# ZKAEDI ANTIQUARIUM GENESIS

Commercial-Ready Product Suite built atop **ZKAEDI PANTOGRAPHIA Ω v4.5.1**.

## Three Integrated Products
1. **ANTIQUARIUM — Relic Forge** ([relic_forge.py](antiquarium_engine/relic_forge.py)): Ingests CC0 1.0 Public Domain artifacts from the Art Institute of Chicago and The Metropolitan Museum of Art alongside locally synthesized golden-ratio SVG medallions, CSS-animated astrolabes, J2000 Keplerian star charts, and fractal ziggurat blueprints.
2. **CHRYSOPOEIA — API Arbitrage** ([chrysopoeia.py](antiquarium_engine/chrysopoeia.py)): Maps commercial redistribution rights across public APIs and computes live `>= 128k` context AI model cost arbitrage pairs from OpenRouter pricing telemetry.
3. **EXOMARTYRIA — Release Sentinel** ([release_sentinel.py](antiquarium_engine/release_sentinel.py)): Queries live PyPI advisories via `api.osv.dev`, tracks breaking schema drift across PANTOGRAPHIA's `1,089` endpoints, and audits Ed25519 release signatures.

## Quickstart

```powershell
# Build all 3 product pipelines, Aurora Divinity UI & seal SHA256SUMS
python antiquarium/antiquarium_cli.py build

# Verify 100% SHA256SUMS, Ed25519 signature, provenance & sandbox workflows
python -O -B antiquarium/ANTIQUARIUM_INDEPENDENT_VERIFIER.py

# Test live SQLite WAL sandbox checkout + entitled download
python antiquarium/antiquarium_cli.py sandbox-checkout --sku antiquarium-commercial-studio

# Launch Aurora Divinity Studio strictly on loopback (allowlist-only HTTP)
python antiquarium/antiquarium_cli.py serve --host 127.0.0.1 --port 8767
```

## Documentation
- [COMMERCIAL_READINESS_REPORT.md](COMMERCIAL_READINESS_REPORT.md)
- [LICENSING_AND_PROVENANCE.md](LICENSING_AND_PROVENANCE.md)
- [PRODUCT_CATALOG.json](PRODUCT_CATALOG.json)
- [UNIT_ECONOMICS_REPORT.json](UNIT_ECONOMICS_REPORT.json)
