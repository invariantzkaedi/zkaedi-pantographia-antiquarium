"""Phase II — OMNICATALOG: Recursive Public Catalog & Sovereign Spec Discovery.

Ingests real public API directories (APIs.guru, Google Discovery, MCP Registry,
OpenRouter, Weather.gov, Mempool.space, USGS) plus local Sovereign specs
(ZCC Blackwell Studio OpenAPI 3.1.0, Bitcoin Cartographer OpenAPI 3.1.0),
with content-addressed caching, cursor persistence, bounded recursion,
cycle detection, schema dependency graphs, and deprecation tracking.
"""

from __future__ import annotations

import hashlib
import json
import urllib.parse
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from .foundation import (
    AuthorizationPolicy,
    BudgetGovernor,
    EvidenceLedger,
    EvidenceLevel,
    SafeHttpClient,
    sha256_bytes,
    utc_now_iso,
)

HTTP_METHODS = frozenset({"get", "post", "put", "patch", "delete", "head", "options", "trace"})


def _extract_openapi_ops(spec: Dict[str, Any], service_id: str, provider: str, version: str, source_tag: str, source_url: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any], List[Dict[str, str]]]:
    """Extract deterministic normalized endpoints, schemas, and $ref edges from OpenAPI 2/3."""
    paths = spec.get("paths") or {}
    endpoints: List[Dict[str, Any]] = []
    if isinstance(paths, dict):
        for path in sorted(paths.keys()):
            methods_obj = paths[path]
            if not isinstance(methods_obj, dict):
                continue
            for method in sorted(methods_obj.keys()):
                if method.lower() not in HTTP_METHODS:
                    continue
                op = methods_obj[method]
                if not isinstance(op, dict):
                    continue
                deprecated = bool(op.get("deprecated", False))
                mutates = method.upper() in ("POST", "PUT", "PATCH", "DELETE")
                endpoints.append({
                    "endpoint_id": f"{provider}:{service_id}:{version}:{method.upper()}:{path}",
                    "provider": provider,
                    "service": service_id,
                    "version": version,
                    "method": method.upper(),
                    "path": path,
                    "protocol": "REST",
                    "operation_id": op.get("operationId") or f"{method.lower()}_{path.strip('/').replace('/', '_') or 'root'}",
                    "summary": str(op.get("summary") or op.get("description") or "")[:180],
                    "deprecated": deprecated,
                    "mutates_state": mutates,
                    "streaming": "stream" in path.lower() or "sse" in str(op.get("responses", {})).lower(),
                    "auth_required": bool(op.get("security") or spec.get("security")),
                    "source_provenance": source_tag,
                    "source_url": source_url,
                    "evidence_level": int(EvidenceLevel.E2_DOCUMENTED),
                    "parameter_count": len(op.get("parameters", []) if isinstance(op.get("parameters"), list) else []),
                    "has_request_body": bool(op.get("requestBody")),
                })

    raw_schemas = (
        (spec.get("components") or {}).get("schemas")
        if isinstance(spec.get("components"), dict)
        else None
    ) or spec.get("definitions") or {}
    schemas: Dict[str, Any] = {}
    ref_edges: List[Dict[str, str]] = []

    def _find_refs(node: Any, acc: Set[str]) -> None:
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str):
                acc.add(ref.split("/")[-1])
            for v in node.values():
                _find_refs(v, acc)
        elif isinstance(node, list):
            for item in node:
                _find_refs(item, acc)

    if isinstance(raw_schemas, dict):
        for sname in sorted(raw_schemas.keys()):
            sdef = raw_schemas[sname]
            if not isinstance(sdef, dict):
                continue
            deps: Set[str] = set()
            _find_refs(sdef, deps)
            props = sdef.get("properties") or {}
            schemas[f"{service_id}:{sname}"] = {
                "service": service_id,
                "name": sname,
                "type": sdef.get("type", "object"),
                "required_fields": sorted(sdef.get("required", [])) if isinstance(sdef.get("required"), list) else [],
                "properties": sorted(props.keys()) if isinstance(props, dict) else [],
                "dependencies": sorted(deps),
                "source_provenance": source_tag,
            }
            for dep in sorted(deps):
                ref_edges.append({"from": f"{service_id}:{sname}", "to": f"{service_id}:{dep}", "service": service_id})

    return endpoints, schemas, ref_edges


