# ZKAEDI PANTOGRAPHIA Ω v4.0 — Reproduction Instructions

## Prerequisites Verified on Host
- Windows Python `3.15.2` (`python`)
- Node.js `v26.13.1` (`node`)
- ZCC C99/WASM32 compiler (`H:\__DOWNLOADS\zcc_github_upload\zcc.exe`)
- WSL2 Ubuntu with `gcc` and `/home/ZKAEDI/.venv/bin/python` (`z3-solver` installed)
- PowerShell `5.1+` (`powershell`)

## Step 1: Run Full Build & Verification Campaign
```powershell
python pantographia/pantographia_engine/build_all.py
```
This executes Phases 0 through X:
1. Authenticates `chartographia/SHA256SUMS` and `ZKAEDI_APEIRON_III_HYPERSTASIS/SHA256SUMS` without modifying them.
2. Fetches live public read-only API directories (`api.apis.guru`, `discovery.googleapis.com`, `registry.modelcontextprotocol.io`, `openrouter.ai`, `api.weather.gov`, `mempool.space`, `earthquake.usgs.gov`) plus local Sovereign OpenAPI specs.
3. Runs `POLYGLOTTA` across 11 live loopback protocol families + reports `gRPC` as `NOT_SUPPORTED`.
4. Computes `SYNAPSIS` 24D fingerprints and differential wormhole verification (`W = S * D * E * P`).
5. Executes `OIKONOMIA` / `LOGOS` EIG vs Uniform benchmark & DAG replay.
6. Compiles `pantographia_kernel.c` via `zcc.exe --target=wasm32` and `wsl gcc`, verifying `0/1024` mismatches, and runs Python/JS/TS/PowerShell SDK live parity.
7. Executes `1,000,000` Nemesis tests, `10` Boss Battles, and `16` AST mutations.
8. Runs `APODEIXIS` Z3 formal proofs (`6/6` invariants + `2/2` non-vacuity checks).
9. Builds zero-CDN `PANTOGRAPHIA_OBSERVATORY.html` and seals `SHA256SUMS`.

## Step 2: Run Standalone Independent Verifier
```powershell
python pantographia/PANTOGRAPHIA_INDEPENDENT_VERIFIER.py
```

## Step 3: Verify MCP Server & Preserved Baselines
```powershell
python pantographia/PANTOGRAPHIA_MCP_SERVER.py --smoke-test
python chartographia/CARTOGRAPHER_INDEPENDENT_VERIFIER.py
wsl /home/ZKAEDI/.venv/bin/python /mnt/c/Users/zkaed/.gemini/config/skills/zkaedi-api-cartographer/test_negative_controls.py -v
```
