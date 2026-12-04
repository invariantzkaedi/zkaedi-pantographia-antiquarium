"""Live integration check executed cleanly against a running loopback lab URL."""

from __future__ import annotations
import sys
from chartographia_generated import VerifiedChartographiaClient

def verify_live(base_url: str) -> dict:
    c = VerifiedChartographiaClient(base_url)
    h = c.service_health()
    cat = c.pagination_limit()
    rpc = c.jsonrpc_math_add(3, 4)
    assert h["status"] == "healthy"
    assert len(cat["items"]) == 1
    assert rpc["result"]["sum"] == 7
    assert not hasattr(c, "phantom_flag_support"), "Contradicted claim leaked into SDK!"
    assert not hasattr(c, "mode_broken_support"), "HTTP 200 semantic error leaked into SDK!"
    return {"health": h, "catalog_limit_1": len(cat["items"]), "rpc_sum": rpc["result"]["sum"]}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Pass base_url")
    print(verify_live(sys.argv[1]))
