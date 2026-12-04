#!/usr/bin/env python3
"""Unified CLI for ZKAEDI ANTIQUARIUM GENESIS (`build`, `verify`, `status`, `sandbox-checkout`, `serve`)."""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import subprocess
import sys
from pathlib import Path

ANTIQUARIUM_ROOT = Path(__file__).resolve().parent
WORKSPACE_ROOT = ANTIQUARIUM_ROOT.parent
PANTOGRAPHIA_ROOT = WORKSPACE_ROOT / "pantographia"


class _HardenedDivinityHandler(http.server.BaseHTTPRequestHandler):
    """Allowlist-only loopback HTTP handler serving strictly AURORA_DIVINITY_STUDIO.html."""

    def __init__(self, *args, html_path: Path, **kwargs) -> None:
        self._html_path = html_path
        super().__init__(*args, **kwargs)

    def do_GET(self) -> None:  # noqa: N802
        clean = self.path.split("?", 1)[0].split("#", 1)[0]
        if clean in ("/", "/AURORA_DIVINITY_STUDIO.html"):
            body = self._html_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)
        elif clean == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            msg = b"403 Forbidden: only AURORA_DIVINITY_STUDIO.html is exposed\n"
            self.send_response(403)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(msg)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(msg)

    def log_message(self, format: str, *args) -> None:
        return


def make_divinity_server(host: str, port: int) -> http.server.ThreadingHTTPServer:
    html_path = ANTIQUARIUM_ROOT / "AURORA_DIVINITY_STUDIO.html"
    handler = functools.partial(_HardenedDivinityHandler, html_path=html_path)
    return http.server.ThreadingHTTPServer((host, port), handler)


def main() -> int:
    parser = argparse.ArgumentParser(prog="antiquarium_cli", description="ZKAEDI ANTIQUARIUM GENESIS CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build", help="Run all 3 product engines, Aurora Divinity UI & seal release")
    sub.add_parser("verify", help="Run standalone zero-assert ANTIQUARIUM_INDEPENDENT_VERIFIER")
    sub.add_parser("status", help="Print release manifest & unit economics disclosure")

    p_co = sub.add_parser("sandbox-checkout", help="Run live SQLite WAL sandbox checkout for a SKU")
    p_co.add_argument("--sku", default="antiquarium-commercial-studio")
    p_co.add_argument("--buyer", default="cli-sandbox@zkaedi.local")

    p_srv = sub.add_parser("serve", help="Serve AURORA_DIVINITY_STUDIO.html on loopback allowlist")
    p_srv.add_argument("--host", default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8767)

    args = parser.parse_args()
    if args.cmd == "build":
        for p in (str(ANTIQUARIUM_ROOT), str(PANTOGRAPHIA_ROOT)):
            if p not in sys.path:
                sys.path.insert(0, p)
        from antiquarium_engine.build_antiquarium import main as _bmain
        return _bmain()

    if args.cmd == "verify":
        return subprocess.run(
            [sys.executable, "-O", "-B", str(ANTIQUARIUM_ROOT / "ANTIQUARIUM_INDEPENDENT_VERIFIER.py")]
        ).returncode

    if args.cmd == "status":
        print((ANTIQUARIUM_ROOT / "ANTIQUARIUM_RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
        return 0

    if args.cmd == "sandbox-checkout":
        for p in (str(ANTIQUARIUM_ROOT), str(PANTOGRAPHIA_ROOT)):
            if p not in sys.path:
                sys.path.insert(0, p)
        from pantographia_engine.foundation import EvidenceLedger
        from antiquarium_engine.commerce import SandboxCommerceEngine

        eng = SandboxCommerceEngine(
            ANTIQUARIUM_ROOT,
            WORKSPACE_ROOT / ".pantographia_private_keys" / "release_ed25519.pem",
            ANTIQUARIUM_ROOT / "ANTIQUARIUM_RELEASE_PUBKEY.pem",
            EvidenceLedger(None),
        )
        receipt = eng.sandbox_checkout(args.sku, args.buyer)
        dl = eng.verify_and_authorize_download(args.sku, receipt)
        print(json.dumps({"receipt": receipt, "download": dl}, indent=2))
        return 0

    if args.cmd == "serve":
        if args.host not in ("127.0.0.1", "localhost", "::1"):
            raise SystemExit("Loopback confinement enforced: --host must be 127.0.0.1, localhost, or ::1")
        httpd = make_divinity_server(args.host, args.port)
        print(f"Serving AURORA_DIVINITY_STUDIO.html at http://{args.host}:{args.port}/AURORA_DIVINITY_STUDIO.html", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            httpd.server_close()
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
