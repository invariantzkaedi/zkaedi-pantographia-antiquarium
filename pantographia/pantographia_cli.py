#!/usr/bin/env python3
"""ZKAEDI PANTOGRAPHIA OMEGA v4.0 — Unified Zero-Dependency CLI & Loopback Server."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict

PANTOGRAPHIA_ROOT = Path(__file__).resolve().parent


def _load_json(name: str) -> Dict[str, Any]:
    path = PANTOGRAPHIA_ROOT / name
    if not path.exists():
        raise FileNotFoundError(f"Artifact not found: {path}. Run `python pantographia/pantographia_cli.py build` first.")
    return json.loads(path.read_text(encoding="utf-8"))


def _cmd_build(_args: argparse.Namespace) -> int:
    return subprocess.run([sys.executable, str(PANTOGRAPHIA_ROOT / "pantographia_engine" / "build_all.py")]).returncode


def _cmd_verify(_args: argparse.Namespace) -> int:
    return subprocess.run([sys.executable, str(PANTOGRAPHIA_ROOT / "PANTOGRAPHIA_INDEPENDENT_VERIFIER.py")]).returncode


def _cmd_status(_args: argparse.Namespace) -> int:
    m = _load_json("PANTOGRAPHIA_RELEASE_MANIFEST.json")
    s = m.get("metrics_summary") or {}
    print(f"Platform            : {m.get('platform')}")
    print(f"Core Release Status : {m.get('core_release_status')}")
    print(f"Omniverse Target    : {m.get('omniverse_full_target_status')}")
    print(f"Services            : {s.get('total_services')} ({s.get('live_public_services')} live public, {s.get('local_sovereign_services')} local sovereign)")
    print(f"Endpoints / Schemas : {s.get('total_endpoints')} / {s.get('total_schemas')}")
    print(f"Protocols           : {s.get('protocols_verified')}/12 verified (+{s.get('protocols_not_supported')} NOT_SUPPORTED)")
    print(f"Nemesis / Bosses    : {s.get('nemesis_cases')} cases | {s.get('bosses_defeated')}/10 bosses")
    print(f"AST Mutants / Z3    : {s.get('ast_mutants_killed')} killed | {s.get('z3_invariants_proven')} proven")
    print(f"WASM32 Parity       : {s.get('wasm32_parity')}")
    print(f"Ledger              : {s.get('ledger_entries')} entries (tail={s.get('ledger_tail_sha256')})")
    print("Honest Gap Inventory:")
    for g in m.get("honest_gap_inventory", []):
        print(f"  - [{g.get('status')}] {g.get('component')}: {g.get('reason')}")
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    reg = _load_json("PANTOGRAPHIA_ENDPOINT_REGISTRY.json")
    q = (args.query or "").lower()
    proto = (args.protocol or "").lower()
    lim = max(1, min(100, int(args.limit)))
    hits = [
        ep for ep in reg.get("endpoints", [])
        if (not q or q in ep.get("endpoint_id", "").lower() or q in ep.get("summary", "").lower())
        and (not proto or ep.get("protocol", "").lower() == proto)
    ][:lim]
    print(json.dumps({"matches": len(hits), "endpoints": hits}, indent=2))
    return 0


def _cmd_wormholes(_args: argparse.Namespace) -> int:
    wr = _load_json("PANTOGRAPHIA_WORMHOLE_REPORT.json")
    out = {
        "formula": wr.get("formula"),
        "verified_substitutes": wr.get("verified_substitutes", []),
        "rejected_sample": wr.get("rejected_with_counterexamples", [])[:10],
    }
    print(json.dumps(out, indent=2))
    return 0


def _cmd_mcp(args: argparse.Namespace) -> int:
    cmd = [sys.executable, str(PANTOGRAPHIA_ROOT / "PANTOGRAPHIA_MCP_SERVER.py")]
    if args.smoke_test:
        cmd.append("--smoke-test")
    return subprocess.run(cmd).returncode


class _HardenedObservatoryHandler(BaseHTTPRequestHandler):
    """Strict allowlist-only HTTP handler: serves ONLY PANTOGRAPHIA_OBSERVATORY.html."""

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send_security_headers(self) -> None:
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data: blob:; connect-src 'none'; base-uri 'none'; form-action 'none';",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")

    def _deny_403(self) -> None:
        body = b"403 Forbidden: only PANTOGRAPHIA_OBSERVATORY.html is exposed\n"
        self.send_response(403)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path
        if path == "/favicon.ico":
            self.send_response(204)
            self._send_security_headers()
            self.end_headers()
            return
        if path not in ("/", "/PANTOGRAPHIA_OBSERVATORY.html"):
            self._deny_403()
            return
        obs = PANTOGRAPHIA_ROOT / "PANTOGRAPHIA_OBSERVATORY.html"
        if not obs.exists():
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self._send_security_headers()
            self.end_headers()
            return
        raw = obs.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self._send_security_headers()
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self) -> None:  # noqa: N802
        self._deny_403()

    def do_PUT(self) -> None:  # noqa: N802
        self._deny_403()

    def do_DELETE(self) -> None:  # noqa: N802
        self._deny_403()


def make_observatory_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise PermissionError(f"Non-loopback bind refused: {host}")
    return ThreadingHTTPServer((host, port), _HardenedObservatoryHandler)


def _cmd_serve(args: argparse.Namespace) -> int:
    host = str(args.host).strip()
    if host not in ("127.0.0.1", "localhost", "::1"):
        sys.stderr.write(f"Refusing non-loopback bind host '{host}'. Only 127.0.0.1, localhost, or ::1 is permitted.\n")
        return 2
    port = int(args.port)
    if port < 0 or port > 65535:
        sys.stderr.write(f"Invalid port: {port}\n")
        return 2
    srv = make_observatory_server(host, port)
    actual_port = srv.server_address[1]
    print(f"Serving PANTOPTES Observatory at http://{host}:{actual_port}/PANTOGRAPHIA_OBSERVATORY.html (Ctrl+C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pantographia_cli", description="ZKAEDI PANTOGRAPHIA OMEGA v4.0 CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("build", help="Run full Phases 0..X build & verification").set_defaults(func=_cmd_build)
    sub.add_parser("verify", help="Run standalone independent verifier").set_defaults(func=_cmd_verify)
    sub.add_parser("status", help="Display release manifest summary & honest gap inventory").set_defaults(func=_cmd_status)

    sp = sub.add_parser("search", help="Search normalized endpoint registry")
    sp.add_argument("query", nargs="?", default="", help="Substring filter")
    sp.add_argument("--protocol", default="", help="Protocol filter (e.g., REST)")
    sp.add_argument("--limit", type=int, default=15, help="Max results (1..100)")
    sp.set_defaults(func=_cmd_search)

    sub.add_parser("wormholes", help="Display verified semantic substitutes & counterexamples").set_defaults(func=_cmd_wormholes)

    mp = sub.add_parser("mcp", help="Launch or smoke-test PANTOGRAPHIA MCP server")
    mp.add_argument("--smoke-test", action="store_true", help="Run JSON-RPC 2.0 smoke test and exit")
    mp.set_defaults(func=_cmd_mcp)

    sv = sub.add_parser("serve", help="Serve PANTOGRAPHIA_OBSERVATORY.html strictly on loopback")
    sv.add_argument("--host", default="127.0.0.1", help="Loopback bind address (127.0.0.1 / localhost / ::1)")
    sv.add_argument("--port", type=int, default=8799, help="TCP port (0..65535)")
    sv.set_defaults(func=_cmd_serve)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
