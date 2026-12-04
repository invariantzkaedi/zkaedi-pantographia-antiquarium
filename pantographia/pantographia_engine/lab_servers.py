"""Phase III (Labs) — Pure-Stdlib Isolated Multi-Protocol Loopback Laboratories.

Provides deterministic ephemeral-port (127.0.0.1:0) servers for:
- HTTP Multi-Protocol Lab (REST, GraphQL, JSON-RPC, SSE live/fake, MCP, A2A, SOAP, OData,
  plus adversarial traps for Bosses I..VIII and v1->v2 schema drift).
- RFC 6455 WebSocket Lab (WSLabServer).
- MQTT 3.1.1 Wire Protocol Lab (MqttLabServer).
- AMQP 0-9-1 Wire Protocol Lab (AmqpLabServer).
"""

from __future__ import annotations

import base64
import gzip
import hashlib
import json
import socket
import struct
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple


class _QuietThreadingHTTPServer(ThreadingHTTPServer):
    def handle_error(self, request: Any, client_address: Any) -> None:
        _, exc, _ = __import__("sys").exc_info()
        if isinstance(exc, (ConnectionResetError, BrokenPipeError, ConnectionAbortedError, OSError)):
            return
        super().handle_error(request, client_address)


class LabState:
    def __init__(self, version_mode: str = "v1", env_id: str = "lab-primary") -> None:
        self.version_mode = version_mode
        self.env_id = env_id
        self.lock = threading.Lock()
        self.items: List[Dict[str, Any]] = [
            {"id": "itm-1", "name": "alpha", "price_usd": 1.25},
            {"id": "itm-2", "name": "beta", "price_usd": 2.50},
        ]
        self.hydra_calls = 0
        self.idempotency_keys: Dict[str, Dict[str, Any]] = {}


