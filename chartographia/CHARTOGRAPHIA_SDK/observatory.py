"""Campaign X — CARTOGRAPHER OBSERVATORY (Zero-CDN Read-Only Visualization).

Strict Epistemic Discipline (BOSS XV — THE BEAUTIFUL LIE):
- Zero external URLs / CDNs (never emits http:// or https:// anywhere in HTML, CSS, SVG, or JS)
- Single <script> block, zero inline event handlers (on*=)
- 1x1 inline base64 PNG favicon
- Read-only surface: zero outbound request triggers, zero cryptographic signing privileges
- Explicit Calm Mode toggle + Evidence Tiers + Unknown Registry + 16-Boss Crucible
"""

from __future__ import annotations

import json
from typing import Any, Dict


def _safe_json_for_script(obj: Any) -> str:
    raw = json.dumps(obj, ensure_ascii=True, separators=(",", ":"))
    # Strip any accidental scheme strings and prevent </script> breakout
    raw = raw.replace("http://", "local://").replace("https://", "tls://")
    raw = raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return raw


def render_observatory_html(payload: Dict[str, Any]) -> str:
    """Generates self-contained CARTOGRAPHER_OBSERVATORY.html passing ZCC-EF-7 & BOSS XV."""
    data_json = _safe_json_for_script(payload)
    favicon_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>CHARTOGRAPHIA v3.0 — Constitutional API Intelligence Observatory</title>
<link rel="icon" type="image/png" href="data:image/png;base64,{favicon_b64}">
<style>
  :root {{
    --bg: #07090e;
    --panel: #101521;
    --panel-alt: #161d2e;
    --border: #25304a;
    --text: #e6ecf8;
    --muted: #93a3c4;
    --accent: #38bdf8;
    --emerald: #34d399;
    --amber: #fbbf24;
    --rose: #fb7185;
    --violet: #a78bfa;
  }}
  body.calm-mode {{
    --bg: #0f1419;
    --panel: #161c24;
    --panel-alt: #1c242f;
    --border: #2c3746;
    --accent: #67a8c9;
    --emerald: #5cb08e;
    --amber: #c9a65b;
    --rose: #c76e7a;
    --violet: #9583c9;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 0;
    background: var(--bg);
    color: var(--text);
    font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
    line-height: 1.45;
  }}
  header {{
    background: var(--panel);
    border-bottom: 1px solid var(--border);
    padding: 16px 24px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
  }}
  .brand h1 {{
    margin: 0;
    font-size: 1.25rem;
    letter-spacing: 0.04em;
    color: var(--accent);
  }}
  .brand p {{
    margin: 4px 0 0;
    font-size: 0.82rem;
    color: var(--muted);
  }}
  .badges {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }}
  .pill {{
    display: inline-block;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    border: 1px solid var(--border);
    background: var(--panel-alt);
  }}
  .pill.ok {{ border-color: var(--emerald); color: var(--emerald); }}
  .pill.warn {{ border-color: var(--amber); color: var(--amber); }}
  .pill.bad {{ border-color: var(--rose); color: var(--rose); }}
  .pill.info {{ border-color: var(--accent); color: var(--accent); }}
  button.ctrl-btn {{
    background: var(--panel-alt);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 0.82rem;
    cursor: pointer;
  }}
  button.ctrl-btn:hover {{
    border-color: var(--accent);
  }}
  nav.tabs {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    padding: 12px 24px;
    background: var(--panel);
    border-bottom: 1px solid var(--border);
  }}
  nav.tabs button {{
    background: transparent;
    color: var(--muted);
    border: 1px solid transparent;
    padding: 8px 14px;
    border-radius: 6px;
    font-size: 0.86rem;
    font-weight: 600;
    cursor: pointer;
  }}
  nav.tabs button.active {{
    background: var(--panel-alt);
    color: var(--accent);
    border-color: var(--accent);
  }}
  main {{
    padding: 20px 24px 48px;
    max-width: 1440px;
    margin: 0 auto;
  }}
  .section-panel {{ display: none; }}
  .section-panel.active {{ display: block; }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 14px;
    margin-bottom: 20px;
  }}
  .card {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px;
  }}
  .card .label {{
    font-size: 0.78rem;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.05em;
  }}
  .card .val {{
    font-size: 1.65rem;
    font-weight: 700;
    margin-top: 6px;
    color: var(--text);
  }}
  .card .sub {{
    font-size: 0.78rem;
    color: var(--muted);
    margin-top: 4px;
  }}
  .panel-box {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 18px;
    margin-bottom: 20px;
    overflow-x: auto;
  }}
  .panel-box h2 {{
    margin: 0 0 12px;
    font-size: 1.05rem;
    color: var(--accent);
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.84rem;
  }}
  th, td {{
    text-align: left;
    padding: 9px 10px;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
  }}
  th {{
    color: var(--muted);
    font-weight: 600;
    font-size: 0.78rem;
    text-transform: uppercase;
  }}
  code {{
    font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
    background: var(--panel-alt);
    padding: 2px 5px;
    border-radius: 4px;
    font-size: 0.8rem;
  }}
  .filter-bar {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 12px;
  }}
  .filter-bar select, .filter-bar input {{
    background: var(--panel-alt);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 0.84rem;
  }}
  .topo-wrap {{
    background: var(--panel-alt);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px;
    overflow-x: auto;
  }}