def _extract_google_discovery_ops(spec: Dict[str, Any], service_id: str, version: str, source_url: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any], List[Dict[str, str]]]:
    endpoints: List[Dict[str, Any]] = []
    schemas: Dict[str, Any] = {}
    ref_edges: List[Dict[str, str]] = []

    def _walk_resources(res_dict: Dict[str, Any]) -> None:
        for rname in sorted(res_dict.keys()):
            robj = res_dict[rname]
            if not isinstance(robj, dict):
                continue
            methods = robj.get("methods") or {}
            if isinstance(methods, dict):
                for mname in sorted(methods.keys()):
                    mobj = methods[mname]
                    if not isinstance(mobj, dict):
                        continue
                    http_m = str(mobj.get("httpMethod", "GET")).upper()
                    path = "/" + str(mobj.get("path", mname)).lstrip("/")
                    endpoints.append({
                        "endpoint_id": f"google:{service_id}:{version}:{http_m}:{path}",
                        "provider": "google",
                        "service": service_id,
                        "version": version,
                        "method": http_m,
                        "path": path,
                        "protocol": "REST",
                        "operation_id": str(mobj.get("id") or mname),
                        "summary": str(mobj.get("description") or "")[:180],
                        "deprecated": bool(mobj.get("deprecated", False)),
                        "mutates_state": http_m in ("POST", "PUT", "PATCH", "DELETE"),
                        "streaming": bool(mobj.get("supportsMediaDownload", False)),
                        "auth_required": bool(mobj.get("scopes")),
                        "source_provenance": "LIVE_PUBLIC_CATALOG",
                        "source_url": source_url,
                        "evidence_level": int(EvidenceLevel.E2_DOCUMENTED),
                        "parameter_count": len(mobj.get("parameters") or {}),
                        "has_request_body": "request" in mobj,
                    })
            sub = robj.get("resources")
            if isinstance(sub, dict):
                _walk_resources(sub)

    if isinstance(spec.get("resources"), dict):
        _walk_resources(spec["resources"])

    raw_schemas = spec.get("schemas") or {}
    if isinstance(raw_schemas, dict):
        for sname in sorted(raw_schemas.keys()):
            sdef = raw_schemas[sname]
            if not isinstance(sdef, dict):
                continue
            props = sdef.get("properties") or {}
            deps: Set[str] = set()
            if isinstance(props, dict):
                for pv in props.values():
                    if isinstance(pv, dict) and isinstance(pv.get("$ref"), str):
                        deps.add(pv["$ref"])
            schemas[f"google.{service_id}:{sname}"] = {
                "service": f"google.{service_id}",
                "name": sname,
                "type": sdef.get("type", "object"),
                "required_fields": [],
                "properties": sorted(props.keys()) if isinstance(props, dict) else [],
                "dependencies": sorted(deps),
                "source_provenance": "LIVE_PUBLIC_CATALOG",
            }
            for dep in sorted(deps):
                ref_edges.append({"from": f"google.{service_id}:{sname}", "to": f"google.{service_id}:{dep}", "service": f"google.{service_id}"})

    return endpoints, schemas, ref_edges


def detect_schema_cycles(edges: List[Dict[str, str]]) -> List[List[str]]:
    """Bounded DFS cycle detection in schema dependency graph."""
    adj: Dict[str, List[str]] = {}
    for e in edges:
        adj.setdefault(e["from"], []).append(e["to"])
    visited: Set[str] = set()
    stack: Set[str] = set()
    cycles: List[List[str]] = []

    def _dfs(node: str, path: List[str]) -> None:
        if len(cycles) >= 16:
            return
        visited.add(node)
        stack.add(node)
        for nxt in adj.get(node, ()):
            if nxt not in visited:
                _dfs(nxt, path + [nxt])
            elif nxt in stack:
                idx = path.index(nxt) if nxt in path else 0
                cycles.append(path[idx:] + [nxt])
        stack.remove(node)

    for n in sorted(adj.keys()):
        if n not in visited:
            _dfs(n, [n])
    return cycles


