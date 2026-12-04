#!/usr/bin/env python3
"""ZKAEDI PANTOGRAPHIA OMEGA v4.0 — Zero-Dependency MCP JSON-RPC 2.0 Server.

Supports stdio MCP transport (`initialize`, `notifications/initialized`, `tools/list`,
`tools/call`, `resources/list`, `resources/read`) and `--smoke-test`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

MAX_RPC_LINE_BYTES = 262_144
PANTOGRAPHIA_ROOT = Path(__file__).resolve().parent
if str(PANTOGRAPHIA_ROOT) not in sys.path:
    sys.path.insert(0, str(PANTOGRAPHIA_ROOT))

from pantographia_engine.foundation import EvidenceLedger


def _load_json(name: str) -> Dict[str, Any]:
    p = PANTOGRAPHIA_ROOT / name
    if not p.exists():
        return {"error": f"{name} not built yet"}
    return json.loads(p.read_text(encoding="utf-8"))


TOOLS: List[Dict[str, Any]] = [
    {
        "name": "pantographia_universe_summary",
        "description": "Return summary of discovered live public and sovereign API services.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "pantographia_search_endpoints",
        "description": "Search normalized endpoints by substring or protocol.",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string"}, "protocol": {"type": "string"}, "limit": {"type": "integer"}},
            "additionalProperties": False,
        },
    },
    {
        "name": "pantographia_check_wormholes",
        "description": "Inspect verified semantic substitutes and rejected false wormhole counterexamples.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "pantographia_verify_ledger",
        "description": "Cryptographically verify PANTOGRAPHIA_EVIDENCE_LEDGER.jsonl hash chain and HMACs.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "pantographia_protocol_matrix",
        "description": "Return 12-protocol conformance matrix including explicit NOT_SUPPORTED statuses.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "pantographia_security_posture",
        "description": "Return authorization, containment, redaction, and Z3 formal proof status.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "pantographia_boss_battles",
        "description": "Return execution results of all 10 adversarial boss battles.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "pantographia_release_status",
        "description": "Return release manifest core status, omniverse status, and honest gap inventory.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
]

RESOURCES: List[Dict[str, Any]] = [
    {"uri": "pantographia://universe", "name": "API Universe Registry", "mimeType": "application/json"},
    {"uri": "pantographia://protocols", "name": "12-Protocol Matrix", "mimeType": "application/json"},
    {"uri": "pantographia://manifest", "name": "Release Manifest", "mimeType": "application/json"},
]


TOOL_SCHEMA_MAP: Dict[str, Dict[str, Any]] = {t["name"]: t["inputSchema"] for t in TOOLS}


def _validate_tool_args(name: str, args: Any) -> Dict[str, Any]:
    if name not in TOOL_SCHEMA_MAP:
        raise KeyError(f"Unknown tool: {name}")
    if args is None:
        args = {}
    if not isinstance(args, dict):
        raise ValueError("Tool arguments must be a JSON object")
    schema = TOOL_SCHEMA_MAP[name]
    allowed_props = set((schema.get("properties") or {}).keys())
    extra = sorted(set(args.keys()) - allowed_props)
    if extra and schema.get("additionalProperties") is False:
        raise ValueError(f"Unexpected argument(s): {extra}")
    return args


def handle_tool_call(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    args = _validate_tool_args(name, args)
    if name == "pantographia_universe_summary":
        u = _load_json("PANTOGRAPHIA_API_UNIVERSE.json")
        return {
            "total_services": u.get("total_services"),
            "live_public_services": u.get("live_public_services"),
            "local_sovereign_services": u.get("local_sovereign_services"),
            "deprecated_versions_tracked": u.get("deprecated_versions_tracked"),
        }
    if name == "pantographia_search_endpoints":
        reg = _load_json("PANTOGRAPHIA_ENDPOINT_REGISTRY.json")
        q_raw = args.get("query", "")
        proto_raw = args.get("protocol", "")
        if not isinstance(q_raw, str) or not isinstance(proto_raw, str):
            raise ValueError("query and protocol must be strings")
        if len(q_raw) > 256 or len(proto_raw) > 64:
            raise ValueError("query or protocol exceeds maximum length")
        q = q_raw.lower()
        proto = proto_raw.lower()
        lim_raw = args.get("limit", 10)
        if not isinstance(lim_raw, int) or isinstance(lim_raw, bool):
            raise ValueError("limit must be an integer")
        lim = min(50, max(1, lim_raw))
        hits = [
            ep for ep in reg.get("endpoints", [])
            if (not q or q in ep.get("endpoint_id", "").lower() or q in ep.get("summary", "").lower())
            and (not proto or ep.get("protocol", "").lower() == proto)
        ][:lim]
        return {"count": len(hits), "endpoints": hits}
    if name == "pantographia_check_wormholes":
        wr = _load_json("PANTOGRAPHIA_WORMHOLE_REPORT.json")
        return {
            "formula": wr.get("formula"),
            "verified_count": len(wr.get("verified_substitutes", [])),
            "rejected_count": len(wr.get("rejected_with_counterexamples", [])),
            "verified_substitutes": wr.get("verified_substitutes", [])[:5],
        }
    if name == "pantographia_verify_ledger":
        return EvidenceLedger.verify_jsonl(PANTOGRAPHIA_ROOT / "PANTOGRAPHIA_EVIDENCE_LEDGER.jsonl")
    if name == "pantographia_protocol_matrix":
        return _load_json("PANTOGRAPHIA_PROTOCOL_MATRIX.json")
    if name == "pantographia_security_posture":
        return {
            "security": _load_json("PANTOGRAPHIA_SECURITY_REPORT.json"),
            "formal_proofs": _load_json("PANTOGRAPHIA_FORMAL_PROOF_REPORT.json"),
        }
    if name == "pantographia_boss_battles":
        return _load_json("PANTOGRAPHIA_BOSS_BATTLE_REPORT.json")
    if name == "pantographia_release_status":
        return _load_json("PANTOGRAPHIA_RELEASE_MANIFEST.json")
    raise KeyError(f"Unknown tool: {name}")


def dispatch_rpc(req: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(req, dict) or req.get("jsonrpc") != "2.0":
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request: expected JSON-RPC 2.0 object"}}
    rid = req.get("id")
    method = req.get("method", "")
    if not isinstance(method, str):
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32600, "message": "Invalid Request: method must be a string"}}
    params = req.get("params")
    if params is None:
        params = {}
    if not isinstance(params, dict):
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": "Invalid params: object expected"}}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": rid,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": {"name": "zkaedi-pantographia-mcp", "version": "4.0.0"},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        tname = str(params.get("name", ""))
        targs = params.get("arguments", {})
        try:
            data = handle_tool_call(tname, targs)
            return {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {"content": [{"type": "text", "text": json.dumps(data, sort_keys=True)}]},
            }
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": str(exc)}}
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"resources": RESOURCES}}
    if method == "resources/read":
        uri = str(params.get("uri", ""))
        mapping = {
            "pantographia://universe": "PANTOGRAPHIA_API_UNIVERSE.json",
            "pantographia://protocols": "PANTOGRAPHIA_PROTOCOL_MATRIX.json",
            "pantographia://manifest": "PANTOGRAPHIA_RELEASE_MANIFEST.json",
        }
        if not uri.startswith("pantographia://") or uri not in mapping:
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": f"Unknown resource: {uri}"}}
        txt = json.dumps(_load_json(mapping[uri]), sort_keys=True)
        return {"jsonrpc": "2.0", "id": rid, "result": {"contents": [{"uri": uri, "mimeType": "application/json", "text": txt}]}}
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def smoke_test() -> int:
    checks = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        {"jsonrpc": "2.0", "id": 3, "method": "resources/list", "params": {}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "pantographia_protocol_matrix", "arguments": {}}},
    ]
    outs = [dispatch_rpc(c) for c in checks]
    if not (outs[0] and outs[0]["result"]["serverInfo"]["name"] == "zkaedi-pantographia-mcp"):
        raise RuntimeError("MCP initialize smoke test failed")
    if not (outs[1] and len(outs[1]["result"]["tools"]) == len(TOOLS)):
        raise RuntimeError("MCP tools/list smoke test failed")
    if not (outs[2] and len(outs[2]["result"]["resources"]) == len(RESOURCES)):
        raise RuntimeError("MCP resources/list smoke test failed")
    if not (outs[3] and "content" in outs[3]["result"]):
        raise RuntimeError("MCP tools/call smoke test failed")

    # Negative controls (must fail closed even under -O -B)
    bad_arg = dispatch_rpc({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "pantographia_protocol_matrix", "arguments": {"evil": 1}}})
    if not (bad_arg and "error" in bad_arg):
        raise RuntimeError("MCP allowed unexpected tool argument")
    bad_uri = dispatch_rpc({"jsonrpc": "2.0", "id": 6, "method": "resources/read", "params": {"uri": "file:///etc/passwd"}})
    if not (bad_uri and "error" in bad_uri):
        raise RuntimeError("MCP allowed non-pantographia URI")
    bad_ver = dispatch_rpc({"jsonrpc": "1.0", "id": 7, "method": "tools/list"})
    if not (bad_ver and "error" in bad_ver and bad_ver["error"]["code"] == -32600):
        raise RuntimeError("MCP accepted non-2.0 JSON-RPC")

    print(json.dumps({"smoke_test": "PASSED", "tools": len(TOOLS), "resources": len(RESOURCES), "negative_controls": 3}))
    return 0


def main() -> int:
    if "--smoke-test" in sys.argv:
        return smoke_test()
    while True:
        line = sys.stdin.readline(MAX_RPC_LINE_BYTES + 1)
        if not line:
            break
        if len(line.encode("utf-8", errors="replace")) > MAX_RPC_LINE_BYTES:
            if not line.endswith("\n"):
                # Drain remainder of oversized line safely
                while True:
                    chunk = sys.stdin.readline(65536)
                    if not chunk or chunk.endswith("\n"):
                        break
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Request line exceeds 262144 bytes"}}) + "\n")
            sys.stdout.flush()
            continue
        s = line.strip()
        if not s:
            continue
        try:
            req = json.loads(s)
        except Exception:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}) + "\n")
            sys.stdout.flush()
            continue
        resp = dispatch_rpc(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
