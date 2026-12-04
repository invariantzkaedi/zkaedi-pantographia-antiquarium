"""Phase IV — AURORA DIVINITY UI: Obsidian, Rose Gold, Ultraviolet & Electric Cyan Studio.

Single-file, zero-CDN, strict offline-CSP studio combining:
- Real WebGL2 Aurora Horizon environment (#divinityGl) with context-loss recovery & FPS telemetry
- Interactive HiDPI Canvas2D API Planets orbital universe (#planetsCanvas)
- 3 original glamorous inline-SVG adult anime AI guides (Aurelia, Chrysanthe, Themis-IX)
- Live Holographic Artifact Gallery (embedded SVG relics + CC0 museum provenance + 1-click export)
- API Arbitrage & Release Sentinel consoles
- Functional Storefront & Sandbox Checkout issuing live entitlement previews
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict


def _safe_json_for_html(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=True).replace("</", "<\\/")


def render_aurora_divinity_html(bundle: Dict[str, Any]) -> str:
    relics = bundle["relic_forge"]
    chry = bundle["chrysopoeia"]
    sent = bundle["release_sentinel"]
    comm = bundle["commerce"]
    panto_univ = bundle["pantographia_universe"]
    ledger_tail = bundle["ledger_tail"]

    embedded = {
        "meta": {
            "title": "ZKAEDI ANTIQUARIUM GENESIS — AURORA DIVINITY STUDIO",
            "version": "1.0.0",
            "ed25519_pubkey_fingerprint": bundle.get("ed25519_pubkey_fingerprint", ""),
            "pantographia_services": panto_univ.get("total_services", 0),
            "museum_cc0_count": len(relics.get("museum_cc0_artifacts") or []),
            "synthesized_relic_count": len(relics.get("synthesized_relics") or []),
            "openrouter_models_count": (chry.get("openrouter_summary") or {}).get("total_models", 0),
            "arbitrage_pairs_count": len(chry.get("verified_arbitrage_pairs") or []),
            "osv_packages_checked": len(sent.get("osv_dependency_intelligence") or []),
            "realized_customers": (comm.get("unit_economics") or {}).get("realized_customers", 0),
        },
        "museum_artifacts": relics.get("museum_cc0_artifacts", []),
        "synthesized_relics": [
            {
                "relic_id": r["relic_id"],
                "title": r["title"],
                "category": r["category"],
                "file": r["file"],
                "license": r["license"],
                "provenance": r["provenance"],
                "svg": r["svg"],
                "sha256": r.get("sha256", ""),
            }
            for r in (relics.get("synthesized_relics") or [])
        ],
        "arbitrage": chry,
        "sentinel": sent,
        "catalog": comm.get("catalog", []),
        "unit_economics": comm.get("unit_economics", {}),
        "workflow_tests": comm.get("workflow_tests", {}),
        "services": (panto_univ.get("services") or [])[:48],
        "ledger_tail": ledger_tail[-25:],
    }
    data_json = _safe_json_for_html(embedded)

    # Inline tasteful original vector-art SVG portraits (0 external images, CSP-safe)
    svg_aurelia = (
        '<svg viewBox="0 0 180 200" width="120" height="134" xmlns="http://www.w3.org/2000/svg">'
        '<defs><linearGradient id="bgA" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#1f102e"/><stop offset="100%" stop-color="#090b14"/></linearGradient>'
        '<linearGradient id="hairA" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#f5c79e"/><stop offset="100%" stop-color="#e8a87c"/></linearGradient></defs>'
        '<rect width="180" height="200" rx="14" fill="url(#bgA)" stroke="#e8a87c" stroke-opacity="0.5"/>'
        '<circle cx="90" cy="76" r="56" fill="none" stroke="#e8a87c" stroke-dasharray="6 4" stroke-opacity="0.65"/>'
        '<path d="M40 198 C45 142 135 142 140 198 Z" fill="#181228" stroke="#e8a87c" stroke-width="1.4"/>'
        '<path d="M46 76 C44 36 136 36 134 76 L142 134 C124 120 56 120 38 134 Z" fill="url(#hairA)" opacity="0.92"/>'
        '<ellipse cx="90" cy="82" rx="28" ry="33" fill="#ffe4d6"/>'
        '<path d="M62 72 Q76 50 90 64 Q104 50 118 72 Q104 58 90 68 Q76 58 62 72 Z" fill="url(#hairA)"/>'
        '<ellipse cx="78" cy="82" rx="4.5" ry="5.5" fill="#22d3ee"/><ellipse cx="102" cy="82" rx="4.5" ry="5.5" fill="#22d3ee"/>'
        '<circle cx="79" cy="80" r="1.6" fill="#fff"/><circle cx="103" cy="80" r="1.6" fill="#fff"/>'
        '<path d="M84 98 Q90 103 96 98" fill="none" stroke="#c06c84" stroke-width="1.8" stroke-linecap="round"/>'
        '<polygon points="90,26 98,42 82,42" fill="#fbbf24" stroke="#fff" stroke-width="0.6"/>'
        '</svg>'
    )
    svg_chrysanthe = (
        '<svg viewBox="0 0 180 200" width="120" height="134" xmlns="http://www.w3.org/2000/svg">'
        '<defs><linearGradient id="bgC" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#072235"/><stop offset="100%" stop-color="#060812"/></linearGradient>'
        '<linearGradient id="hairC" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#22d3ee"/><stop offset="100%" stop-color="#9333ea"/></linearGradient></defs>'
        '<rect width="180" height="200" rx="14" fill="url(#bgC)" stroke="#22d3ee" stroke-opacity="0.5"/>'
        '<polygon points="90,16 144,68 144,132 90,174 36,132 36,68" fill="none" stroke="#22d3ee" stroke-opacity="0.35"/>'
        '<path d="M40 198 C48 140 132 140 140 198 Z" fill="#0d1b2a" stroke="#22d3ee" stroke-width="1.4"/>'
        '<path d="M44 78 C46 32 134 32 136 78 L146 144 L34 144 Z" fill="url(#hairC)" opacity="0.9"/>'
        '<ellipse cx="90" cy="82" rx="27" ry="32" fill="#ffe8dc"/>'
        '<rect x="64" y="75" width="52" height="12" rx="4" fill="rgba(34,211,238,0.22)" stroke="#22d3ee" stroke-width="1"/>'
        '<ellipse cx="78" cy="81" rx="4.5" ry="5" fill="#fbbf24"/><ellipse cx="102" cy="81" rx="4.5" ry="5" fill="#fbbf24"/>'
        '<path d="M84 97 Q90 102 96 97" fill="none" stroke="#e8a87c" stroke-width="1.8" stroke-linecap="round"/>'
        '</svg>'
    )
    svg_themis = (
        '<svg viewBox="0 0 180 200" width="120" height="134" xmlns="http://www.w3.org/2000/svg">'
        '<defs><linearGradient id="bgT" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#250b3a"/><stop offset="100%" stop-color="#05060b"/></linearGradient>'
        '<linearGradient id="hairT" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#c084fc"/><stop offset="100%" stop-color="#f5c79e"/></linearGradient></defs>'
        '<rect width="180" height="200" rx="14" fill="url(#bgT)" stroke="#c084fc" stroke-opacity="0.5"/>'
        '<circle cx="90" cy="80" r="60" fill="none" stroke="#fbbf24" stroke-opacity="0.35" stroke-width="1.4"/>'
        '<path d="M40 198 C48 142 132 142 140 198 Z" fill="#170b28" stroke="#c084fc" stroke-width="1.4"/>'
        '<path d="M45 78 C45 30 135 30 135 78 L138 140 L42 140 Z" fill="url(#hairT)" opacity="0.92"/>'
        '<ellipse cx="90" cy="82" rx="27" ry="32" fill="#ffe4d6"/>'
        '<ellipse cx="78" cy="82" rx="4.5" ry="5.5" fill="#c084fc"/><ellipse cx="102" cy="82" rx="4.5" ry="5.5" fill="#c084fc"/>'
        '<circle cx="79" cy="80" r="1.6" fill="#fff"/><circle cx="103" cy="80" r="1.6" fill="#fff"/>'
        '<path d="M84 98 Q90 101 96 98" fill="none" stroke="#c084fc" stroke-width="1.8" stroke-linecap="round"/>'
        '<path d="M64 46 L90 28 L116 46" fill="none" stroke="#fbbf24" stroke-width="2"/>'
        '</svg>'
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data: blob:; connect-src 'none'; base-uri 'none'; form-action 'none';">
<title>AURORA DIVINITY — ZKAEDI ANTIQUARIUM GENESIS</title>
<style>
:root {{
  --obsidian: #05060b;
  --panel: #0c0e19;
  --panel2: #14172a;
  --border: #2a2448;
  --rosegold: #e8a87c;
  --gold-hi: #f5c79e;
  --ultraviolet: #9333ea;
  --uv-hi: #c084fc;
  --cyan: #22d3ee;
  --amber: #fbbf24;
  --ok: #22c55e;
  --bad: #ef4444;
  --text: #f1f5f9;
  --muted: #94a3b8;
  --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  color: var(--text);
  background: radial-gradient(circle at 80% 10%, rgba(147,51,234,0.18), transparent 45%),
              radial-gradient(circle at 18% 12%, rgba(232,168,124,0.14), transparent 45%),
              var(--obsidian);
}}
header {{
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px;
  padding: 14px 22px;
  border-bottom: 1px solid var(--border);
  background: rgba(12, 14, 25, 0.94);
  position: sticky; top: 0; z-index: 30;
}}
.brand h1 {{
  margin: 0; font-size: 19px; letter-spacing: 0.08em;
  background: linear-gradient(90deg, var(--gold-hi), var(--cyan), var(--uv-hi));
  -webkit-background-clip: text; color: transparent;
}}
.brand .sub {{ font-size: 12px; color: var(--muted); margin-top: 3px; }}
button, select, input {{
  background: var(--panel2); color: var(--text); border: 1px solid var(--border);
  border-radius: 6px; padding: 7px 11px; font-size: 12px;
}}
button {{ cursor: pointer; transition: border-color 0.15s ease, transform 0.1s ease; }}
button:hover {{ border-color: var(--cyan); }}
button.active {{ background: rgba(147,51,234,0.32); border-color: var(--rosegold); color: var(--gold-hi); }}
.btn-gold {{ border-color: var(--rosegold); color: var(--gold-hi); background: rgba(232,168,124,0.12); }}
.kpis {{
  display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 10px; padding: 14px 22px;
}}
.kpi {{
  background: linear-gradient(160deg, var(--panel2), var(--panel));
  border: 1px solid var(--border); border-radius: 10px; padding: 11px 13px;
}}
.kpi .lbl {{ font-size: 10px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; }}
.kpi .val {{ font-size: 19px; font-weight: 700; margin-top: 4px; font-family: var(--mono); color: var(--gold-hi); }}
.tabs {{
  display: flex; gap: 8px; flex-wrap: wrap; padding: 0 22px 12px; border-bottom: 1px solid var(--border);
}}
main {{ padding: 16px 22px 44px; }}
.section {{ display: none; }}
.section.active {{ display: block; }}
.card {{
  background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 15px; margin-bottom: 16px;
}}
.card h2 {{ margin: 0 0 10px; font-size: 14px; color: var(--gold-hi); letter-spacing: 0.05em; text-transform: uppercase; }}
.guides {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; margin-bottom: 16px; }}
.guide-card {{
  display: flex; gap: 14px; align-items: center;
  background: linear-gradient(135deg, rgba(20,23,42,0.95), rgba(12,14,25,0.98));
  border: 1px solid rgba(232,168,124,0.35); border-radius: 12px; padding: 12px;
}}
.guide-meta h3 {{ margin: 0 0 4px; font-size: 14px; color: var(--cyan); letter-spacing: 0.06em; }}
.guide-meta .role {{ font-size: 11px; color: var(--rosegold); font-family: var(--mono); margin-bottom: 6px; }}
.guide-meta p {{ margin: 0; font-size: 12px; color: var(--muted); line-height: 1.45; }}
.canvas-wrap {{ position: relative; border-radius: 10px; overflow: hidden; background: #04050a; border: 1px solid rgba(232,168,124,0.35); }}
#divinityGl {{ position: absolute; inset: 0; width: 100%; height: 420px; display: block; pointer-events: none; }}
#planetsCanvas {{ position: relative; width: 100%; height: 420px; display: block; background: transparent; z-index: 2; }}
#planetTip {{
  position: absolute; display: none; pointer-events: none; z-index: 20;
  background: rgba(12,14,25,0.96); border: 1px solid var(--cyan); border-radius: 6px;
  padding: 6px 8px; font-size: 11px; font-family: var(--mono);
}}
.toolbar {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-bottom: 10px; }}
.gallery {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 14px; }}
.relic-box {{
  background: var(--panel2); border: 1px solid var(--border); border-radius: 10px; padding: 12px;
  display: flex; flex-direction: column; gap: 8px;
}}
.relic-svg {{ background: #04050a; border-radius: 8px; padding: 8px; display: flex; justify-content: center; }}
.relic-svg svg {{ width: 100%; max-width: 240px; height: auto; }}
.badge {{
  display: inline-block; padding: 2px 7px; border-radius: 4px; font-size: 10px; font-family: var(--mono);
  border: 1px solid var(--border);
}}
.ok {{ color: var(--ok); border-color: rgba(34,197,94,0.45); background: rgba(34,197,94,0.08); }}
.cyan {{ color: var(--cyan); border-color: rgba(34,211,238,0.45); background: rgba(34,211,238,0.08); }}
.gold {{ color: var(--gold-hi); border-color: rgba(232,168,124,0.45); background: rgba(232,168,124,0.1); }}
.mono {{ font-family: var(--mono); }}
table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
th, td {{ text-align: left; padding: 7px 8px; border-bottom: 1px solid var(--border); vertical-align: top; }}
th {{ color: var(--rosegold); position: sticky; top: 0; background: var(--panel); }}
.scroll {{ max-height: 360px; overflow: auto; }}
pre {{ background: #04050a; border: 1px solid var(--border); border-radius: 8px; padding: 10px; font-size: 11px; font-family: var(--mono); overflow: auto; }}
</style>
</head>
<body>
<header>
  <div class="brand">
    <h1>AURORA DIVINITY · ZKAEDI ANTIQUARIUM GENESIS</h1>
    <div class="sub">Obsidian · Rose Gold · Ultraviolet · Electric Cyan · Zero-CDN WebGL2 Commerce &amp; Discovery Studio</div>
  </div>
  <div class="toolbar" style="margin:0;">
    <span class="badge gold">SANDBOX_MODE</span>
    <span class="badge cyan" id="glTelemetry">WebGL2 init...</span>
    <button id="btnExportCatalog" class="btn-gold">Export Catalog JSON</button>
  </div>
</header>

<section class="kpis" id="kpiGrid"></section>

<nav class="tabs">
  <button class="tabBtn active" data-tab="cosmos">1. Aurora Divinity &amp; API Planets</button>
  <button class="tabBtn" data-tab="antiquarium">2. ANTIQUARIUM Relic Forge</button>
  <button class="tabBtn" data-tab="chrysopoeia">3. CHRYSOPOEIA API Arbitrage</button>
  <button class="tabBtn" data-tab="sentinel">4. EXOMARTYRIA Sentinel</button>
  <button class="tabBtn" data-tab="storefront">5. Storefront &amp; Sandbox Checkout</button>
</nav>

<main>
  <section id="tab-cosmos" class="section active">
    <div class="guides">
      <div class="guide-card">
        {svg_aurelia}
        <div class="guide-meta">
          <h3>AURELIA-VII</h3>
          <div class="role">ANTIQUARIUM RELIC CURATOR</div>
          <p>Curates CC0 museum open-access artifacts &amp; locally computed sacred-geometry SVG relics with strict license provenance.</p>
        </div>
      </div>
      <div class="guide-card">
        {svg_chrysanthe}
        <div class="guide-meta">
          <h3>CHRYSANTHE</h3>
          <div class="role">API ARBITRAGE STRATEGIST</div>
          <p>Maps free public-domain telemetry &amp; OpenRouter pricing into verified cost-optimized multi-API workflows.</p>
        </div>
      </div>
      <div class="guide-card">
        {svg_themis}
        <div class="guide-meta">
          <h3>THEMIS-IX</h3>
          <div class="role">EXOMARTYRIA SENTINEL WARDEN</div>
          <p>Audits live OSV vulnerability advisories, 1,089-endpoint schema drift, and Ed25519 asymmetric release attestations.</p>
        </div>
      </div>
    </div>

    <div class="card">
      <h2>Neon Sunrise Aurora WebGL2 + Interactive API Planets</h2>
      <div class="toolbar">
        <button id="btnPlanetsPause">Pause Orbit</button>
        <button id="btnPlanetsZoomIn">Zoom +</button>
        <button id="btnPlanetsZoomOut">Zoom -</button>
        <button id="btnSimGlLoss">Test GL Loss</button>
        <span class="mono" id="planetStatus" style="font-size:12px;color:var(--gold-hi);">Active WebGL2 Aurora Horizon</span>
      </div>
      <div class="canvas-wrap">
        <canvas id="divinityGl" width="1100" height="420"></canvas>
        <canvas id="planetsCanvas" width="1100" height="420"></canvas>
        <div id="planetTip"></div>
      </div>
      <div id="planetInspector" class="mono" style="margin-top:8px;font-size:12px;color:var(--muted);">Hover or click any API Planet to inspect its provenance &amp; domain telemetry.</div>
    </div>
  </section>

  <section id="tab-antiquarium" class="section">
    <div class="card">
      <h2>Holographic Relic Gallery (Local Computational Synthesis + Keplerian Star Charts)</h2>
      <div class="gallery" id="relicGallery"></div>
    </div>
    <div class="card">
      <h2>Live Museum Open-Access Ingestion (CC0 1.0 Public Domain Filtered)</h2>
      <div class="scroll"><table><thead><tr><th>Institution</th><th>Title</th><th>Date</th><th>Origin</th><th>License</th></tr></thead><tbody id="museumTbody"></tbody></table></div>
    </div>
  </section>

  <section id="tab-chrysopoeia" class="section">
    <div class="card">
      <h2>Live OpenRouter &gt;=128k Context Arbitrage Pairs</h2>
      <table><thead><tr><th>Incumbent Model</th><th>Incumbent $/1M</th><th>Arbitrage Alternative</th><th>Alt $/1M</th><th>Savings %</th></tr></thead><tbody id="arbTbody"></tbody></table>
    </div>
    <div class="card">
      <h2>Commercial Rights &amp; Redistribution Matrix</h2>
      <table><thead><tr><th>API Source</th><th>License Class</th><th>Commercial Redistribution</th><th>Unit Cost</th></tr></thead><tbody id="rightsTbody"></tbody></table>
    </div>
  </section>

  <section id="tab-sentinel" class="section">
    <div class="card">
      <h2>Live OSV.dev Vulnerability Intelligence &amp; Cryptographic Release Audit</h2>
      <table><thead><tr><th>Package</th><th>Version</th><th>HTTP</th><th>Vulns</th><th>Sample CVE/GHSA IDs</th></tr></thead><tbody id="osvTbody"></tbody></table>
      <pre id="sentinelCryptoPre" style="margin-top:12px;"></pre>
    </div>
  </section>

  <section id="tab-storefront" class="section">
    <div class="card">
      <h2>ANTIQUARIUM Storefront &amp; Sandbox Checkout (No Real Payment Charged)</h2>
      <div class="toolbar">
        <select id="skuSelect"></select>
        <input id="buyerEmail" type="text" value="evaluator@zkaedi-sandbox.local" style="min-width:240px;">
        <button id="btnSandboxCheckout" class="btn-gold">Run Sandbox Checkout &amp; Issue Entitlement</button>
        <button id="btnDownloadEntitled">Download Entitled Bundle JSON</button>
      </div>
      <div id="checkoutStatus" class="mono" style="font-size:12px;color:var(--cyan);margin-bottom:8px;">Select a tier and click Run Sandbox Checkout to test entitlement generation.</div>
      <pre id="checkoutReceiptPre"></pre>
    </div>
    <div class="card">
      <h2>Verified Unit Economics &amp; Workflow Gate Tests</h2>
      <pre id="unitEconPre"></pre>
    </div>
  </section>
</main>

<script>
const STUDIO = {data_json};
let lastSandboxEntitlement = null;

function esc(s) {{
  return String(s == null ? "" : s).replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}}[c]));
}}

function renderStudio() {{
  const m = STUDIO.meta;
  const kpis = [
    ["API Universe", m.pantographia_services + " services"],
    ["Museum CC0 Artifacts", m.museum_cc0_count + " verified"],
    ["Computed SVG Relics", m.synthesized_relic_count + " packs"],
    ["OpenRouter Catalog", m.openrouter_models_count + " models"],
    ["Arbitrage Pairs", m.arbitrage_pairs_count + " pairs"],
    ["OSV Packages Audited", m.osv_packages_checked + " live"],
    ["Realized Revenue", "$0.00 (Sandbox)"],
    ["Ed25519 Anchor", String(m.ed25519_pubkey_fingerprint || "").slice(0, 12)]
  ];
  document.getElementById("kpiGrid").innerHTML = kpis.map(([l, v]) =>
    '<div class="kpi"><div class="lbl">' + esc(l) + '</div><div class="val">' + esc(v) + '</div></div>'
  ).join("");

  document.getElementById("relicGallery").innerHTML = STUDIO.synthesized_relics.map((r, idx) =>
    '<div class="relic-box">' +
    '<div class="relic-svg">' + r.svg + '</div>' +
    '<div><b>' + esc(r.title) + '</b></div>' +
    '<div><span class="badge gold">' + esc(r.category) + '</span> <span class="badge ok">SYNTHETIC COMMERCIAL</span></div>' +
    '<div class="mono" style="font-size:10px;color:var(--muted);">' + esc(r.license) + '</div>' +
    '<button class="expRelicBtn btn-gold" data-idx="' + idx + '">Export SVG File</button>' +
    '</div>'
  ).join("");

  document.querySelectorAll(".expRelicBtn").forEach(btn => {{
    btn.addEventListener("click", () => {{
      const r = STUDIO.synthesized_relics[Number(btn.dataset.idx)];
      downloadBlob(r.relic_id + ".svg", r.svg, "image/svg+xml");
    }});
  }});

  document.getElementById("museumTbody").innerHTML = STUDIO.museum_artifacts.map(a =>
    "<tr><td>" + esc(a.source_institution) + "</td><td><b>" + esc(a.title) + "</b></td><td>" +
    esc(a.date_display) + "</td><td>" + esc(a.origin) + "</td><td><span class='badge ok'>" + esc(a.license) + "</span></td></tr>"
  ).join("");

  document.getElementById("arbTbody").innerHTML = (STUDIO.arbitrage.verified_arbitrage_pairs || []).map(p =>
    "<tr><td class='mono'>" + esc(p.incumbent_model.id) + "</td><td>$" + esc(p.incumbent_model.blended_usd_per_1m) +
    "</td><td class='mono'>" + esc(p.arbitrage_alternative.id) + "</td><td>$" + esc(p.arbitrage_alternative.blended_usd_per_1m) +
    "</td><td><span class='badge ok'>" + esc(p.blended_savings_pct) + "%</span></td></tr>"
  ).join("");

  document.getElementById("rightsTbody").innerHTML = (STUDIO.arbitrage.commercial_rights_catalog || []).map(c =>
    "<tr><td><b>" + esc(c.api) + "</b></td><td class='mono'>" + esc(c.license_class) +
    "</td><td><span class='badge cyan'>" + esc(c.commercial_redistribution) + "</span></td><td>$" + esc(c.unit_cost_usd_per_call) + "</td></tr>"
  ).join("");

  document.getElementById("osvTbody").innerHTML = (STUDIO.sentinel.osv_dependency_intelligence || []).map(o =>
    "<tr><td class='mono'>" + esc(o.package) + "</td><td>" + esc(o.version) + "</td><td>" + esc(o.http_status || o.error) +
    "</td><td>" + esc(o.vuln_count || 0) + "</td><td class='mono'>" + esc((o.vuln_ids || []).join(", ")) + "</td></tr>"
  ).join("");

  document.getElementById("sentinelCryptoPre").textContent = JSON.stringify({{
    crypto_audit: STUDIO.sentinel.pantographia_crypto_audit,
    schema_drift: STUDIO.sentinel.api_schema_drift
  }}, null, 2);

  const skuSel = document.getElementById("skuSelect");
  skuSel.innerHTML = STUDIO.catalog.map(p =>
    '<option value="' + esc(p.sku) + '">' + esc(p.product) + ' [' + esc(p.tier) + '] - $' + esc(p.price_usd) + '</option>'
  ).join("");

  document.getElementById("unitEconPre").textContent = JSON.stringify({{
    workflow_tests: STUDIO.workflow_tests,
    unit_economics: STUDIO.unit_economics
  }}, null, 2);
}}

function downloadBlob(filename, text, mime) {{
  const b = new Blob([text], {{ type: mime }});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(b);
  a.download = filename;
  a.click();
}}

document.querySelectorAll(".tabBtn").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.querySelectorAll(".tabBtn").forEach(x => x.classList.remove("active"));
    document.querySelectorAll(".section").forEach(s => s.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
  }});
}});

document.getElementById("btnExportCatalog").addEventListener("click", () => {{
  downloadBlob("antiquarium_catalog.json", JSON.stringify(STUDIO.catalog, null, 2), "application/json");
}});

document.getElementById("btnSandboxCheckout").addEventListener("click", async () => {{
  const skuVal = document.getElementById("skuSelect").value;
  const buyer = document.getElementById("buyerEmail").value || "sandbox@local";
  const prod = STUDIO.catalog.find(x => x.sku === skuVal) || STUDIO.catalog[0];
  let sigHex = "webcrypto-fallback";
  const payload = {{
    mode: "SANDBOX_MODE_NO_PAYMENT",
    sku: prod.sku,
    tier: prod.tier,
    price_usd: prod.price_usd,
    buyer_ref: buyer,
    issued_at: new Date().toISOString(),
    deliverables: prod.deliverables
  }};
  if (crypto && crypto.subtle) {{
    const dig = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(JSON.stringify(payload)));
    sigHex = Array.from(new Uint8Array(dig)).map(b => b.toString(16).padStart(2, "0")).join("");
  }}
  lastSandboxEntitlement = {{ entitlement: payload, preview_sha256: sigHex }};
  document.getElementById("checkoutStatus").textContent = "SANDBOX ENTITLEMENT ISSUED: " + prod.sku + " [" + prod.tier + "]";
  document.getElementById("checkoutReceiptPre").textContent = JSON.stringify(lastSandboxEntitlement, null, 2);
}});

document.getElementById("btnDownloadEntitled").addEventListener("click", () => {{
  if (!lastSandboxEntitlement) {{
    document.getElementById("checkoutStatus").textContent = "BLOCKED: Run Sandbox Checkout first to obtain an entitlement receipt.";
    return;
  }}
  downloadBlob("antiquarium_entitled_bundle.json", JSON.stringify({{
    receipt: lastSandboxEntitlement,
    license_provenance: STUDIO.synthesized_relics.map(r => ({{ id: r.relic_id, license: r.license, provenance: r.provenance }}))
  }}, null, 2), "application/json");
}});

// WebGL2 Divinity Aurora + Interactive API Planets
const glCvs = document.getElementById("divinityGl");
let gl = glCvs ? (glCvs.getContext("webgl2") || glCvs.getContext("webgl")) : null;
let glProg = null, glT = null, glR = null, glLost = false, simGlLoss = false;
function initDivinityGL() {{
  if (!glCvs) return false;
  gl = gl || glCvs.getContext("webgl2") || glCvs.getContext("webgl");
  if (!gl) return false;
  const vs = "attribute vec2 p; void main(){{ gl_Position=vec4(p,0.0,1.0); }}";
  const fs = "precision mediump float; uniform float u_t; uniform vec2 u_r; void main(){{ vec2 uv=gl_FragCoord.xy/max(u_r,vec2(1.0)); float a=0.5+0.5*sin(uv.x*6.0+u_t*0.5+sin(uv.y*5.0-u_t*0.4)); vec3 obs=mix(vec3(0.02,0.02,0.05), vec3(0.11,0.04,0.18), uv.y); vec3 gold=vec3(0.91,0.66,0.48)*exp(-abs(uv.y-0.25)*6.0)*0.32; vec3 cyanUv=mix(vec3(0.13,0.82,0.93), vec3(0.58,0.20,0.92), a)*exp(-abs(uv.y-(0.58+0.1*sin(uv.x*3.5+u_t*0.3)))*4.5)*0.48; gl_FragColor=vec4(obs+gold+cyanUv,1.0); }}";
  function comp(t, s) {{ const sh = gl.createShader(t); gl.shaderSource(sh, s); gl.compileShader(sh); return sh; }}
  const pr = gl.createProgram();
  gl.attachShader(pr, comp(gl.VERTEX_SHADER, vs));
  gl.attachShader(pr, comp(gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(pr);
  if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return false;
  glProg = pr;
  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 1,-1, -1,1, 1,1]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(pr, "p");
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  glT = gl.getUniformLocation(pr, "u_t");
  glR = gl.getUniformLocation(pr, "u_r");
  return true;
}}
if (glCvs) {{
  glCvs.addEventListener("webglcontextlost", ev => {{ ev.preventDefault(); glLost = true; glProg = null; }});
  glCvs.addEventListener("webglcontextrestored", () => {{ glLost = false; simGlLoss = false; initDivinityGL(); }});
  initDivinityGL();
}}

const pCvs = document.getElementById("planetsCanvas");
const pCtx = pCvs.getContext("2d");
const pTip = document.getElementById("planetTip");
let pAngle = 0, pPaused = false, pZoom = 1.0, lastTs = performance.now(), fAcc = 0, fCnt = 0, lastPerf = performance.now();
const planetPts = [];
const svcs = STUDIO.services.length ? STUDIO.services : [{{service_id:"antiquarium",provider:"ZKAEDI"}}];

function drawPlanets(ts) {{
  const now = ts || performance.now();
  const dt = Math.max(0.5, now - lastTs);
  lastTs = now;
  fAcc += 1000.0 / dt; fCnt += 1;
  if (now - lastPerf >= 500 && fCnt > 0) {{
    const fps = (fAcc / fCnt).toFixed(1);
    const ms = (1000.0 / Math.max(1, fAcc / fCnt)).toFixed(1);
    const mode = (gl && glProg && !glLost && !simGlLoss) ? "WebGL2" : "Canvas2D-Fallback";
    document.getElementById("glTelemetry").textContent = mode + " · " + fps + " FPS (" + ms + "ms)";
    fAcc = 0; fCnt = 0; lastPerf = now;
  }}

  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const cssW = pCvs.clientWidth || 1100, cssH = pCvs.clientHeight || 420;
  if (pCvs.width !== Math.round(cssW * dpr) || pCvs.height !== Math.round(cssH * dpr)) {{
    pCvs.width = Math.round(cssW * dpr); pCvs.height = Math.round(cssH * dpr);
  }}
  pCtx.setTransform(dpr, 0, 0, dpr, 0, 0);

  if (gl && glProg && glCvs && !glLost && !simGlLoss) {{
    if (glCvs.width !== pCvs.width || glCvs.height !== pCvs.height) {{ glCvs.width = pCvs.width; glCvs.height = pCvs.height; }}
    gl.viewport(0, 0, glCvs.width, glCvs.height);
    gl.useProgram(glProg);
    gl.uniform1f(glT, pAngle * 2.5);
    gl.uniform2f(glR, glCvs.width, glCvs.height);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    pCtx.clearRect(0, 0, cssW, cssH);
  }} else {{
    const g = pCtx.createLinearGradient(0, 0, 0, cssH);
    g.addColorStop(0, "#05060b"); g.addColorStop(0.55, "#1d0f2f"); g.addColorStop(1, "#120c14");
    pCtx.fillStyle = g; pCtx.fillRect(0, 0, cssW, cssH);
  }}

  if (!pPaused) pAngle += 0.008;
  const cx = cssW / 2, cy = cssH / 2;
  // Golden orbital rings
  for (let r = 64; r <= 220; r += 52) {{
    pCtx.beginPath(); pCtx.arc(cx, cy, r * pZoom, 0, Math.PI * 2);
    pCtx.strokeStyle = "rgba(232,168,124,0.22)"; pCtx.lineWidth = 1; pCtx.stroke();
  }}
  // Central Golden Star
  pCtx.beginPath(); pCtx.arc(cx, cy, 13 * pZoom, 0, Math.PI * 2);
  pCtx.fillStyle = "#f5c79e"; pCtx.fill();

  planetPts.length = 0;
  const colors = ["#e8a87c", "#22d3ee", "#c084fc", "#fbbf24"];
  for (let i = 0; i < Math.min(svcs.length, 32); i++) {{
    const s = svcs[i];
    const orbit = (64 + (i % 4) * 52) * pZoom;
    const th = (i / 32.0) * Math.PI * 2 + pAngle * (1.2 - (i % 4) * 0.18);
    const px = cx + Math.cos(th) * orbit * 1.48;
    const py = cy + Math.sin(th) * orbit * 0.78;
    const r = 4.5 + (i % 3) * 2.0;
    const col = colors[i % colors.length];
    pCtx.beginPath(); pCtx.arc(px, py, r, 0, Math.PI * 2);
    pCtx.fillStyle = col; pCtx.fill();
    pCtx.strokeStyle = "rgba(255,255,255,0.45)"; pCtx.lineWidth = 1; pCtx.stroke();
    planetPts.push({{ x: px, y: py, r, svc: s }});
  }}
  requestAnimationFrame(drawPlanets);
}}

pCvs.addEventListener("mousemove", ev => {{
  const rect = pCvs.getBoundingClientRect();
  const sx = ev.clientX - rect.left, sy = ev.clientY - rect.top;
  let best = null, bestD = 9999;
  for (const p of planetPts) {{
    const d = Math.hypot(p.x - sx, p.y - sy);
    if (d < bestD && d < 22) {{ bestD = d; best = p; }}
  }}
  if (best) {{
    pTip.style.display = "block"; pTip.style.left = (sx + 10) + "px"; pTip.style.top = Math.max(8, sy - 24) + "px";
    pTip.textContent = (best.svc.service_id || best.svc.name || "service");
  }} else {{ pTip.style.display = "none"; }}
}});
pCvs.addEventListener("click", ev => {{
  const rect = pCvs.getBoundingClientRect();
  const sx = ev.clientX - rect.left, sy = ev.clientY - rect.top;
  let best = null, bestD = 9999;
  for (const p of planetPts) {{
    const d = Math.hypot(p.x - sx, p.y - sy);
    if (d < bestD && d < 24) {{ bestD = d; best = p; }}
  }}
  if (best) document.getElementById("planetInspector").textContent = JSON.stringify(best.svc);
}});
document.getElementById("btnPlanetsPause").addEventListener("click", () => {{ pPaused = !pPaused; document.getElementById("btnPlanetsPause").textContent = pPaused ? "Resume Orbit" : "Pause Orbit"; }});
document.getElementById("btnPlanetsZoomIn").addEventListener("click", () => {{ pZoom = Math.min(2.0, pZoom + 0.15); }});
document.getElementById("btnPlanetsZoomOut").addEventListener("click", () => {{ pZoom = Math.max(0.6, pZoom - 0.15); }});
document.getElementById("btnSimGlLoss").addEventListener("click", () => {{
  simGlLoss = !simGlLoss;
  document.getElementById("btnSimGlLoss").textContent = simGlLoss ? "Restore WebGL2" : "Test GL Loss";
  document.getElementById("planetStatus").textContent = simGlLoss ? "Simulated GL Loss -> Canvas2D Fallback Active" : "Active WebGL2 Aurora Horizon";
}});

renderStudio();
drawPlanets();
</script>
</body>
</html>
"""


def audit_divinity_html(html_text: str) -> Dict[str, Any]:
    scripts = re.findall(r"<script\b[^>]*>", html_text, flags=re.IGNORECASE)
    inlines = re.findall(r"\son[a-z]+\s*=", html_text, flags=re.IGNORECASE)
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
        "script_tag_count": len(scripts),
        "inline_handler_count": len(inlines),
        "external_url_count": len(external_refs),
        "csp_present": csp_present,
        "zcc_ef7_compliant": (len(scripts) == 1 and len(inline_handlers := inlines) == 0 and len(external_refs) == 0 and csp_present),
    }
