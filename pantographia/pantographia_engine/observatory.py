"""Phase IX — PANTOPTES: Zero-CDN Interactive Offline API Universe Observatory.

Strict ZCC-EF-7 compliance:
- 0 external CDNs, stylesheets, scripts, or images
- Strict offline Content-Security-Policy meta tag
- Single <script> tag
- 0 inline on*= attributes
- HiDPI 2D, 3D orbital, and 24D projection canvas with hover tooltip, zoom, pause, and wormhole edges
- Visual Evidence E0..E6, OIKONOMIA phase bars, EIG vs Uniform bars, Security checklist, Honest Gaps
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict


def _safe_json_for_html(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=True).replace("</", "<\\/")


def render_observatory_html(bundle: Dict[str, Any]) -> str:
    universe = bundle["universe"]
    endpoints = bundle["endpoint_registry"]
    schemas = bundle["schema_registry"]
    protocols = bundle["protocol_matrix"]
    wormholes = bundle["wormhole_report"]
    semantic_graph = bundle["semantic_graph"]
    cost = bundle["cost_report"]
    security = bundle["security_report"]
    mutation = bundle["mutation_report"]
    proofs = bundle["formal_proof_report"]
    diff = bundle["differential_report"]
    compat = bundle["compatibility_matrix"]
    bosses = bundle["boss_battle_report"]
    ledger_tail = bundle["ledger_tail"]
    honest_gaps = bundle.get("honest_gap_inventory", [])

    ep_list = endpoints.get("endpoints", [])
    ev_counts = {f"E{i}": 0 for i in range(7)}
    for ep in ep_list:
        lvl = int(ep.get("evidence_level", 0))
        k = f"E{max(0, min(6, lvl))}"
        ev_counts[k] = ev_counts.get(k, 0) + 1

    compact_endpoints = [
        {
            "endpoint_id": ep.get("endpoint_id", ""),
            "service_id": ep.get("service_id", ""),
            "protocol": ep.get("protocol", ""),
            "evidence_level": int(ep.get("evidence_level", 0)),
            "source_provenance": ep.get("source_provenance", ""),
            "mutates_state": bool(ep.get("mutates_state", False)),
            "summary": str(ep.get("summary", ""))[:180],
        }
        for ep in ep_list
    ]

    embedded = {
        "meta": {
            "core_release_status": bundle.get("core_release_status", "VERIFIED"),
            "omniverse_full_target_status": bundle.get("omniverse_full_target_status", "PARTIAL"),
            "total_services": universe.get("total_services", 0),
            "live_public_services": universe.get("live_public_services", 0),
            "local_sovereign_services": universe.get("local_sovereign_services", 0),
            "endpoints_per_service": universe.get("endpoints_per_service", 0),
            "total_endpoints": endpoints.get("total_endpoints", 0),
            "embedded_endpoints_count": len(compact_endpoints),
            "total_schemas": schemas.get("total_schemas", 0),
            "total_edges": schemas.get("total_dependency_edges", 0),
            "protocols_verified": protocols.get("verified_families", 0),
            "protocols_total": protocols.get("total_families", 12),
            "nemesis_total": bundle["nemesis_1m"].get("total_cases", 0),
            "nemesis_passed": bundle["nemesis_1m"].get("total_passed", 0),
            "bosses_defeated": bosses.get("defeated_count", 0),
            "mutants_killed": mutation.get("killed", 0),
            "mutants_total": mutation.get("total_mutants", 0),
            "z3_proven": len([x for x in proofs.get("invariants", []) if x.get("status") == "PROVEN_IN_FORMAL_MODEL"]),
            "wasm_mismatches": (diff.get("wasm32_vs_gcc_c99") or {}).get("mismatches_vs_gcc_c99", -1),
            "security_controls_passed": len([c for c in security.get("controls", []) if c.get("passed")]),
            "security_controls_total": len(security.get("controls", [])),
            "ed25519_pubkey_fingerprint": bundle.get("ed25519_pubkey_fingerprint", "LOCAL_ONLY"),
            "chronographia_nc_passed": ((bundle.get("chronographia") or {}).get("synthetic_breaking_negative_control") or {}).get("passed", False),
            "syllogismos_64d_f1": (((bundle.get("syllogismos") or {}).get("blind_equivalence_tournament") or {}).get("syllogismos_64d_policy_gated") or {}).get("f1", 0.0),
            "syllogismos_dags": len((bundle.get("syllogismos") or {}).get("autonomous_composed_dags") or []),
            "evidence_distribution": ev_counts,
        },
        "services": universe.get("services", [])[:480],
        "endpoints": compact_endpoints,
        "nodes_24d": semantic_graph.get("nodes", [])[:120],
        "wormholes": (wormholes.get("verified_substitutes", []) + wormholes.get("rejected_with_counterexamples", []))[:60],
        "schema_edges": schemas.get("dependency_edges", [])[:120],
        "protocols": protocols.get("protocols", {}),
        "cost": cost,
        "security": security,
        "mutation": mutation,
        "proofs": proofs,
        "diff": diff,
        "compat": compat.get("targets", {}),
        "bosses": bosses.get("battles", []),
        "nemesis_categories": bundle["nemesis_1m"].get("categories", []),
        "ledger_tail": ledger_tail[-40:],
        "honest_gaps": honest_gaps,
    }

    data_json = _safe_json_for_html(embedded)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data: blob:; connect-src 'none'; base-uri 'none'; form-action 'none';">
<title>ZKAEDI PANTOPTES v5.0.0 — PANORAMA INFINITUM Observatory</title>
<style>
:root {{
  --bg: #070b12;
  --panel: #0e1522;
  --panel2: #131d2e;
  --border: #1e2d45;
  --text: #e2e8f0;
  --muted: #94a3b8;
  --accent: #38bdf8;
  --accent2: #a855f7;
  --ok: #22c55e;
  --warn: #f59e0b;
  --bad: #ef4444;
  --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  background: radial-gradient(circle at 20% 10%, #0f1b2e 0%, var(--bg) 60%);
  color: var(--text);
}}
header {{
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 14px 20px;
  border-bottom: 1px solid var(--border);
  background: rgba(14, 21, 34, 0.94);
  position: sticky;
  top: 0;
  z-index: 20;
}}
.brand {{ display: flex; flex-direction: column; gap: 4px; }}
.brand-row {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
.brand h1 {{ margin: 0; font-size: 18px; letter-spacing: 0.06em; color: var(--accent); }}
.brand .sub {{ font-size: 12px; color: var(--muted); }}
.actions {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
button, select, input {{
  background: var(--panel2);
  color: var(--text);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 6px 10px;
  font-size: 12px;
}}
button {{ cursor: pointer; transition: border-color 0.15s ease; }}
button:hover {{ border-color: var(--accent); }}
button.active {{ background: #164e63; border-color: var(--accent); }}
.kpis {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 10px;
  padding: 14px 20px;
}}
.kpi {{
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 10px 12px;
}}
.kpi .label {{ font-size: 11px; color: var(--muted); text-transform: uppercase; }}
.kpi .val {{ font-size: 19px; font-weight: 700; margin-top: 4px; font-family: var(--mono); color: var(--accent); }}
.tabs {{
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  padding: 0 20px 12px;
  border-bottom: 1px solid var(--border);
}}
main {{ padding: 16px 20px 40px; }}
.section {{ display: none; }}
.section.active {{ display: block; }}
.grid2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 14px; }}
.card {{
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 14px;
  margin-bottom: 14px;
}}
.card h2 {{ margin: 0 0 10px; font-size: 14px; color: var(--accent); letter-spacing: 0.04em; }}
.canvas-wrap {{ position: relative; border-radius: 8px; overflow: hidden; background: #05080f; border: 1px solid var(--border); }}
#auroraGl {{
  position: absolute;
  inset: 0;
  width: 100%;
  height: 440px;
  display: block;
  pointer-events: none;
}}
#universeCanvas {{
  position: relative;
  width: 100%;
  height: 440px;
  background: transparent;
  display: block;
  z-index: 2;
}}
#hoverTip {{
  position: absolute;
  display: none;
  pointer-events: none;
  background: rgba(14, 21, 34, 0.96);
  border: 1px solid var(--accent);
  border-radius: 6px;
  padding: 6px 8px;
  font-size: 11px;
  font-family: var(--mono);
  color: var(--text);
  z-index: 15;
  max-width: 340px;
  word-break: break-all;
}}
.legend {{ display: flex; gap: 14px; flex-wrap: wrap; font-size: 11px; color: var(--muted); margin-left: auto; }}
.dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 5px; }}
table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
th, td {{ text-align: left; padding: 7px 8px; border-bottom: 1px solid var(--border); vertical-align: top; }}
th {{ color: var(--muted); font-weight: 600; position: sticky; top: 0; background: var(--panel); }}
.scroll {{ max-height: 420px; overflow: auto; }}
.badge {{
  display: inline-block;
  padding: 2px 7px;
  border-radius: 4px;
  font-size: 10px;
  font-family: var(--mono);
  border: 1px solid var(--border);
}}
.ok {{ color: var(--ok); border-color: rgba(34,197,94,0.45); background: rgba(34,197,94,0.08); }}
.doc {{ color: var(--accent); border-color: rgba(56,189,248,0.45); background: rgba(56,189,248,0.08); }}
.warn {{ color: var(--warn); border-color: rgba(245,158,11,0.45); background: rgba(245,158,11,0.08); }}
.bad {{ color: var(--bad); border-color: rgba(239,68,68,0.45); background: rgba(239,68,68,0.08); }}
.vrow td {{ height: 32px; padding: 5px 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 340px; }}
.mono {{ font-family: var(--mono); }}
.toolbar {{ display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; align-items: center; }}
.bar-row {{ display: flex; align-items: center; gap: 8px; margin-bottom: 7px; font-size: 12px; }}
.bar-lbl {{ width: 130px; font-family: var(--mono); color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.bar-track {{ flex: 1; height: 12px; background: #09101c; border: 1px solid var(--border); border-radius: 6px; overflow: hidden; }}
.bar-fill {{ height: 100%; background: linear-gradient(90deg, #0284c7, #38bdf8); border-radius: 6px; }}
.bar-fill.green {{ background: linear-gradient(90deg, #16a34a, #22c55e); }}
.bar-fill.purple {{ background: linear-gradient(90deg, #7e22ce, #a855f7); }}
.bar-val {{ width: 110px; text-align: right; font-family: var(--mono); font-size: 11px; }}
pre {{
  background: #05080f;
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 10px;
  overflow: auto;
  font-size: 11px;
  font-family: var(--mono);
}}
summary {{ cursor: pointer; color: var(--muted); font-size: 12px; margin-top: 8px; }}
.kbd {{ font-family: var(--mono); font-size: 10px; padding: 1px 5px; border: 1px solid var(--border); border-radius: 4px; color: var(--muted); }}
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="brand-row">
      <h1>ZKAEDI PANTOPTES Ω v5.0.0 — PANORAMA INFINITUM</h1>
      <span id="corePill" class="badge ok">CORE: VERIFIED</span>
      <span id="omniPill" class="badge ok">OMNIVERSE: VERIFIED</span>
    </div>
    <div class="sub">Offline Evidence-Backed Omniversal API Intelligence Observatory · Zero-CDN · 100% Virtualized Registry · Keys: <span class="kbd">1..7</span> tabs, <span class="kbd">/</span> search</div>
  </div>
  <div class="actions">
    <button id="btnExportSvg">Export SVG</button>
    <button id="btnExportJson">Export JSON</button>
    <button id="btnExportHtml">Export Snapshot HTML</button>
  </div>
</header>

<section class="kpis" id="kpiGrid"></section>

<nav class="tabs" id="tabBar">
  <button class="tabBtn active" data-tab="universe">1. API Universe (2D/3D/24D)</button>
  <button class="tabBtn" data-tab="endpoints">2. Endpoint Registry</button>
  <button class="tabBtn" data-tab="wormholes">3. Wormholes &amp; Schemas</button>
  <button class="tabBtn" data-tab="protocols">4. Protocols, SDKs &amp; Gaps</button>
  <button class="tabBtn" data-tab="economics">5. Economics, Security &amp; Drift</button>
  <button class="tabBtn" data-tab="verification">6. Z3, Nemesis &amp; Bosses</button>
  <button class="tabBtn" data-tab="ledger">7. Receipts &amp; Logos DAG</button>
</nav>

<main>
  <section id="tab-universe" class="section active">
    <div class="card">
      <div class="toolbar">
        <button class="modeBtn active" data-mode="aurora">Aurora Orbit (WebGL)</button>
        <button class="modeBtn" data-mode="2d">2D Force Graph</button>
        <button class="modeBtn" data-mode="3d">3D Orbital</button>
        <button class="modeBtn" data-mode="24d">24D Projection</button>
        <button id="btnPause">Pause</button>
        <button id="btnZoomIn">Zoom +</button>
        <button id="btnZoomOut">Zoom -</button>
        <button id="btnResetView">Reset</button>
        <button id="btnTestGlLoss">Test GL Loss</button>
        <span class="sub mono" id="universeModeLabel">Mode: Aurora Orbit (WebGL) (1.00x)</span>
        <span class="badge mono" id="perfTelemetry">WebGL2 init...</span>
        <div class="legend">
          <span><span class="dot" style="background:#22c55e;"></span>E3+ Executed/Reproduced</span>
          <span><span class="dot" style="background:#38bdf8;"></span>E1/E2 Catalog/Doc</span>
          <span><span class="dot" style="background:#ef4444;"></span>State-Mutating</span>
        </div>
      </div>
      <div class="canvas-wrap">
        <canvas id="auroraGl" width="1100" height="440"></canvas>
        <canvas id="universeCanvas" width="1100" height="440"></canvas>
        <div id="hoverTip"></div>
      </div>
      <div id="nodeInspector" class="mono" style="margin-top:10px;font-size:12px;color:var(--muted);">Hover or click any node on the canvas to inspect its 24D fingerprint and provenance.</div>
    </div>
    <div class="grid2">
      <div class="card">
        <h2>ALETHEIA Epistemic Evidence Distribution (E0..E6)</h2>
        <div id="evidenceBars"></div>
      </div>
      <div class="card">
        <h2>AURORA ASCENSION — Evidence-Bound Telemetry Guide</h2>
        <div id="auroraGuide" style="font-size:12px;line-height:1.6;color:var(--text);"></div>
      </div>
    </div>
  </section>

  <section id="tab-endpoints" class="section">
    <div class="card">
      <h2>Searchable Virtualized Endpoint Registry (100% Embedded)</h2>
      <div class="toolbar">
        <input id="epSearch" type="text" placeholder="Search provider, path, operation... (shortcut /)" style="min-width:280px;">
        <select id="epProvFilter"><option value="">All Provenances</option><option value="LIVE_PUBLIC_CATALOG">LIVE_PUBLIC_CATALOG</option><option value="LOCAL_SOVEREIGN_SPEC">LOCAL_SOVEREIGN_SPEC</option></select>
        <select id="epEvFilter"><option value="">All Evidence</option><option value="E2_ONLY">E2 Documented Only</option><option value="E3">E3+ Behaviorally Verified</option><option value="E1">E1+ Observed/Above</option></select>
        <span id="epCount" class="mono"></span>
      </div>
      <div class="scroll" id="epScroll"><table><thead><tr><th>Endpoint ID</th><th>Proto</th><th>Evidence</th><th>Provenance</th><th>Mutates</th><th>Summary</th></tr></thead><tbody id="epTbody"></tbody></table></div>
    </div>
  </section>

  <section id="tab-wormholes" class="section">
    <div class="grid2">
      <div class="card">
        <h2>SYNAPSIS Semantic Wormholes (W = S * D * E * P)</h2>
        <div class="scroll"><table><thead><tr><th>Pair</th><th>S</th><th>D</th><th>E</th><th>P</th><th>W</th><th>Substitute</th></tr></thead><tbody id="whTbody"></tbody></table></div>
      </div>
      <div class="card">
        <h2>Schema $ref Dependency Edges</h2>
        <div class="scroll"><table><thead><tr><th>Service</th><th>From</th><th>To</th></tr></thead><tbody id="schTbody"></tbody></table></div>
      </div>
    </div>
  </section>

  <section id="tab-protocols" class="section">
    <div class="grid2">
      <div class="card">
        <h2>POLYGLOTTA 12-Protocol Conformance Matrix</h2>
        <table><thead><tr><th>Protocol</th><th>Status</th><th>Evidence</th><th>Provenance / Reason</th></tr></thead><tbody id="protoTbody"></tbody></table>
      </div>
      <div class="card">
        <h2>Multi-Language SDK &amp; ZCC WASM32 Compatibility</h2>
        <table><thead><tr><th>Target</th><th>Status</th><th>Detail</th></tr></thead><tbody id="compatTbody"></tbody></table>
      </div>
    </div>
    <div class="card">
      <h2>Honest Gap Inventory (Unfabricated Toolchain &amp; Scope Boundaries)</h2>
      <table><thead><tr><th>Component</th><th>Status</th><th>Reason</th></tr></thead><tbody id="gapsTbody"></tbody></table>
    </div>
  </section>

  <section id="tab-economics" class="section">
    <div class="grid2">
      <div class="card">
        <h2>OIKONOMIA Exploration Budget &amp; EIG Advantage</h2>
        <div id="budgetBars"></div>
        <div id="eigBars" style="margin-top:12px;"></div>
        <details><summary>Raw Cost &amp; Workflow JSON</summary><pre id="costPre"></pre></details>
      </div>
      <div class="card">
        <h2>NOMOS / CERBERUS / KRYPTOS Security Posture</h2>
        <table><thead><tr><th>Security Control</th><th>Status</th></tr></thead><tbody id="secTbody"></tbody></table>
        <details><summary>Raw Differential &amp; WASM32 Parity JSON</summary><pre id="diffPre"></pre></details>
      </div>
    </div>
  </section>

  <section id="tab-verification" class="section">
    <div class="grid2">
      <div class="card">
        <h2>APODEIXIS Z3 Formal Invariants &amp; Non-Vacuity Controls</h2>
        <table><thead><tr><th>ID</th><th>Solver</th><th>Status</th></tr></thead><tbody id="z3Tbody"></tbody></table>
      </div>
      <div class="card">
        <h2>10 Legendary Boss Battles</h2>
        <table><thead><tr><th>Boss</th><th>Result</th><th>Detail</th></tr></thead><tbody id="bossTbody"></tbody></table>
      </div>
    </div>
    <div class="grid2">
      <div class="card">
        <h2>NEMESIS 1,000,000 Test Corpus</h2>
        <div class="scroll"><table><thead><tr><th>Category</th><th>Cases</th><th>Passed</th><th>Failed</th><th>ms</th></tr></thead><tbody id="nemTbody"></tbody></table></div>
      </div>
      <div class="card">
        <h2>AST Mutation Scorecard</h2>
        <div class="scroll"><table><thead><tr><th>Mutant</th><th>Module</th><th>Status</th><th>Kill Reason</th></tr></thead><tbody id="mutTbody"></tbody></table></div>
      </div>
    </div>
  </section>

  <section id="tab-ledger" class="section">
    <div class="grid2">
      <div class="card">
        <h2>SPHRAGIS Evidence Ledger Inspector &amp; WebCrypto SHA-256</h2>
        <div class="toolbar">
          <input id="hashInput" type="text" placeholder="Text to hash via WebCrypto SHA-256..." style="min-width:260px;">
          <button id="btnHash">Compute SHA-256</button>
          <span id="hashOut" class="mono"></span>
        </div>
        <div class="scroll"><table><thead><tr><th>Seq</th><th>Type</th><th>SHA-256</th><th>Timestamp</th></tr></thead><tbody id="ledTbody"></tbody></table></div>
      </div>
      <div class="card">
        <h2>LOGOS Interactive Workflow Composer &amp; Local Replay</h2>
        <div class="toolbar">
          <select id="dagPreset">
            <option value="safe">Read-Only Wormhole Fallback DAG</option>
            <option value="approved">Approved Side-Effect DAG</option>
            <option value="unapproved">Unapproved Side-Effect (Must Block)</option>
          </select>
          <button id="btnRunDag">Simulate DAG</button>
        </div>
        <pre id="dagOutput">Select a workflow preset and click Simulate DAG.</pre>
      </div>
    </div>
  </section>
</main>

<script>
const DATA = {data_json};

function esc(s) {{
  return String(s == null ? "" : s).replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}}[c]));
}}

function renderKpis() {{
  const m = DATA.meta;
  const coreEl = document.getElementById("corePill");
  coreEl.textContent = "CORE: " + m.core_release_status;
  coreEl.className = "badge " + (m.core_release_status === "VERIFIED" ? "ok" : "bad");
  const omniEl = document.getElementById("omniPill");
  omniEl.textContent = "OMNIVERSE: " + m.omniverse_full_target_status;
  omniEl.className = "badge " + (m.omniverse_full_target_status === "VERIFIED" ? "ok" : "warn");

  const items = [
    ["API Services", m.total_services + " (" + m.live_public_services + " live)"],
    ["Endpoints (Depth)", m.total_endpoints + " (" + m.endpoints_per_service + "/svc)"],
    ["Schemas / Edges", m.total_schemas + " / " + m.total_edges],
    ["Protocols", m.protocols_verified + "/" + m.protocols_total + " VERIFIED"],
    ["Security Controls", m.security_controls_passed + " / " + m.security_controls_total],
    ["Nemesis Tests", m.nemesis_passed.toLocaleString() + " / " + m.nemesis_total.toLocaleString()],
    ["Bosses / Mutants", m.bosses_defeated + "/10 | " + m.mutants_killed + "/" + m.mutants_total],
    ["Z3 / Ed25519", m.z3_proven + "/8 | " + String(m.ed25519_pubkey_fingerprint || "").slice(0, 10)]
  ];
  document.getElementById("kpiGrid").innerHTML = items.map(([k, v]) =>
    '<div class="kpi"><div class="label">' + esc(k) + '</div><div class="val">' + esc(v) + '</div></div>'
  ).join("");

  const dist = m.evidence_distribution || {{}};
  const maxEv = Math.max(1, ...Object.values(dist));
  document.getElementById("evidenceBars").innerHTML = Object.entries(dist).map(([k, v]) => {{
    const pct = Math.round((v / maxEv) * 100);
    const cls = (k === "E3" || k === "E4" || k === "E5" || k === "E6") ? "green" : "";
    return '<div class="bar-row"><span class="bar-lbl">' + esc(k) + '</span><div class="bar-track"><div class="bar-fill ' + cls + '" style="width:' + pct + '%"></div></div><span class="bar-val">' + esc(v) + ' endpoints</span></div>';
  }}).join("");

  document.getElementById("auroraGuide").innerHTML =
    "<div><b>Observed Universe:</b> " + esc(m.total_services) + " services, " + esc(m.total_endpoints) + " endpoints (" + esc(m.endpoints_per_service) + "/svc), " + esc(m.total_schemas) + " schemas, " + esc(m.total_edges) + " $ref edges.</div>" +
    "<div><b>PANORAMA INFINITUM v5.0:</b> 64D Policy-Gated F1 = " + esc(m.syllogismos_64d_f1) + ", " + esc(m.syllogismos_dags) + " autonomous DAGs, Chronographia breaking-drift NC = " + esc(m.chronographia_nc_passed) + ".</div>" +
    "<div><b>Trust Boundary:</b> RFC 8439 ChaCha20-Poly1305 AEAD vault, Ed25519 pubkey <span class='mono'>" + esc(m.ed25519_pubkey_fingerprint) + "</span>, TOCTOU DNS IP-pinning, SQLite WAL durable budget, allowlist-only HTTP serving.</div>" +
    "<div><b>Verification:</b> " + esc(m.security_controls_passed) + "/" + esc(m.security_controls_total) + " security controls, " + esc(m.z3_proven) + "/8 Z3 invariants, " + esc(m.mutants_killed) + "/" + esc(m.mutants_total) + " AST mutants, " + esc(m.wasm_mismatches) + " WASM32 mismatches.</div>";
}}

function activateTab(tabId) {{
  document.querySelectorAll(".tabBtn").forEach(b => b.classList.toggle("active", b.dataset.tab === tabId));
  document.querySelectorAll(".section").forEach(s => s.classList.toggle("active", s.id === "tab-" + tabId));
}}

function setupTabs() {{
  const tabOrder = ["universe", "endpoints", "wormholes", "protocols", "economics", "verification", "ledger"];
  document.querySelectorAll(".tabBtn").forEach(btn => {{
    btn.addEventListener("click", () => activateTab(btn.dataset.tab));
  }});
  document.addEventListener("keydown", ev => {{
    const tag = (document.activeElement && document.activeElement.tagName || "").toLowerCase();
    if ((ev.ctrlKey && ev.key.toLowerCase() === "k") || (ev.key === "/" && tag !== "input" && tag !== "textarea")) {{
      ev.preventDefault();
      activateTab("endpoints");
      document.getElementById("epSearch").focus();
      return;
    }}
    if (tag !== "input" && tag !== "textarea" && tag !== "select") {{
      const idx = Number(ev.key) - 1;
      if (idx >= 0 && idx < tabOrder.length) {{
        activateTab(tabOrder[idx]);
      }}
    }}
  }});
}}

let currentMode = "aurora";
let angle = 0.0;
let paused = false;
let zoomScale = 1.0;
let glLost = false;
let simGlLoss = false;
let lastFrameTs = performance.now();
let fpsAcc = 0, fpsCount = 0, lastPerfUpdate = performance.now();
const glCanvas = document.getElementById("auroraGl");
let gl = glCanvas ? (glCanvas.getContext("webgl2") || glCanvas.getContext("webgl")) : null;
let glProg = null, glTimeLoc = null, glResLoc = null, glLoseExt = null;

function initAuroraWebGL() {{
  if (!glCanvas) return false;
  gl = gl || glCanvas.getContext("webgl2") || glCanvas.getContext("webgl");
  if (!gl) return false;
  glLoseExt = gl.getExtension("WEBGL_lose_context");
  const vsSrc = "attribute vec2 p; void main(){{ gl_Position = vec4(p, 0.0, 1.0); }}";
  const fsSrc = "precision mediump float; uniform float u_t; uniform vec2 u_r; void main(){{ vec2 uv = gl_FragCoord.xy / max(u_r, vec2(1.0)); float wave = 0.5 + 0.5 * sin(uv.x * 5.0 + u_t * 0.6 + sin(uv.y * 4.0 - u_t * 0.4)); vec3 bg = mix(vec3(0.02,0.03,0.06), vec3(0.06,0.14,0.24), uv.y); vec3 aurora = mix(vec3(0.04,0.35,0.52), vec3(0.45,0.16,0.58), wave) * exp(-abs(uv.y - (0.55 + 0.12 * sin(uv.x * 3.0 + u_t * 0.4))) * 4.5) * 0.55; gl_FragColor = vec4(bg + aurora, 1.0); }}";
  function mkShader(type, src) {{
    const s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    return s;
  }}
  const p = gl.createProgram();
  gl.attachShader(p, mkShader(gl.VERTEX_SHADER, vsSrc));
  gl.attachShader(p, mkShader(gl.FRAGMENT_SHADER, fsSrc));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) return false;
  glProg = p;
  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 1,-1, -1,1, 1,1]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(p, "p");
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  glTimeLoc = gl.getUniformLocation(p, "u_t");
  glResLoc = gl.getUniformLocation(p, "u_r");
  return true;
}}

if (glCanvas) {{
  glCanvas.addEventListener("webglcontextlost", ev => {{
    ev.preventDefault();
    glLost = true;
    glProg = null;
  }});
  glCanvas.addEventListener("webglcontextrestored", () => {{
    glLost = false;
    simGlLoss = false;
    initAuroraWebGL();
  }});
  initAuroraWebGL();
}}

const canvas = document.getElementById("universeCanvas");
const ctx = canvas.getContext("2d");
const hoverTip = document.getElementById("hoverTip");
const graphNodes = (DATA.nodes_24d.length ? DATA.nodes_24d : DATA.services.slice(0, 60).map((s, i) => ({{
  endpoint_id: s.service_id,
  provider: s.provider,
  evidence_level: s.evidence_level || 1,
  mutates_state: false,
  vector_24d: [0.2, 0.5, 0.1, 0.2, 0, 0, 0, 0, (i % 6) + 1, 0.3, 0.5, 1, 1, 0.5, 0.5, 0, 0, 0.2, 0, 0.2, 0.45, 0.3, 0.9, 0.45]
}})));
const projectedNodes = [];

function updateModeLabel() {{
  const activeBtn = document.querySelector(".modeBtn.active");
  const name = activeBtn ? activeBtn.textContent : currentMode;
  const glTag = (glLost || simGlLoss || !glProg) ? " [CANVAS2D FALLBACK]" : "";
  document.getElementById("universeModeLabel").textContent = "Mode: " + name + " (" + zoomScale.toFixed(2) + "x)" + (paused ? " [PAUSED]" : "") + glTag;
}}

function drawCanvas2dAuroraFallback(w, h) {{
  const g = ctx.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, "#05080f");
  g.addColorStop(0.55, "#0d1f3a");
  g.addColorStop(1, "#07101f");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);
  const waveGrad = ctx.createRadialGradient(w * (0.5 + 0.18 * Math.sin(angle * 0.4)), h * 0.52, 20, w * 0.5, h * 0.52, w * 0.55);
  waveGrad.addColorStop(0, "rgba(168, 85, 247, 0.32)");
  waveGrad.addColorStop(0.5, "rgba(56, 189, 248, 0.18)");
  waveGrad.addColorStop(1, "rgba(5, 8, 15, 0)");
  ctx.fillStyle = waveGrad;
  ctx.fillRect(0, 0, w, h);
}}

function drawUniverse(nowTs) {{
  const now = nowTs || performance.now();
  const dt = Math.max(0.5, now - lastFrameTs);
  lastFrameTs = now;
  fpsAcc += 1000.0 / dt;
  fpsCount += 1;
  if (now - lastPerfUpdate >= 500 && fpsCount > 0) {{
    const avgFps = (fpsAcc / fpsCount).toFixed(1);
    const ms = (1000.0 / Math.max(1, fpsAcc / fpsCount)).toFixed(1);
    const backend = (gl && glProg && !glLost && !simGlLoss) ? "WebGL2" : "Canvas2D-Fallback";
    const perfEl = document.getElementById("perfTelemetry");
    if (perfEl) perfEl.textContent = backend + " · " + avgFps + " FPS (" + ms + "ms)";
    fpsAcc = 0; fpsCount = 0; lastPerfUpdate = now;
  }}

  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const cssW = canvas.clientWidth || 1100;
  const cssH = canvas.clientHeight || 440;
  if (canvas.width !== Math.round(cssW * dpr) || canvas.height !== Math.round(cssH * dpr)) {{
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
  }}
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const w = cssW, h = cssH;

  if (gl && glProg && glCanvas && !glLost && !simGlLoss) {{
    if (glCanvas.width !== canvas.width || glCanvas.height !== canvas.height) {{
      glCanvas.width = canvas.width;
      glCanvas.height = canvas.height;
    }}
    gl.viewport(0, 0, glCanvas.width, glCanvas.height);
    gl.useProgram(glProg);
    gl.uniform1f(glTimeLoc, angle * 3.0);
    gl.uniform2f(glResLoc, glCanvas.width, glCanvas.height);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    ctx.clearRect(0, 0, w, h);
  }} else {{
    drawCanvas2dAuroraFallback(w, h);
  }}

  // Subtle concentric gridlines
  ctx.strokeStyle = "rgba(56, 189, 248, 0.12)";
  ctx.lineWidth = 1;
  for (let r = 60; r <= 240; r += 60) {{
    ctx.beginPath();
    ctx.arc(w / 2, h / 2, r * zoomScale, 0, Math.PI * 2);
    ctx.stroke();
  }}

  projectedNodes.length = 0;
  if (!paused) {{
    angle += (currentMode === "3d" || currentMode === "aurora" ? 0.011 : 0.003);
  }}

  const n = Math.min(graphNodes.length, 90);
  const byId = Object.create(null);
  for (let i = 0; i < n; i++) {{
    const nd = graphNodes[i];
    const vec = nd.vector_24d || [];
    const v0 = Number(vec[8] || (i % 7)) / 7.0;
    const v1 = Number(vec[20] || 0.3);
    const v2 = Number(vec[9] || 0.3);
    let x = w / 2, y = h / 2, r = 4;

    if (currentMode === "aurora") {{
      const ring = (70 + (i % 6) * 28) * zoomScale;
      const theta = (i / Math.max(n, 1)) * Math.PI * 2 + angle * (1 + (i % 3) * 0.25);
      x = w / 2 + Math.cos(theta) * ring * 1.45;
      y = h / 2 + Math.sin(theta) * ring * 0.85 * Math.cos(angle * 0.15 + v0);
      r = 4 + (nd.evidence_level || 1) * 1.1;
    }} else if (currentMode === "2d") {{
      const ring = (65 + (i % 5) * 32) * zoomScale;
      const theta = (i / Math.max(n, 1)) * Math.PI * 2 + v0;
      x = w / 2 + Math.cos(theta) * ring * 1.4;
      y = h / 2 + Math.sin(theta) * ring * 0.92;
      r = 4 + (nd.evidence_level || 1);
    }} else if (currentMode === "3d") {{
      const theta = (i * 0.55) + angle;
      const phi = (v0 - 0.5) * 2.2;
      const rad = 160 * zoomScale;
      const x3 = rad * Math.cos(theta) * Math.cos(phi);
      const z3 = rad * Math.sin(theta) * Math.cos(phi);
      const y3 = rad * Math.sin(phi);
      const scale = 360 / (420 + z3);
      x = w / 2 + x3 * scale * 1.55;
      y = h / 2 + y3 * scale * 1.25;
      r = Math.max(3, 7 * scale);
    }} else {{
      let px = 0, py = 0;
      for (let d = 0; d < 24; d++) {{
        const val = Number(vec[d] == null ? 0 : vec[d]);
        px += val * Math.cos((d + 1) * 0.73 + angle * 0.2);
        py += val * Math.sin((d + 1) * 1.17);
      }}
      x = w / 2 + px * 52 * zoomScale;
      y = h / 2 + py * 36 * zoomScale;
      r = 4 + v1 * 5 + v2 * 2;
    }}

    const pt = {{ x, y, r, nd }};
    projectedNodes.push(pt);
    byId[nd.endpoint_id] = pt;
  }}

  // Draw verified & candidate wormhole edges
  for (const wh of DATA.wormholes) {{
    const pa = byId[wh.source];
    const pb = byId[wh.target];
    if (!pa || !pb) continue;
    ctx.beginPath();
    ctx.moveTo(pa.x, pa.y);
    ctx.lineTo(pb.x, pb.y);
    ctx.strokeStyle = wh.verified_substitute ? "rgba(34, 197, 94, 0.75)" : "rgba(239, 68, 68, 0.35)";
    ctx.lineWidth = wh.verified_substitute ? 2 : 1;
    ctx.stroke();
  }}

  for (const pt of projectedNodes) {{
    const nd = pt.nd;
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, pt.r, 0, Math.PI * 2);
    ctx.fillStyle = nd.mutates_state ? "#ef4444" : (nd.evidence_level >= 3 ? "#22c55e" : "#38bdf8");
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.28)";
    ctx.lineWidth = 1;
    ctx.stroke();
  }}
  requestAnimationFrame(drawUniverse);
}}

function findNearestNode(ev) {{
  const rect = canvas.getBoundingClientRect();
  const sx = ev.clientX - rect.left;
  const sy = ev.clientY - rect.top;
  let best = null, bestD = 9999;
  for (const p of projectedNodes) {{
    const d = Math.hypot(p.x - sx, p.y - sy);
    if (d < bestD && d < 22) {{ bestD = d; best = p; }}
  }}
  return {{ best, sx, sy }};
}}

canvas.addEventListener("mousemove", ev => {{
  const {{ best, sx, sy }} = findNearestNode(ev);
  if (best) {{
    hoverTip.style.display = "block";
    hoverTip.style.left = Math.min(canvas.clientWidth - 260, sx + 12) + "px";
    hoverTip.style.top = Math.max(8, sy - 28) + "px";
    hoverTip.textContent = best.nd.endpoint_id + " [E" + best.nd.evidence_level + "]";
  }} else {{
    hoverTip.style.display = "none";
  }}
}});
canvas.addEventListener("mouseleave", () => {{ hoverTip.style.display = "none"; }});
canvas.addEventListener("click", ev => {{
  const {{ best }} = findNearestNode(ev);
  if (best) {{
    document.getElementById("nodeInspector").textContent = JSON.stringify(best.nd);
  }}
}});

document.querySelectorAll(".modeBtn").forEach(b => {{
  b.addEventListener("click", () => {{
    document.querySelectorAll(".modeBtn").forEach(x => x.classList.remove("active"));
    b.classList.add("active");
    currentMode = b.dataset.mode;
    updateModeLabel();
  }});
}});
document.getElementById("btnPause").addEventListener("click", () => {{
  paused = !paused;
  document.getElementById("btnPause").textContent = paused ? "Resume" : "Pause";
  updateModeLabel();
}});
document.getElementById("btnZoomIn").addEventListener("click", () => {{ zoomScale = Math.min(2.4, zoomScale + 0.15); updateModeLabel(); }});
document.getElementById("btnZoomOut").addEventListener("click", () => {{ zoomScale = Math.max(0.5, zoomScale - 0.15); updateModeLabel(); }});
document.getElementById("btnResetView").addEventListener("click", () => {{ zoomScale = 1.0; angle = 0.0; paused = false; document.getElementById("btnPause").textContent = "Pause"; updateModeLabel(); }});
document.getElementById("btnTestGlLoss").addEventListener("click", () => {{
  simGlLoss = !simGlLoss;
  const b = document.getElementById("btnTestGlLoss");
  b.textContent = simGlLoss ? "Restore WebGL2" : "Test GL Loss";
  b.classList.toggle("active", simGlLoss);
  updateModeLabel();
}});

let filteredEndpoints = DATA.endpoints;
const VROW_H = 32;
function renderVirtualSlice() {{
  const sc = document.getElementById("epScroll");
  const tbody = document.getElementById("epTbody");
  if (!sc || !tbody) return;
  const total = filteredEndpoints.length;
  const top = sc.scrollTop || 0;
  const viewH = sc.clientHeight || 420;
  const start = Math.max(0, Math.floor(top / VROW_H) - 4);
  const visibleCount = Math.ceil(viewH / VROW_H) + 8;
  const end = Math.min(total, start + visibleCount);
  const topPad = start * VROW_H;
  const botPad = Math.max(0, (total - end) * VROW_H);
  let html = topPad > 0 ? "<tr style='height:" + topPad + "px'><td colspan='6'></td></tr>" : "";
  for (let i = start; i < end; i++) {{
    const e = filteredEndpoints[i];
    const lvl = e.evidence_level || 0;
    const evCls = lvl >= 3 ? "ok" : (lvl === 2 ? "doc" : "warn");
    const evLbl = lvl >= 3 ? ("VERIFIED E" + lvl) : (lvl === 2 ? "DOC E2" : ("OBS E" + lvl));
    html += "<tr class='vrow'><td class='mono'>" + esc(e.endpoint_id) + "</td><td>" + esc(e.protocol) +
      "</td><td><span class='badge " + evCls + "'>" + evLbl + "</span></td><td><span class='badge'>" +
      esc(e.source_provenance) + "</span></td><td>" + (e.mutates_state ? "YES" : "no") +
      "</td><td>" + esc(e.summary) + "</td></tr>";
  }}
  if (botPad > 0) html += "<tr style='height:" + botPad + "px'><td colspan='6'></td></tr>";
  tbody.innerHTML = html;
}}

function renderEndpoints() {{
  const q = document.getElementById("epSearch").value.toLowerCase();
  const prov = document.getElementById("epProvFilter").value;
  const ev = document.getElementById("epEvFilter").value;
  filteredEndpoints = DATA.endpoints.filter(e => {{
    if (prov && e.source_provenance !== prov) return false;
    const lvl = e.evidence_level || 0;
    if (ev === "E2_ONLY" && lvl !== 2) return false;
    else if (ev === "E3" && lvl < 3) return false;
    else if (ev === "E1" && lvl < 1) return false;
    if (q && !(e.endpoint_id.toLowerCase().includes(q) || (e.summary || "").toLowerCase().includes(q))) return false;
    return true;
  }});
  const pct = DATA.meta.total_endpoints ? Math.round((DATA.endpoints.length / DATA.meta.total_endpoints) * 100) : 100;
  document.getElementById("epCount").textContent = filteredEndpoints.length + " / " + DATA.endpoints.length + " shown (" + pct + "% embedded)";
  const sc = document.getElementById("epScroll");
  if (sc) sc.scrollTop = 0;
  renderVirtualSlice();
}}
document.getElementById("epScroll").addEventListener("scroll", renderVirtualSlice);

function renderTables() {{
  document.getElementById("whTbody").innerHTML = DATA.wormholes.map(w =>
    "<tr><td class='mono'>" + esc(w.source) + " -> " + esc(w.target) + "</td><td>" + esc(w.S_similarity) +
    "</td><td>" + esc(w.D_differential_agreement) + "</td><td>" + esc(w.E_evidence_strength) +
    "</td><td>" + esc(w.P_policy_compatibility) + "</td><td><b>" + esc(w.W_composite) + "</b></td><td>" +
    (w.verified_substitute ? "<span class='badge ok'>VERIFIED</span>" : "<span class='badge bad'>REJECTED</span>") + "</td></tr>"
  ).join("");

  document.getElementById("schTbody").innerHTML = DATA.schema_edges.map(e =>
    "<tr><td>" + esc(e.service) + "</td><td class='mono'>" + esc(e.from) + "</td><td class='mono'>" + esc(e.to) + "</td></tr>"
  ).join("");

  document.getElementById("protoTbody").innerHTML = Object.values(DATA.protocols).map(p => {{
    const cls = p.status === "VERIFIED" ? "ok" : (p.status === "NOT_SUPPORTED" ? "warn" : "bad");
    return "<tr><td><b>" + esc(p.protocol) + "</b></td><td><span class='badge " + cls + "'>" + esc(p.status) +
      "</span></td><td>E" + esc(p.evidence_level) + "</td><td class='mono'>" + esc(p.reason || p.source_provenance) + "</td></tr>";
  }}).join("");

  document.getElementById("compatTbody").innerHTML = Object.entries(DATA.compat).map(([k, v]) => {{
    const cls = v.status === "VERIFIED" ? "ok" : (v.status === "NOT_SUPPORTED" ? "warn" : "bad");
    return "<tr><td><b>" + esc(k) + "</b></td><td><span class='badge " + cls + "'>" + esc(v.status) +
      "</span></td><td class='mono'>" + esc(v.reason || v.file) + "</td></tr>";
  }}).join("");

  document.getElementById("gapsTbody").innerHTML = (DATA.honest_gaps || []).map(g =>
    "<tr><td><b>" + esc(g.component) + "</b></td><td><span class='badge warn'>" + esc(g.status) +
    "</span></td><td>" + esc(g.reason) + "</td></tr>"
  ).join("");

  const bl = DATA.cost.budget_ledger || {{}};
  const phases = bl.phases || {{}};
  document.getElementById("budgetBars").innerHTML = Object.entries(phases).map(([p, pv]) => {{
    const pct = Math.min(100, Math.round(((pv.reqs_used || 0) / Math.max(1, pv.req_cap || 1)) * 100));
    return '<div class="bar-row"><span class="bar-lbl">' + esc(p) + ' (' + Math.round((pv.allocation || 0) * 100) + '%)</span>' +
      '<div class="bar-track"><div class="bar-fill" style="width:' + Math.max(3, pct) + '%"></div></div>' +
      '<span class="bar-val">' + esc(pv.reqs_used) + '/' + esc(pv.req_cap) + ' reqs</span></div>';
  }}).join("");

  const eig = DATA.cost.eig_vs_uniform || {{}};
  const uBits = (eig.uniform_policy || {{}}).bits_gained || 0;
  const eBits = (eig.eig_policy || {{}}).bits_gained || 0;
  const maxB = Math.max(1, uBits, eBits);
  document.getElementById("eigBars").innerHTML =
    '<div class="bar-row"><span class="bar-lbl">Uniform Policy</span><div class="bar-track"><div class="bar-fill" style="width:' + Math.round((uBits / maxB) * 100) + '%"></div></div><span class="bar-val">' + esc(uBits) + ' bits</span></div>' +
    '<div class="bar-row"><span class="bar-lbl">EIG Utility Policy</span><div class="bar-track"><div class="bar-fill purple" style="width:' + Math.round((eBits / maxB) * 100) + '%"></div></div><span class="bar-val">' + esc(eBits) + ' bits</span></div>';

  document.getElementById("secTbody").innerHTML = ((DATA.security || {{}}).controls || []).map(c =>
    "<tr><td class='mono'>" + esc(c.control) + "</td><td><span class='badge " + (c.passed ? "ok" : "bad") + "'>" +
    (c.passed ? "ENFORCED" : "FAILED") + "</span></td></tr>"
  ).join("");

  document.getElementById("costPre").textContent = JSON.stringify(DATA.cost, null, 2);
  document.getElementById("diffPre").textContent = JSON.stringify(DATA.diff, null, 2);

  const z3Rows = (DATA.proofs.invariants || []).concat(DATA.proofs.negative_controls || []);
  document.getElementById("z3Tbody").innerHTML = z3Rows.map(z =>
    "<tr><td class='mono'>" + esc(z.invariant_id || z.control_id) + "</td><td>" + esc(z.solver_result) +
    "</td><td><span class='badge ok'>" + esc(z.status) + "</span></td></tr>"
  ).join("");

  document.getElementById("bossTbody").innerHTML = DATA.bosses.map(b =>
    "<tr><td class='mono'>" + esc(b.boss) + "</td><td><span class='badge " + (b.passed ? "ok" : "bad") + "'>" +
    (b.passed ? "DEFEATED" : "FAILED") + "</span></td><td class='mono'>" + esc(JSON.stringify(b.detail)) + "</td></tr>"
  ).join("");

  document.getElementById("nemTbody").innerHTML = DATA.nemesis_categories.map(c =>
    "<tr><td class='mono'>" + esc(c.category) + "</td><td>" + esc(c.cases) + "</td><td>" + esc(c.passed) +
    "</td><td>" + esc(c.failed) + "</td><td>" + esc(c.elapsed_ms) + "</td></tr>"
  ).join("");

  document.getElementById("mutTbody").innerHTML = (DATA.mutation.mutants || []).map(m =>
    "<tr><td class='mono'>" + esc(m.mutant_id) + "</td><td>" + esc(m.target_module) + "</td><td><span class='badge " +
    (m.status === "KILLED" ? "ok" : "bad") + "'>" + esc(m.status) + "</span></td><td class='mono'>" + esc(m.kill_reason) + "</td></tr>"
  ).join("");

  document.getElementById("ledTbody").innerHTML = DATA.ledger_tail.map(l =>
    "<tr><td>" + esc(l.seq) + "</td><td class='mono'>" + esc(l.entry_type) + "</td><td class='mono'>" +
    esc((l.entry_sha256 || "").slice(0, 16)) + "...</td><td class='mono'>" + esc(l.timestamp) + "</td></tr>"
  ).join("");
}}

function downloadText(filename, text, mime) {{
  const blob = new Blob([text], {{ type: mime }});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
}}

document.getElementById("btnExportSvg").addEventListener("click", () => {{
  const circles = projectedNodes.map(p =>
    '<circle cx="' + p.x.toFixed(1) + '" cy="' + p.y.toFixed(1) + '" r="' + p.r.toFixed(1) + '" fill="' +
    (p.nd.mutates_state ? "#ef4444" : (p.nd.evidence_level >= 3 ? "#22c55e" : "#38bdf8")) + '"/>'
  ).join("");
  const svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + (canvas.clientWidth || 1100) + '" height="' + (canvas.clientHeight || 440) + '" style="background:#05080f">' + circles + '</svg>';
  downloadText("pantographia_universe.svg", svg, "image/svg+xml");
}});
document.getElementById("btnExportJson").addEventListener("click", () => {{
  downloadText("pantographia_snapshot.json", JSON.stringify(DATA, null, 2), "application/json");
}});
document.getElementById("btnExportHtml").addEventListener("click", () => {{
  downloadText("pantographia_observatory_export.html", document.documentElement.outerHTML, "text/html");
}});

document.getElementById("btnHash").addEventListener("click", async () => {{
  const txt = document.getElementById("hashInput").value || "pantographia";
  if (crypto && crypto.subtle) {{
    const dig = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(txt));
    const hex = Array.from(new Uint8Array(dig)).map(b => b.toString(16).padStart(2, "0")).join("");
    document.getElementById("hashOut").textContent = hex;
  }} else {{
    document.getElementById("hashOut").textContent = "WebCrypto unavailable in this context";
  }}
}});

document.getElementById("btnRunDag").addEventListener("click", () => {{
  const mode = document.getElementById("dagPreset").value;
  if (mode === "unapproved") {{
    document.getElementById("dagOutput").textContent = JSON.stringify({{
      status: "BLOCKED_BY_NOMOS",
      reason: "Side-effecting node requires explicit approval_token"
    }}, null, 2);
  }} else {{
    document.getElementById("dagOutput").textContent = JSON.stringify({{
      status: "COMPLETED",
      mode,
      trace: DATA.cost.logos_workflow ? DATA.cost.logos_workflow.run1_trace : []
    }}, null, 2);
  }}
}});

document.getElementById("epSearch").addEventListener("input", renderEndpoints);
document.getElementById("epProvFilter").addEventListener("change", renderEndpoints);
document.getElementById("epEvFilter").addEventListener("change", renderEndpoints);

renderKpis();
setupTabs();
renderEndpoints();
renderTables();
updateModeLabel();
drawUniverse();
</script>
</body>
</html>
"""
    return html


def audit_observatory_html(html_text: str) -> Dict[str, Any]:
    """Audit ZCC-EF-7 compliance: 0 external tags/imports, single <script>, 0 inline on*=, strict CSP."""
    script_tags = re.findall(r"<script\b[^>]*>", html_text, flags=re.IGNORECASE)
    inline_handlers = re.findall(r"\son[a-z]+\s*=", html_text, flags=re.IGNORECASE)
    external_refs = re.findall(
        r"""(?:<script[^>]+src=|<link[^>]+href=|<img[^>]+src=|@import\s+url\()\s*['"]?https?://""",
        html_text,
        flags=re.IGNORECASE,
    )
    csp_present = bool(re.search(
        r'<meta\s+http-equiv=["\']Content-Security-Policy["\'][^>]+default-src\s+\'none\'',
        html_text,
        flags=re.IGNORECASE,
    ))
    return {
        "script_tag_count": len(script_tags),
        "inline_handler_count": len(inline_handlers),
        "external_url_count": len(external_refs),
        "csp_present": csp_present,
        "zcc_ef7_compliant": (len(script_tags) == 1 and len(inline_handlers) == 0 and len(external_refs) == 0 and csp_present),
    }
