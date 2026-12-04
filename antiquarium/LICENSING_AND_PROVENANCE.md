# ZKAEDI ANTIQUARIUM GENESIS — Licensing & Provenance Policy

## 1. Strict Provenance Separation
Every asset in **ANTIQUARIUM — Relic Forge** carries an immutable `provenance` classification in [LICENSE_PROVENANCE.json](exports/relic_packs/LICENSE_PROVENANCE.json):

| Category | Provenance Field | License | Historical Authenticity Claim |
| :--- | :--- | :--- | :--- |
| Art Institute of Chicago artworks (`is_public_domain == True`) | `LIVE_MUSEUM_OPEN_ACCESS` | `CC0 1.0 Public Domain` | Museum metadata verbatim from `api.artic.edu` |
| Metropolitan Museum of Art artworks (`isPublicDomain == True`) | `LIVE_MUSEUM_OPEN_ACCESS` | `CC0 1.0 Public Domain` | Museum metadata verbatim from `collectionapi.metmuseum.org` |
| Procedural mathematical SVGs, animated astrolabes, fractal elevations | `LOCAL_COMPUTATIONAL_SYNTHESIS` | ZKAEDI Original Computational Synthesis — Commercial Ready | **None (`false`)** — synthetic computational art |
| Keplerian epoch sky maps (`331 BCE`, `100 BCE`, `1543 CE`, `2026 CE`) | `LOCAL_COMPUTATIONAL_SYNTHESIS` | ZKAEDI Original Astronomical Computation — Commercial Ready | **None (`false`)** — J2000 planetary math visualization |

## 2. Public API Redistribution Boundaries (CHRYSOPOEIA & EXOMARTYRIA)
- **NWS (`api.weather.gov`) & openFDA (`api.fda.gov`):** US Government Public Domain (`commercial_redistribution: PERMITTED`).
- **OSV (`api.osv.dev`):** `CC-BY 4.0` — attribution required (`Data via api.osv.dev`).
- **Mempool.space:** Open API — check upstream Terms of Service and rate limits before high-frequency commercial redistribution.
- **OpenRouter Model Catalog:** Free metadata discovery; downstream inference calls are metered per token.