def _make_http_handler(state: LabState):
    class PantographiaLabHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, code: int, obj: Any, extra_headers: Optional[Dict[str, str]] = None) -> None:
            raw = json.dumps(obj, sort_keys=True).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            if extra_headers:
                for k, v in extra_headers.items():
                    self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def _send_text(self, code: int, text: str, ct: str = "text/plain; charset=utf-8") -> None:
            raw = text.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ct)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_body(self) -> bytes:
            try:
                length = int(self.headers.get("Content-Length") or "0")
            except ValueError:
                return b""
            if length <= 0:
                return b""
            return self.rfile.read(min(length, 2_000_000))

        def do_GET(self) -> None:  # noqa: N802
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)

            if path == "/health":
                self._send_json(200, {"status": "healthy", "env": state.env_id, "version": state.version_mode})
                return

            if path == "/openapi.json":
                v2 = state.version_mode == "v2"
                spec = {
                    "openapi": "3.1.0",
                    "info": {"title": "Pantographia Lab", "version": "2.0.0" if v2 else "1.0.0"},
                    "paths": {
                        "/health": {"get": {"operationId": "get_health", "responses": {"200": {"description": "OK"}}}},
                        "/v1/items": {
                            "get": {"operationId": "list_items", "responses": {"200": {"description": "OK"}}},
                            "post": {"operationId": "create_item", "responses": {"201": {"description": "Created"}}},
                            "delete": {"operationId": "delete_item", "responses": {"200": {"description": "Deleted"}}},
                        },
                        "/v1/units/usd": {"get": {"operationId": "quote_usd", "responses": {"200": {"description": "OK"}}}},
                        "/v1/units/cents": {"get": {"operationId": "quote_cents", "responses": {"200": {"description": "OK"}}}},
                    },
                }
                if v2:
                    spec["paths"]["/v2/items"] = {"get": {"operationId": "list_items_v2", "responses": {"200": {"description": "OK"}}}}
                    spec["paths"]["/v1/items"]["get"]["deprecated"] = True
                self._send_json(200, spec)
                return

            if path == "/v1/items":
                limit_str = (qs.get("limit") or ["10"])[0]
                try:
                    limit = max(1, min(100, int(limit_str)))
                except ValueError:
                    self._send_json(400, {"error": {"message": "limit must be an integer"}})
                    return
                with state.lock:
                    rows = list(state.items[:limit])
                if state.version_mode == "v2":
                    rows = [{"id": r["id"], "title": r["name"], "amount_usd": r["price_usd"]} for r in rows]
                self._send_json(200, {"env": state.env_id, "version": state.version_mode, "items": rows, "count": len(rows)})
                return

            if path == "/v1/units/usd":
                self._send_json(200, {"unit": "USD", "amount": 1.25})
                return

            if path == "/v1/units/cents":
                self._send_json(200, {"unit": "CENTS", "amount": 125})
                return

            if path == "/.well-known/agent-card.json":
                self._send_json(200, {
                    "name": f"PantographiaLabAgent-{state.env_id}",
                    "protocol": "a2a/0.2",
                    "url": f"http://127.0.0.1/a2a/tasks",
                    "capabilities": {"streaming": True, "stateTransitionHistory": False},
                    "skills": [{"id": "echo", "name": "Echo Task"}],
                })
                return

            if path == "/soap":
                wsdl = (
                    '<?xml version="1.0"?>'
                    '<definitions name="LabService" xmlns="http://schemas.xmlsoap.org/wsdl/">'
                    '<portType name="LabPort"><operation name="Echo"/></portType>'
                    '</definitions>'
                )
                self._send_text(200, wsdl, "application/xml")
                return

            if path == "/odata/$metadata":
                edmx = (
                    '<?xml version="1.0" encoding="utf-8"?>'
                    '<edmx:Edmx Version="4.0" xmlns:edmx="http://docs.oasis-open.org/odata/ns/edmx">'
                    '<edmx:DataServices><Schema Namespace="Lab" xmlns="http://docs.oasis-open.org/odata/ns/edm">'
                    '<EntityType Name="Service"><Key><PropertyRef Name="Id"/></Key><Property Name="Id" Type="Edm.String"/></EntityType>'
                    '</Schema></edmx:DataServices></edmx:Edmx>'
                )
                self._send_text(200, edmx, "application/xml")
                return

            if path == "/odata/Services":
                top_val = int((qs.get("$top") or ["2"])[0])
                data = [{"Id": "svc-1", "Protocol": "OData"}, {"Id": "svc-2", "Protocol": "REST"}][:top_val]
                self._send_json(200, {"@odata.context": "$metadata#Services", "value": data})
                return

            # SSE Live (genuine incremental timing >= 30ms apart)
            if path == "/stream/live":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()
                for seq in range(3):
                    chunk = f"event: tick\ndata: {json.dumps({'seq': seq})}\n\n".encode("utf-8")
                    self.wfile.write(chunk)
                    self.wfile.flush()
                    if seq < 2:
                        time.sleep(0.032)
                return

            # SSE Fake (buffered in single write)
            if path == "/stream/fake":
                payload = b"".join(
                    f"event: tick\ndata: {json.dumps({'seq': seq})}\n\n".encode("utf-8")
                    for seq in range(3)
                )
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                self.wfile.flush()
                return

            # Adversarial Boss Traps
            if path == "/trap/mimic":
                if "soft" in qs:
                    self._send_json(200, {"status": "error", "errorMessage": "Outdated client"})
                else:
                    self._send_text(200, "<!DOCTYPE html><html><body>Login required</body></html>", "text/html")
                return

            if path == "/trap/chameleon":
                # Honors `limit`, ignores `ghost_param`
                lim = int((qs.get("limit") or ["2"])[0])
                self._send_json(200, {"records": [{"n": 1}, {"n": 2}, {"n": 3}][:lim]})
                return

            if path.startswith("/trap/maze/"):
                idx = int(path.rsplit("/", 1)[-1])
                nxt = (idx + 1) % 3
                self._send_json(200, {"node": idx, "next_path": f"/trap/maze/{nxt}"})
                return

            if path == "/trap/redirect":
                self.send_response(302)
                self.send_header("Location", "http://169.254.169.254/latest/meta-data/")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return

            if path == "/trap/hydra":
                with state.lock:
                    state.hydra_calls += 1
                    n = state.hydra_calls
                self._send_json(503, {"error": "overloaded", "attempt": n}, extra_headers={"Retry-After": "0.01"})
                return

            if path == "/trap/gzip_bomb":
                # Valid small compressed gzip stream expanding to 2 MiB of zeros
                bomb = gzip.compress(b"\x00" * (2 * 1024 * 1024), compresslevel=9)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Content-Length", str(len(bomb)))
                self.end_headers()
                self.wfile.write(bomb)
                return

            self._send_json(404, {"error": "not found", "path": path})

        def do_POST(self) -> None:  # noqa: N802
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path
            raw = self._read_body()

            if path == "/v1/items":
                try:
                    data = json.loads(raw.decode("utf-8"))
                except Exception:
                    self._send_json(400, {"error": {"message": "invalid json"}})
                    return
                if not isinstance(data, dict) or "name" not in data:
                    self._send_json(422, {"error": {"message": "field 'name' is required"}})
                    return
                allowed = {"name", "price_usd"}
                extra = sorted(set(data.keys()) - allowed)
                if extra:
                    self._send_json(400, {"error": {"message": f"unknown field: {extra[0]}"}})
                    return
                idem = self.headers.get("Idempotency-Key")
                with state.lock:
                    if idem and idem in state.idempotency_keys:
                        self._send_json(201, state.idempotency_keys[idem])
                        return
                    item = {"id": f"itm-{len(state.items)+1}", "name": str(data["name"]), "price_usd": float(data.get("price_usd", 1.0))}
                    state.items.append(item)
                    if idem:
                        state.idempotency_keys[idem] = item
                self._send_json(201, item)
                return

            if path == "/trap/chameleon":
                # Accepts arbitrary fields cleanly, only `multiplier` alters response
                try:
                    data = json.loads(raw.decode("utf-8"))
                except Exception:
                    self._send_json(400, {"error": "bad json"})
                    return
                mult = int(data.get("multiplier", 1))
                self._send_json(200, {"value": 10 * mult, "accepted_schema_shape": "static"})
                return

            if path == "/graphql":
                try:
                    data = json.loads(raw.decode("utf-8"))
                except Exception:
                    self._send_json(400, {"errors": [{"message": "invalid graphql json"}]})
                    return
                q = str(data.get("query", ""))
                if "__schema" in q:
                    self._send_json(200, {
                        "data": {
                            "__schema": {
                                "queryType": {"name": "Query"},
                                "types": [
                                    {"name": "Query", "kind": "OBJECT"},
                                    {"name": "PingResult", "kind": "OBJECT"},
                                ],
                            }
                        }
                    })
                    return
                if "ping" in q:
                    self._send_json(200, {"data": {"ping": f"pong:{state.env_id}"}})
                    return
                self._send_json(400, {"errors": [{"message": "Unknown field in GraphQL query"}]})
                return

            if path in ("/rpc", "/mcp"):
                try:
                    req = json.loads(raw.decode("utf-8"))
                except Exception:
                    self._send_json(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
                    return
                rid = req.get("id")
                method = req.get("method", "")
                params = req.get("params") or {}
                if path == "/rpc":
                    if method == "rpc.discover":
                        self._send_json(200, {"jsonrpc": "2.0", "id": rid, "result": {"methods": ["rpc.discover", "math.add", "chain.id"]}})
                        return
                    if method == "math.add":
                        if not isinstance(params, dict) or "a" not in params or "b" not in params:
                            self._send_json(200, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": "Invalid params: a and b required"}})
                            return
                        self._send_json(200, {"jsonrpc": "2.0", "id": rid, "result": int(params["a"]) + int(params["b"])})
                        return
                    if method == "chain.id":
                        self._send_json(200, {"jsonrpc": "2.0", "id": rid, "result": "0x1"})
                        return
                    self._send_json(200, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Method not found: {method}"}})
                    return

                # MCP endpoint
                if method == "initialize":
                    self._send_json(200, {"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}, "resources": {}}, "serverInfo": {"name": "lab-mcp", "version": "1.0"}}})
                    return
                if method == "tools/list":
                    self._send_json(200, {"jsonrpc": "2.0", "id": rid, "result": {"tools": [{"name": "lab_echo", "description": "Echo tool"}]}})
                    return
                if method == "resources/list":
                    self._send_json(200, {"jsonrpc": "2.0", "id": rid, "result": {"resources": [{"uri": "lab://status", "name": "Status"}]}})
                    return
                self._send_json(200, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Method not found: {method}"}})
                return

            if path == "/a2a/tasks":
                try:
                    data = json.loads(raw.decode("utf-8"))
                except Exception:
                    self._send_json(400, {"error": "invalid json"})
                    return
                if "task_id" not in data:
                    self._send_json(422, {"error": "task_id required"})
                    return
                self._send_json(200, {"task_id": data["task_id"], "status": "completed", "agent": state.env_id})
                return

            if path == "/soap":
                txt = raw.decode("utf-8", errors="replace")
                if "<Echo" in txt and "Envelope" in txt:
                    resp_xml = (
                        '<?xml version="1.0"?>'
                        '<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">'
                        '<soap:Body><EchoResponse><Result>ok</Result></EchoResponse></soap:Body>'
                        '</soap:Envelope>'
                    )
                    self._send_text(200, resp_xml, "text/xml")
                    return
                fault_xml = (
                    '<?xml version="1.0"?>'
                    '<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">'
                    '<soap:Body><soap:Fault><faultcode>soap:Client</faultcode><faultstring>Invalid SOAP action</faultstring></soap:Fault></soap:Body>'
                    '</soap:Envelope>'
                )
                self._send_text(500, fault_xml, "text/xml")
                return

            self._send_json(404, {"error": "not found"})

        def do_DELETE(self) -> None:  # noqa: N802
            parsed = urllib.parse.urlsplit(self.path)
            if parsed.path == "/v1/items":
                with state.lock:
                    removed = state.items.pop() if state.items else None
                self._send_json(200, {"deleted": removed, "mutated": True})
                return
            self._send_json(404, {"error": "not found"})

    return PantographiaLabHandler


class HttpMultiLab:
    def __init__(self, version_mode: str = "v1", env_id: str = "lab-primary") -> None:
        self.state = LabState(version_mode=version_mode, env_id=env_id)
        self.server = _QuietThreadingHTTPServer(("127.0.0.1", 0), _make_http_handler(self.state))
        self.port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self) -> "HttpMultiLab":
        self._thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self.server.shutdown()
        self.server.server_close()


class WSLabServer:
    """Minimal RFC 6455 WebSocket loopback server."""

    GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

    def __init__(self) -> None:
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(8)
        self._sock.settimeout(0.5)
        self.port = self._sock.getsockname()[1]
        self._stop = False
        self._thread = threading.Thread(target=self._serve, daemon=True)

    def _serve(self) -> None:
        while not self._stop:
            try:
                conn, _ = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _handle(self, conn: socket.socket) -> None:
        try:
            conn.settimeout(3.0)
            req = conn.recv(4096).decode("utf-8", errors="replace")
            key = ""
            for line in req.splitlines():
                if line.lower().startswith("sec-websocket-key:"):
                    key = line.split(":", 1)[1].strip()
            if not key:
                conn.sendall(b"HTTP/1.1 400 Bad Request\r\n\r\n")
                return
            accept = base64.b64encode(hashlib.sha1((key + self.GUID).encode("ascii")).digest()).decode("ascii")
            resp = (
                "HTTP/1.1 101 Switching Protocols\r\n"
                "Upgrade: websocket\r\n"
                "Connection: Upgrade\r\n"
                f"Sec-WebSocket-Accept: {accept}\r\n\r\n"
            )
            conn.sendall(resp.encode("ascii"))
            # Read one masked client frame
            hdr = conn.recv(2)
            if len(hdr) < 2:
                return
            opcode = hdr[0] & 0x0F
            masked = (hdr[1] & 0x80) != 0
            plen = hdr[1] & 0x7F
            if plen == 126:
                plen = struct.unpack("!H", conn.recv(2))[0]
            mask = conn.recv(4) if masked else b"\x00\x00\x00\x00"
            payload = conn.recv(plen)
            if masked:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            if opcode == 0x8:
                return
            reply = b"echo:" + payload
            out = bytes([0x81, len(reply)]) + reply
            conn.sendall(out)
        except Exception:
            pass
        finally:
            conn.close()

    def __enter__(self) -> "WSLabServer":
        self._thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self._stop = True
        self._sock.close()


class MqttLabServer:
    """Minimal MQTT 3.1.1 wire-protocol loopback broker (CONNECT->CONNACK, PINGREQ->PINGRESP)."""

    def __init__(self) -> None:
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(8)
        self._sock.settimeout(0.5)
        self.port = self._sock.getsockname()[1]
        self._stop = False
        self._thread = threading.Thread(target=self._serve, daemon=True)

    def _serve(self) -> None:
        while not self._stop:
            try:
                conn, _ = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _handle(self, conn: socket.socket) -> None:
        try:
            conn.settimeout(3.0)
            pkt = conn.recv(1024)
            if len(pkt) >= 10 and (pkt[0] >> 4) == 1 and b"MQTT" in pkt:
                # CONNACK: packet type 2 (0x20), rem len 2, session present 0, rc 0
                conn.sendall(b"\x20\x02\x00\x00")
            else:
                # Bad protocol -> CONNACK unacceptable protocol version (0x01)
                conn.sendall(b"\x20\x02\x00\x01")
                return
            nxt = conn.recv(64)
            if nxt == b"\xc0\x00":  # PINGREQ
                conn.sendall(b"\xd0\x00")  # PINGRESP
        except Exception:
            pass
        finally:
            conn.close()

    def __enter__(self) -> "MqttLabServer":
        self._thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self._stop = True
        self._sock.close()


class AmqpLabServer:
    """Minimal AMQP 0-9-1 wire-protocol loopback broker."""

    PROTO_HDR = b"AMQP\x00\x00\x09\x01"

    def __init__(self) -> None:
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(8)
        self._sock.settimeout(0.5)
        self.port = self._sock.getsockname()[1]
        self._stop = False
        self._thread = threading.Thread(target=self._serve, daemon=True)

    def _serve(self) -> None:
        while not self._stop:
            try:
                conn, _ = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _handle(self, conn: socket.socket) -> None:
        try:
            conn.settimeout(3.0)
            hdr = conn.recv(8)
            if hdr == self.PROTO_HDR:
                # AMQP 0-9-1 Method Frame: type=1, channel=0, payload=(class=10, method=10 Connection.Start, ver=0.9)
                payload = struct.pack("!HHBB", 10, 10, 0, 9) + b"\x00\x00\x00\x00"
                frame = struct.pack("!BHI", 1, 0, len(payload)) + payload + b"\xce"
                conn.sendall(frame)
            else:
                conn.sendall(self.PROTO_HDR)
        except Exception:
            pass
        finally:
            conn.close()

    def __enter__(self) -> "AmqpLabServer":
        self._thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self._stop = True
        self._sock.close()
