# ZKAEDI PANTOGRAPHIA Ω v4.0 — Migration Guide (v2.0 / v3.0 → v4.0)

## What Changed From Cartographer v2.0 & Chartographia v3.0
1. **Hard Budget Governance (`OIKONOMIA`):** `budget_spent` and per-phase limits (`5% / 20% / 30% / 20% / 25%`) are enforced atomically in integer microdollars via `BudgetGovernor.reserve()` / `commit()` / `release()` *before* network dispatch.
2. **Conservative Epistemic Evidence (`ALETHEIA`):** Replaces `status != 400 or "unknown" not in body` with `analyze_field_probe()` and `EvidenceLevel` (`E0..E6`). HTTP `401/403/404/429/5xx` never count as field support, and silently ignored 200 fields are separated from behaviorally effective fields.
3. **Full Bounded Parse Before Truncation:** `SafeHttpClient` enforces `max_response_bytes + 1` cap, parses complete JSON before truncating diagnostic previews, and refuses schema inference on truncated payloads.
4. **Containment & Redaction (`NOMOS` / `STYX` / `KRYPTOS`):** Redirects fail closed (`RedirectBlockedError`), SSRF private/metadata IPs are blocked, and sensitive headers/tokens are redacted before ledger writes.
5. **24D Semantic Wormholes (`SYNAPSIS`):** Upgrades 8D cosine similarity to 24D continuous/categorical/missing-masked vectors and `W(A,B) = S * D * E * P`, strictly rejecting read-only vs mutating pairs (`P = 0`) and unit mismatches (`D < 0.2`).
6. **Preserved Baselines:** `chartographia/`, `epistemarchia/`, `ZKAEDI_APEIRON_*`, and `bitcoin_cartographer_core.py` remain untouched and verified via `SHA256SUMS`.
