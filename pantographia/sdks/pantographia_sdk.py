"""ZKAEDI PANTOGRAPHIA v4.0 Hardened Python SDK (E3+ Verified Contracts Only)."""
from __future__ import annotations
import json, urllib.request, urllib.parse
from typing import Any, Dict

class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError(f"Redirect HTTP {code} blocked by SDK policy")

class PantographiaClient:
    def __init__(self, base_url: str, timeout: float = 5.0) -> None:
        parsed = urllib.parse.urlsplit(base_url)
        if parsed.scheme not in ("http", "https") or parsed.username is not None or parsed.password is not None or "@" in parsed.netloc:
            raise ValueError("Invalid or unsafe base_url")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._opener = urllib.request.build_opener(_NoRedirectHandler())

    def _get(self, path: str) -> Dict[str, Any]:
        req = urllib.request.Request(f"{self.base_url}{path}", method="GET", headers={"Accept": "application/json"})
        with self._opener.open(req, timeout=self.timeout) as resp:
            raw = resp.read(1_048_577)
            if len(raw) > 1_048_576:
                raise RuntimeError("Response exceeds 1 MiB SDK cap")
            return json.loads(raw.decode("utf-8"))

    def get_health(self) -> Dict[str, Any]:
        return self._get("/health")

    def list_items(self, limit: int = 2) -> Dict[str, Any]:
        safe_lim = max(1, min(100, int(limit)))
        return self._get(f"/v1/items?limit={safe_lim}")

    def quote_usd(self) -> Dict[str, Any]:
        return self._get("/v1/units/usd")

if __name__ == "__main__":
    import sys
    c = PantographiaClient(sys.argv[1])
    print(json.dumps({"health": c.get_health(), "items_count": c.list_items(1).get("count"), "usd": c.quote_usd()}, sort_keys=True))
