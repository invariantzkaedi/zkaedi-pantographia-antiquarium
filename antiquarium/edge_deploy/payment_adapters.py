"""Pure-Stdlib Python Payment Rail Adapters (Stripe HMAC-SHA256, x402 Base USDC, Bitcoin BIP-21)."""

from __future__ import annotations

import hashlib
import hmac
import time
import urllib.parse
from typing import Any, Dict, Tuple


def sign_stripe_webhook_payload(raw_body: str, secret: str, timestamp: int | None = None) -> str:
    ts = int(time.time()) if timestamp is None else int(timestamp)
    signed = f"{ts}.{raw_body}".encode("utf-8")
    v1 = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    return f"t={ts},v1={v1}"


def verify_stripe_webhook_payload(raw_body: str, sig_header: str, secret: str, *, tolerance_sec: int = 300, now_sec: int | None = None) -> Tuple[bool, str]:
    now = int(time.time()) if now_sec is None else int(now_sec)
    parts: Dict[str, str] = {}
    for item in sig_header.split(","):
        if "=" in item:
            k, v = item.strip().split("=", 1)
            parts[k] = v
    if "t" not in parts or "v1" not in parts:
        return False, "MALFORMED_STRIPE_HEADER"
    try:
        ts = int(parts["t"])
    except ValueError:
        return False, "INVALID_TIMESTAMP"
    if abs(now - ts) > tolerance_sec:
        return False, "TIMESTAMP_OUTSIDE_REPLAY_WINDOW"
    expected = hmac.new(secret.encode("utf-8"), f"{ts}.{raw_body}".encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, parts["v1"]):
        return False, "HMAC_MISMATCH"
    return True, "VERIFIED"


def build_x402_base_usdc_invoice(sku: str, price_usd: float, pay_to: str) -> Dict[str, Any]:
    return {
        "x402Version": 2,
        "scheme": "exact",
        "network": "eip155:8453",
        "asset": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
        "maxAmountRequired": str(int(round(price_usd * 1_000_000))),
        "payTo": pay_to,
        "resource": f"/api/download/{sku}",
        "mode": "SANDBOX_INVOICE",
    }


def build_btc_bip21_invoice(address: str, price_usd: float, btc_usd_price: float, sku: str) -> Dict[str, Any]:
    btc = round(price_usd / max(1.0, btc_usd_price), 8)
    uri = f"bitcoin:{address}?amount={btc:.8f}&label={urllib.parse.quote(sku)}"
    return {"address": address, "amount_btc": f"{btc:.8f}", "bip21_uri": uri}
