"""Phase IV — AURORA DIVINITY UI: Obsidian, Rose Gold, Ultraviolet & Electric Cyan Studio.

Single-file, zero-CDN, strict offline-CSP studio combining:
- Real WebGL2 Aurora Horizon environment (#divinityGl) with context-loss recovery & FPS telemetry
- Interactive HiDPI Canvas2D API Planets orbital universe (#planetsCanvas)
- 3 original glamorous inline-SVG adult anime AI guides (Aurelia, Chrysanthe, Themis-IX)
- 4-Mode Interactive Celestial & Relic Forge (Any-Date J2000 Solar System + Moon Phase + Aspects,
  Phyllotaxis Medallion, Animated CSS Astrolabe, Metatron Lattice & Fractal Ziggurat)
- Client-side SVG Vector, 4K PNG (3840x3840), Shareable URL Hash (#forge=...), and JSON Recipe exports
- Live Holographic Artifact Gallery with 1-click "Load into Forge" & SVG export
- API Arbitrage & Release Sentinel consoles
- Functional Storefront & Sandbox Checkout issuing live entitlement previews
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict


def _safe_json_for_html(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=True).replace("</", "<\\/")


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data: blob:; connect-src 'none'; base-uri 'none'; form-action 'none';">
<title>AURORA DIVINITY — ZKAEDI ANTIQUARIUM GENESIS</title>
<style>
:root {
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
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  color: var(--text);
  background: radial-gradient(circle at 80% 10%, rgba(147,51,234,0.18), transparent 45%),
              radial-gradient(circle at 18% 12%, rgba(232,168,124,0.14), transparent 45%),
              var(--obsidian);
}
header {
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px;
  padding: 14px 22px;
  border-bottom: 1px solid var(--border);
  background: rgba(12, 14, 25, 0.94);
  position: sticky; top: 0; z-index: 30;
}
.brand h1 {
  margin: 0; font-size: 19px; letter-spacing: 0.08em;
  background: linear-gradient(90deg, var(--gold-hi), var(--cyan), var(--uv-hi));
  -webkit-background-clip: text; color: transparent;
}
.brand .sub { font-size: 12px; color: var(--muted); margin-top: 3px; }
button, select, input {
  background: var(--panel2); color: var(--text); border: 1px solid var(--border);
  border-radius: 6px; padding: 7px 11px; font-size: 12px;
}
input[type="color"] {
  padding: 2px 4px; width: 44px; height: 30px; cursor: pointer;
}
input[type="range"] {
  padding: 0; accent-color: var(--cyan); cursor: pointer;
}
input[type="checkbox"] {
  width: 15px; height: 15px; padding: 0; accent-color: var(--cyan); cursor: pointer;
}
button { cursor: pointer; transition: border-color 0.15s ease, transform 0.1s ease; }
button:hover { border-color: var(--cyan); }
button.active { background: rgba(147,51,234,0.32); border-color: var(--rosegold); color: var(--gold-hi); }
.btn-gold { border-color: var(--rosegold); color: var(--gold-hi); background: rgba(232,168,124,0.12); }
.btn-cyan { border-color: var(--cyan); color: var(--cyan); background: rgba(34,211,238,0.10); }
.kpis {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 10px; padding: 14px 22px;
}
.kpi {
  background: linear-gradient(160deg, var(--panel2), var(--panel));
  border: 1px solid var(--border); border-radius: 10px; padding: 11px 13px;
}
.kpi .lbl { font-size: 10px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; }
.kpi .val { font-size: 19px; font-weight: 700; margin-top: 4px; font-family: var(--mono); color: var(--gold-hi); }
.tabs {
  display: flex; gap: 8px; flex-wrap: wrap; padding: 0 22px 12px; border-bottom: 1px solid var(--border);
}
main { padding: 16px 22px 44px; }
.section { display: none; }
.section.active { display: block; }
.card {
  background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 15px; margin-bottom: 16px;
}
.card h2 { margin: 0 0 10px; font-size: 14px; color: var(--gold-hi); letter-spacing: 0.05em; text-transform: uppercase; }
.guides { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; margin-bottom: 16px; }
.guide-card {
  display: flex; gap: 14px; align-items: center;
  background: linear-gradient(135deg, rgba(20,23,42,0.95), rgba(12,14,25,0.98));
  border: 1px solid rgba(232,168,124,0.35); border-radius: 12px; padding: 12px;
}
.guide-meta h3 { margin: 0 0 4px; font-size: 14px; color: var(--cyan); letter-spacing: 0.06em; }
.guide-meta .role { font-size: 11px; color: var(--rosegold); font-family: var(--mono); margin-bottom: 6px; }
.guide-meta p { margin: 0; font-size: 12px; color: var(--muted); line-height: 1.45; }
.canvas-wrap { position: relative; border-radius: 10px; overflow: hidden; background: #04050a; border: 1px solid rgba(232,168,124,0.35); }
#divinityGl { position: absolute; inset: 0; width: 100%; height: 420px; display: block; pointer-events: none; }
#planetsCanvas { position: relative; width: 100%; height: 420px; display: block; background: transparent; z-index: 2; }
#planetTip {
  position: absolute; display: none; pointer-events: none; z-index: 20;
  background: rgba(12,14,25,0.96); border: 1px solid var(--cyan); border-radius: 6px;
  padding: 6px 8px; font-size: 11px; font-family: var(--mono);
}
.toolbar { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-bottom: 10px; }
.gallery { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 14px; }
.relic-box {
  background: var(--panel2); border: 1px solid var(--border); border-radius: 10px; padding: 12px;
  display: flex; flex-direction: column; gap: 8px;
}
.relic-svg { background: #04050a; border-radius: 8px; padding: 8px; display: flex; justify-content: center; }
.relic-svg svg { width: 100%; max-width: 240px; height: auto; }
.relic-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.forge-layout {
  display: grid; grid-template-columns: minmax(300px, 410px) 1fr; gap: 16px; align-items: start;
}
@media (max-width: 920px) {
  .forge-layout { grid-template-columns: 1fr; }
}
.forge-controls {
  background: var(--panel2); border: 1px solid var(--border); border-radius: 10px; padding: 13px;
  display: flex; flex-direction: column; gap: 11px;
}
.forge-panel {
  border-top: 1px solid var(--border); padding-top: 10px; display: flex; flex-direction: column; gap: 8px;
}
.forge-panel h3 {
  margin: 0; font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--cyan);
}
.forge-row {
  display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 12px;
}
.forge-row label { color: var(--muted); flex: 0 0 auto; }
.forge-row input[type="text"], .forge-row select { flex: 1 1 auto; min-width: 0; }
.forge-row input[type="range"] { flex: 1 1 auto; }
.forge-grid-4 {
  display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 6px;
}
.forge-grid-4 label {
  display: flex; flex-direction: column; gap: 3px; font-size: 10px; color: var(--muted); text-transform: uppercase;
}
.forge-grid-4 input { width: 100%; padding: 6px 7px; }
.forge-stage {
  display: flex; flex-direction: column; gap: 12px;
}
.forge-preview-box {
  background: radial-gradient(circle at 50% 45%, rgba(147,51,234,0.10), #04050a 70%);
  border: 1px solid rgba(232,168,124,0.38); border-radius: 12px; padding: 14px;
  display: flex; justify-content: center; align-items: center;
}
#forgePreview {
  width: 100%; max-width: 620px; aspect-ratio: 1 / 1; display: flex; justify-content: center; align-items: center;
}
#forgePreview svg {
  width: 100%; height: 100%; display: block; border-radius: 10px; box-shadow: 0 12px 36px rgba(0,0,0,0.55);
}
.forge-readout {
  background: var(--panel2); border: 1px solid var(--border); border-radius: 10px; padding: 12px;
}
.forge-moon-row {
  display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between;
  padding-bottom: 10px; margin-bottom: 10px; border-bottom: 1px solid var(--border);
}
.badge {
  display: inline-block; padding: 2px 7px; border-radius: 4px; font-size: 10px; font-family: var(--mono);
  border: 1px solid var(--border);
}
.ok { color: var(--ok); border-color: rgba(34,197,94,0.45); background: rgba(34,197,94,0.08); }
.cyan { color: var(--cyan); border-color: rgba(34,211,238,0.45); background: rgba(34,211,238,0.08); }
.gold { color: var(--gold-hi); border-color: rgba(232,168,124,0.45); background: rgba(232,168,124,0.1); }
.uv { color: var(--uv-hi); border-color: rgba(192,132,252,0.45); background: rgba(147,51,234,0.12); }
.mono { font-family: var(--mono); }
table { width: 100%; border-collapse: collapse; font-size: 12px; }
th, td { text-align: left; padding: 7px 8px; border-bottom: 1px solid var(--border); vertical-align: top; }
th { color: var(--rosegold); position: sticky; top: 0; background: var(--panel); }
.scroll { max-height: 360px; overflow: auto; }
.scroll-sm { max-height: 240px; overflow: auto; }
pre { background: #04050a; border: 1px solid var(--border); border-radius: 8px; padding: 10px; font-size: 11px; font-family: var(--mono); overflow: auto; }
</style>
</head>
<body>
<header>
  <div class="brand">
    <h1>AURORA DIVINITY · ZKAEDI ANTIQUARIUM GENESIS</h1>
    <div class="sub">Obsidian · Rose Gold · Ultraviolet · Electric Cyan · Zero-CDN WebGL2 &amp; Interactive Relic Studio</div>
  </div>
  <div class="toolbar" style="margin:0;">
    <span class="badge gold">SANDBOX_MODE</span>
    <span class="badge cyan" id="glTelemetry">WebGL2 init...</span>
    <button id="btnJumpForge" class="btn-cyan">Open Interactive Forge</button>
    <button id="btnExportCatalog" class="btn-gold">Export Catalog JSON</button>
  </div>
</header>

<section class="kpis" id="kpiGrid"></section>

<nav class="tabs">
  <button class="tabBtn active" data-tab="cosmos">1. Aurora Divinity &amp; API Planets</button>
  <button class="tabBtn" data-tab="antiquarium">2. ANTIQUARIUM Interactive Relic Forge</button>
  <button class="tabBtn" data-tab="chrysopoeia">3. CHRYSOPOEIA API Arbitrage</button>
  <button class="tabBtn" data-tab="sentinel">4. EXOMARTYRIA Sentinel</button>
  <button class="tabBtn" data-tab="storefront">5. Storefront &amp; Sandbox Checkout</button>
</nav>

<main>
  <section id="tab-cosmos" class="section active">
    <div class="guides">
      <div class="guide-card">
        __SVG_AURELIA__
        <div class="guide-meta">
          <h3>AURELIA-VII</h3>
          <div class="role">ANTIQUARIUM RELIC CURATOR</div>
          <p>Curates CC0 museum open-access artifacts &amp; locally computed sacred-geometry SVG/4K PNG relics with strict license provenance.</p>
        </div>
      </div>
      <div class="guide-card">
        __SVG_CHRYSANTHE__
        <div class="guide-meta">
          <h3>CHRYSANTHE</h3>
          <div class="role">API ARBITRAGE STRATEGIST</div>
          <p>Maps free public-domain telemetry &amp; OpenRouter pricing into verified cost-optimized multi-API workflows.</p>
        </div>
      </div>
      <div class="guide-card">
        __SVG_THEMIS__
        <div class="guide-meta">
          <h3>THEMIS-IX</h3>
          <div class="role">EXOMARTYRIA SENTINEL WARDEN</div>
          <p>Audits live OSV vulnerability advisories, __ENDPOINT_COUNT__-endpoint schema drift, and Ed25519 asymmetric release attestations.</p>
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
    <div class="card" id="interactiveForgeCard">
      <h2>4-Mode Interactive Celestial &amp; Sacred Geometry Relic Forge</h2>
      <div class="toolbar" id="forgeModeBar">
        <button class="forgeModeBtn active" data-mode="celestial">1. Any-Date Star Chart</button>
        <button class="forgeModeBtn" data-mode="phyllotaxis">2. Phyllotaxis Medallion</button>
        <button class="forgeModeBtn" data-mode="astrolabe">3. Animated Astrolabe</button>
        <button class="forgeModeBtn" data-mode="geometry">4. Metatron &amp; Ziggurat</button>
        <span class="badge uv">LOCAL_COMPUTATIONAL_SYNTHESIS</span>
        <span class="badge ok">ZERO-CDN · 4K PNG READY</span>
      </div>

      <div class="forge-layout">
        <div class="forge-controls">
          <div class="forge-panel" style="border-top:0;padding-top:0;">
            <h3>Signature Theme &amp; Personalization</h3>
            <div class="forge-row">
              <label for="forgeTheme">Palette</label>
              <select id="forgeTheme">
                <option value="aurora">Aurora Obsidian / Rose-Gold</option>
                <option value="parchment">Celestial Parchment / Gold</option>
                <option value="ultraviolet">Ultraviolet Neon</option>
                <option value="blueprint">Blueprint Electric Cyan</option>
              </select>
            </div>
            <div class="forge-row">
              <label>Accents</label>
              <div style="display:flex;gap:8px;align-items:center;">
                <span class="mono" style="font-size:11px;color:var(--muted);">Primary</span>
                <input type="color" id="forgeColorPrimary" value="#e8a87c">
                <span class="mono" style="font-size:11px;color:var(--muted);">Secondary</span>
                <input type="color" id="forgeColorSecondary" value="#22d3ee">
              </div>
            </div>
            <div class="forge-row">
              <label for="forgeTitle">Title</label>
              <input type="text" id="forgeTitle" maxlength="64" value="AURORA DIVINITY EPOCH">
            </div>
            <div class="forge-row">
              <label for="forgeSubtitle">Inscription</label>
              <input type="text" id="forgeSubtitle" maxlength="96" value="J2000 KEPLERIAN SOLAR SYSTEM · ZKAEDI FORGE">
            </div>
          </div>

          <div class="forge-panel" id="ctrl-celestial">
            <h3>Any-Date J2000 Astronomy Engine (-3000 to +3000)</h3>
            <div class="forge-row">
              <label for="forgeEraPreset">Preset</label>
              <select id="forgeEraPreset">
                <option value="modern2026">Aurora Epoch (2026-12-04)</option>
                <option value="today">Today UTC (Live Clock)</option>
                <option value="alexandria">Alexandria Founding (-331-04-07)</option>
                <option value="antikythera">Antikythera Mechanism (-100-05-17)</option>
                <option value="copernicus">Copernicus 1543 (1543-05-24)</option>
                <option value="apollo11">Apollo 11 Moonwalk (1969-07-20)</option>
                <option value="conjunction2040">Great Alignment (2040-09-08)</option>
              </select>
            </div>
            <div class="forge-grid-4">
              <label>Year<input type="number" id="forgeYear" min="-3000" max="3000" step="1" value="2026"></label>
              <label>Month<input type="number" id="forgeMonth" min="1" max="12" step="1" value="12"></label>
              <label>Day<input type="number" id="forgeDay" min="1" max="31" step="1" value="4"></label>
              <label>UTC Hr<input type="number" id="forgeHour" min="0" max="23.75" step="0.25" value="12"></label>
            </div>
            <div class="forge-row">
              <label for="forgeDayScrub">Day Scrub</label>
              <input type="range" id="forgeDayScrub" min="1" max="366" step="1" value="338">
              <span class="mono" id="lblDayScrub" style="font-size:11px;min-width:44px;text-align:right;">D338</span>
            </div>
            <div class="forge-row">
              <label for="forgeShowAspects">Aspect Lines (0°/60°/90°/120°/180°)</label>
              <input type="checkbox" id="forgeShowAspects" checked>
            </div>
            <div class="forge-row">
              <label for="forgeAspectOrb">Aspect Orb</label>
              <input type="range" id="forgeAspectOrb" min="2" max="10" step="0.5" value="6">
              <span class="mono" id="lblAspectOrb" style="font-size:11px;min-width:38px;text-align:right;">6.0°</span>
            </div>
          </div>

          <div class="forge-panel" id="ctrl-phyllotaxis" style="display:none;">
            <h3>Golden-Ratio Phyllotaxis Parameters</h3>
            <div class="forge-row">
              <label for="forgeSeeds">Seed Count</label>
              <input type="range" id="forgeSeeds" min="80" max="600" step="10" value="260">
              <span class="mono" id="lblSeeds" style="font-size:11px;min-width:36px;text-align:right;">260</span>
            </div>
            <div class="forge-row">
              <label for="forgeDivAngle">Divergence</label>
              <input type="range" id="forgeDivAngle" min="130" max="145" step="0.05" value="137.51">
              <span class="mono" id="lblDivAngle" style="font-size:11px;min-width:52px;text-align:right;">137.51°</span>
            </div>
            <div class="forge-row">
              <label>Golden Ratio</label>
              <button type="button" id="btnResetPhi" class="btn-cyan">Reset to Golden φ (137.51°)</button>
            </div>
            <div class="forge-row">
              <label for="forgeRadScale">Radial Scale</label>
              <input type="range" id="forgeRadScale" min="8" max="18" step="0.5" value="13.5">
              <span class="mono" id="lblRadScale" style="font-size:11px;min-width:36px;text-align:right;">13.5</span>
            </div>
            <div class="forge-row">
              <label for="forgeDotSize">Dot Radius</label>
              <input type="range" id="forgeDotSize" min="1.5" max="6.5" step="0.25" value="3.25">
              <span class="mono" id="lblDotSize" style="font-size:11px;min-width:36px;text-align:right;">3.25</span>
            </div>
            <div class="forge-row">
              <label for="forgeHalos">Halo Rings</label>
              <input type="range" id="forgeHalos" min="0" max="6" step="1" value="3">
              <span class="mono" id="lblHalos" style="font-size:11px;min-width:36px;text-align:right;">3</span>
            </div>
          </div>

          <div class="forge-panel" id="ctrl-astrolabe" style="display:none;">
            <h3>Orbital Astrolabe Engineering</h3>
            <div class="forge-row">
              <label for="forgeAstroAnim">Animate Rete Spin (CSS Keyframes)</label>
              <input type="checkbox" id="forgeAstroAnim" checked>
            </div>
            <div class="forge-row">
              <label for="forgeAstroSpeed">Period (sec)</label>
              <input type="range" id="forgeAstroSpeed" min="4" max="40" step="1" value="18">
              <span class="mono" id="lblAstroSpeed" style="font-size:11px;min-width:36px;text-align:right;">18s</span>
            </div>
            <div class="forge-row">
              <label for="forgeAlmucantars">Almucantars</label>
              <input type="range" id="forgeAlmucantars" min="4" max="14" step="1" value="8">
              <span class="mono" id="lblAlmucantars" style="font-size:11px;min-width:36px;text-align:right;">8</span>
            </div>
            <div class="forge-row">
              <label for="forgeAzimuths">Azimuth Rays</label>
              <input type="range" id="forgeAzimuths" min="8" max="36" step="2" value="18">
              <span class="mono" id="lblAzimuths" style="font-size:11px;min-width:36px;text-align:right;">18</span>
            </div>
            <div class="forge-row">
              <label for="forgePointers">Star Pointers</label>
              <input type="range" id="forgePointers" min="4" max="16" step="1" value="10">
              <span class="mono" id="lblPointers" style="font-size:11px;min-width:36px;text-align:right;">10</span>
            </div>
          </div>

          <div class="forge-panel" id="ctrl-geometry" style="display:none;">
            <h3>Sacred Geometry &amp; Fractal Ziggurat</h3>
            <div class="forge-row">
              <label for="forgeGeoSub">Structure</label>
              <select id="forgeGeoSub">
                <option value="metatron">Metatron Sacred Lattice</option>
                <option value="ziggurat">Fractal Sierpinski Ziggurat</option>
              </select>
            </div>
            <div class="forge-row">
              <label for="forgeGeoDepth">Depth / Tiers</label>
              <input type="range" id="forgeGeoDepth" min="2" max="6" step="1" value="4">
              <span class="mono" id="lblGeoDepth" style="font-size:11px;min-width:36px;text-align:right;">4</span>
            </div>
            <div class="forge-row">
              <label for="forgeGeoScale">Scale</label>
              <input type="range" id="forgeGeoScale" min="0.6" max="1.3" step="0.05" value="1.0">
              <span class="mono" id="lblGeoScale" style="font-size:11px;min-width:36px;text-align:right;">1.00</span>
            </div>
            <div class="forge-row">
              <label for="forgeGeoStroke">Stroke Width</label>
              <input type="range" id="forgeGeoStroke" min="0.6" max="3.0" step="0.1" value="1.3">
              <span class="mono" id="lblGeoStroke" style="font-size:11px;min-width:36px;text-align:right;">1.3</span>
            </div>
            <div class="forge-row">
              <label for="forgeGeoGuides">Construction Halos &amp; Axes</label>
              <input type="checkbox" id="forgeGeoGuides" checked>
            </div>
          </div>

          <div class="forge-panel">
            <h3>1-Click Client-Side Exports &amp; Shareable URL</h3>
            <div class="toolbar" style="margin-bottom:4px;">
              <button id="btnForgeSvg" class="btn-gold">Download SVG</button>
              <button id="btnForgePng4k" class="btn-cyan">Download 4K PNG (3840px)</button>
              <button id="btnForgeShare">Copy Shareable URL</button>
              <button id="btnForgeRecipe">Download JSON Recipe</button>
            </div>
            <div id="forgeStatus" class="mono" style="font-size:11px;color:var(--cyan);">Forge ready · 800x800 live vector synced</div>
          </div>
        </div>

        <div class="forge-stage">
          <div class="forge-preview-box">
            <div id="forgePreview"></div>
          </div>
          <div class="forge-readout" id="forgeReadout"></div>
        </div>
      </div>
    </div>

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
const STUDIO = __DATA_JSON__;
let lastSandboxEntitlement = null;

function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}

function downloadBlob(filename, content, mime) {
  const b = content instanceof Blob ? content : new Blob([content], { type: mime });
  const url = URL.createObjectURL(b);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

function switchTab(tabName) {
  document.querySelectorAll(".tabBtn").forEach(x => {
    x.classList.toggle("active", x.dataset.tab === tabName);
  });
  document.querySelectorAll(".section").forEach(s => {
    s.classList.toggle("active", s.id === "tab-" + tabName);
  });
}

// ===========================================================================
// Interactive 4-Mode Celestial & Sacred Geometry Relic Forge
// ===========================================================================
const FORGE_THEMES = {
  aurora: {
    name: "Aurora Obsidian / Rose-Gold",
    bg1: "#141029",
    bg2: "#05060b",
    frame: "#e8a87c",
    primary: "#e8a87c",
    secondary: "#22d3ee",
    tertiary: "#c084fc",
    ink: "#f5c79e",
    muted: "#94a3b8",
    darkText: false
  },
  parchment: {
    name: "Celestial Parchment / Gold",
    bg1: "#f7eed8",
    bg2: "#e6d5b2",
    frame: "#9a671f",
    primary: "#9a671f",
    secondary: "#1e4b6e",
    tertiary: "#6b3fa0",
    ink: "#2a1f10",
    muted: "#5c4d3c",
    darkText: true
  },
  ultraviolet: {
    name: "Ultraviolet Neon",
    bg1: "#240a3d",
    bg2: "#07030e",
    frame: "#c084fc",
    primary: "#c084fc",
    secondary: "#f472b6",
    tertiary: "#38bdf8",
    ink: "#f5d0fe",
    muted: "#a5b4fc",
    darkText: false
  },
  blueprint: {
    name: "Blueprint Electric Cyan",
    bg1: "#07213d",
    bg2: "#030b16",
    frame: "#22d3ee",
    primary: "#22d3ee",
    secondary: "#f8fafc",
    tertiary: "#fbbf24",
    ink: "#e0f2fe",
    muted: "#7dd3fc",
    darkText: false
  }
};

const FORGE_PRESETS = {
  modern2026: { year: 2026, month: 12, day: 4, hour: 12, title: "AURORA DIVINITY EPOCH", subtitle: "2026 CE KEPLERIAN SOLAR SYSTEM · ZKAEDI FORGE" },
  alexandria: { year: -331, month: 4, day: 7, hour: 12, title: "ALEXANDRIA FOUNDING", subtitle: "331 BCE JULIAN EPOCH · HELIOCENTRIC RECONSTRUCTION" },
  antikythera: { year: -100, month: 5, day: 17, hour: 12, title: "ANTIKYTHERA MECHANISM EPOCH", subtitle: "100 BCE HELLENISTIC CONJUNCTIONS · J2000 SOLVER" },
  copernicus: { year: 1543, month: 5, day: 24, hour: 12, title: "DE REVOLUTIONIBUS 1543", subtitle: "COPERNICAN HELIOCENTRIC PUBLICATION EPOCH" },
  apollo11: { year: 1969, month: 7, day: 20, hour: 20.25, title: "APOLLO 11 TRANQUILITY BASE", subtitle: "1969-07-20 20:15 UTC · LUNAR TOUCHDOWN SKY" },
  conjunction2040: { year: 2040, month: 9, day: 8, hour: 12, title: "GREAT CONJUNCTION 2040", subtitle: "2040-09-08 ECLIPTIC CLUSTERING · PREDICTIVE CHART" }
};

const ZODIAC = [
  { name: "Aries", glyph: "\u2648" },
  { name: "Taurus", glyph: "\u2649" },
  { name: "Gemini", glyph: "\u264a" },
  { name: "Cancer", glyph: "\u264b" },
  { name: "Leo", glyph: "\u264c" },
  { name: "Virgo", glyph: "\u264d" },
  { name: "Libra", glyph: "\u264e" },
  { name: "Scorpio", glyph: "\u264f" },
  { name: "Sagittarius", glyph: "\u2650" },
  { name: "Capricorn", glyph: "\u2651" },
  { name: "Aquarius", glyph: "\u2652" },
  { name: "Pisces", glyph: "\u2653" }
];

const J2000_PLANETS = [
  { name: "Mercury", sym: "\u263f", color: "#22d3ee", a: 0.38709927, e: 0.20563593, l0: 252.25032, w0: 77.45779, lrate: 149472.67411, wrate: 0.16047 },
  { name: "Venus",   sym: "\u2640", color: "#f5c79e", a: 0.72333566, e: 0.00677672, l0: 181.97909, w0: 131.60246, lrate: 58517.81539, wrate: 0.00268 },
  { name: "Earth",   sym: "\u2609", color: "#fbbf24", a: 1.00000261, e: 0.01671123, l0: 100.46457, w0: 102.93768, lrate: 35999.37245, wrate: 0.32327 },
  { name: "Mars",    sym: "\u2642", color: "#fb7185", a: 1.52371034, e: 0.09339410, l0: -4.55343,  w0: -23.94363, lrate: 19140.30268, wrate: 0.44441 },
  { name: "Jupiter", sym: "\u2643", color: "#e8a87c", a: 5.20288700, e: 0.04838624, l0: 34.39644,  w0: 14.72848,  lrate: 3034.74612,  wrate: 0.21252 },
  { name: "Saturn",  sym: "\u2644", color: "#c084fc", a: 9.53667594, e: 0.05386179, l0: 49.95424,  w0: 92.59888,  lrate: 1222.49362,  wrate: -0.41897 },
  { name: "Uranus",  sym: "\u2645", color: "#38bdf8", a: 19.18916464, e: 0.04725744, l0: 313.23810, w0: 170.95427, lrate: 428.48202, wrate: 0.40805 },
  { name: "Neptune", sym: "\u2646", color: "#818cf8", a: 30.06992276, e: 0.00859048, l0: -55.12002, w0: 44.96476,  lrate: 218.45945, wrate: -0.32241 }
];

const ASPECT_DEFS = [
  { name: "Conjunction", glyph: "\u260c", angle: 0, color: "#fbbf24", dash: "" },
  { name: "Sextile",     glyph: "\u26b9", angle: 60, color: "#22d3ee", dash: "4 3" },
  { name: "Square",      glyph: "\u25a1", angle: 90, color: "#fb7185", dash: "" },
  { name: "Trine",       glyph: "\u25b3", angle: 120, color: "#34d399", dash: "" },
  { name: "Opposition",  glyph: "\u260d", angle: 180, color: "#c084fc", dash: "6 3" }
];

const forgeState = {
  mode: "celestial",
  theme: "aurora",
  colorPrimary: "#e8a87c",
  colorSecondary: "#22d3ee",
  title: "AURORA DIVINITY EPOCH",
  subtitle: "J2000 KEPLERIAN SOLAR SYSTEM · ZKAEDI FORGE",
  eraPreset: "modern2026",
  year: 2026,
  month: 12,
  day: 4,
  hour: 12,
  showAspects: true,
  aspectOrb: 6,
  seeds: 260,
  divAngle: 137.51,
  radScale: 13.5,
  dotSize: 3.25,
  halos: 3,
  astroAnim: true,
  astroSpeed: 18,
  almucantars: 8,
  azimuths: 18,
  pointers: 10,
  geoSub: "metatron",
  geoDepth: 4,
  geoScale: 1.0,
  geoStroke: 1.3,
  geoGuides: true
};

let lastForgeSvg = "";
let lastForgeEphem = null;

function clampNum(v, lo, hi, fallback) {
  const n = Number(v);
  if (!Number.isFinite(n)) return fallback;
  return Math.max(lo, Math.min(hi, n));
}

function normDeg(d) {
  return ((d % 360) + 360) % 360;
}

function deg2rad(d) {
  return d * (Math.PI / 180);
}

function isGregorianDate(year, month, day) {
  if (year > 1582) return true;
  if (year < 1582) return false;
  if (month > 10) return true;
  if (month < 10) return false;
  return day >= 15;
}

function julianDay(year, month, day, hour) {
  let y = Math.trunc(year);
  let m = Math.trunc(month);
  if (m <= 2) {
    y -= 1;
    m += 12;
  }
  const a = Math.floor(y / 100);
  const b = isGregorianDate(year, month, day) ? (2 - a + Math.floor(a / 4)) : 0;
  return Math.floor(365.25 * (y + 4716)) + Math.floor(30.6001 * (m + 1)) + day + (hour / 24.0) + b - 1524.5;
}

function isLeapYear(y) {
  if (!isGregorianDate(y, 1, 1)) return y % 4 === 0;
  return (y % 4 === 0 && y % 100 !== 0) || (y % 400 === 0);
}

function dayOfYearFromDate(y, m, d) {
  const md = [31, isLeapYear(y) ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  let doy = 0;
  for (let i = 0; i < Math.max(0, Math.min(11, m - 1)); i++) doy += md[i];
  return doy + Math.max(1, Math.min(md[Math.max(0, Math.min(11, m - 1))], d));
}

function monthDayFromDoy(y, doy) {
  const md = [31, isLeapYear(y) ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  let rem = Math.max(1, Math.min(isLeapYear(y) ? 366 : 365, Math.trunc(doy)));
  for (let i = 0; i < 12; i++) {
    if (rem <= md[i]) return { month: i + 1, day: rem };
    rem -= md[i];
  }
  return { month: 12, day: 31 };
}

function formatYearLabel(y) {
  return y <= 0 ? (Math.abs(y) + " BCE") : (y + " CE");
}

function computeSolarSystemAndMoon(year, month, day, hour, aspectOrb) {
  const jd = julianDay(year, month, day, hour);
  const T = (jd - 2451545.0) / 36525.0;
  const helio = {};
  for (const p of J2000_PLANETS) {
    const L = normDeg(p.l0 + p.lrate * T);
    const w = normDeg(p.w0 + p.wrate * T);
    const M = deg2rad(normDeg(L - w));
    let E = M + p.e * Math.sin(M);
    for (let k = 0; k < 6; k++) {
      E = E - (E - p.e * Math.sin(E) - M) / (1.0 - p.e * Math.cos(E));
    }
    const xv = p.a * (Math.cos(E) - p.e);
    const yv = p.a * Math.sqrt(Math.max(0, 1.0 - p.e * p.e)) * Math.sin(E);
    const v = Math.atan2(yv, xv);
    const r = Math.hypot(xv, yv);
    const lonH = v + deg2rad(w);
    helio[p.name] = { x: r * Math.cos(lonH), y: r * Math.sin(lonH), helioDeg: normDeg((lonH * 180) / Math.PI) };
  }

  const earth = helio.Earth;
  const bodies = [];
  for (const p of J2000_PLANETS) {
    const h = helio[p.name];
    let gx, gy, bodyName;
    if (p.name === "Earth") {
      gx = -earth.x;
      gy = -earth.y;
      bodyName = "Sol";
    } else {
      gx = h.x - earth.x;
      gy = h.y - earth.y;
      bodyName = p.name;
    }
    const geoDeg = normDeg((Math.atan2(gy, gx) * 180) / Math.PI);
    const zIdx = Math.floor(geoDeg / 30) % 12;
    bodies.push({
      body: bodyName,
      sym: p.sym,
      color: p.color,
      geoDeg: Number(geoDeg.toFixed(2)),
      helioDeg: Number(h.helioDeg.toFixed(2)),
      zodiac: ZODIAC[zIdx].name,
      zodiacGlyph: ZODIAC[zIdx].glyph,
      signDeg: Number((geoDeg % 30).toFixed(1))
    });
  }

  // Lunar ephemeris (Meeus Ch. 47 simplified periodic series)
  const Lp = normDeg(218.3164477 + 481267.88123421 * T - 0.0015786 * T * T);
  const D  = normDeg(297.8501921 + 445267.1114034 * T - 0.0018819 * T * T);
  const Ms = normDeg(357.5291092 + 35999.0502909 * T - 0.0001536 * T * T);
  const Mm = normDeg(134.9633964 + 477198.8675055 * T + 0.0087414 * T * T);
  const F  = normDeg(93.2720950  + 483202.0175233 * T - 0.0036539 * T * T);
  const moonLon = normDeg(
    Lp
    + 6.288774 * Math.sin(deg2rad(Mm))
    + 1.274027 * Math.sin(deg2rad(2 * D - Mm))
    + 0.658314 * Math.sin(deg2rad(2 * D))
    + 0.213618 * Math.sin(deg2rad(2 * Mm))
    - 0.185116 * Math.sin(deg2rad(Ms))
    - 0.114332 * Math.sin(deg2rad(2 * F))
    + 0.058793 * Math.sin(deg2rad(2 * D - 2 * Mm))
    + 0.057066 * Math.sin(deg2rad(2 * D - Ms - Mm))
  );
  const sol = bodies.find(b => b.body === "Sol");
  const elong = normDeg(moonLon - sol.geoDeg);
  const illum = 0.5 * (1.0 - Math.cos(deg2rad(elong)));
  const phaseIdx = Math.floor(((elong + 22.5) % 360) / 45);
  const phaseNames = [
    "New Moon", "Waxing Crescent", "First Quarter", "Waxing Gibbous",
    "Full Moon", "Waning Gibbous", "Last Quarter", "Waning Crescent"
  ];
  const mZIdx = Math.floor(moonLon / 30) % 12;
  const moonEntry = {
    body: "Luna",
    sym: "\u263d",
    color: "#f8fafc",
    geoDeg: Number(moonLon.toFixed(2)),
    helioDeg: Number(moonLon.toFixed(2)),
    zodiac: ZODIAC[mZIdx].name,
    zodiacGlyph: ZODIAC[mZIdx].glyph,
    signDeg: Number((moonLon % 30).toFixed(1))
  };
  // Insert Luna right after Sol
  const solIdx = bodies.findIndex(b => b.body === "Sol");
  bodies.splice(solIdx + 1, 0, moonEntry);

  // Pairwise aspects
  const aspects = [];
  for (let i = 0; i < bodies.length; i++) {
    for (let j = i + 1; j < bodies.length; j++) {
      const sep = Math.abs(((bodies[i].geoDeg - bodies[j].geoDeg + 540) % 360) - 180);
      for (const asp of ASPECT_DEFS) {
        const orbErr = Math.abs(sep - asp.angle);
        if (orbErr <= aspectOrb) {
          aspects.push({
            a: bodies[i].body,
            b: bodies[j].body,
            aDeg: bodies[i].geoDeg,
            bDeg: bodies[j].geoDeg,
            aspect: asp.name,
            glyph: asp.glyph,
            color: asp.color,
            dash: asp.dash,
            orb: Number(orbErr.toFixed(2))
          });
          break;
        }
      }
    }
  }

  return {
    jd: Number(jd.toFixed(2)),
    calendar: isGregorianDate(year, month, day) ? "Gregorian" : "Julian",
    moon: {
      phaseName: phaseNames[phaseIdx],
      illuminationPct: Number((illum * 100).toFixed(1)),
      elongationDeg: Number(elong.toFixed(1))
    },
    bodies,
    aspects
  };
}

function buildMoonPhaseSvg(elongDeg, size, primaryCol, bgCol) {
  const cx = size / 2, cy = size / 2, r = size * 0.42;
  const rad = deg2rad(elongDeg);
  const rx = Math.abs(Math.cos(rad)) * r;
  const waxing = elongDeg <= 180;
  // Lit semicircle + ellipse terminator
  const sweepOuter = waxing ? 1 : 0;
  const sweepInner = (elongDeg < 90 || (elongDeg > 180 && elongDeg < 270)) ? (waxing ? 0 : 1) : (waxing ? 1 : 0);
  const d = [
    "M", cx, cy - r,
    "A", r, r, 0, 0, sweepOuter, cx, cy + r,
    "A", Math.max(0.5, rx), r, 0, 0, sweepInner, cx, cy - r,
    "Z"
  ].join(" ");
  return (
    '<circle cx="' + cx + '" cy="' + cy + '" r="' + r.toFixed(1) + '" fill="' + bgCol + '" stroke="' + primaryCol + '" stroke-width="1.4"/>' +
    '<path d="' + d + '" fill="' + primaryCol + '" fill-opacity="0.92"/>'
  );
}

function activePalette() {
  const t = FORGE_THEMES[forgeState.theme] || FORGE_THEMES.aurora;
  return {
    bg1: t.bg1,
    bg2: t.bg2,
    frame: forgeState.colorPrimary || t.frame,
    primary: forgeState.colorPrimary || t.primary,
    secondary: forgeState.colorSecondary || t.secondary,
    tertiary: t.tertiary,
    ink: t.ink,
    muted: t.muted,
    darkText: t.darkText
  };
}

function buildCelestialSvg(pal) {
  const ep = computeSolarSystemAndMoon(
    forgeState.year, forgeState.month, forgeState.day, forgeState.hour, forgeState.aspectOrb
  );
  lastForgeEphem = ep;
  const cx = 400, cy = 400;
  let out = [];
  out.push('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800" width="800" height="800">');
  out.push('<defs>');
  out.push('<radialGradient id="fgSky" cx="50%" cy="48%" r="62%"><stop offset="0%" stop-color="' + pal.bg1 + '"/><stop offset="100%" stop-color="' + pal.bg2 + '"/></radialGradient>');
  out.push('</defs>');
  out.push('<rect width="800" height="800" rx="28" fill="url(#fgSky)" stroke="' + pal.frame + '" stroke-opacity="0.55" stroke-width="2"/>');

  // Deterministic background starfield
  const starSeed = Math.abs(Math.trunc(ep.jd * 10)) % 997;
  for (let i = 0; i < 64; i++) {
    const sx = 38 + (((i * 137 + starSeed * 29) % 724));
    const sy = 56 + (((i * 251 + starSeed * 43) % 688));
    if (Math.hypot(sx - cx, sy - cy) > 348 || (i % 4 === 0)) {
      const sr = (0.7 + (i % 3) * 0.5).toFixed(1);
      out.push('<circle cx="' + sx + '" cy="' + sy + '" r="' + sr + '" fill="' + pal.ink + '" fill-opacity="0.34"/>');
    }
  }

  // Outer zodiac rings & degree ticks
  out.push('<circle cx="400" cy="400" r="338" fill="none" stroke="' + pal.frame + '" stroke-opacity="0.65" stroke-width="1.8"/>');
  out.push('<circle cx="400" cy="400" r="296" fill="none" stroke="' + pal.secondary + '" stroke-opacity="0.45" stroke-width="1.2"/>');
  out.push('<circle cx="400" cy="400" r="264" fill="none" stroke="' + pal.tertiary + '" stroke-opacity="0.28" stroke-width="1"/>');

  for (let deg = 0; deg < 360; deg += 5) {
    const a = deg2rad(deg - 90);
    const isSign = deg % 30 === 0;
    const isTen = deg % 10 === 0;
    const r0 = isSign ? 296 : (isTen ? 324 : 330);
    const x1 = cx + r0 * Math.cos(a), y1 = cy + r0 * Math.sin(a);
    const x2 = cx + 338 * Math.cos(a), y2 = cy + 338 * Math.sin(a);
    out.push('<line x1="' + x1.toFixed(1) + '" y1="' + y1.toFixed(1) + '" x2="' + x2.toFixed(1) + '" y2="' + y2.toFixed(1) + '" stroke="' + pal.frame + '" stroke-opacity="' + (isSign ? "0.7" : "0.35") + '" stroke-width="' + (isSign ? "1.6" : "0.9") + '"/>');
  }

  // Zodiac labels
  for (let z = 0; z < 12; z++) {
    const midA = deg2rad(z * 30 + 15 - 90);
    const zx = cx + 317 * Math.cos(midA);
    const zy = cy + 317 * Math.sin(midA);
    out.push('<text x="' + zx.toFixed(1) + '" y="' + (zy + 5).toFixed(1) + '" text-anchor="middle" fill="' + pal.ink + '" font-family="serif" font-size="16" font-weight="600">' + ZODIAC[z].glyph + '</text>');
  }

  // Planetary orbit circles & aspect chord lines
  const radii = [80, 102, 126, 150, 174, 198, 222, 244, 264, 282];
  for (let i = 0; i < ep.bodies.length; i++) {
    out.push('<circle cx="400" cy="400" r="' + radii[i] + '" fill="none" stroke="' + pal.primary + '" stroke-opacity="0.16" stroke-width="1"/>');
  }

  if (forgeState.showAspects) {
    const aspectR = 264;
    for (const asp of ep.aspects) {
      const a1 = deg2rad(asp.aDeg - 90);
      const a2 = deg2rad(asp.bDeg - 90);
      const x1 = cx + aspectR * Math.cos(a1), y1 = cy + aspectR * Math.sin(a1);
      const x2 = cx + aspectR * Math.cos(a2), y2 = cy + aspectR * Math.sin(a2);
      const dashAttr = asp.dash ? ' stroke-dasharray="' + asp.dash + '"' : '';
      out.push('<line x1="' + x1.toFixed(1) + '" y1="' + y1.toFixed(1) + '" x2="' + x2.toFixed(1) + '" y2="' + y2.toFixed(1) + '" stroke="' + asp.color + '" stroke-opacity="0.46" stroke-width="1.3"' + dashAttr + '/>');
    }
  }

  // Bodies + labels
  for (let i = 0; i < ep.bodies.length; i++) {
    const b = ep.bodies[i];
    const rr = radii[i];
    const th = deg2rad(b.geoDeg - 90);
    const px = cx + rr * Math.cos(th);
    const py = cy + rr * Math.sin(th);
    const bCol = b.body === "Sol" ? pal.primary : (b.body === "Luna" ? pal.ink : b.color);
    out.push('<line x1="400" y1="400" x2="' + px.toFixed(1) + '" y2="' + py.toFixed(1) + '" stroke="' + bCol + '" stroke-opacity="0.32" stroke-width="1"/>');
    out.push('<circle cx="' + px.toFixed(1) + '" cy="' + py.toFixed(1) + '" r="' + (b.body === "Sol" ? 9 : 6.5) + '" fill="' + bCol + '" stroke="' + pal.bg2 + '" stroke-width="1.5"/>');
    const lx = px + (Math.cos(th) >= 0 ? 11 : -11);
    const ly = py + (Math.sin(th) >= 0 ? 12 : -7);
    const anchor = Math.cos(th) >= 0 ? "start" : "end";
    out.push('<text x="' + lx.toFixed(1) + '" y="' + ly.toFixed(1) + '" text-anchor="' + anchor + '" fill="' + pal.ink + '" font-family="monospace" font-size="11">' + esc(b.sym + " " + b.body.slice(0, 3) + " " + Math.round(b.geoDeg) + "°") + '</text>');
  }

  // Central Earth geocentric origin
  out.push('<circle cx="400" cy="400" r="10" fill="' + pal.secondary + '" stroke="' + pal.ink + '" stroke-width="1.6"/>');
  out.push('<circle cx="400" cy="400" r="3" fill="' + pal.bg2 + '"/>');

  // Top-right Moon Phase medallion inset
  out.push('<g transform="translate(684,56)">');
  out.push(buildMoonPhaseSvg(ep.moon.elongationDeg, 74, pal.primary, pal.bg2));
  out.push('<text x="37" y="84" text-anchor="middle" fill="' + pal.muted + '" font-family="monospace" font-size="10">' + esc(ep.moon.phaseName + " " + ep.moon.illuminationPct + "%") + '</text>');
  out.push('</g>');

  // Title & footer inscription
  const dateText = formatYearLabel(forgeState.year) + " · M" + String(forgeState.month).padStart(2, "0") + "-D" + String(forgeState.day).padStart(2, "0") + " · " + ep.calendar + " · JD " + ep.jd.toFixed(1);
  out.push('<text x="400" y="34" text-anchor="middle" fill="' + pal.primary + '" font-family="system-ui, sans-serif" font-size="18" font-weight="700" letter-spacing="2">' + esc(forgeState.title) + '</text>');
  out.push('<text x="400" y="54" text-anchor="middle" fill="' + pal.muted + '" font-family="monospace" font-size="11">' + esc(dateText) + '</text>');
  out.push('<text x="400" y="766" text-anchor="middle" fill="' + pal.ink + '" font-family="monospace" font-size="12">' + esc(forgeState.subtitle) + '</text>');
  out.push('<text x="400" y="784" text-anchor="middle" fill="' + pal.muted + '" font-family="monospace" font-size="9.5">LOCAL COMPUTATIONAL SYNTHESIS · 10-BODY KEPLERIAN + LUNAR EPHEMERIS</text>');
  out.push('</svg>');
  return out.join("");
}

function buildPhyllotaxisSvg(pal) {
  lastForgeEphem = null;
  const cx = 400, cy = 400;
  const n = Math.trunc(forgeState.seeds);
  const angleRad = deg2rad(forgeState.divAngle);
  let out = [];
  out.push('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800" width="800" height="800">');
  out.push('<defs><radialGradient id="fgPhy" cx="50%" cy="50%" r="60%"><stop offset="0%" stop-color="' + pal.bg1 + '"/><stop offset="100%" stop-color="' + pal.bg2 + '"/></radialGradient></defs>');
  out.push('<rect width="800" height="800" rx="28" fill="url(#fgPhy)" stroke="' + pal.frame + '" stroke-opacity="0.55" stroke-width="2"/>');

  const halos = Math.trunc(forgeState.halos);
  for (let h = 1; h <= halos; h++) {
    const rr = (330 * h) / Math.max(1, halos);
    out.push('<circle cx="400" cy="400" r="' + rr.toFixed(1) + '" fill="none" stroke="' + pal.primary + '" stroke-opacity="0.28" stroke-width="1.2"/>');
  }
  const cols = [pal.primary, pal.secondary, pal.tertiary];
  for (let i = 1; i <= n; i++) {
    const r = forgeState.radScale * Math.sqrt(i);
    if (r > 334) continue;
    const th = i * angleRad;
    const x = cx + r * Math.cos(th);
    const y = cy + r * Math.sin(th);
    const dotR = forgeState.dotSize * (0.65 + ((i % 7) * 0.1));
    const col = cols[i % 3];
    out.push('<circle cx="' + x.toFixed(2) + '" cy="' + y.toFixed(2) + '" r="' + dotR.toFixed(2) + '" fill="' + col + '" fill-opacity="0.88"/>');
  }
  out.push('<circle cx="400" cy="400" r="342" fill="none" stroke="' + pal.secondary + '" stroke-opacity="0.4" stroke-width="1.5"/>');
  out.push('<text x="400" y="36" text-anchor="middle" fill="' + pal.primary + '" font-family="system-ui, sans-serif" font-size="18" font-weight="700" letter-spacing="2">' + esc(forgeState.title) + '</text>');
  out.push('<text x="400" y="766" text-anchor="middle" fill="' + pal.ink + '" font-family="monospace" font-size="12">' + esc(forgeState.subtitle) + '</text>');
  out.push('<text x="400" y="784" text-anchor="middle" fill="' + pal.muted + '" font-family="monospace" font-size="9.5">LOCAL COMPUTATIONAL SYNTHESIS · N=' + n + ' SEEDS · DIV ' + forgeState.divAngle.toFixed(2) + '°</text>');
  out.push('</svg>');
  return out.join("");
}

function buildAstrolabeSvg(pal) {
  lastForgeEphem = null;
  const cx = 400, cy = 400;
  const sp = Math.max(4, Math.trunc(forgeState.astroSpeed));
  const alm = Math.trunc(forgeState.almucantars);
  const azm = Math.trunc(forgeState.azimuths);
  const ptrs = Math.trunc(forgeState.pointers);
  let out = [];
  out.push('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800" width="800" height="800">');
  out.push('<style>');
  out.push('@keyframes spinCW { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }');
  out.push('@keyframes spinCCW { from { transform: rotate(360deg); } to { transform: rotate(0deg); } }');
  if (forgeState.astroAnim) {
    out.push('.reteCw { transform-origin: 400px 400px; animation: spinCW ' + sp + 's linear infinite; }');
    out.push('.reteCcw { transform-origin: 400px 400px; animation: spinCCW ' + Math.max(4, Math.round(sp * 1.45)) + 's linear infinite; }');
  } else {
    out.push('.reteCw, .reteCcw { transform-origin: 400px 400px; }');
  }
  out.push('</style>');
  out.push('<rect width="800" height="800" rx="28" fill="' + pal.bg2 + '" stroke="' + pal.frame + '" stroke-opacity="0.55" stroke-width="2"/>');
  // Throne crown
  out.push('<circle cx="400" cy="68" r="24" fill="none" stroke="' + pal.primary + '" stroke-width="3"/>');
  out.push('<circle cx="400" cy="68" r="10" fill="' + pal.secondary + '"/>');
  // Mater limb
  out.push('<circle cx="400" cy="400" r="326" fill="' + pal.bg1 + '" fill-opacity="0.55" stroke="' + pal.primary + '" stroke-width="2.5"/>');
  out.push('<circle cx="400" cy="400" r="296" fill="none" stroke="' + pal.primary + '" stroke-opacity="0.65" stroke-width="1.3"/>');
  for (let d = 0; d < 360; d += 5) {
    const a = deg2rad(d);
    const r0 = d % 30 === 0 ? 296 : (d % 15 === 0 ? 308 : 316);
    out.push('<line x1="' + (cx + r0 * Math.cos(a)).toFixed(1) + '" y1="' + (cy + r0 * Math.sin(a)).toFixed(1) + '" x2="' + (cx + 326 * Math.cos(a)).toFixed(1) + '" y2="' + (cy + 326 * Math.sin(a)).toFixed(1) + '" stroke="' + pal.ink + '" stroke-opacity="' + (d % 30 === 0 ? "0.85" : "0.4") + '" stroke-width="' + (d % 30 === 0 ? "1.8" : "1") + '"/>');
  }
  // Tympan almucantars & azimuth rays
  for (let i = 1; i <= alm; i++) {
    const rr = 38 + (i * 230) / alm;
    const offY = (alm - i) * 7.5;
    out.push('<circle cx="400" cy="' + (cy - offY).toFixed(1) + '" r="' + (rr * 0.84).toFixed(1) + '" fill="none" stroke="' + pal.secondary + '" stroke-opacity="0.34" stroke-width="1"/>');
  }
  for (let k = 0; k < azm; k++) {
    const a = deg2rad((360 * k) / azm);
    out.push('<line x1="400" y1="400" x2="' + (cx + 292 * Math.cos(a)).toFixed(1) + '" y2="' + (cy + 292 * Math.sin(a)).toFixed(1) + '" stroke="' + pal.tertiary + '" stroke-opacity="0.28" stroke-width="1"/>');
  }
  // Rotating Rete
  out.push('<g class="reteCw">');
  out.push('<circle cx="400" cy="342" r="144" fill="none" stroke="' + pal.primary + '" stroke-width="2.2"/>');
  out.push('<circle cx="400" cy="400" r="244" fill="none" stroke="' + pal.secondary + '" stroke-dasharray="10 6" stroke-width="1.6"/>');
  for (let p = 0; p < ptrs; p++) {
    const a = deg2rad((360 * p) / ptrs);
    const bx = cx + 190 * Math.cos(a), by = cy + 190 * Math.sin(a);
    const tx = cx + 266 * Math.cos(a + 0.14), ty = cy + 266 * Math.sin(a + 0.14);
    out.push('<line x1="' + bx.toFixed(1) + '" y1="' + by.toFixed(1) + '" x2="' + tx.toFixed(1) + '" y2="' + ty.toFixed(1) + '" stroke="' + pal.primary + '" stroke-width="1.8"/>');
    out.push('<circle cx="' + tx.toFixed(1) + '" cy="' + ty.toFixed(1) + '" r="4.2" fill="' + pal.secondary + '"/>');
  }
  out.push('</g>');
  // Alidade rule
  out.push('<g class="reteCcw">');
  out.push('<line x1="400" y1="92" x2="400" y2="708" stroke="' + pal.ink + '" stroke-width="2.2" stroke-opacity="0.88"/>');
  out.push('<polygon points="400,104 410,126 390,126" fill="' + pal.primary + '"/>');
  out.push('</g>');
  out.push('<circle cx="400" cy="400" r="11" fill="' + pal.primary + '" stroke="' + pal.bg2 + '" stroke-width="2"/>');
  out.push('<text x="400" y="34" text-anchor="middle" fill="' + pal.primary + '" font-family="system-ui, sans-serif" font-size="18" font-weight="700" letter-spacing="2">' + esc(forgeState.title) + '</text>');
  out.push('<text x="400" y="766" text-anchor="middle" fill="' + pal.ink + '" font-family="monospace" font-size="12">' + esc(forgeState.subtitle) + '</text>');
  out.push('<text x="400" y="784" text-anchor="middle" fill="' + pal.muted + '" font-family="monospace" font-size="9.5">LOCAL COMPUTATIONAL SYNTHESIS · CSS KEYFRAME ASTROLABE · ZERO-JS SVG</text>');
  out.push('</svg>');
  return out.join("");
}

function buildGeometrySvg(pal) {
  lastForgeEphem = null;
  const cx = 400, cy = 400;
  const depth = Math.trunc(forgeState.geoDepth);
  const scale = forgeState.geoScale;
  const sw = forgeState.geoStroke;
  let out = [];
  out.push('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800" width="800" height="800">');
  out.push('<defs><radialGradient id="fgGeo" cx="50%" cy="50%" r="60%"><stop offset="0%" stop-color="' + pal.bg1 + '"/><stop offset="100%" stop-color="' + pal.bg2 + '"/></radialGradient></defs>');
  out.push('<rect width="800" height="800" rx="28" fill="url(#fgGeo)" stroke="' + pal.frame + '" stroke-opacity="0.55" stroke-width="2"/>');

  if (forgeState.geoSub === "ziggurat") {
    const levels = depth + 3;
    const baseY = 668;
    const stepH = Math.min(64, (490 / levels) * scale);
    for (let lv = 0; lv < levels; lv++) {
      const w = 600 * scale * Math.pow(0.78, lv);
      const h = stepH * 0.82;
      const x = cx - w / 2;
      const y = baseY - (lv + 1) * stepH;
      const col = lv % 2 === 0 ? pal.primary : pal.secondary;
      out.push('<rect x="' + x.toFixed(1) + '" y="' + y.toFixed(1) + '" width="' + w.toFixed(1) + '" height="' + h.toFixed(1) + '" rx="4" fill="' + pal.tertiary + '" fill-opacity="0.14" stroke="' + col + '" stroke-width="' + sw.toFixed(1) + '"/>');
      const cols = Math.min(14, 2 + Math.pow(2, Math.min(lv, 3)));
      const cw = w / (cols * 1.55);
      for (let c = 0; c < cols; c++) {
        const sx = x + (c + 0.5) * (w / cols) - cw / 2;
        out.push('<rect x="' + sx.toFixed(1) + '" y="' + (y + 6).toFixed(1) + '" width="' + cw.toFixed(1) + '" height="' + Math.max(8, h - 12).toFixed(1) + '" fill="none" stroke="' + pal.tertiary + '" stroke-opacity="0.65" stroke-width="' + (sw * 0.72).toFixed(1) + '"/>');
      }
    }
    const apexY = baseY - levels * stepH - 20;
    out.push('<polygon points="400,' + Math.max(76, apexY - 62).toFixed(1) + ' ' + (400 + 48 * scale).toFixed(1) + ',' + apexY.toFixed(1) + ' ' + (400 - 48 * scale).toFixed(1) + ',' + apexY.toFixed(1) + '" fill="none" stroke="' + pal.primary + '" stroke-width="' + (sw * 1.3).toFixed(1) + '"/>');
    if (forgeState.geoGuides) {
      out.push('<circle cx="400" cy="400" r="' + (320 * Math.min(1.08, scale)).toFixed(1) + '" fill="none" stroke="' + pal.frame + '" stroke-opacity="0.24" stroke-dasharray="6 5" stroke-width="1.2"/>');
    }
  } else {
    // Metatron Fruit of Life with depth-scaled rings
    const pts = [[cx, cy]];
    const ringCount = Math.max(1, Math.min(3, depth - 1));
    const stepR = 110 * scale;
    for (let rIdx = 1; rIdx <= ringCount; rIdx++) {
      const rr = stepR * rIdx * (3 / (ringCount + 1));
      for (let k = 0; k < 6; k++) {
        const a = deg2rad(k * 60 - 90);
        pts.push([cx + rr * Math.cos(a), cy + rr * Math.sin(a)]);
      }
    }
    for (let i = 0; i < pts.length; i++) {
      for (let j = i + 1; j < pts.length; j++) {
        const col = (i + j) % 2 === 0 ? pal.tertiary : pal.secondary;
        out.push('<line x1="' + pts[i][0].toFixed(1) + '" y1="' + pts[i][1].toFixed(1) + '" x2="' + pts[j][0].toFixed(1) + '" y2="' + pts[j][1].toFixed(1) + '" stroke="' + col + '" stroke-opacity="0.34" stroke-width="' + (sw * 0.8).toFixed(1) + '"/>');
      }
    }
    if (forgeState.geoGuides) {
      const cRad = 54 * scale;
      for (const pt of pts) {
        out.push('<circle cx="' + pt[0].toFixed(1) + '" cy="' + pt[1].toFixed(1) + '" r="' + cRad.toFixed(1) + '" fill="none" stroke="' + pal.primary + '" stroke-opacity="0.74" stroke-width="' + sw.toFixed(1) + '"/>');
      }
      out.push('<circle cx="400" cy="400" r="' + (328 * Math.min(1.06, scale)).toFixed(1) + '" fill="none" stroke="' + pal.frame + '" stroke-opacity="0.45" stroke-width="' + (sw * 1.2).toFixed(1) + '"/>');
    }
  }

  out.push('<text x="400" y="36" text-anchor="middle" fill="' + pal.primary + '" font-family="system-ui, sans-serif" font-size="18" font-weight="700" letter-spacing="2">' + esc(forgeState.title) + '</text>');
  out.push('<text x="400" y="766" text-anchor="middle" fill="' + pal.ink + '" font-family="monospace" font-size="12">' + esc(forgeState.subtitle) + '</text>');
  out.push('<text x="400" y="784" text-anchor="middle" fill="' + pal.muted + '" font-family="monospace" font-size="9.5">LOCAL COMPUTATIONAL SYNTHESIS · ' + esc(forgeState.geoSub.toUpperCase()) + ' DEPTH ' + depth + '</text>');
  out.push('</svg>');
  return out.join("");
}

function renderForgeReadout(pal) {
  const box = document.getElementById("forgeReadout");
  if (forgeState.mode === "celestial" && lastForgeEphem) {
    const ep = lastForgeEphem;
    const bodyRows = ep.bodies.map(b =>
      '<tr><td><b>' + esc(b.sym + " " + b.body) + '</b></td>' +
      '<td class="mono">' + esc(b.geoDeg.toFixed(2)) + '°</td>' +
      '<td>' + esc(b.zodiacGlyph + " " + b.zodiac + " " + b.signDeg.toFixed(1) + "°") + '</td>' +
      '<td class="mono">' + esc(b.helioDeg.toFixed(1)) + '°</td></tr>'
    ).join("");
    const aspBadges = ep.aspects.length
      ? ep.aspects.slice(0, 14).map(a =>
          '<span class="badge cyan" style="margin:2px;">' + esc(a.a.slice(0, 3) + " " + a.glyph + " " + a.b.slice(0, 3) + " (" + a.orb.toFixed(1) + "°)") + '</span>'
        ).join("")
      : '<span class="mono" style="font-size:11px;color:var(--muted);">No major aspects within ±' + esc(forgeState.aspectOrb) + '° orb.</span>';
    box.innerHTML =
      '<div class="forge-moon-row">' +
      '<div><span class="badge gold">JD ' + esc(ep.jd.toFixed(2)) + '</span> <span class="badge uv">' + esc(ep.calendar) + ' Calendar</span> ' +
      '<span class="badge ok">Moon: ' + esc(ep.moon.phaseName) + ' (' + esc(ep.moon.illuminationPct) + '% lit)</span></div>' +
      '<svg viewBox="0 0 40 40" width="36" height="36">' + buildMoonPhaseSvg(ep.moon.elongationDeg, 40, pal.primary, pal.bg2) + '</svg>' +
      '</div>' +
      '<div class="scroll-sm"><table><thead><tr><th>Body</th><th>Geocentric</th><th>Zodiac Sign</th><th>Heliocentric</th></tr></thead><tbody>' + bodyRows + '</tbody></table></div>' +
      '<div style="margin-top:10px;"><div class="mono" style="font-size:11px;color:var(--rosegold);margin-bottom:4px;">Active Aspects (' + ep.aspects.length + ' within ±' + esc(forgeState.aspectOrb) + '° orb):</div>' + aspBadges + '</div>';
  } else if (forgeState.mode === "phyllotaxis") {
    box.innerHTML =
      '<div class="mono" style="font-size:12px;color:var(--gold-hi);margin-bottom:6px;">Phyllotaxis Vogel Spiral · r = scale * sqrt(n), theta = n * divAngle</div>' +
      '<div class="mono" style="font-size:11px;color:var(--muted);">Seeds: ' + esc(forgeState.seeds) + ' | Divergence: ' + esc(forgeState.divAngle.toFixed(2)) + '° | Radial Scale: ' + esc(forgeState.radScale) + ' | Halos: ' + esc(forgeState.halos) + '</div>';
  } else if (forgeState.mode === "astrolabe") {
    box.innerHTML =
      '<div class="mono" style="font-size:12px;color:var(--gold-hi);margin-bottom:6px;">CSS-Animated Stereographic Astrolabe (Zero-JS Inside Exported SVG)</div>' +
      '<div class="mono" style="font-size:11px;color:var(--muted);">Animation: ' + (forgeState.astroAnim ? ('ON (' + esc(forgeState.astroSpeed) + 's period)') : 'STATIC') + ' | Almucantars: ' + esc(forgeState.almucantars) + ' | Azimuth Rays: ' + esc(forgeState.azimuths) + ' | Pointers: ' + esc(forgeState.pointers) + '</div>';
  } else {
    box.innerHTML =
      '<div class="mono" style="font-size:12px;color:var(--gold-hi);margin-bottom:6px;">Sacred Geometry Synthesis · ' + esc(forgeState.geoSub.toUpperCase()) + '</div>' +
      '<div class="mono" style="font-size:11px;color:var(--muted);">Depth: ' + esc(forgeState.geoDepth) + ' | Scale: ' + esc(forgeState.geoScale.toFixed(2)) + ' | Stroke: ' + esc(forgeState.geoStroke.toFixed(1)) + 'px | Guides: ' + (forgeState.geoGuides ? 'ON' : 'OFF') + '</div>';
  }
}

function renderForge() {
  const pal = activePalette();
  let svgText = "";
  if (forgeState.mode === "celestial") svgText = buildCelestialSvg(pal);
  else if (forgeState.mode === "phyllotaxis") svgText = buildPhyllotaxisSvg(pal);
  else if (forgeState.mode === "astrolabe") svgText = buildAstrolabeSvg(pal);
  else svgText = buildGeometrySvg(pal);
  lastForgeSvg = svgText;
  document.getElementById("forgePreview").innerHTML = svgText;
  renderForgeReadout(pal);
}

function syncControlsFromForgeState() {
  document.querySelectorAll(".forgeModeBtn").forEach(b => {
    b.classList.toggle("active", b.dataset.mode === forgeState.mode);
  });
  ["celestial", "phyllotaxis", "astrolabe", "geometry"].forEach(m => {
    const el = document.getElementById("ctrl-" + m);
    if (el) el.style.display = (m === forgeState.mode) ? "flex" : "none";
  });
  document.getElementById("forgeTheme").value = forgeState.theme;
  document.getElementById("forgeColorPrimary").value = forgeState.colorPrimary;
  document.getElementById("forgeColorSecondary").value = forgeState.colorSecondary;
  document.getElementById("forgeTitle").value = forgeState.title;
  document.getElementById("forgeSubtitle").value = forgeState.subtitle;

  document.getElementById("forgeEraPreset").value = forgeState.eraPreset;
  document.getElementById("forgeYear").value = forgeState.year;
  document.getElementById("forgeMonth").value = forgeState.month;
  document.getElementById("forgeDay").value = forgeState.day;
  document.getElementById("forgeHour").value = forgeState.hour;
  const doy = dayOfYearFromDate(forgeState.year, forgeState.month, forgeState.day);
  document.getElementById("forgeDayScrub").value = doy;
  document.getElementById("lblDayScrub").textContent = "D" + doy;
  document.getElementById("forgeShowAspects").checked = Boolean(forgeState.showAspects);
  document.getElementById("forgeAspectOrb").value = forgeState.aspectOrb;
  document.getElementById("lblAspectOrb").textContent = Number(forgeState.aspectOrb).toFixed(1) + "°";

  document.getElementById("forgeSeeds").value = forgeState.seeds;
  document.getElementById("lblSeeds").textContent = String(forgeState.seeds);
  document.getElementById("forgeDivAngle").value = forgeState.divAngle;
  document.getElementById("lblDivAngle").textContent = Number(forgeState.divAngle).toFixed(2) + "°";
  document.getElementById("forgeRadScale").value = forgeState.radScale;
  document.getElementById("lblRadScale").textContent = Number(forgeState.radScale).toFixed(1);
  document.getElementById("forgeDotSize").value = forgeState.dotSize;
  document.getElementById("lblDotSize").textContent = Number(forgeState.dotSize).toFixed(2);
  document.getElementById("forgeHalos").value = forgeState.halos;
  document.getElementById("lblHalos").textContent = String(forgeState.halos);

  document.getElementById("forgeAstroAnim").checked = Boolean(forgeState.astroAnim);
  document.getElementById("forgeAstroSpeed").value = forgeState.astroSpeed;
  document.getElementById("lblAstroSpeed").textContent = forgeState.astroSpeed + "s";
  document.getElementById("forgeAlmucantars").value = forgeState.almucantars;
  document.getElementById("lblAlmucantars").textContent = String(forgeState.almucantars);
  document.getElementById("forgeAzimuths").value = forgeState.azimuths;
  document.getElementById("lblAzimuths").textContent = String(forgeState.azimuths);
  document.getElementById("forgePointers").value = forgeState.pointers;
  document.getElementById("lblPointers").textContent = String(forgeState.pointers);

  document.getElementById("forgeGeoSub").value = forgeState.geoSub;
  document.getElementById("forgeGeoDepth").value = forgeState.geoDepth;
  document.getElementById("lblGeoDepth").textContent = String(forgeState.geoDepth);
  document.getElementById("forgeGeoScale").value = forgeState.geoScale;
  document.getElementById("lblGeoScale").textContent = Number(forgeState.geoScale).toFixed(2);
  document.getElementById("forgeGeoStroke").value = forgeState.geoStroke;
  document.getElementById("lblGeoStroke").textContent = Number(forgeState.geoStroke).toFixed(1);
  document.getElementById("forgeGeoGuides").checked = Boolean(forgeState.geoGuides);
}

function applyEraPreset(key) {
  forgeState.eraPreset = key;
  if (key === "today") {
    const now = new Date();
    forgeState.year = now.getUTCFullYear();
    forgeState.month = now.getUTCMonth() + 1;
    forgeState.day = now.getUTCDate();
    forgeState.hour = Number((now.getUTCHours() + now.getUTCMinutes() / 60).toFixed(2));
    forgeState.title = "LIVE UTC SKY · " + now.toISOString().slice(0, 10);
    forgeState.subtitle = "REAL-TIME KEPLERIAN EPHEMERIS · ZKAEDI FORGE";
  } else if (FORGE_PRESETS[key]) {
    const p = FORGE_PRESETS[key];
    forgeState.year = p.year;
    forgeState.month = p.month;
    forgeState.day = p.day;
    forgeState.hour = p.hour;
    forgeState.title = p.title;
    forgeState.subtitle = p.subtitle;
  }
  syncControlsFromForgeState();
  renderForge();
}

function loadGalleryRelicIntoForge(relic) {
  const id = relic.relic_id || "";
  if (id === "celestial_alexandria_331bce") {
    forgeState.mode = "celestial";
    applyEraPreset("alexandria");
  } else if (id === "celestial_antikythera_100bce") {
    forgeState.mode = "celestial";
    applyEraPreset("antikythera");
  } else if (id === "celestial_copernicus_1543ce") {
    forgeState.mode = "celestial";
    applyEraPreset("copernicus");
  } else if (id === "celestial_modern_2026ce") {
    forgeState.mode = "celestial";
    applyEraPreset("modern2026");
  } else if (id === "relic_phyllotaxis_phi") {
    forgeState.mode = "phyllotaxis";
    forgeState.seeds = 260;
    forgeState.divAngle = 137.51;
    forgeState.title = "GOLDEN-RATIO PHYLLOTAXIS MEDALLION";
    forgeState.subtitle = "VOGEL SPIRAL PHI 137.508° · ZKAEDI FORGE";
    syncControlsFromForgeState();
    renderForge();
  } else if (id === "relic_animated_astrolabe") {
    forgeState.mode = "astrolabe";
    forgeState.astroAnim = true;
    forgeState.title = "OBSIDIAN ORBITAL ASTROLABE";
    forgeState.subtitle = "ANIMATED CSS RETE · ZERO-JS CSP SAFE";
    syncControlsFromForgeState();
    renderForge();
  } else if (id === "fractal_sacred_ziggurat") {
    forgeState.mode = "geometry";
    forgeState.geoSub = "ziggurat";
    forgeState.title = "RECURSIVE SIERPINSKI ZIGGURAT";
    forgeState.subtitle = "SACRED ARCHITECTURAL ELEVATION · ZKAEDI FORGE";
    syncControlsFromForgeState();
    renderForge();
  } else {
    forgeState.mode = "geometry";
    forgeState.geoSub = "metatron";
    forgeState.title = "METATRON ROSE-GOLD SACRED LATTICE";
    forgeState.subtitle = "FRUIT OF LIFE CHORD GRAPH · ZKAEDI FORGE";
    syncControlsFromForgeState();
    renderForge();
  }
  document.getElementById("forgeStatus").textContent = "Loaded relic preset: " + (relic.title || id);
  document.getElementById("interactiveForgeCard").scrollIntoView({ behavior: "smooth", block: "start" });
}

function encodeForgeHash() {
  const json = JSON.stringify(forgeState);
  const bytes = new TextEncoder().encode(json);
  let bin = "";
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return "#forge=" + btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function tryRestoreForgeFromHash() {
  const h = window.location.hash || "";
  if (!h.startsWith("#forge=")) return false;
  try {
    let b64 = h.slice(7).replace(/-/g, "+").replace(/_/g, "/");
    while (b64.length % 4) b64 += "=";
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const obj = JSON.parse(new TextDecoder().decode(bytes));
    if (["celestial", "phyllotaxis", "astrolabe", "geometry"].includes(obj.mode)) forgeState.mode = obj.mode;
    if (FORGE_THEMES[obj.theme]) forgeState.theme = obj.theme;
    if (typeof obj.colorPrimary === "string" && /^#[0-9a-fA-F]{6}$/.test(obj.colorPrimary)) forgeState.colorPrimary = obj.colorPrimary;
    if (typeof obj.colorSecondary === "string" && /^#[0-9a-fA-F]{6}$/.test(obj.colorSecondary)) forgeState.colorSecondary = obj.colorSecondary;
    if (typeof obj.title === "string") forgeState.title = obj.title.slice(0, 64);
    if (typeof obj.subtitle === "string") forgeState.subtitle = obj.subtitle.slice(0, 96);
    if (typeof obj.eraPreset === "string") forgeState.eraPreset = obj.eraPreset;
    forgeState.year = Math.trunc(clampNum(obj.year, -3000, 3000, 2026));
    forgeState.month = Math.trunc(clampNum(obj.month, 1, 12, 12));
    forgeState.day = Math.trunc(clampNum(obj.day, 1, 31, 4));
    forgeState.hour = clampNum(obj.hour, 0, 23.75, 12);
    forgeState.showAspects = obj.showAspects !== false;
    forgeState.aspectOrb = clampNum(obj.aspectOrb, 2, 10, 6);
    forgeState.seeds = Math.trunc(clampNum(obj.seeds, 80, 600, 260));
    forgeState.divAngle = clampNum(obj.divAngle, 130, 145, 137.51);
    forgeState.radScale = clampNum(obj.radScale, 8, 18, 13.5);
    forgeState.dotSize = clampNum(obj.dotSize, 1.5, 6.5, 3.25);
    forgeState.halos = Math.trunc(clampNum(obj.halos, 0, 6, 3));
    forgeState.astroAnim = obj.astroAnim !== false;
    forgeState.astroSpeed = Math.trunc(clampNum(obj.astroSpeed, 4, 40, 18));
    forgeState.almucantars = Math.trunc(clampNum(obj.almucantars, 4, 14, 8));
    forgeState.azimuths = Math.trunc(clampNum(obj.azimuths, 8, 36, 18));
    forgeState.pointers = Math.trunc(clampNum(obj.pointers, 4, 16, 10));
    if (obj.geoSub === "metatron" || obj.geoSub === "ziggurat") forgeState.geoSub = obj.geoSub;
    forgeState.geoDepth = Math.trunc(clampNum(obj.geoDepth, 2, 6, 4));
    forgeState.geoScale = clampNum(obj.geoScale, 0.6, 1.3, 1.0);
    forgeState.geoStroke = clampNum(obj.geoStroke, 0.6, 3.0, 1.3);
    forgeState.geoGuides = obj.geoGuides !== false;
    switchTab("antiquarium");
    document.getElementById("forgeStatus").textContent = "Restored exact Forge preset from shareable URL hash.";
    return true;
  } catch (e) {
    document.getElementById("forgeStatus").textContent = "Could not parse #forge URL hash; loaded default epoch.";
    return false;
  }
}

async function computeSha256Hex(text) {
  if (window.crypto && window.crypto.subtle) {
    const dig = await window.crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
    return Array.from(new Uint8Array(dig)).map(b => b.toString(16).padStart(2, "0")).join("");
  }
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return "fnv1a-" + (h >>> 0).toString(16).padStart(8, "0");
}

function exportForgePng4k() {
  if (!lastForgeSvg) return;
  const statusEl = document.getElementById("forgeStatus");
  statusEl.textContent = "Rasterizing 3840x3840 4K PNG...";
  const svg4k = lastForgeSvg
    .replace('width="800"', 'width="3840"')
    .replace('height="800"', 'height="3840"');
  const svgBlob = new Blob([svg4k], { type: "image/svg+xml;charset=utf-8" });
  const svgUrl = URL.createObjectURL(svgBlob);
  const img = new Image();
  img.addEventListener("load", () => {
    try {
      const cvs = document.createElement("canvas");
      cvs.width = 3840;
      cvs.height = 3840;
      const ctx = cvs.getContext("2d");
      ctx.drawImage(img, 0, 0, 3840, 3840);
      URL.revokeObjectURL(svgUrl);
      cvs.toBlob(pngBlob => {
        if (!pngBlob) {
          statusEl.textContent = "4K PNG export failed: canvas toBlob returned null.";
          return;
        }
        downloadBlob("zkaedi_forge_" + forgeState.mode + "_4k.png", pngBlob, "image/png");
        statusEl.textContent = "4K PNG exported (3840x3840, " + Math.round(pngBlob.size / 1024) + " KB)";
      }, "image/png");
    } catch (err) {
      URL.revokeObjectURL(svgUrl);
      statusEl.textContent = "4K PNG export error: " + String(err);
    }
  });
  img.addEventListener("error", () => {
    URL.revokeObjectURL(svgUrl);
    statusEl.textContent = "4K PNG SVG image decode error.";
  });
  img.src = svgUrl;
}

function wireForgeEvents() {
  document.getElementById("btnJumpForge").addEventListener("click", () => {
    switchTab("antiquarium");
    document.getElementById("interactiveForgeCard").scrollIntoView({ behavior: "smooth", block: "start" });
  });

  document.querySelectorAll(".forgeModeBtn").forEach(btn => {
    btn.addEventListener("click", () => {
      forgeState.mode = btn.dataset.mode;
      syncControlsFromForgeState();
      renderForge();
      document.getElementById("forgeStatus").textContent = "Switched Forge mode to " + forgeState.mode;
    });
  });

  document.getElementById("forgeTheme").addEventListener("change", ev => {
    const tKey = ev.target.value;
    if (FORGE_THEMES[tKey]) {
      forgeState.theme = tKey;
      forgeState.colorPrimary = FORGE_THEMES[tKey].primary;
      forgeState.colorSecondary = FORGE_THEMES[tKey].secondary;
      syncControlsFromForgeState();
      renderForge();
    }
  });
  document.getElementById("forgeColorPrimary").addEventListener("input", ev => {
    forgeState.colorPrimary = ev.target.value;
    renderForge();
  });
  document.getElementById("forgeColorSecondary").addEventListener("input", ev => {
    forgeState.colorSecondary = ev.target.value;
    renderForge();
  });
  document.getElementById("forgeTitle").addEventListener("input", ev => {
    forgeState.title = ev.target.value;
    renderForge();
  });
  document.getElementById("forgeSubtitle").addEventListener("input", ev => {
    forgeState.subtitle = ev.target.value;
    renderForge();
  });

  document.getElementById("forgeEraPreset").addEventListener("change", ev => {
    applyEraPreset(ev.target.value);
  });

  const syncDateInputs = () => {
    forgeState.year = Math.trunc(clampNum(document.getElementById("forgeYear").value, -3000, 3000, 2026));
    forgeState.month = Math.trunc(clampNum(document.getElementById("forgeMonth").value, 1, 12, 12));
    forgeState.day = Math.trunc(clampNum(document.getElementById("forgeDay").value, 1, 31, 4));
    forgeState.hour = clampNum(document.getElementById("forgeHour").value, 0, 23.75, 12);
    const doy = dayOfYearFromDate(forgeState.year, forgeState.month, forgeState.day);
    document.getElementById("forgeDayScrub").value = doy;
    document.getElementById("lblDayScrub").textContent = "D" + doy;
    renderForge();
  };
  ["forgeYear", "forgeMonth", "forgeDay", "forgeHour"].forEach(id => {
    document.getElementById(id).addEventListener("input", syncDateInputs);
  });
  document.getElementById("forgeDayScrub").addEventListener("input", ev => {
    const doy = Math.trunc(clampNum(ev.target.value, 1, 366, 1));
    const md = monthDayFromDoy(forgeState.year, doy);
    forgeState.month = md.month;
    forgeState.day = md.day;
    document.getElementById("forgeMonth").value = md.month;
    document.getElementById("forgeDay").value = md.day;
    document.getElementById("lblDayScrub").textContent = "D" + doy;
    renderForge();
  });
  document.getElementById("forgeShowAspects").addEventListener("change", ev => {
    forgeState.showAspects = ev.target.checked;
    renderForge();
  });
  document.getElementById("forgeAspectOrb").addEventListener("input", ev => {
    forgeState.aspectOrb = clampNum(ev.target.value, 2, 10, 6);
    document.getElementById("lblAspectOrb").textContent = forgeState.aspectOrb.toFixed(1) + "°";
    renderForge();
  });

  document.getElementById("forgeSeeds").addEventListener("input", ev => {
    forgeState.seeds = Math.trunc(clampNum(ev.target.value, 80, 600, 260));
    document.getElementById("lblSeeds").textContent = String(forgeState.seeds);
    renderForge();
  });
  document.getElementById("forgeDivAngle").addEventListener("input", ev => {
    forgeState.divAngle = clampNum(ev.target.value, 130, 145, 137.51);
    document.getElementById("lblDivAngle").textContent = forgeState.divAngle.toFixed(2) + "°";
    renderForge();
  });
  document.getElementById("btnResetPhi").addEventListener("click", () => {
    forgeState.divAngle = 137.51;
    syncControlsFromForgeState();
    renderForge();
  });
  document.getElementById("forgeRadScale").addEventListener("input", ev => {
    forgeState.radScale = clampNum(ev.target.value, 8, 18, 13.5);
    document.getElementById("lblRadScale").textContent = forgeState.radScale.toFixed(1);
    renderForge();
  });
  document.getElementById("forgeDotSize").addEventListener("input", ev => {
    forgeState.dotSize = clampNum(ev.target.value, 1.5, 6.5, 3.25);
    document.getElementById("lblDotSize").textContent = forgeState.dotSize.toFixed(2);
    renderForge();
  });
  document.getElementById("forgeHalos").addEventListener("input", ev => {
    forgeState.halos = Math.trunc(clampNum(ev.target.value, 0, 6, 3));
    document.getElementById("lblHalos").textContent = String(forgeState.halos);
    renderForge();
  });

  document.getElementById("forgeAstroAnim").addEventListener("change", ev => {
    forgeState.astroAnim = ev.target.checked;
    renderForge();
  });
  document.getElementById("forgeAstroSpeed").addEventListener("input", ev => {
    forgeState.astroSpeed = Math.trunc(clampNum(ev.target.value, 4, 40, 18));
    document.getElementById("lblAstroSpeed").textContent = forgeState.astroSpeed + "s";
    renderForge();
  });
  document.getElementById("forgeAlmucantars").addEventListener("input", ev => {
    forgeState.almucantars = Math.trunc(clampNum(ev.target.value, 4, 14, 8));
    document.getElementById("lblAlmucantars").textContent = String(forgeState.almucantars);
    renderForge();
  });
  document.getElementById("forgeAzimuths").addEventListener("input", ev => {
    forgeState.azimuths = Math.trunc(clampNum(ev.target.value, 8, 36, 18));
    document.getElementById("lblAzimuths").textContent = String(forgeState.azimuths);
    renderForge();
  });
  document.getElementById("forgePointers").addEventListener("input", ev => {
    forgeState.pointers = Math.trunc(clampNum(ev.target.value, 4, 16, 10));
    document.getElementById("lblPointers").textContent = String(forgeState.pointers);
    renderForge();
  });

  document.getElementById("forgeGeoSub").addEventListener("change", ev => {
    forgeState.geoSub = ev.target.value;
    renderForge();
  });
  document.getElementById("forgeGeoDepth").addEventListener("input", ev => {
    forgeState.geoDepth = Math.trunc(clampNum(ev.target.value, 2, 6, 4));
    document.getElementById("lblGeoDepth").textContent = String(forgeState.geoDepth);
    renderForge();
  });
  document.getElementById("forgeGeoScale").addEventListener("input", ev => {
    forgeState.geoScale = clampNum(ev.target.value, 0.6, 1.3, 1.0);
    document.getElementById("lblGeoScale").textContent = forgeState.geoScale.toFixed(2);
    renderForge();
  });
  document.getElementById("forgeGeoStroke").addEventListener("input", ev => {
    forgeState.geoStroke = clampNum(ev.target.value, 0.6, 3.0, 1.3);
    document.getElementById("lblGeoStroke").textContent = forgeState.geoStroke.toFixed(1);
    renderForge();
  });
  document.getElementById("forgeGeoGuides").addEventListener("change", ev => {
    forgeState.geoGuides = ev.target.checked;
    renderForge();
  });

  document.getElementById("btnForgeSvg").addEventListener("click", () => {
    downloadBlob("zkaedi_forge_" + forgeState.mode + ".svg", lastForgeSvg, "image/svg+xml");
    document.getElementById("forgeStatus").textContent = "Downloaded vector SVG: zkaedi_forge_" + forgeState.mode + ".svg";
  });
  document.getElementById("btnForgePng4k").addEventListener("click", exportForgePng4k);
  document.getElementById("btnForgeShare").addEventListener("click", async () => {
    const hash = encodeForgeHash();
    try { history.replaceState(null, "", hash); } catch (e) { window.location.hash = hash; }
    let copied = false;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      try {
        await navigator.clipboard.writeText(window.location.href);
        copied = true;
      } catch (e) { copied = false; }
    }
    document.getElementById("forgeStatus").textContent =
      (copied ? "Copied shareable URL to clipboard! Hash updated: " : "Shareable URL hash updated: ") + hash.slice(0, 42) + "...";
  });
  document.getElementById("btnForgeRecipe").addEventListener("click", async () => {
    const payload = {
      schema: "zkaedi.antiquarium.forge_recipe.v1",
      provenance: "LOCAL_COMPUTATIONAL_SYNTHESIS",
      historical_authenticity_claim: false,
      generated_at: new Date().toISOString(),
      state: forgeState,
      ephemeris: lastForgeEphem
    };
    const digest = await computeSha256Hex(JSON.stringify(payload));
    payload.recipe_sha256 = digest;
    downloadBlob("zkaedi_forge_recipe_" + forgeState.mode + ".json", JSON.stringify(payload, null, 2), "application/json");
    document.getElementById("forgeStatus").textContent = "Downloaded JSON Recipe (SHA-256: " + digest.slice(0, 16) + "...)";
  });
}

function renderStudio() {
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
    '<div class="relic-actions">' +
    '<button class="loadForgeBtn btn-cyan" data-idx="' + idx + '">Load into Forge</button>' +
    '<button class="expRelicBtn btn-gold" data-idx="' + idx + '">Export SVG File</button>' +
    '</div>' +
    '</div>'
  ).join("");

  document.querySelectorAll(".expRelicBtn").forEach(btn => {
    btn.addEventListener("click", () => {
      const r = STUDIO.synthesized_relics[Number(btn.dataset.idx)];
      downloadBlob(r.relic_id + ".svg", r.svg, "image/svg+xml");
    });
  });

  document.querySelectorAll(".loadForgeBtn").forEach(btn => {
    btn.addEventListener("click", () => {
      const r = STUDIO.synthesized_relics[Number(btn.dataset.idx)];
      loadGalleryRelicIntoForge(r);
    });
  });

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

  document.getElementById("sentinelCryptoPre").textContent = JSON.stringify({
    crypto_audit: STUDIO.sentinel.pantographia_crypto_audit,
    schema_drift: STUDIO.sentinel.api_schema_drift
  }, null, 2);

  const skuSel = document.getElementById("skuSelect");
  skuSel.innerHTML = STUDIO.catalog.map(p =>
    '<option value="' + esc(p.sku) + '">' + esc(p.product) + ' [' + esc(p.tier) + '] - $' + esc(p.price_usd) + '</option>'
  ).join("");

  document.getElementById("unitEconPre").textContent = JSON.stringify({
    workflow_tests: STUDIO.workflow_tests,
    unit_economics: STUDIO.unit_economics
  }, null, 2);
}

document.querySelectorAll(".tabBtn").forEach(btn => {
  btn.addEventListener("click", () => {
    switchTab(btn.dataset.tab);
  });
});

document.getElementById("btnExportCatalog").addEventListener("click", () => {
  downloadBlob("antiquarium_catalog.json", JSON.stringify(STUDIO.catalog, null, 2), "application/json");
});

document.getElementById("btnSandboxCheckout").addEventListener("click", async () => {
  const skuVal = document.getElementById("skuSelect").value;
  const buyer = document.getElementById("buyerEmail").value || "sandbox@local";
  const prod = STUDIO.catalog.find(x => x.sku === skuVal) || STUDIO.catalog[0];
  let sigHex = "webcrypto-fallback";
  const payload = {
    mode: "SANDBOX_MODE_NO_PAYMENT",
    sku: prod.sku,
    tier: prod.tier,
    price_usd: prod.price_usd,
    buyer_ref: buyer,
    issued_at: new Date().toISOString(),
    deliverables: prod.deliverables
  };
  if (crypto && crypto.subtle) {
    const dig = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(JSON.stringify(payload)));
    sigHex = Array.from(new Uint8Array(dig)).map(b => b.toString(16).padStart(2, "0")).join("");
  }
  lastSandboxEntitlement = { entitlement: payload, preview_sha256: sigHex };
  document.getElementById("checkoutStatus").textContent = "SANDBOX ENTITLEMENT ISSUED: " + prod.sku + " [" + prod.tier + "]";
  document.getElementById("checkoutReceiptPre").textContent = JSON.stringify(lastSandboxEntitlement, null, 2);
});

document.getElementById("btnDownloadEntitled").addEventListener("click", () => {
  if (!lastSandboxEntitlement) {
    document.getElementById("checkoutStatus").textContent = "BLOCKED: Run Sandbox Checkout first to obtain an entitlement receipt.";
    return;
  }
  downloadBlob("antiquarium_entitled_bundle.json", JSON.stringify({
    receipt: lastSandboxEntitlement,
    license_provenance: STUDIO.synthesized_relics.map(r => ({ id: r.relic_id, license: r.license, provenance: r.provenance }))
  }, null, 2), "application/json");
});

// WebGL2 Divinity Aurora + Interactive API Planets
const glCvs = document.getElementById("divinityGl");
let gl = glCvs ? (glCvs.getContext("webgl2") || glCvs.getContext("webgl")) : null;
let glProg = null, glT = null, glR = null, glLost = false, simGlLoss = false;
function initDivinityGL() {
  if (!glCvs) return false;
  gl = gl || glCvs.getContext("webgl2") || glCvs.getContext("webgl");
  if (!gl) return false;
  const vs = "attribute vec2 p; void main(){ gl_Position=vec4(p,0.0,1.0); }";
  const fs = "precision mediump float; uniform float u_t; uniform vec2 u_r; void main(){ vec2 uv=gl_FragCoord.xy/max(u_r,vec2(1.0)); float a=0.5+0.5*sin(uv.x*6.0+u_t*0.5+sin(uv.y*5.0-u_t*0.4)); vec3 obs=mix(vec3(0.02,0.02,0.05), vec3(0.11,0.04,0.18), uv.y); vec3 gold=vec3(0.91,0.66,0.48)*exp(-abs(uv.y-0.25)*6.0)*0.32; vec3 cyanUv=mix(vec3(0.13,0.82,0.93), vec3(0.58,0.20,0.92), a)*exp(-abs(uv.y-(0.58+0.1*sin(uv.x*3.5+u_t*0.3)))*4.5)*0.48; gl_FragColor=vec4(obs+gold+cyanUv,1.0); }";
  function comp(t, s) { const sh = gl.createShader(t); gl.shaderSource(sh, s); gl.compileShader(sh); return sh; }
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
}
if (glCvs) {
  glCvs.addEventListener("webglcontextlost", ev => { ev.preventDefault(); glLost = true; glProg = null; });
  glCvs.addEventListener("webglcontextrestored", () => { glLost = false; simGlLoss = false; initDivinityGL(); });
  initDivinityGL();
}

const pCvs = document.getElementById("planetsCanvas");
const pCtx = pCvs.getContext("2d");
const pTip = document.getElementById("planetTip");
let pAngle = 0, pPaused = false, pZoom = 1.0, lastTs = performance.now(), fAcc = 0, fCnt = 0, lastPerf = performance.now();
const planetPts = [];
const svcs = STUDIO.services.length ? STUDIO.services : [{ service_id: "antiquarium", provider: "ZKAEDI" }];

function drawPlanets(ts) {
  const now = ts || performance.now();
  const dt = Math.max(0.5, now - lastTs);
  lastTs = now;
  fAcc += 1000.0 / dt; fCnt += 1;
  if (now - lastPerf >= 500 && fCnt > 0) {
    const fps = (fAcc / fCnt).toFixed(1);
    const ms = (1000.0 / Math.max(1, fAcc / fCnt)).toFixed(1);
    const mode = (gl && glProg && !glLost && !simGlLoss) ? "WebGL2" : "Canvas2D-Fallback";
    document.getElementById("glTelemetry").textContent = mode + " · " + fps + " FPS (" + ms + "ms)";
    fAcc = 0; fCnt = 0; lastPerf = now;
  }

  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const cssW = pCvs.clientWidth || 1100, cssH = pCvs.clientHeight || 420;
  if (pCvs.width !== Math.round(cssW * dpr) || pCvs.height !== Math.round(cssH * dpr)) {
    pCvs.width = Math.round(cssW * dpr); pCvs.height = Math.round(cssH * dpr);
  }
  pCtx.setTransform(dpr, 0, 0, dpr, 0, 0);

  if (gl && glProg && glCvs && !glLost && !simGlLoss) {
    if (glCvs.width !== pCvs.width || glCvs.height !== pCvs.height) { glCvs.width = pCvs.width; glCvs.height = pCvs.height; }
    gl.viewport(0, 0, glCvs.width, glCvs.height);
    gl.useProgram(glProg);
    gl.uniform1f(glT, pAngle * 2.5);
    gl.uniform2f(glR, glCvs.width, glCvs.height);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    pCtx.clearRect(0, 0, cssW, cssH);
  } else {
    const g = pCtx.createLinearGradient(0, 0, 0, cssH);
    g.addColorStop(0, "#05060b"); g.addColorStop(0.55, "#1d0f2f"); g.addColorStop(1, "#120c14");
    pCtx.fillStyle = g; pCtx.fillRect(0, 0, cssW, cssH);
  }

  if (!pPaused) pAngle += 0.008;
  const cx = cssW / 2, cy = cssH / 2;
  for (let r = 64; r <= 220; r += 52) {
    pCtx.beginPath(); pCtx.arc(cx, cy, r * pZoom, 0, Math.PI * 2);
    pCtx.strokeStyle = "rgba(232,168,124,0.22)"; pCtx.lineWidth = 1; pCtx.stroke();
  }
  pCtx.beginPath(); pCtx.arc(cx, cy, 13 * pZoom, 0, Math.PI * 2);
  pCtx.fillStyle = "#f5c79e"; pCtx.fill();

  planetPts.length = 0;
  const colors = ["#e8a87c", "#22d3ee", "#c084fc", "#fbbf24"];
  for (let i = 0; i < Math.min(svcs.length, 32); i++) {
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
    planetPts.push({ x: px, y: py, r, svc: s });
  }
  requestAnimationFrame(drawPlanets);
}

pCvs.addEventListener("mousemove", ev => {
  const rect = pCvs.getBoundingClientRect();
  const sx = ev.clientX - rect.left, sy = ev.clientY - rect.top;
  let best = null, bestD = 9999;
  for (const p of planetPts) {
    const d = Math.hypot(p.x - sx, p.y - sy);
    if (d < bestD && d < 22) { bestD = d; best = p; }
  }
  if (best) {
    pTip.style.display = "block"; pTip.style.left = (sx + 10) + "px"; pTip.style.top = Math.max(8, sy - 24) + "px";
    pTip.textContent = (best.svc.service_id || best.svc.name || "service");
  } else { pTip.style.display = "none"; }
});
pCvs.addEventListener("click", ev => {
  const rect = pCvs.getBoundingClientRect();
  const sx = ev.clientX - rect.left, sy = ev.clientY - rect.top;
  let best = null, bestD = 9999;
  for (const p of planetPts) {
    const d = Math.hypot(p.x - sx, p.y - sy);
    if (d < bestD && d < 24) { bestD = d; best = p; }
  }
  if (best) document.getElementById("planetInspector").textContent = JSON.stringify(best.svc);
});
document.getElementById("btnPlanetsPause").addEventListener("click", () => { pPaused = !pPaused; document.getElementById("btnPlanetsPause").textContent = pPaused ? "Resume Orbit" : "Pause Orbit"; });
document.getElementById("btnPlanetsZoomIn").addEventListener("click", () => { pZoom = Math.min(2.0, pZoom + 0.15); });
document.getElementById("btnPlanetsZoomOut").addEventListener("click", () => { pZoom = Math.max(0.6, pZoom - 0.15); });
document.getElementById("btnSimGlLoss").addEventListener("click", () => {
  simGlLoss = !simGlLoss;
  document.getElementById("btnSimGlLoss").textContent = simGlLoss ? "Restore WebGL2" : "Test GL Loss";
  document.getElementById("planetStatus").textContent = simGlLoss ? "Simulated GL Loss -> Canvas2D Fallback Active" : "Active WebGL2 Aurora Horizon";
});

renderStudio();
wireForgeEvents();
tryRestoreForgeFromHash();
syncControlsFromForgeState();
renderForge();
drawPlanets();
</script>
</body>
</html>
"""