class OmniCatalogEngine:
    """Bounded recursive public & local API catalog engine."""

    PUBLIC_ALLOWED_HOSTS = (
        "api.apis.guru",
        "discovery.googleapis.com",
        "*.googleapis.com",
        "registry.modelcontextprotocol.io",
        "openrouter.ai",
        "api.weather.gov",
        "mempool.space",
        "earthquake.usgs.gov",
        "raw.githubusercontent.com",
    )

    def __init__(
        self,
        pantographia_root: Path,
        workspace_root: Path,
        budget: BudgetGovernor,
        ledger: EvidenceLedger,
        max_recursion_depth: int = 4,
    ) -> None:
        self.pantographia_root = pantographia_root
        self.workspace_root = workspace_root
        self.budget = budget
        self.ledger = ledger
        self.max_recursion_depth = max_recursion_depth
        self.cache_dir = pantographia_root / "cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cursor_path = self.cache_dir / "cursors.json"

        self.policy = AuthorizationPolicy(
            policy_id="omnicatalog_public_readonly",
            allowed_schemes=("https",),
            allowed_hosts=self.PUBLIC_ALLOWED_HOSTS,
            allowed_methods=("GET", "HEAD"),
            allow_loopback_http=False,
            allow_side_effects=False,
            allow_redirects=False,
            max_response_bytes=20_000_000,
        )
        self.client = SafeHttpClient(self.policy, self.budget, self.ledger, timeout=15.0, max_retries=1)
        self.visited_urls: Set[str] = set()
        self.cache_hits = 0
        self.cache_misses = 0

    def _fetch_json_cached(self, url: str, depth: int, phase: str = "discovery", bypass_cache: bool = False) -> Tuple[Optional[Any], Dict[str, Any]]:
        if depth > self.max_recursion_depth:
            return None, {"status": None, "reason": "MAX_RECURSION_DEPTH_REACHED", "url": url}
        if url in self.visited_urls:
            return None, {"status": None, "reason": "CYCLE_DETECTED_SKIPPED", "url": url}
        self.visited_urls.add(url)

        key_hash = hashlib.sha256(url.encode("utf-8")).hexdigest()
        cache_file = self.cache_dir / f"{key_hash}.json"
        if not bypass_cache and cache_file.exists():
            try:
                cached_doc = json.loads(cache_file.read_text(encoding="utf-8"))
                self.cache_hits += 1
                self.ledger.append("OMNICATALOG_CACHE_HIT", {"url": url, "cache_sha256": cached_doc.get("sha256"), "depth": depth})
                return cached_doc.get("payload"), {"status": 200, "cached": True, "sha256": cached_doc.get("sha256"), "url": url}
            except Exception:
                pass

        self.cache_misses += 1
        try:
            res = self.client.request("GET", url, phase=phase, bypass_rate_limit=True)
        except Exception as exc:
            return None, {"status": None, "reason": str(exc), "url": url}

        if res.get("ok") and res.get("parsed_json") is not None and not res.get("truncated"):
            payload = res["parsed_json"]
            cache_wrap = {"url": url, "fetched_at": utc_now_iso(), "sha256": res["response_sha256"], "payload": payload}
            cache_file.write_text(json.dumps(cache_wrap, ensure_ascii=True), encoding="utf-8")
            return payload, {"status": res["status"], "cached": False, "sha256": res["response_sha256"], "bytes": res["bytes_read"], "url": url}
        return None, {"status": res.get("status"), "reason": res.get("envelope_reason"), "url": url}

    def run_discovery(self) -> Dict[str, Any]:
        services: Dict[str, Dict[str, Any]] = {}
        endpoints: List[Dict[str, Any]] = []
        schemas: Dict[str, Any] = {}
        ref_edges: List[Dict[str, str]] = []
        cursors: Dict[str, Any] = {}
        fetch_observations: List[Dict[str, Any]] = []
        openrouter_models: List[Dict[str, Any]] = []

        # Queue of bounded recursive spec fetches: (url, depth, kind, meta)
        spec_queue: deque = deque()

        # 1. APIs.guru catalog
        guru_metrics, gm_meta = self._fetch_json_cached("https://api.apis.guru/v2/metrics.json", depth=0, phase="recon")
        fetch_observations.append({"target": "apis_guru_metrics", **gm_meta})

        guru_list, gl_meta = self._fetch_json_cached("https://api.apis.guru/v2/list.json", depth=0, phase="discovery")
        fetch_observations.append({"target": "apis_guru_list", **gl_meta})
        if isinstance(guru_list, dict):
            # Take up to 220 diverse preferred APIs deterministically
            selected_keys = sorted(guru_list.keys())[:220]
            spec_candidates = 0
            for k in selected_keys:
                entry = guru_list[k]
                if not isinstance(entry, dict):
                    continue
                pref = str(entry.get("preferred", ""))
                versions = entry.get("versions") or {}
                v_obj = versions.get(pref) if isinstance(versions, dict) else None
                if not isinstance(v_obj, dict):
                    continue
                info = v_obj.get("info") or {}
                cats = info.get("x-apisguru-categories") or []
                swagger_url = v_obj.get("swaggerUrl") or ""
                svc_id = f"apisguru:{k}"
                services[svc_id] = {
                    "service_id": svc_id,
                    "provider": k.split(":")[0] if ":" in k else k,
                    "name": k,
                    "title": str(info.get("title") or k)[:120],
                    "preferred_version": pref,
                    "all_versions": sorted(versions.keys()) if isinstance(versions, dict) else [pref],
                    "deprecated_versions": max(0, (len(versions) - 1) if isinstance(versions, dict) else 0),
                    "categories": cats if isinstance(cats, list) else [],
                    "spec_url": swagger_url,
                    "spec_format": str(v_obj.get("openapiVer") or "openapi"),
                    "source_provenance": "LIVE_PUBLIC_CATALOG",
                    "catalog_sha256": gl_meta.get("sha256"),
                    "evidence_level": int(EvidenceLevel.E2_DOCUMENTED if swagger_url else EvidenceLevel.E1_OBSERVED),
                }
                # Queue up to 40 real OpenAPI JSON specs hosted on api.apis.guru
                if spec_candidates < 40 and isinstance(swagger_url, str) and swagger_url.startswith("https://api.apis.guru/"):
                    spec_queue.append((swagger_url, 1, "openapi", {"service": k, "provider": k.split(":")[0], "version": pref}))
                    spec_candidates += 1

        # 2. Google Discovery catalog
        g_disc, gd_meta = self._fetch_json_cached("https://discovery.googleapis.com/discovery/v1/apis", depth=0, phase="discovery")
        fetch_observations.append({"target": "google_discovery", **gd_meta})
        if isinstance(g_disc, dict) and isinstance(g_disc.get("items"), list):
            preferred_items = [it for it in g_disc["items"] if isinstance(it, dict) and it.get("preferred")]
            preferred_items.sort(key=lambda x: (str(x.get("name", "")), str(x.get("version", ""))))
            deep_google_targets = {
                "oauth2", "discovery", "dns", "books", "translate",
                "calendar", "drive", "gmail", "sheets", "docs",
                "youtube", "blogger", "storage", "pubsub", "bigquery",
                "cloudresourcemanager", "iam", "kms", "secretmanager",
                "tasks", "slides", "forms", "people", "fitness", "classroom",
            }
            g_spec_count = 0
            for idx_g, it in enumerate(preferred_items):
                name = str(it.get("name", "unknown"))
                ver = str(it.get("version", "v1"))
                svc_id = f"google:{name}"
                durl = str(it.get("discoveryRestUrl") or "")
                want_deep = (name in deep_google_targets and durl.startswith("https://") and g_spec_count < 25)
                if idx_g < 140 or want_deep:
                    services[svc_id] = {
                        "service_id": svc_id,
                        "provider": "google",
                        "name": name,
                        "title": str(it.get("title") or name)[:120],
                        "preferred_version": ver,
                        "all_versions": [ver],
                        "deprecated_versions": 0,
                        "categories": ["google_discovery"],
                        "spec_url": durl,
                        "spec_format": "google-discovery-v1",
                        "source_provenance": "LIVE_PUBLIC_CATALOG",
                        "catalog_sha256": gd_meta.get("sha256"),
                        "evidence_level": int(EvidenceLevel.E2_DOCUMENTED if durl else EvidenceLevel.E1_OBSERVED),
                    }
                if want_deep:
                    spec_queue.append((durl, 1, "google_discovery", {"service": name, "version": ver}))
                    g_spec_count += 1

        # 3. MCP Registry (with cursor pagination)
        mcp_url = "https://registry.modelcontextprotocol.io/v0.1/servers"
        mcp_pages = 0
        while mcp_url and mcp_pages < 2:
            mcp_data, mcp_meta = self._fetch_json_cached(mcp_url, depth=mcp_pages, phase="discovery")
            fetch_observations.append({"target": f"mcp_registry_p{mcp_pages}", **mcp_meta})
            if not isinstance(mcp_data, dict):
                break
            servers = mcp_data.get("servers") or []
            for item in servers:
                srv = item.get("server") if isinstance(item, dict) and "server" in item else item
                if not isinstance(srv, dict):
                    continue
                sname = str(srv.get("name") or srv.get("title") or f"mcp_{len(services)}")
                ver = str(srv.get("version") or "0.1")
                svc_id = f"mcp:{sname}"
                services[svc_id] = {
                    "service_id": svc_id,
                    "provider": sname.split("/")[0] if "/" in sname else "mcp_registry",
                    "name": sname,
                    "title": str(srv.get("description") or sname)[:120],
                    "preferred_version": ver,
                    "all_versions": [ver],
                    "deprecated_versions": 0,
                    "categories": ["mcp"],
                    "spec_url": mcp_url,
                    "spec_format": "mcp-registry-v0.1",
                    "source_provenance": "LIVE_PUBLIC_CATALOG",
                    "catalog_sha256": mcp_meta.get("sha256"),
                    "evidence_level": int(EvidenceLevel.E1_OBSERVED),
                }
            next_cursor = ((mcp_data.get("metadata") or {}).get("nextCursor")) if isinstance(mcp_data.get("metadata"), dict) else None
            cursors[f"mcp_registry_page_{mcp_pages}"] = next_cursor
            if next_cursor:
                mcp_url = f"https://registry.modelcontextprotocol.io/v0.1/servers?cursor={urllib.parse.quote(str(next_cursor))}"
                mcp_pages += 1
            else:
                mcp_url = ""

        # 4. OpenRouter Model Pricing & Capability Catalog
        or_data, or_meta = self._fetch_json_cached("https://openrouter.ai/api/v1/models", depth=0, phase="models")
        fetch_observations.append({"target": "openrouter_models", **or_meta})
        services["openrouter:models_catalog"] = {
            "service_id": "openrouter:models_catalog",
            "provider": "openrouter",
            "name": "openrouter/models",
            "title": "OpenRouter Unified Model & Pricing Catalog",
            "preferred_version": "v1",
            "all_versions": ["v1"],
            "deprecated_versions": 0,
            "categories": ["ai_inference", "pricing"],
            "spec_url": "https://openrouter.ai/api/v1/models",
            "spec_format": "json-catalog",
            "source_provenance": "LIVE_PUBLIC_CATALOG",
            "catalog_sha256": or_meta.get("sha256"),
            "evidence_level": int(EvidenceLevel.E2_DOCUMENTED if isinstance(or_data, dict) else EvidenceLevel.E1_OBSERVED),
        }
        if isinstance(or_data, dict) and isinstance(or_data.get("data"), list):
            for m in or_data["data"][:40]:
                if not isinstance(m, dict):
                    continue
                pricing = m.get("pricing") or {}
                try:
                    prompt_usd_1m = round(float(pricing.get("prompt", 0.0)) * 1_000_000, 4)
                    comp_usd_1m = round(float(pricing.get("completion", 0.0)) * 1_000_000, 4)
                except Exception:
                    prompt_usd_1m, comp_usd_1m = 0.0, 0.0
                openrouter_models.append({
                    "id": m.get("id"),
                    "context_length": m.get("context_length"),
                    "prompt_usd_per_1m": prompt_usd_1m,
                    "completion_usd_per_1m": comp_usd_1m,
                    "supported_parameters": sorted(m.get("supported_parameters") or []),
                })
            endpoints.append({
                "endpoint_id": "openrouter:models_catalog:v1:GET:/api/v1/models",
                "provider": "openrouter",
                "service": "models_catalog",
                "version": "v1",
                "method": "GET",
                "path": "/api/v1/models",
                "protocol": "REST",
                "operation_id": "list_openrouter_models",
                "summary": f"Observed {len(or_data['data'])} models with USD pricing",
                "deprecated": False,
                "mutates_state": False,
                "streaming": False,
                "auth_required": False,
                "source_provenance": "LIVE_PUBLIC_CATALOG",
                "source_url": "https://openrouter.ai/api/v1/models",
                "evidence_level": int(EvidenceLevel.E3_EXECUTED),
                "parameter_count": 0,
                "has_request_body": False,
            })

        # 5. Live Public OpenAPI + Scientific + Bitcoin Fee Endpoints
        weather_spec, w_meta = self._fetch_json_cached("https://api.weather.gov/openapi.json", depth=1, phase="schema")
        fetch_observations.append({"target": "weather_gov_openapi", **w_meta})
        if isinstance(weather_spec, dict) and "paths" in weather_spec:
            services["noaa:weather_gov"] = {
                "service_id": "noaa:weather_gov",
                "provider": "noaa",
                "name": "api.weather.gov",
                "title": "National Weather Service API",
                "preferred_version": str((weather_spec.get("info") or {}).get("version", "v1")),
                "all_versions": [str((weather_spec.get("info") or {}).get("version", "v1"))],
                "deprecated_versions": 0,
                "categories": ["scientific", "weather"],
                "spec_url": "https://api.weather.gov/openapi.json",
                "spec_format": "openapi-3.0",
                "source_provenance": "LIVE_PUBLIC_CATALOG",
                "catalog_sha256": w_meta.get("sha256"),
                "evidence_level": int(EvidenceLevel.E2_DOCUMENTED),
            }
            w_eps, w_sch, w_edges = _extract_openapi_ops(
                weather_spec, "weather_gov", "noaa", str((weather_spec.get("info") or {}).get("version", "v1")),
                "LIVE_PUBLIC_CATALOG", "https://api.weather.gov/openapi.json"
            )
            endpoints.extend(w_eps)
            schemas.update(w_sch)
            ref_edges.extend(w_edges)

        for svc_id, prov, url, op_id in [
            ("mempool:space_fees", "mempool", "https://mempool.space/api/v1/fees/recommended", "get_recommended_fees"),
            ("usgs:earthquakes", "usgs", "https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&limit=5", "query_earthquakes"),
        ]:
            payload, p_meta = self._fetch_json_cached(url, depth=0, phase="discovery")
            fetch_observations.append({"target": svc_id, **p_meta})
            parsed_path = urllib.parse.urlsplit(url).path
            ok_obs = payload is not None
            services[svc_id] = {
                "service_id": svc_id,
                "provider": prov,
                "name": svc_id,
                "title": f"{prov.upper()} Live Read-Only Endpoint",
                "preferred_version": "v1",
                "all_versions": ["v1"],
                "deprecated_versions": 0,
                "categories": ["bitcoin" if prov == "mempool" else "scientific"],
                "spec_url": url,
                "spec_format": "json-rest",
                "source_provenance": "LIVE_PUBLIC_CATALOG",
                "catalog_sha256": p_meta.get("sha256"),
                "evidence_level": int(EvidenceLevel.E3_EXECUTED if ok_obs else EvidenceLevel.E1_OBSERVED),
            }
            endpoints.append({
                "endpoint_id": f"{prov}:{svc_id}:v1:GET:{parsed_path}",
                "provider": prov,
                "service": svc_id,
                "version": "v1",
                "method": "GET",
                "path": parsed_path,
                "protocol": "REST",
                "operation_id": op_id,
                "summary": f"Live read-only JSON endpoint ({'observed HTTP 200' if ok_obs else 'unavailable'})",
                "deprecated": False,
                "mutates_state": False,
                "streaming": False,
                "auth_required": False,
                "source_provenance": "LIVE_PUBLIC_CATALOG",
                "source_url": url,
                "evidence_level": int(EvidenceLevel.E3_EXECUTED if ok_obs else EvidenceLevel.E1_OBSERVED),
                "parameter_count": 0,
                "has_request_body": False,
            })

        # 6. Process bounded recursive spec queue
        while spec_queue:
            s_url, depth, kind, meta = spec_queue.popleft()
            spec_doc, s_meta = self._fetch_json_cached(s_url, depth=depth, phase="schema")
            fetch_observations.append({"target": f"recursive_{meta['service']}", **s_meta})
            if not isinstance(spec_doc, dict):
                continue
            if kind == "openapi" and "paths" in spec_doc:
                ops, sch, edges = _extract_openapi_ops(
                    spec_doc, meta["service"], meta["provider"], meta["version"], "LIVE_PUBLIC_CATALOG", s_url
                )
                endpoints.extend(ops)
                schemas.update(sch)
                ref_edges.extend(edges)
            elif kind == "google_discovery" and "resources" in spec_doc:
                ops, sch, edges = _extract_google_discovery_ops(spec_doc, meta["service"], meta["version"], s_url)
                endpoints.extend(ops)
                schemas.update(sch)
                ref_edges.extend(edges)

        # 7. Local Sovereign OpenAPI Specifications (direct disk ingestion with SHA-256)
        local_specs = [
            ("sovereign_blackwell_studio", "zkaedi_zcc", Path(r"H:\__DOWNLOADS\zcc_github_upload\docs\openapi.json")),
            ("bitcoin_cartographer_v2", "zkaedi_btc", self.workspace_root / "out" / "bitcoin_api_openapi_3_1.json"),
        ]
        for svc_id, prov, spath in local_specs:
            if not spath.exists():
                continue
            raw_bytes = spath.read_bytes()
            spec_sha = sha256_bytes(raw_bytes)
            spec_obj = json.loads(raw_bytes.decode("utf-8"))
            ver = str((spec_obj.get("info") or {}).get("version", "1.0.0"))
            services[f"{prov}:{svc_id}"] = {
                "service_id": f"{prov}:{svc_id}",
                "provider": prov,
                "name": svc_id,
                "title": str((spec_obj.get("info") or {}).get("title", svc_id)),
                "preferred_version": ver,
                "all_versions": [ver],
                "deprecated_versions": 0,
                "categories": ["sovereign_local"],
                "spec_url": str(spath),
                "spec_format": f"openapi-{spec_obj.get('openapi', '3.1.0')}",
                "source_provenance": "LOCAL_SOVEREIGN_SPEC",
                "catalog_sha256": spec_sha,
                "evidence_level": int(EvidenceLevel.E2_DOCUMENTED),
            }
            ops, sch, edges = _extract_openapi_ops(spec_obj, svc_id, prov, ver, "LOCAL_SOVEREIGN_SPEC", str(spath))
            endpoints.extend(ops)
            schemas.update(sch)
            ref_edges.extend(edges)
            self.ledger.append("LOCAL_SPEC_INGESTED", {"service": svc_id, "path": str(spath), "sha256": spec_sha, "operations": len(ops)})

        # Deduplicate & sort deterministically
        ep_map: Dict[str, Dict[str, Any]] = {}
        for ep in endpoints:
            ep_map[ep["endpoint_id"]] = ep
        sorted_endpoints = [ep_map[k] for k in sorted(ep_map.keys())]
        sorted_services = [services[k] for k in sorted(services.keys())]
        sorted_edges = sorted(ref_edges, key=lambda e: (e["from"], e["to"]))
        schema_cycles = detect_schema_cycles(sorted_edges)

        self.cursor_path.write_text(json.dumps(cursors, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        universe = {
            "schema": "zkaedi.pantographia.api_universe.v4",
            "generated_at": utc_now_iso(),
            "total_services": len(sorted_services),
            "live_public_services": sum(1 for s in sorted_services if s["source_provenance"] == "LIVE_PUBLIC_CATALOG"),
            "local_sovereign_services": sum(1 for s in sorted_services if s["source_provenance"] == "LOCAL_SOVEREIGN_SPEC"),
            "endpoints_per_service": round(len(sorted_endpoints) / max(1, len(sorted_services)), 2),
            "deprecated_versions_tracked": sum(s["deprecated_versions"] for s in sorted_services),
            "recursion_bound": self.max_recursion_depth,
            "cache_stats": {"hits": self.cache_hits, "misses": self.cache_misses},
            "apis_guru_metrics_snapshot": guru_metrics if isinstance(guru_metrics, dict) else {},
            "openrouter_sample_models": openrouter_models,
            "fetch_observations": fetch_observations,
            "services": sorted_services,
        }
        endpoint_registry = {
            "schema": "zkaedi.pantographia.endpoint_registry.v4",
            "generated_at": utc_now_iso(),
            "total_endpoints": len(sorted_endpoints),
            "deterministic_order": True,
            "endpoints": sorted_endpoints,
        }
        schema_registry = {
            "schema": "zkaedi.pantographia.schema_registry.v4",
            "generated_at": utc_now_iso(),
            "total_schemas": len(schemas),
            "total_dependency_edges": len(sorted_edges),
            "cycles_detected": len(schema_cycles),
            "cycle_samples": schema_cycles[:8],
            "schemas": schemas,
            "dependency_edges": sorted_edges[:500],
        }
        return {
            "universe": universe,
            "endpoint_registry": endpoint_registry,
            "schema_registry": schema_registry,
        }