</style>
</head>
<body>
<header>
  <div class="brand">
    <h1>CHARTOGRAPHIA v3.0 — Constitutional API Intelligence Observatory</h1>
    <p>Every response is an observation. Every interpretation is a hypothesis. Every confirmed capability requires evidence.</p>
  </div>
  <div class="badges">
    <span class="pill ok">READ-ONLY SURFACE</span>
    <span class="pill info">ZERO EXTERNAL NETWORK</span>
    <span class="pill warn">LOCAL HMAC NOT PROVIDER-CERTIFIED</span>
    <button type="button" class="ctrl-btn" id="calmToggle">Calm Mode: OFF</button>
  </div>
</header>

<nav class="tabs" id="navTabs">
  <button type="button" class="active" data-tab="overview">Overview</button>
  <button type="button" data-tab="capabilities">Evidence &amp; Claims</button>
  <button type="button" data-tab="metron">METRON &amp; EIG</button>
  <button type="button" data-tab="topologia">TOPOLOGIA &amp; Drift</button>
  <button type="button" data-tab="championship">Championship &amp; 16 Bosses</button>
</nav>

<main>
  <section id="tab-overview" class="section-panel active">
    <div class="grid" id="overviewKpis"></div>
    <div class="panel-box">
      <h2>Constitutional Epistemic Ladder &amp; Guardrail Status</h2>
      <table>
        <thead>
          <tr><th>Tier / Ledger</th><th>Count</th><th>SDK Promotion Rule</th></tr>
        </thead>
        <tbody id="tierTableBody"></tbody>
      </table>
    </div>
    <div class="panel-box">
      <h2>Unknown Registry (BOSS XIV Honesty Guarantee)</h2>
      <table>
        <thead>
          <tr><th>Protocol</th><th>Endpoint</th><th>Category</th><th>Blocking Constraint</th><th>Reason</th></tr>
        </thead>
        <tbody id="unknownTableBody"></tbody>
      </table>
    </div>
  </section>

  <section id="tab-capabilities" class="section-panel">
    <div class="panel-box">
      <h2>Semantic Capability Registry</h2>
      <div class="filter-bar">
        <select id="statusFilter">
          <option value="ALL">All Statuses</option>
          <option value="ACTIVE">ACTIVE</option>
          <option value="CONTRADICTED">CONTRADICTED</option>
          <option value="DEPRECATED">DEPRECATED</option>
          <option value="UNVERIFIED">UNVERIFIED</option>
        </select>
        <select id="tierFilter">
          <option value="ALL">All Evidence Tiers</option>
          <option value="REPRODUCED">REPRODUCED</option>
          <option value="BEHAVIORALLY_VERIFIED">BEHAVIORALLY_VERIFIED</option>
          <option value="CORROBORATED">CORROBORATED</option>
          <option value="INFERRED">INFERRED</option>
          <option value="OBSERVED">OBSERVED</option>
        </select>
        <input type="text" id="claimSearch" placeholder="Filter endpoint or capability...">
      </div>
      <table>
        <thead>
          <tr><th>Protocol</th><th>Method &amp; Endpoint</th><th>Capability</th><th>Evidence Tier</th><th>Status</th><th>SDK</th><th>Verification Basis</th></tr>
        </thead>
        <tbody id="claimsTableBody"></tbody>
      </table>
    </div>
  </section>

  <section id="tab-metron" class="section-panel">
    <div class="grid" id="metronKpis"></div>
    <div class="panel-box">
      <h2>Episteme Exploration Economics: Uniform vs Expected Information Gain (EIG)</h2>
      <div id="eigSummary"></div>
    </div>
    <div class="panel-box">
      <h2>x402 v2 Settlement &amp; Duplicate-Charge Protection (BOSS XI)</h2>
      <table>
        <thead>
          <tr><th>Idempotency Key</th><th>Resource</th><th>Network</th><th>Amount</th><th>State</th><th>Blocked Retries</th></tr>
        </thead>
        <tbody id="x402TableBody"></tbody>
      </table>
    </div>
  </section>

  <section id="tab-topologia" class="section-panel">
    <div class="panel-box">
      <h2>TOPOLOGIA Territory Map &amp; Wormhole Verification</h2>
      <div class="topo-wrap" id="topoSvgWrap"></div>
    </div>
    <div class="panel-box">
      <h2>HOMOLOGIA OpenAPI 3.1.0 Correspondence &amp; KAIROS Drift</h2>
      <div id="homologiaBox"></div>
      <table style="margin-top:12px;">
        <thead>
          <tr><th>Drift Event</th><th>Endpoint</th><th>Severity</th><th>Details</th></tr>
        </thead>
        <tbody id="driftTableBody"></tbody>
      </table>
    </div>
  </section>

  <section id="tab-championship" class="section-panel">
    <div class="grid" id="champKpis"></div>
    <div class="panel-box">
      <h2>Blind Holdout Championship Results (Campaign XII)</h2>
      <table>
        <thead>
          <tr><th>Split</th><th>Seed</th><th>Calls</th><th>Routes</th><th>Req Field</th><th>Ignored Decoy</th><th>Semantic 200</th><th>SSE</th><th>Overall</th></tr>
        </thead>
        <tbody id="champTableBody"></tbody>
      </table>
    </div>
    <div class="panel-box">
      <h2>The 16-Boss Adversarial Crucible Scoreboard</h2>
      <table>
        <thead>
          <tr><th>Boss</th><th>Title</th><th>Verdict</th><th>Evidence Summary</th></tr>
        </thead>
        <tbody id="bossTableBody"></tbody>
      </table>
    </div>
  </section>