def render_aurora_divinity_html(bundle: Dict[str, Any]) -> str:
    relics = bundle["relic_forge"]
    chry = bundle["chrysopoeia"]
    sent = bundle["release_sentinel"]
    comm = bundle["commerce"]
    panto_univ = bundle["pantographia_universe"]
    ledger_tail = bundle["ledger_tail"]
    endpoint_count = int(panto_univ.get("total_endpoints", 2049))

    embedded = {
        "meta": {
            "title": "ZKAEDI ANTIQUARIUM GENESIS — AURORA DIVINITY STUDIO",
            "version": "1.1.0",
            "ed25519_pubkey_fingerprint": bundle.get("ed25519_pubkey_fingerprint", ""),
            "pantographia_services": panto_univ.get("total_services", 0),
            "pantographia_endpoints": endpoint_count,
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

    return (
        _HTML_TEMPLATE
        .replace("__DATA_JSON__", data_json)
        .replace("__SVG_AURELIA__", svg_aurelia)
        .replace("__SVG_CHRYSANTHE__", svg_chrysanthe)
        .replace("__SVG_THEMIS__", svg_themis)
        .replace("__ENDPOINT_COUNT__", f"{endpoint_count:,}")
    )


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
        "zcc_ef7_compliant": (len(scripts) == 1 and len(inlines) == 0 and len(external_refs) == 0 and csp_present),
    }
