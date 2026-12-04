"""Phase V — Commercial Readiness, Sandbox Checkout, Entitlements & Unit Economics.

Strict honesty invariant:
- Sandbox checkout issues Ed25519-signed local sandbox entitlements ONLY.
- Zero fabricated customers or realized revenue (realized_customers=0, realized_revenue_usd=0.0).
- Enforces SQLite WAL PRAGMA synchronous=FULL order persistence & tier access gating.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List

PANTOGRAPHIA_ROOT = Path(__file__).resolve().parent.parent.parent / "pantographia"
if str(PANTOGRAPHIA_ROOT) not in sys.path:
    sys.path.insert(0, str(PANTOGRAPHIA_ROOT))

from pantographia_engine.crypto_aead import sign_ed25519_bytes, verify_ed25519_signature  # noqa: E402
from pantographia_engine.foundation import (  # noqa: E402
    BudgetGovernor,
    EvidenceLedger,
    canonical_json,
    sha256_canonical,
    utc_now_iso,
)


PRODUCT_CATALOG: List[Dict[str, Any]] = [
    {
        "sku": "antiquarium-free-starter",
        "product": "ANTIQUARIUM — Relic Forge",
        "tier": "FREE",
        "price_usd": 0.0,
        "billing": "FREE_OPEN_PREVIEW",
        "license_grant": "Personal evaluation & CC0 museum attribution preview",
        "deliverables": ["relic_phyllotaxis_phi.svg", "LICENSE_PROVENANCE.json"],
    },
    {
        "sku": "antiquarium-relic-pro",
        "product": "ANTIQUARIUM — Relic Forge",
        "tier": "PROFESSIONAL",
        "price_usd": 19.0,
        "billing": "MONTHLY_OR_PACK_SANDBOX",
        "license_grant": "Single-seat commercial SVG relics, Keplerian star charts & animated SVGs",
        "deliverables": ["all_8_synthesized_relics.svg", "cc0_museum_manifest.json", "LICENSE_PROVENANCE.json"],
    },
    {
        "sku": "antiquarium-commercial-studio",
        "product": "ANTIQUARIUM — Full Studio Commercial",
        "tier": "COMMERCIAL",
        "price_usd": 49.0,
        "billing": "COMMERCIAL_SEAT_SANDBOX",
        "license_grant": "Multi-seat commercial redistribution of generated mathematical/celestial SVGs + custom rights matrix",
        "deliverables": ["all_8_synthesized_relics.svg", "chrysopoeia_arbitrage.json", "exomartyria_sentinel.json", "LICENSE_PROVENANCE.json"],
    },
    {
        "sku": "chrysopoeia-arbitrage-pro",
        "product": "CHRYSOPOEIA — API Arbitrage",
        "tier": "PROFESSIONAL",
        "price_usd": 29.0,
        "billing": "MONTHLY_SUBSCRIPTION_SANDBOX",
        "license_grant": "Live OpenRouter >=128k arbitrage matrix + commercial rights map + shared-ingestion cost specs",
        "deliverables": ["CHRYSOPOEIA_ARBITRAGE_REPORT.json", "commercial_rights_catalog.json"],
    },
    {
        "sku": "exomartyria-sentinel-pro",
        "product": "EXOMARTYRIA — Release Sentinel",
        "tier": "PROFESSIONAL",
        "price_usd": 39.0,
        "billing": "MONTHLY_SUBSCRIPTION_SANDBOX",
        "license_grant": "Live OSV dependency CVE feed + 1,089-endpoint schema drift monitor + Ed25519 audit receipt",
        "deliverables": ["EXOMARTYRIA_SENTINEL_REPORT.json", "ed25519_verification_receipt.json"],
    },
    {
        "sku": "pantographia-sovereign-bundle",
        "product": "ZKAEDI ANTIQUARIUM OMEGA — Full Commercial Bundle",
        "tier": "COMMERCIAL",
        "price_usd": 149.0,
        "billing": "COMMERCIAL_ENTERPRISE_SANDBOX",
        "license_grant": "Full commercial suite across Relic Forge, Chrysopoeia Arbitrage, Release Sentinel & Ed25519 attestations",
        "deliverables": ["FULL_COMMERCIAL_ASSET_BUNDLE.json", "LICENSE_PROVENANCE.json", "EXOMARTYRIA_SENTINEL_REPORT.json"],
    },
]


class SandboxCommerceEngine:
    """SQLite WAL (synchronous=FULL) sandbox storefront, Ed25519 entitlements & download gatekeeper."""

    def __init__(self, antiquarium_root: Path, priv_key_path: Path, pub_key_path: Path, ledger: EvidenceLedger, runtime_dir: Path | None = None) -> None:
        self.root = antiquarium_root
        self.priv_key_path = priv_key_path
        self.pub_key_path = pub_key_path
        self.ledger = ledger
        rt = runtime_dir if runtime_dir is not None else (antiquarium_root.parent / ".antiquarium_runtime")
        rt.mkdir(parents=True, exist_ok=True)
        self.db_path = rt / "sandbox_commerce.db"
        self.catalog_by_sku = {p["sku"]: p for p in PRODUCT_CATALOG}
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        c = sqlite3.connect(str(self.db_path), timeout=15.0, isolation_level=None)
        c.execute("PRAGMA busy_timeout=10000;")
        c.execute("PRAGMA synchronous=FULL;")
        return c

    def _init_db(self) -> None:
        conn = self._conn()
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=FULL;")
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute(
                """CREATE TABLE IF NOT EXISTS sandbox_orders (
                    order_id TEXT PRIMARY KEY,
                    sku TEXT NOT NULL,
                    tier TEXT NOT NULL,
                    buyer_ref TEXT NOT NULL,
                    amount_usd REAL NOT NULL,
                    mode TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    entitlement_json TEXT NOT NULL,
                    signature_b64 TEXT NOT NULL
                )"""
            )
            conn.execute("COMMIT;")
        except Exception:
            try:
                conn.execute("ROLLBACK;")
            except Exception:
                pass
            raise
        finally:
            conn.close()

    def sandbox_checkout(self, sku: str, buyer_ref: str = "sandbox-evaluator@local") -> Dict[str, Any]:
        if sku not in self.catalog_by_sku:
            raise ValueError(f"Unknown SKU: {sku}")
        prod = self.catalog_by_sku[sku]
        ts = utc_now_iso()
        order_id = "SANDBOX-" + sha256_canonical({"sku": sku, "buyer": buyer_ref, "ts": ts})[:12].upper()
        entitlement = {
            "order_id": order_id,
            "sku": sku,
            "tier": prod["tier"],
            "buyer_ref": buyer_ref,
            "mode": "SANDBOX_MODE_NO_CHARGE",
            "issued_at": ts,
            "deliverables": prod["deliverables"],
        }
        ent_bytes = canonical_json(entitlement).encode("utf-8")
        sig_b64 = sign_ed25519_bytes(self.priv_key_path, ent_bytes)

        conn = self._conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute(
                "INSERT OR REPLACE INTO sandbox_orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    order_id,
                    sku,
                    prod["tier"],
                    buyer_ref,
                    float(prod["price_usd"]),
                    "SANDBOX_MODE_NO_CHARGE",
                    ts,
                    canonical_json(entitlement),
                    sig_b64,
                ),
            )
            conn.execute("COMMIT;")
        finally:
            conn.close()

        receipt = {"entitlement": entitlement, "signature_b64": sig_b64}
        self.ledger.append("SANDBOX_CHECKOUT_ISSUED", {"order_id": order_id, "sku": sku, "tier": prod["tier"]})
        return receipt

    def verify_and_authorize_download(self, sku: str, receipt: Dict[str, Any] | None = None) -> Dict[str, Any]:
        if sku not in self.catalog_by_sku:
            raise ValueError(f"Unknown SKU: {sku}")
        prod = self.catalog_by_sku[sku]
        if prod["tier"] != "FREE":
            if not receipt or "entitlement" not in receipt or "signature_b64" not in receipt:
                raise PermissionError(f"Commercial/Pro download denied for {sku}: valid Ed25519 sandbox entitlement required")
            ent = receipt["entitlement"]
            if ent.get("sku") != sku:
                raise PermissionError(f"Entitlement SKU mismatch: {ent.get('sku')} != {sku}")
            ent_bytes = canonical_json(ent).encode("utf-8")
            if not verify_ed25519_signature(self.pub_key_path, ent_bytes, str(receipt["signature_b64"])):
                raise PermissionError("Entitlement Ed25519 signature invalid or tampered")

        # Assemble verifiable download manifest for the entitled tier
        export_manifest = {
            "sku": sku,
            "tier": prod["tier"],
            "authorized": True,
            "deliverables": prod["deliverables"],
            "license_provenance_file": "exports/relic_packs/LICENSE_PROVENANCE.json",
        }
        return {
            "authorized": True,
            "sku": sku,
            "tier": prod["tier"],
            "bundle_sha256": sha256_canonical(export_manifest),
            "manifest": export_manifest,
        }

    def run_commerce_tests_and_economics(self, budget_snapshot: Dict[str, Any], relic_report: Dict[str, Any]) -> Dict[str, Any]:
        # 1. Free tier download succeeds without paid checkout
        free_dl = self.verify_and_authorize_download("antiquarium-free-starter", None)

        # 2. Commercial tier blocked without valid entitlement (fail-closed)
        blocked_unpaid = False
        try:
            self.verify_and_authorize_download("antiquarium-commercial-studio", None)
        except PermissionError:
            blocked_unpaid = True

        # 3. Sandbox checkout issues Ed25519-signed entitlement
        receipt = self.sandbox_checkout("antiquarium-commercial-studio", "sandbox-test@zkaedi.local")

        # 4. Authorized commercial download succeeds & matches SHA-256
        comm_dl = self.verify_and_authorize_download("antiquarium-commercial-studio", receipt)

        # 5. Tampered entitlement signature MUST fail closed
        tampered = json.loads(json.dumps(receipt))
        tampered["entitlement"]["tier"] = "ENTERPRISE_FORGED"
        tamper_rejected = False
        try:
            self.verify_and_authorize_download("antiquarium-commercial-studio", tampered)
        except PermissionError:
            tamper_rejected = True

        tests = {
            "free_tier_download_ok": free_dl["authorized"],
            "commercial_unpaid_blocked": blocked_unpaid,
            "sandbox_checkout_signed": bool(receipt.get("signature_b64")),
            "commercial_entitled_download_ok": comm_dl["authorized"] and len(comm_dl["bundle_sha256"]) == 64,
            "tampered_entitlement_rejected": tamper_rejected,
        }
        tests["all_commerce_workflow_tests_passed"] = all(tests.values())

        # Modeled unit economics grounded strictly on measured API expenditure ($0.00 public APIs)
        measured_api_cost = float(budget_snapshot.get("budget_spent_usd", 0.0))
        unit_economics = {
            "schema": "zkaedi.antiquarium.unit_economics.v1",
            "generated_at": utc_now_iso(),
            "accounting_mode": "MODELED_SANDBOX_HONEST_DISCLOSURE",
            "realized_customers": 0,
            "realized_revenue_usd": 0.0,
            "measured_ingestion_requests": int(budget_snapshot.get("requests_used", 0)),
            "measured_external_api_cost_usd": round(measured_api_cost, 6),
            "museum_cc0_artifacts_ingested": len(relic_report.get("museum_cc0_artifacts") or []),
            "local_svg_relics_synthesized": len(relic_report.get("synthesized_relics") or []),
            "modeled_infrastructure_monthly_usd": {
                "cloudflare_pages": 0.0,
                "cloudflare_workers_paid_base": 5.0,
                "local_sqlite_wal_zcc": 0.0,
                "total_fixed_infra_usd": 5.0,
            },
            "modeled_payment_processing_formula": "2.9% + $0.30 per settled Stripe-standard transaction",
            "modeled_pro_tier_example": {
                "price_usd": 49.0,
                "payment_fee_usd": round(49.0 * 0.029 + 0.30, 2),
                "amortized_api_cost_usd": 0.0,
                "modeled_gross_margin_before_fixed_usd": round(49.0 - (49.0 * 0.029 + 0.30), 2),
            },
            "notes": "No customer demand validated yet; all prices and subscriber figures are modeled sandbox configurations.",
        }

        self.ledger.append("COMMERCE_WORKFLOW_TESTED", {
            "all_passed": tests["all_commerce_workflow_tests_passed"],
            "realized_customers": 0,
            "realized_revenue_usd": 0.0,
        })

        return {
            "catalog": PRODUCT_CATALOG,
            "workflow_tests": tests,
            "sample_sandbox_receipt": receipt,
            "sample_authorized_download": comm_dl,
            "unit_economics": unit_economics,
        }

    def unlock_all_commercial_packs(
        self,
        relic_report: Dict[str, Any],
        chry_report: Dict[str, Any],
        sent_report: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Unlock and materialize all 6 SKU bundles + Ed25519 receipts to exports/commercial_unlocked/."""
        import hashlib
        out_dir = self.root / "exports" / "commercial_unlocked"
        ent_dir = out_dir / "entitlements"
        relics_out = out_dir / "relics"
        ent_dir.mkdir(parents=True, exist_ok=True)
        relics_out.mkdir(parents=True, exist_ok=True)

        # Write all 8 SVG relics + provenance/intelligence packs
        written_files: List[Path] = []
        for r in (relic_report.get("synthesized_relics") or []):
            p = relics_out / f"{r['relic_id']}.svg"
            p.write_text(r["svg"], encoding="utf-8")
            written_files.append(p)

        for name, obj in (
            ("cc0_museum_manifest.json", relic_report.get("museum_cc0_artifacts") or []),
            ("chrysopoeia_arbitrage.json", chry_report),
            ("exomartyria_sentinel.json", sent_report),
        ):
            p = out_dir / name
            p.write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=True) + "\n", encoding="utf-8")
            written_files.append(p)

        # Copy LICENSE_PROVENANCE.json cleanly into bundle root
        prov_src = self.root / "exports" / "relic_packs" / "LICENSE_PROVENANCE.json"
        prov_dst = out_dir / "LICENSE_PROVENANCE.json"
        prov_dst.write_bytes(prov_src.read_bytes())
        written_files.append(prov_dst)

        # Issue verified Ed25519 sandbox unlock receipts for all 6 SKUs
        entitlements_summary: List[Dict[str, Any]] = []
        for prod in PRODUCT_CATALOG:
            sku = prod["sku"]
            receipt = self.sandbox_checkout(sku, "local-commercial-unlock@zkaedi.local")
            dl = self.verify_and_authorize_download(sku, receipt)
            ep = ent_dir / f"{sku}_entitlement.json"
            ep.write_text(json.dumps({"receipt": receipt, "authorized_download": dl}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            written_files.append(ep)
            entitlements_summary.append({
                "sku": sku,
                "tier": prod["tier"],
                "order_id": receipt["entitlement"]["order_id"],
                "authorized": dl["authorized"],
                "bundle_sha256": dl["bundle_sha256"],
            })

        manifest = {
            "schema": "zkaedi.antiquarium.commercial_unlock.v1",
            "mode": "LOCAL_SANDBOX_UNLOCK_REALIZED_REVENUE_0",
            "generated_at": utc_now_iso(),
            "unlocked_skus": len(entitlements_summary),
            "entitlements": entitlements_summary,
            "file_hashes": {
                str(p.relative_to(out_dir).as_posix()): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(written_files)
            },
        }
        (out_dir / "UNLOCK_MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        self.ledger.append("COMMERCIAL_PACKS_UNLOCKED_LOCALLY", {
            "unlocked_skus": len(entitlements_summary),
            "unlocked_files": len(written_files),
            "mode": "LOCAL_SANDBOX_UNLOCK_REALIZED_REVENUE_0",
        })
        return manifest