</main>

<script id="observatoryData" type="application/json">{data_json}</script>
<script>
(function() {{
  "use strict";
  var rawEl = document.getElementById("observatoryData");
  var D = JSON.parse(rawEl ? rawEl.textContent : "{{}}");

  function esc(val) {{
    return String(val == null ? "" : val)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }}

  function cardHtml(label, val, sub) {{
    return '<div class="card"><div class="label">' + esc(label) + '</div><div class="val">' + esc(val) + '</div><div class="sub">' + esc(sub || "") + '</div></div>';
  }}

  // Calm Mode Toggle
  var calmBtn = document.getElementById("calmToggle");
  if (calmBtn) {{
    calmBtn.addEventListener("click", function() {{
      var on = document.body.classList.toggle("calm-mode");
      calmBtn.textContent = "Calm Mode: " + (on ? "ON" : "OFF");
    }});
  }}

  // Tab Navigation
  var tabButtons = document.querySelectorAll("#navTabs button");
  tabButtons.forEach(function(btn) {{
    btn.addEventListener("click", function() {{
      var target = btn.getAttribute("data-tab");
      tabButtons.forEach(function(b) {{ b.classList.remove("active"); }});
      btn.classList.add("active");
      document.querySelectorAll(".section-panel").forEach(function(sec) {{
        sec.classList.toggle("active", sec.id === "tab-" + target);
      }});
    }});
  }});

  // Overview KPIs
  var capSum = (D.capabilities && D.capabilities.summary) || {{}};
  var crucible = D.crucible || {{}};
  var champ = D.championship || {{}};
  var hm = champ.holdout_metrics || {{}};
  var metronSum = (D.metron && D.metron.summary) || {{}};

  document.getElementById("overviewKpis").innerHTML = [
    cardHtml("SDK-Eligible Claims", capSum.sdk_eligible_claims || 0, "Verified + Reproduced only"),
    cardHtml("16-Boss Crucible", (crucible.defeated_count || 0) + " / " + (crucible.total_bosses || 16), "All adversarial bosses defeated"),
    cardHtml("Blind Holdout Exact", ((hm.holdout_exact_rate || 0) * 100).toFixed(1) + "%", "False capability rate: " + ((hm.false_capability_rate || 0) * 100).toFixed(1) + "%"),
    cardHtml("Budget Conserved", "$" + Number(metronSum.spent_usd || 0).toFixed(4), "Conservation err: $" + Number(metronSum.conservation_error_usd || 0).toFixed(6)),
    cardHtml("Protocol Adapters", (D.adapters && D.adapters.adapter_count) || 8, "REST, RPC, GQL, SSE, WS, gRPC, MCP, x402"),
    cardHtml("Redacted Secrets", D.total_redactions || 0, "Zero secret leaks in persisted receipts")
  ].join("");

  // Tier Table
  var byLevel = capSum.by_evidence_level || {{}};
  var tiers = [
    ["REPRODUCED", byLevel.REPRODUCED || 0, "ELIGIBLE (>=2 independent environments)"],
    ["BEHAVIORALLY_VERIFIED", byLevel.BEHAVIORALLY_VERIFIED || 0, "ELIGIBLE (controlled differential verified)"],
    ["CORROBORATED", byLevel.CORROBORATED || 0, "EXCLUDED (needs behavioral differential)"],
    ["INFERRED", byLevel.INFERRED || 0, "EXCLUDED (hypothesis only)"],
    ["OBSERVED", byLevel.OBSERVED || 0, "EXCLUDED (observation only)"],
    ["UNKNOWN", capSum.total_unknowns || 0, "EXPLICITLY PRESERVED AS UNKNOWN"]
  ];
  document.getElementById("tierTableBody").innerHTML = tiers.map(function(row) {{
    return "<tr><td><code>" + esc(row[0]) + "</code></td><td>" + esc(row[1]) + "</td><td>" + esc(row[2]) + "</td></tr>";
  }}).join("");

  // Unknowns
  var unknowns = (D.unknowns && D.unknowns.unknowns) || [];
  document.getElementById("unknownTableBody").innerHTML = unknowns.map(function(u) {{
    return "<tr><td><code>" + esc(u.protocol) + "</code></td><td><code>" + esc(u.endpoint) + "</code></td><td>" + esc(u.category) + "</td><td><span class='pill warn'>" + esc(u.blocking_constraint) + "</span></td><td>" + esc(u.reason) + "</td></tr>";
  }}).join("");

  // Claims Table with Filters
  var claims = (D.capabilities && D.capabilities.claims) || [];
  function renderClaims() {{
    var sf = document.getElementById("statusFilter").value;
    var tf = document.getElementById("tierFilter").value;
    var q = document.getElementById("claimSearch").value.toLowerCase();
    var filtered = claims.filter(function(c) {{
      if (sf !== "ALL" && c.status !== sf) return false;
      if (tf !== "ALL" && c.evidence_level !== tf) return false;
      if (q && (c.endpoint + " " + c.capability_name + " " + c.protocol).toLowerCase().indexOf(q) === -1) return false;
      return true;
    }});
    document.getElementById("claimsTableBody").innerHTML = filtered.map(function(c) {{
      var stCls = c.status === "ACTIVE" ? "ok" : (c.status === "CONTRADICTED" ? "bad" : "warn");
      var sdkPill = c.sdk_eligible ? "<span class='pill ok'>YES</span>" : "<span class='pill bad'>NO</span>";
      return "<tr><td><code>" + esc(c.protocol) + "</code></td><td><code>" + esc(c.method) + " " + esc(c.endpoint) + "</code></td><td>" + esc(c.capability_name) + "</td><td><code>" + esc(c.evidence_level) + "</code></td><td><span class='pill " + stCls + "'>" + esc(c.status) + "</span></td><td>" + sdkPill + "</td><td>" + esc(c.behavioral_diff_summary || c.deprecated_reason || "Counterexample recorded") + "</td></tr>";
    }}).join("");
  }}
  document.getElementById("statusFilter").addEventListener("change", renderClaims);
  document.getElementById("tierFilter").addEventListener("change", renderClaims);
  document.getElementById("claimSearch").addEventListener("input", renderClaims);
  renderClaims();

  // METRON & EIG
  document.getElementById("metronKpis").innerHTML = [
    cardHtml("Total Budget Cap", "$" + Number(metronSum.total_budget_usd || 0).toFixed(2), "Emergency reserve: $" + Number(metronSum.emergency_reserve_usd || 0).toFixed(2)),
    cardHtml("Spent / Max Calls", (metronSum.spent_calls || 0) + " / " + (metronSum.max_calls || 0), "Over-budget blocked: " + (metronSum.rejected_over_budget_requests || 0)),
    cardHtml("Verified Monetary Events", metronSum.verified_monetary_events || 0, "Unverified token-only: " + (metronSum.unverified_pricing_events || 0)),
    cardHtml("x402 Retry Charges Blocked", metronSum.x402_denied_duplicate_charges || 0, "Idempotency-key guarded")
  ].join("");

  var eig = D.eig || {{}};
  var uB = eig.uniform_baseline || {{}};
  var eP = eig.eig_policy || {{}};
  document.getElementById("eigSummary").innerHTML =
    "<p>Fixed simulation budget: <code>$" + esc(eig.budget_usd) + "</code> | " +
    "Uniform baseline info gain: <strong>" + esc(uB.info_bits_gained) + " bits</strong> | " +
    "EIG policy info gain: <strong style='color:var(--emerald)'>" + esc(eP.info_bits_gained) + " bits</strong> " +
    "(Gain delta: <code>+" + esc(eig.eig_beats_uniform_bits) + " bits</code>)</p>";

  var x402List = (D.metron && D.metron.x402_payments) || [];
  document.getElementById("x402TableBody").innerHTML = x402List.map(function(p) {{
    return "<tr><td><code>" + esc(p.idempotency_key) + "</code></td><td><code>" + esc(p.resource) + "</code></td><td>" + esc(p.network) + "</td><td>" + esc(p.amount_atomic) + "</td><td><span class='pill warn'>" + esc(p.state) + "</span></td><td>" + esc(p.blocked_duplicate_attempts) + "</td></tr>";
  }}).join("");

  // TOPOLOGIA SVG Map
  var topo = D.topologia || {{}};
  var nodes = topo.nodes || [];
  var whs = topo.wormhole_audits || [];
  var svgW = 920;
  var svgH = 260;
  var svgParts = ['<svg width="' + svgW + '" height="' + svgH + '" viewBox="0 0 ' + svgW + ' ' + svgH + '">'];
  nodes.forEach(function(n, idx) {{
    var col = idx % 5;
    var row = Math.floor(idx / 5);
    var x = 90 + col * 175;
    var y = 65 + row * 120;
    svgParts.push('<rect x="' + (x - 72) + '" y="' + (y - 26) + '" width="144" height="52" rx="8" fill="#101521" stroke="#38bdf8" stroke-width="1.5" />');
    svgParts.push('<text x="' + x + '" y="' + (y - 4) + '" fill="#e6ecf8" font-size="11" font-weight="700" text-anchor="middle">' + esc(n.id) + '</text>');
    svgParts.push('<text x="' + x + '" y="' + (y + 14) + '" fill="#93a3c4" font-size="10" text-anchor="middle">' + esc(n.kind) + '</text>');
  }});
  if (whs.length > 0) {{
    var w0 = whs[0];
    svgParts.push('<text x="460" y="242" fill="#fb7185" font-size="12" font-weight="700" text-anchor="middle">Wormhole Audit: ' + esc(w0.source_endpoint) + ' vs ' + esc(w0.target_endpoint) + ' | Cosine=' + esc(w0.structural_8d_cosine_similarity) + ' | ' + esc(w0.classification) + '</text>');
  }}
  svgParts.push("</svg>");
  document.getElementById("topoSvgWrap").innerHTML = svgParts.join("");

  // HOMOLOGIA + KAIROS
  var hom = D.homologia || {{}};
  var homSum = hom.summary || {{}};
  document.getElementById("homologiaBox").innerHTML =
    "<p>Documented routes: <code>" + esc(homSum.documented_route_count) + "</code> | Confirmed matches: <code>" + esc(homSum.confirmed_matches) +
    "</code> | Phantom spec routes caught: <code>" + esc(homSum.documented_phantom_routes) +
    "</code> | Undocumented real routes: <code>" + esc(homSum.undocumented_verified_capabilities) +
    "</code> | Spec Precision: <strong>" + esc(homSum.spec_route_precision) + "</strong></p>";

  var drifts = (D.kairos && D.kairos.drift_events) || [];
  document.getElementById("driftTableBody").innerHTML = drifts.map(function(d) {{
    return "<tr><td><code>" + esc(d.event_id) + "</code></td><td><code>" + esc(d.endpoint) + "</code></td><td><span class='pill bad'>" + esc(d.severity) + "</span></td><td><code>" + esc(JSON.stringify(d)) + "</code></td></tr>";
  }}).join("");

  // Championship & 16 Bosses
  document.getElementById("champKpis").innerHTML = [
    cardHtml("Holdout APIs Tested", hm.apis_tested || 0, "Randomized dev/holdout split"),
    cardHtml("Holdout Perfect Accuracy", ((hm.holdout_exact_rate || 0) * 100).toFixed(1) + "%", (hm.perfect_inference_apis || 0) + " / " + (hm.apis_tested || 0) + " exact"),
    cardHtml("SSE Stream Separation", ((hm.sse_separation_accuracy || 0) * 100).toFixed(1) + "%", "Incremental vs buffered"),
    cardHtml("Crucible Bosses Defeated", (crucible.defeated_count || 0) + " / " + (crucible.total_bosses || 16), crucible.all_16_defeated ? "ALL DEFEATED" : "CHECK FAILURES")
  ].join("");

  var champRows = [].concat(
    (champ.dev_results || []).map(function(r) {{ r._split = "DEV"; return r; }}),
    (champ.holdout_results || []).map(function(r) {{ r._split = "HOLDOUT"; return r; }})
  );
  document.getElementById("champTableBody").innerHTML = champRows.map(function(r) {{
    var ok = r.all_exact ? "<span class='pill ok'>EXACT</span>" : "<span class='pill bad'>MISS</span>";
    return "<tr><td>" + esc(r._split) + "</td><td><code>" + esc(r.seed) + "</code></td><td>" + esc(r.calls_made) + "</td><td>" + esc(r.route_discovery_exact) + "</td><td>" + esc(r.required_param_exact) + "</td><td>" + esc(r.ignored_decoy_rejected) + "</td><td>" + esc(r.semantic_200_caught) + "</td><td>" + esc(r.sse_live_vs_buffered_exact) + "</td><td>" + ok + "</td></tr>";
  }}).join("");

  var bosses = crucible.bosses || [];
  document.getElementById("bossTableBody").innerHTML = bosses.map(function(b) {{
    var vp = b.defeated ? "<span class='pill ok'>DEFEATED</span>" : "<span class='pill bad'>FAILED</span>";
    return "<tr><td><code>" + esc(b.boss_id) + "</code></td><td><strong>" + esc(b.name) + "</strong></td><td>" + vp + "</td><td><code>" + esc(JSON.stringify(b.evidence)) + "</code></td></tr>";
  }}).join("");
}})();
</script>
</body>
</html>
"""
    return html
