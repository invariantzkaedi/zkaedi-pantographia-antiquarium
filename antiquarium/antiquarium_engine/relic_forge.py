"""Product 1: ANTIQUARIUM — Relic Forge.

Combines CC0 Public Domain museum API ingestion (Art Institute of Chicago &
The Metropolitan Museum of Art) with deterministic locally computed mathematical
relics, CSS-animated SVGs, Keplerian historical celestial maps, and fractal
architecture blueprints with strict license provenance.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

PANTOGRAPHIA_ROOT = Path(__file__).resolve().parent.parent.parent / "pantographia"
if str(PANTOGRAPHIA_ROOT) not in sys.path:
    sys.path.insert(0, str(PANTOGRAPHIA_ROOT))

from pantographia_engine.foundation import (  # noqa: E402
    BudgetGovernor,
    EvidenceLedger,
    SafeHttpClient,
    canonical_json,
    sha256_canonical,
    utc_now_iso,
)


# ---------------------------------------------------------------------------
# 1. Astronomical / Keplerian Computation for Historical Celestial Maps
# ---------------------------------------------------------------------------

def julian_day(year: int, month: int, day: int, hour: float = 12.0) -> float:
    """Proleptic Gregorian/Julian calendar date to Julian Day."""
    y = year
    m = month
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    # Switchover before 1582-10-15 uses Julian calendar
    if (year, month, day) < (1582, 10, 15):
        b = 0
    else:
        b = 2 - a + (a // 4)
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + day + (hour / 24.0) + b - 1524.5


def compute_planetary_longitudes(jd: float) -> List[Dict[str, Any]]:
    """Compute simplified JPL J2000 Keplerian heliocentric & geocentric ecliptic longitudes."""
    T = (jd - 2451545.0) / 36525.0
    # J2000 elements: (a, e, I_deg, L_deg, long_peri_deg, long_node_deg, rates per Julian century)
    planets = [
        ("Mercury", "#22d3ee", 0.38709927, 0.20563593, 252.25032, 77.45779, 149472.67411, 0.16047),
        ("Venus", "#f5c79e", 0.72333566, 0.00677672, 181.97909, 131.60246, 58517.81539, 0.00268),
        ("Earth", "#60a5fa", 1.00000261, 0.01671123, 100.46457, 102.93768, 35999.37245, 0.32327),
        ("Mars", "#fb7185", 1.52371034, 0.09339410, -4.55343, -23.94363, 19140.30268, 0.44441),
        ("Jupiter", "#fbbf24", 5.20288700, 0.04838624, 34.39644, 14.72848, 3034.74612, 0.21252),
        ("Saturn", "#c084fc", 9.53667594, 0.05386179, 49.95424, 92.59888, 1222.49362, -0.41897),
    ]
    helio: Dict[str, Tuple[float, float]] = {}
    out: List[Dict[str, Any]] = []
    for name, color, a, e, l0, w0, lrate, wrate in planets:
        L = (l0 + lrate * T) % 360.0
        w = (w0 + wrate * T) % 360.0
        M = math.radians((L - w) % 360.0)
        # Solve Kepler's equation E - e sin(E) = M via 6 Newton steps
        E = M + e * math.sin(M)
        for _ in range(6):
            E = E - (E - e * math.sin(E) - M) / (1.0 - e * math.cos(E))
        xv = a * (math.cos(E) - e)
        yv = a * math.sqrt(max(0.0, 1.0 - e * e)) * math.sin(E)
        v = math.atan2(yv, xv)
        r = math.hypot(xv, yv)
        lon_helio = (v + math.radians(w)) % (2.0 * math.pi)
        xh = r * math.cos(lon_helio)
        yh = r * math.sin(lon_helio)
        helio[name] = (xh, yh)
        out.append({"planet": name, "color": color, "xh": xh, "yh": yh, "helio_deg": round(math.degrees(lon_helio) % 360.0, 3)})

    ex, ey = helio["Earth"]
    zodiac = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
    final_rows: List[Dict[str, Any]] = []
    for row in out:
        if row["planet"] == "Earth":
            # Sun geocentric longitude
            gx, gy = -ex, -ey
            label = "Sol (Geocentric)"
        else:
            gx, gy = row["xh"] - ex, row["yh"] - ey
            label = row["planet"]
        geo_deg = round(math.degrees(math.atan2(gy, gx)) % 360.0, 2)
        sign = zodiac[int(geo_deg // 30) % 12]
        final_rows.append({
            "body": label,
            "color": row["color"],
            "geocentric_lon_deg": geo_deg,
            "heliocentric_lon_deg": row["helio_deg"],
            "zodiac_sign": sign,
        })
    return final_rows


# ---------------------------------------------------------------------------
# 2. Pure-SVG Local Computational Relics (Zero <script>, Offline CSP-Safe)
# ---------------------------------------------------------------------------

def _svg_phyllotaxis_medallion() -> str:
    dots: List[str] = []
    phi = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(1, 234):
        r = 11.2 * math.sqrt(i)
        th = i * phi
        x = 220.0 + r * math.cos(th)
        y = 220.0 + r * math.sin(th)
        rad = 1.6 + (i % 7) * 0.48
        col = "#e8a87c" if i % 3 == 0 else ("#22d3ee" if i % 3 == 1 else "#c084fc")
        dots.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{rad:.2f}" fill="{col}" fill-opacity="0.86"/>')
    rings = "".join(
        f'<circle cx="220" cy="220" r="{rr}" fill="none" stroke="#e8a87c" stroke-opacity="0.28" stroke-width="0.9"/>'
        for rr in (55, 110, 165, 200)
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 440" width="440" height="440">'
        '<defs><radialGradient id="gPhy" cx="50%" cy="50%" r="55%">'
        '<stop offset="0%" stop-color="#1e1033"/><stop offset="65%" stop-color="#090c18"/><stop offset="100%" stop-color="#04050a"/>'
        '</radialGradient></defs>'
        '<rect width="440" height="440" rx="18" fill="url(#gPhy)"/>'
        f'{rings}{"".join(dots)}'
        '<text x="220" y="422" text-anchor="middle" fill="#f5c79e" font-family="monospace" font-size="11">'
        'ZKAEDI ANTIQUARIUM · PHYLLOTAXIS PHI RELIC · SYNTHETIC'
        '</text></svg>'
    )


def _svg_metatron_lattice() -> str:
    pts: List[Tuple[float, float]] = [(220.0, 220.0)]
    for ring_r in (72.0, 144.0):
        for k in range(6):
            a = math.radians(k * 60.0 - 90.0)
            pts.append((220.0 + ring_r * math.cos(a), 220.0 + ring_r * math.sin(a)))
    lines: List[str] = []
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[j]
            col = "#c084fc" if (i + j) % 2 == 0 else "#22d3ee"
            lines.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-opacity="0.34" stroke-width="1"/>')
    circles = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="36" fill="none" stroke="#e8a87c" stroke-opacity="0.72" stroke-width="1.2"/>'
        for x, y in pts
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 440" width="440" height="440">'
        '<rect width="440" height="440" rx="18" fill="#05060b"/>'
        '<circle cx="220" cy="220" r="192" fill="none" stroke="#e8a87c" stroke-opacity="0.4" stroke-width="1.5"/>'
        f'{"".join(lines)}{circles}'
        '<text x="220" y="424" text-anchor="middle" fill="#f5c79e" font-family="monospace" font-size="11">'
        'ZKAEDI ANTIQUARIUM · METATRON SACRED LATTICE · SYNTHETIC'
        '</text></svg>'
    )


def _svg_animated_astrolabe() -> str:
    ticks = "".join(
        f'<line x1="{220 + 168 * math.cos(math.radians(d)):.1f}" y1="{220 + 168 * math.sin(math.radians(d)):.1f}" '
        f'x2="{220 + 180 * math.cos(math.radians(d)):.1f}" y2="{220 + 180 * math.sin(math.radians(d)):.1f}" '
        f'stroke="#f5c79e" stroke-width="{2 if d % 30 == 0 else 1}" stroke-opacity="0.78"/>'
        for d in range(0, 360, 10)
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 440" width="440" height="440">'
        '<style>'
        '@keyframes spinCW { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }'
        '@keyframes spinCCW { from { transform: rotate(360deg); } to { transform: rotate(0deg); } }'
        '.cw { transform-origin: 220px 220px; animation: spinCW 28s linear infinite; }'
        '.ccw { transform-origin: 220px 220px; animation: spinCCW 19s linear infinite; }'
        '</style>'
        '<rect width="440" height="440" rx="18" fill="#060711"/>'
        '<circle cx="220" cy="220" r="184" fill="none" stroke="#e8a87c" stroke-width="2"/>'
        f'{ticks}'
        '<g class="cw">'
        '<circle cx="220" cy="220" r="142" fill="none" stroke="#22d3ee" stroke-width="1.4" stroke-dasharray="10 6"/>'
        '<polygon points="220,78 342,290 98,290" fill="none" stroke="#e8a87c" stroke-width="1.3"/>'
        '</g>'
        '<g class="ccw">'
        '<circle cx="220" cy="182" r="76" fill="none" stroke="#c084fc" stroke-width="1.4"/>'
        '<line x1="220" y1="62" x2="220" y2="378" stroke="#f5c79e" stroke-width="1.5"/>'
        '<circle cx="220" cy="100" r="6" fill="#22d3ee"/>'
        '</g>'
        '<circle cx="220" cy="220" r="8" fill="#fbbf24"/>'
        '<text x="220" y="424" text-anchor="middle" fill="#22d3ee" font-family="monospace" font-size="11">'
        'ANIMATED CSS ASTROLABE · ZERO-JS CSP SAFE'
        '</text></svg>'
    )


def _svg_celestial_map(epoch_title: str, year: int, month: int, day: int) -> Tuple[str, List[Dict[str, Any]]]:
    jd = julian_day(year, month, day, 12.0)
    ephem = compute_planetary_longitudes(jd)
    radii = [48, 72, 98, 124, 152, 178]
    planets_svg: List[str] = []
    for idx, row in enumerate(ephem):
        rr = radii[idx % len(radii)]
        rad = math.radians(row["geocentric_lon_deg"])
        px = 220.0 + rr * math.cos(rad)
        py = 220.0 + rr * math.sin(rad)
        planets_svg.append(
            f'<circle cx="220" cy="220" r="{rr}" fill="none" stroke="rgba(232,168,124,0.22)" stroke-width="1"/>'
            f'<line x1="220" y1="220" x2="{px:.1f}" y2="{py:.1f}" stroke="{row["color"]}" stroke-opacity="0.35" stroke-width="1"/>'
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5.5" fill="{row["color"]}"/>'
            f'<text x="{px + 8:.1f}" y="{py + 3:.1f}" fill="{row["color"]}" font-family="monospace" font-size="9">{row["body"][:3]} {row["geocentric_lon_deg"]:.0f}°</text>'
        )
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 440" width="440" height="440">'
        '<rect width="440" height="440" rx="18" fill="#050711"/>'
        '<circle cx="220" cy="220" r="192" fill="none" stroke="#c084fc" stroke-opacity="0.5" stroke-width="1.4"/>'
        f'{"".join(planets_svg)}'
        '<circle cx="220" cy="220" r="6" fill="#e8a87c"/>'
        f'<text x="220" y="24" text-anchor="middle" fill="#f5c79e" font-family="monospace" font-size="11">{epoch_title} (JD {jd:.1f})</text>'
        '<text x="220" y="426" text-anchor="middle" fill="#94a3b8" font-family="monospace" font-size="10">KEPLERIAN J2000 COMPUTATION · SYNTHETIC SKY MAP</text>'
        '</svg>'
    )
    return svg, ephem


def _svg_fractal_ziggurat() -> str:
    rects: List[str] = []
    # Recursive Golden Sierpinski-Ziggurat terraces
    for level in range(7):
        w = 340.0 * (0.76 ** level)
        h = 34.0 * (0.90 ** level)
        x = 220.0 - w / 2.0
        y = 358.0 - level * 42.0
        col = "#e8a87c" if level % 2 == 0 else "#22d3ee"
        rects.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3" fill="rgba(147,51,234,0.16)" stroke="{col}" stroke-width="1.3"/>')
        sub_n = min(12, 2 ** min(level, 3) + 2)
        sw = w / (sub_n * 1.6)
        for s in range(sub_n):
            sx = x + (s + 0.5) * (w / sub_n) - sw / 2.0
            rects.append(f'<rect x="{sx:.1f}" y="{y + 5:.1f}" width="{sw:.1f}" height="{max(6.0, h - 10):.1f}" fill="none" stroke="#c084fc" stroke-opacity="0.65" stroke-width="0.9"/>')
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 440" width="440" height="440">'
        '<rect width="440" height="440" rx="18" fill="#06070d"/>'
        f'{"".join(rects)}'
        '<polygon points="220,38 252,78 188,78" fill="none" stroke="#fbbf24" stroke-width="1.6"/>'
        '<text x="220" y="422" text-anchor="middle" fill="#f5c79e" font-family="monospace" font-size="11">'
        'FRACTAL ZIGGURAT ARCHITECTURAL ELEVATION · SYNTHETIC'
        '</text></svg>'
    )


class RelicForgeEngine:
    """Ingests CC0 museum open-access artifacts and synthesizes commercial-ready SVG relic packs."""

    def __init__(self, antiquarium_root: Path, policy, budget: BudgetGovernor, ledger: EvidenceLedger) -> None:
        self.root = antiquarium_root
        self.cache_dir = antiquarium_root / "cache" / "museum"
        self.export_dir = antiquarium_root / "exports" / "relic_packs"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.export_dir.mkdir(parents=True, exist_ok=True)
        self.policy = policy
        self.budget = budget
        self.ledger = ledger
        self.client = SafeHttpClient(policy, budget, ledger, timeout=10.0, max_retries=1)

    def _fetch_artic_cc0(self) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        url = (
            "https://api.artic.edu/api/v1/artworks/search"
            "?q=ancient+gold&limit=8&fields=id,title,date_display,artist_display,is_public_domain,place_of_origin,medium_display,api_link"
        )
        artifacts: List[Dict[str, Any]] = []
        status_info: Dict[str, Any] = {"source": "Art Institute of Chicago Public API", "url": url}
        try:
            resp = self.client.request("GET", url, phase="discovery", bypass_rate_limit=True)
            status_info["http_status"] = resp.get("status")
            status_info["connected_peer_ip"] = resp.get("connected_peer_ip")
            parsed = resp.get("parsed_json") or {}
            rows = parsed.get("data") or []
            for item in rows:
                if item.get("is_public_domain") is True:
                    artifacts.append({
                        "artifact_id": f"artic_{item.get('id')}",
                        "title": item.get("title") or "Untitled",
                        "date_display": item.get("date_display") or "Unknown",
                        "origin": item.get("place_of_origin") or "Unknown",
                        "medium": item.get("medium_display") or "Unknown",
                        "source_institution": "Art Institute of Chicago",
                        "source_url": item.get("api_link") or f"https://www.artic.edu/artworks/{item.get('id')}",
                        "license": "CC0 1.0 Public Domain",
                        "commercial_use_permitted": True,
                        "attribution_required": False,
                        "provenance": "LIVE_MUSEUM_OPEN_ACCESS",
                    })
            (self.cache_dir / "artic_ancient_gold.json").write_text(json.dumps(artifacts, indent=2), encoding="utf-8")
            status_info["cc0_count"] = len(artifacts)
        except Exception as exc:
            status_info["error"] = str(exc)
        return artifacts, status_info

    def _fetch_met_cc0(self) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        search_url = "https://collectionapi.metmuseum.org/public/collection/v1/search?isPublicDomain=true&q=astrolabe"
        artifacts: List[Dict[str, Any]] = []
        status_info: Dict[str, Any] = {"source": "Metropolitan Museum of Art Open Access API", "url": search_url}
        try:
            resp = self.client.request("GET", search_url, phase="discovery", bypass_rate_limit=True)
            status_info["http_status"] = resp.get("status")
            status_info["connected_peer_ip"] = resp.get("connected_peer_ip")
            ids = ((resp.get("parsed_json") or {}).get("objectIDs") or [])[:5]
            for oid in ids:
                obj_url = f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}"
                oresp = self.client.request("GET", obj_url, phase="discovery", bypass_rate_limit=True)
                obj = oresp.get("parsed_json") or {}
                if obj.get("isPublicDomain") is True:
                    artifacts.append({
                        "artifact_id": f"met_{oid}",
                        "title": obj.get("title") or "Untitled",
                        "date_display": obj.get("objectDate") or "Unknown",
                        "origin": obj.get("culture") or obj.get("country") or "Unknown",
                        "medium": obj.get("medium") or "Unknown",
                        "source_institution": "The Metropolitan Museum of Art",
                        "source_url": obj.get("objectURL") or obj_url,
                        "license": "CC0 1.0 Public Domain",
                        "commercial_use_permitted": True,
                        "attribution_required": False,
                        "provenance": "LIVE_MUSEUM_OPEN_ACCESS",
                    })
            (self.cache_dir / "met_astrolabe.json").write_text(json.dumps(artifacts, indent=2), encoding="utf-8")
            status_info["cc0_count"] = len(artifacts)
        except Exception as exc:
            status_info["error"] = str(exc)
        return artifacts, status_info

    def run_forge(self) -> Dict[str, Any]:
        artic_items, artic_status = self._fetch_artic_cc0()
        met_items, met_status = self._fetch_met_cc0()
        museum_artifacts = artic_items + met_items

        # Generate local computational relics (SVGs) + Keplerian celestial charts
        alex_svg, alex_ephem = _svg_celestial_map("ALEXANDRIA FOUNDING 331 BCE", -331, 4, 7)
        anti_svg, anti_ephem = _svg_celestial_map("ANTIKYTHERA MECHANISM EPOCH 100 BCE", -100, 5, 17)
        cope_svg, cope_ephem = _svg_celestial_map("COPERNICUS DE REVOLUTIONIBUS 1543", 1543, 5, 24)
        mod_svg, mod_ephem = _svg_celestial_map("AURORA DIVINITY EPOCH 2026", 2026, 12, 4)

        synthesized_relics: List[Dict[str, Any]] = [
            {
                "relic_id": "relic_phyllotaxis_phi",
                "title": "Golden-Ratio Phyllotaxis Medallion",
                "category": "MATHEMATICAL_RELIC",
                "file": "exports/relic_packs/relic_phyllotaxis_phi.svg",
                "svg": _svg_phyllotaxis_medallion(),
                "license": "ZKAEDI Original Computational Synthesis — Commercial Tier Ready",
                "commercial_use_permitted": True,
                "provenance": "LOCAL_COMPUTATIONAL_SYNTHESIS",
                "historical_authenticity_claim": False,
            },
            {
                "relic_id": "relic_metatron_lattice",
                "title": "Metatron Rose-Gold Sacred Lattice",
                "category": "MATHEMATICAL_RELIC",
                "file": "exports/relic_packs/relic_metatron_lattice.svg",
                "svg": _svg_metatron_lattice(),
                "license": "ZKAEDI Original Computational Synthesis — Commercial Tier Ready",
                "commercial_use_permitted": True,
                "provenance": "LOCAL_COMPUTATIONAL_SYNTHESIS",
                "historical_authenticity_claim": False,
            },
            {
                "relic_id": "relic_animated_astrolabe",
                "title": "Obsidian Orbital Astrolabe (Animated SVG)",
                "category": "ANIMATED_SVG",
                "file": "exports/relic_packs/relic_animated_astrolabe.svg",
                "svg": _svg_animated_astrolabe(),
                "license": "ZKAEDI Original Computational Synthesis — Commercial Tier Ready",
                "commercial_use_permitted": True,
                "provenance": "LOCAL_COMPUTATIONAL_SYNTHESIS",
                "historical_authenticity_claim": False,
            },
            {
                "relic_id": "celestial_alexandria_331bce",
                "title": "Keplerian Celestial Map — Alexandria 331 BCE",
                "category": "CELESTIAL_MAP",
                "file": "exports/relic_packs/celestial_alexandria_331bce.svg",
                "svg": alex_svg,
                "ephemeris": alex_ephem,
                "license": "ZKAEDI Original Astronomical Computation — Commercial Tier Ready",
                "commercial_use_permitted": True,
                "provenance": "LOCAL_COMPUTATIONAL_SYNTHESIS",
                "historical_authenticity_claim": False,
            },
            {
                "relic_id": "celestial_antikythera_100bce",
                "title": "Keplerian Celestial Map — Antikythera 100 BCE",
                "category": "CELESTIAL_MAP",
                "file": "exports/relic_packs/celestial_antikythera_100bce.svg",
                "svg": anti_svg,
                "ephemeris": anti_ephem,
                "license": "ZKAEDI Original Astronomical Computation — Commercial Tier Ready",
                "commercial_use_permitted": True,
                "provenance": "LOCAL_COMPUTATIONAL_SYNTHESIS",
                "historical_authenticity_claim": False,
            },
            {
                "relic_id": "celestial_copernicus_1543ce",
                "title": "Keplerian Celestial Map — Copernicus 1543 CE",
                "category": "CELESTIAL_MAP",
                "file": "exports/relic_packs/celestial_copernicus_1543ce.svg",
                "svg": cope_svg,
                "ephemeris": cope_ephem,
                "license": "ZKAEDI Original Astronomical Computation — Commercial Tier Ready",
                "commercial_use_permitted": True,
                "provenance": "LOCAL_COMPUTATIONAL_SYNTHESIS",
                "historical_authenticity_claim": False,
            },
            {
                "relic_id": "celestial_modern_2026ce",
                "title": "Keplerian Celestial Map — Modern Epoch 2026 CE",
                "category": "CELESTIAL_MAP",
                "file": "exports/relic_packs/celestial_modern_2026ce.svg",
                "svg": mod_svg,
                "ephemeris": mod_ephem,
                "license": "ZKAEDI Original Astronomical Computation — Commercial Tier Ready",
                "commercial_use_permitted": True,
                "provenance": "LOCAL_COMPUTATIONAL_SYNTHESIS",
                "historical_authenticity_claim": False,
            },
            {
                "relic_id": "fractal_sacred_ziggurat",
                "title": "Recursive Sierpinski Ziggurat Elevation",
                "category": "FRACTAL_ARCHITECTURE",
                "file": "exports/relic_packs/fractal_sacred_ziggurat.svg",
                "svg": _svg_fractal_ziggurat(),
                "license": "ZKAEDI Original Computational Synthesis — Commercial Tier Ready",
                "commercial_use_permitted": True,
                "provenance": "LOCAL_COMPUTATIONAL_SYNTHESIS",
                "historical_authenticity_claim": False,
            },
        ]

        # Export SVGs + LICENSE_PROVENANCE.json
        for rec in synthesized_relics:
            out_path = self.root / rec["file"]
            out_path.write_text(rec["svg"], encoding="utf-8")
            rec["sha256"] = sha256_canonical({"id": rec["relic_id"], "svg": rec["svg"]})

        provenance_manifest = {
            "schema": "zkaedi.antiquarium.license_provenance.v1",
            "generated_at": utc_now_iso(),
            "museum_ingestion_sources": [artic_status, met_status],
            "museum_cc0_artifacts": museum_artifacts,
            "synthesized_relics": [
                {k: v for k, v in r.items() if k != "svg"}
                for r in synthesized_relics
            ],
            "policy_statement": (
                "All museum items ingested are strictly filtered to CC0 1.0 Public Domain. "
                "All generated SVGs and celestial charts are explicitly marked LOCAL_COMPUTATIONAL_SYNTHESIS "
                "and are never marketed as authentic historical artifacts."
            ),
        }
        (self.export_dir / "LICENSE_PROVENANCE.json").write_text(
            json.dumps(provenance_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

        self.ledger.append("ANTIQUARIUM_RELIC_FORGE_BUILT", {
            "museum_cc0_count": len(museum_artifacts),
            "synthesized_svg_count": len(synthesized_relics),
            "artic_status": artic_status.get("http_status"),
            "met_status": met_status.get("http_status"),
        })

        return {
            "schema": "zkaedi.antiquarium.relic_forge.v1",
            "generated_at": utc_now_iso(),
            "museum_sources": [artic_status, met_status],
            "museum_cc0_artifacts": museum_artifacts,
            "synthesized_relics": synthesized_relics,
            "license_provenance_file": "exports/relic_packs/LICENSE_PROVENANCE.json",
        }
