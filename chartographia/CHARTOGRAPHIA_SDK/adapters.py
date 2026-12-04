"""CHARTOGRAPHIA Protocol Adapter Registry, RFC 9110 Classifier & Safe Transport.

Covers 8 protocol families + legacy versioned x402/v1:
1. rest/v1 (OpenAPI / HTTP semantics + RFC 9110 404/405/429/500 classification)
2. jsonrpc/2.0
3. graphql/2021
4. sse/1.0 (real multi-chunk timing & incremental parser — defeats BOSS X)
5. websocket/rfc6455 (pure-stdlib WebSocket handshake + frame echo)
6. grpc-descriptor/v1
7. mcp/2025-06
8. x402/v2 (canonical PAYMENT-REQUIRED / PAYMENT-SIGNATURE / PAYMENT-RESPONSE; distinguishes x402/v1 X-Payment)
"""

from __future__ import annotations

import base64
import dataclasses
import hashlib
import http.client
import json
import os
import socket
import struct
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from .atlantis import AtlantisGate
from .constitution import ConstitutionalLedger, EvidenceLevel, Observation, RedactedReceipt
from .metron import BudgetLedger, CostStatus


@dataclasses.dataclass
class ProtocolAdapterSpec:
    adapter_id: str
    protocol_family: str
    spec_version: str
    transport: str
    streaming_semantics: str
    capability_probe_method: str
    error_envelope_rule: str
    maturity: str = "GA"

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)


class ProtocolAdapterRegistry:
    """Formal registry of protocol adapters powering CHARTOGRAPHIA."""

    def __init__(self) -> None:
        self.adapters: Dict[str, ProtocolAdapterSpec] = {
            "rest/v1": ProtocolAdapterSpec(
                adapter_id="rest/v1",
                protocol_family="REST/HTTP",
                spec_version="RFC 9110",
                transport="HTTP/1.1",
                streaming_semantics="request-response",
                capability_probe_method="differential_single_variable_probe",
                error_envelope_rule="Inspect JSON body keys (error, errors, ok=false, success=false) even on HTTP 200",
            ),
            "jsonrpc/2.0": ProtocolAdapterSpec(
                adapter_id="jsonrpc/2.0",
                protocol_family="JSON-RPC",
                spec_version="2.0",
                transport="HTTP POST JSON",
                streaming_semantics="request-response",
                capability_probe_method="jsonrpc_method_and_param_differential",
                error_envelope_rule="JSON-RPC error object (-32601/-32602/-32603) inside HTTP 200",
            ),
            "graphql/2021": ProtocolAdapterSpec(
                adapter_id="graphql/2021",
                protocol_family="GraphQL",
                spec_version="October 2021",
                transport="HTTP POST JSON",
                streaming_semantics="query/mutation",
                capability_probe_method="introspection_plus_execution_verification",
                error_envelope_rule="Top-level errors[] array in HTTP 200 indicates failure or partial error",
            ),
            "sse/1.0": ProtocolAdapterSpec(
                adapter_id="sse/1.0",
                protocol_family="Server-Sent Events",
                spec_version="WHATWG EventSource",
                transport="HTTP Chunked text/event-stream",
                streaming_semantics="incremental_server_push",
                capability_probe_method="inter_chunk_arrival_delta_verification",
                error_envelope_rule="event: error frame or single-burst buffered body fails incremental check",
            ),
            "websocket/rfc6455": ProtocolAdapterSpec(
                adapter_id="websocket/rfc6455",
                protocol_family="WebSocket",
                spec_version="RFC 6455",
                transport="TCP Upgrade 101",
                streaming_semantics="full_duplex_frames",
                capability_probe_method="101_accept_signature_plus_masked_frame_roundtrip",
                error_envelope_rule="Close frame >= 1002 or failed Sec-WebSocket-Accept digest",
            ),
            "grpc-descriptor/v1": ProtocolAdapterSpec(
                adapter_id="grpc-descriptor/v1",
                protocol_family="gRPC Descriptor Reflection",
                spec_version="v1alpha",
                transport="HTTP JSON Descriptor Reflection",
                streaming_semantics="unary_and_stream_metadata",
                capability_probe_method="service_descriptor_enumeration",
                error_envelope_rule="gRPC non-zero status code or reflection error",
            ),
            "mcp/2025-06": ProtocolAdapterSpec(
                adapter_id="mcp/2025-06",
                protocol_family="Model Context Protocol",
                spec_version="2025-06-18",
                transport="JSON-RPC over HTTP",
                streaming_semantics="tool_discovery_and_invocation",
                capability_probe_method="initialize_tools_list_and_call_verification",
                error_envelope_rule="JSON-RPC error or result.isError == true",
            ),
            "x402/v2": ProtocolAdapterSpec(
                adapter_id="x402/v2",
                protocol_family="x402 HTTP Payment Transport",
                spec_version="v2 (with v1 X-Payment explicitly segregated)",
                transport="HTTP 402 + PAYMENT-REQUIRED / PAYMENT-SIGNATURE / PAYMENT-RESPONSE",
                streaming_semantics="challenge_sign_settle",
                capability_probe_method="402_header_parse_eip712_domain_check_and_idempotent_settlement",
                error_envelope_rule="402 challenge mismatch or legacy X-Payment header deprecation",
            ),
        }

    def export_registry(self) -> Dict[str, Any]:
        return {
            "registry_version": "3.0.0",
            "adapter_count": len(self.adapters),
            "adapters": [a.to_dict() for a in self.adapters.values()],
            "legacy_compatibility_notes": {
                "x402/v1": "Uses X-Payment header; explicitly segregated from canonical x402/v2 PAYMENT-REQUIRED / PAYMENT-SIGNATURE / PAYMENT-RESPONSE headers."
            },
        }


def detect_semantic_error_envelope(status_code: int, body: Any) -> Tuple[bool, str]:
    """Fixes CART-F08 / BOSS IX: Detects application/semantic errors hidden inside HTTP 200."""
    if not isinstance(body, dict):
        return False, ""
    if body.get("ok") is False or body.get("success") is False:
        return True, str(body.get("error") or body.get("message") or "ok/success is false")
    if "error" in body and body["error"] not in (None, False, "", {}):
        return True, str(body["error"])
    errors = body.get("errors")
    if isinstance(errors, list) and len(errors) > 0:
        return True, f"{len(errors)} GraphQL/envelope errors"
    if str(body.get("status", "")).lower() in ("error", "failed", "rejected", "denied"):
        return True, f"status={body.get('status')}"
    if status_code >= 400:
        return True, f"http_{status_code}"
    return False, ""


def classify_http_observation(
    status_code: int,
    headers: Dict[str, str],
    body: Any,
    transport_error: Optional[str] = None,
) -> Tuple[str, str]:
    """Fixes CART-F03: Never promotes 500/429/transport errors or uncorroborated 404/405 to valid routes."""
    if transport_error is not None:
        return "TRANSPORT_FAILURE", transport_error

    lower_h = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
    if status_code >= 500:
        return "SERVER_ERROR_NON_EXISTENCE", f"HTTP {status_code} is NOT evidence of valid endpoint"
    if status_code == 429:
        ra = lower_h.get("retry-after", "missing")
        return "RATE_LIMITED", f"HTTP 429 Retry-After={ra} (never misclassify as schema or endpoint truth)"
    if status_code == 404:
        return "RFC9110_404_AMBIGUOUS", "RFC 9110 permits 404 to conceal forbidden resources or absent routes"
    if status_code == 405:
        allow = lower_h.get("allow", "")
        if allow:
            return "RFC9110_405_WITH_ALLOW", f"405 Method Not Allowed; Allow={allow}"
        return "RFC9110_405_NONCONFORMANT", "405 missing required RFC 9110 Allow header"
    if status_code == 402:
        if "payment-required" in lower_h:
            return "X402_V2_PAYMENT_REQUIRED", "Canonical x402 v2 PAYMENT-REQUIRED challenge observed"
        if "x-payment" in lower_h or (isinstance(body, dict) and body.get("x402Version") == 1):
            return "X402_V1_LEGACY_CHALLENGE", "Legacy x402 v1 challenge observed"
        return "HTTP_402_CHALLENGE", "402 challenge without recognized x402 headers"
    if 200 <= status_code < 300:
        sem_err, reason = detect_semantic_error_envelope(status_code, body)
        if sem_err:
            return "SEMANTIC_ERROR_IN_200", reason
        if lower_h.get("deprecation", "").lower() == "true" or "sunset" in lower_h:
            return "HTTP_2XX_DEPRECATED_WARNING", f"Deprecated route header Sunset={lower_h.get('sunset', '')}"
        return "HTTP_2XX_VALID", "2xx without semantic error envelope"
    if 400 <= status_code < 500:
        return f"HTTP_{status_code}_CLIENT_REJECTION", f"Client validation/auth status {status_code}"
    return f"HTTP_{status_code}_OTHER", ""


class SSEStreamValidator:
    """Real multi-chunk HTTP/1.1 incremental SSE verifier (CART-F09 / BOSS X)."""

    @staticmethod
    def probe_sse(url: str, timeout: float = 5.0, min_chunk_spread_ms: float = 20.0) -> Dict[str, Any]:
        parsed = urllib.parse.urlparse(url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = parsed.path or "/"
        if parsed.query:
            path = f"{path}?{parsed.query}"

        conn = http.client.HTTPConnection(host, port, timeout=timeout)
        t0 = time.perf_counter()
        events: List[Dict[str, Any]] = []
        raw_timestamps_ms: List[float] = []
        try:
            conn.request("GET", path, headers={"Accept": "text/event-stream", "Cache-Control": "no-cache", "Connection": "close"})
            resp = conn.getresponse()
            status = resp.status
            headers = {k: v for k, v in resp.getheaders()}
            ctype = headers.get("Content-Type", headers.get("content-type", ""))
            content_len = resp.length
            bytes_read = 0
            buf = b""
            while True:
                if content_len is not None and bytes_read >= content_len:
                    break
                line = resp.fp.readline(65536)
                if not line:
                    break
                bytes_read += len(line)
                buf += line
                if line in (b"\n", b"\r\n"):
                    block = buf.decode("utf-8", errors="replace").strip()
                    buf = b""
                    if block:
                        t_now = (time.perf_counter() - t0) * 1000.0
                        raw_timestamps_ms.append(round(t_now, 2))
                        events.append({"t_ms": round(t_now, 2), "raw": block})
            if buf.strip():
                t_now = (time.perf_counter() - t0) * 1000.0
                raw_timestamps_ms.append(round(t_now, 2))
                events.append({"t_ms": round(t_now, 2), "raw": buf.decode("utf-8", errors="replace").strip()})

            spread_ms = (max(raw_timestamps_ms) - min(raw_timestamps_ms)) if len(raw_timestamps_ms) >= 2 else 0.0
            is_incremental = (
                status == 200
                and "text/event-stream" in ctype.lower()
                and len(events) >= 2
                and spread_ms >= min_chunk_spread_ms
            )
            return {
                "status_code": status,
                "content_type": ctype,
                "event_count": len(events),
                "arrival_timestamps_ms": raw_timestamps_ms,
                "spread_ms": round(spread_ms, 2),
                "incremental_streaming_verified": is_incremental,
                "classification": "INCREMENTAL_SSE_VERIFIED" if is_incremental else "BUFFERED_OR_FAKE_SSE",
                "events": events,
            }
        finally:
            conn.close()


class WebSocketProbeClient:
    """Minimal pure-stdlib RFC 6455 WebSocket handshake + single masked text frame probe."""

    GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

    @classmethod
    def probe_ws(cls, url: str, message: str = "chartographia-ws-ping", timeout: float = 3.0) -> Dict[str, Any]:
        parsed = urllib.parse.urlparse(url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = parsed.path or "/ws"
        key_bytes = os.urandom(16)
        sec_key = base64.b64encode(key_bytes).decode("ascii")
        expected_accept = base64.b64encode(
            hashlib.sha1((sec_key + cls.GUID).encode("ascii")).digest()
        ).decode("ascii")

        sock = socket.create_connection((host, port), timeout=timeout)
        t0 = time.perf_counter()
        try:
            req = (
                f"GET {path} HTTP/1.1\r\n"
                f"Host: {host}:{port}\r\n"
                f"Upgrade: websocket\r\n"
                f"Connection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {sec_key}\r\n"
                f"Sec-WebSocket-Version: 13\r\n\r\n"
            )
            sock.sendall(req.encode("ascii"))
            raw_hdr = b""
            while b"\r\n\r\n" not in raw_hdr:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                raw_hdr += chunk
            hdr_text = raw_hdr.decode("utf-8", errors="replace")
            status_line = hdr_text.splitlines()[0] if hdr_text else ""
            accept_ok = expected_accept in hdr_text
            handshake_ok = ("101" in status_line) and accept_ok

            echo_text = ""
            if handshake_ok:
                payload = message.encode("utf-8")
                mask = os.urandom(4)
                header = bytearray([0x81, 0x80 | len(payload)]) + mask
                masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
                sock.sendall(bytes(header) + masked)

                frame_hdr = sock.recv(2)
                if len(frame_hdr) == 2:
                    length = frame_hdr[1] & 0x7F
                    if length == 126:
                        length = struct.unpack("!H", sock.recv(2))[0]
                    data = b""
                    while len(data) < length:
                        more = sock.recv(length - len(data))
                        if not more:
                            break
                        data += more
                    echo_text = data.decode("utf-8", errors="replace")

            latency_ms = (time.perf_counter() - t0) * 1000.0
            return {
                "handshake_ok": handshake_ok,
                "status_line": status_line,
                "accept_signature_valid": accept_ok,
                "sent_message": message,
                "echo_received": echo_text,
                "roundtrip_verified": handshake_ok and (message in echo_text),
                "latency_ms": round(latency_ms, 2),
            }
        finally:
            sock.close()


class SafeProbeClient:
    """Constitutional probe executor binding ATLANTIS -> METRON -> HTTP/Protocol -> SecretRedactor -> Ledger."""

    def __init__(
        self,
        ledger: ConstitutionalLedger,
        metron: BudgetLedger,
        atlantis: AtlantisGate,
        environment_id: str = "lab-primary",
    ):
        self.ledger = ledger
        self.metron = metron
        self.atlantis = atlantis
        self.environment_id = environment_id

    def request_json(
        self,
        protocol: str,
        method: str,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json_body: Any = None,
        is_mutating: bool = False,
        is_paid: bool = False,
        estimated_cost_usd: Optional[float] = None,
        purpose: str = "probe",
        timeout: float = 5.0,
    ) -> Tuple[int, Dict[str, str], Any, RedactedReceipt, Observation]:
        # 1. ATLANTIS authorization (raises AuthorizationViolationError BEFORE reservation/network)
        self.atlantis.authorize_request(method, url, is_mutating=is_mutating, is_paid=is_paid)

        # 2. METRON atomic reservation (raises BudgetExhaustedError BEFORE network)
        reservation = self.metron.reserve_atomic(purpose=purpose, estimated_cost_usd=estimated_cost_usd, calls=1)

        req_headers = {"Accept": "application/json", **(headers or {})}
        raw_data: Optional[bytes] = None
        if json_body is not None:
            raw_data = json.dumps(json_body).encode("utf-8")
            req_headers.setdefault("Content-Type", "application/json")

        req = urllib.request.Request(url=url, data=raw_data, headers=req_headers, method=method.upper())
        t0 = time.perf_counter()
        status_code = 0
        res_headers: Dict[str, str] = {}
        res_body: Any = None
        transport_err: Optional[str] = None

        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status_code = resp.status
                res_headers = dict(resp.headers.items())
                raw_bytes = resp.read()
                text = raw_bytes.decode("utf-8", errors="replace")
                try:
                    res_body = json.loads(text)
                except json.JSONDecodeError:
                    res_body = text
        except urllib.error.HTTPError as he:
            status_code = he.code
            res_headers = dict(he.headers.items()) if he.headers else {}
            text = he.read().decode("utf-8", errors="replace")
            try:
                res_body = json.loads(text)
            except json.JSONDecodeError:
                res_body = text
        except Exception as exc:
            transport_err = str(exc)
            status_code = 0
            res_body = {"transport_error": transport_err}

        latency_ms = (time.perf_counter() - t0) * 1000.0

        # 3. Inspect untrusted response for prompt injection (BOSS XIII)
        self.atlantis.inspect_response_untrusted(url, res_body)

        # 4. Commit METRON spend strictly using verified monetary vs unverified token rules (BOSS VII)
        actual_cost, cost_status, price_ev = self.metron.extract_monetary_cost_from_response(
            res_headers, res_body, fallback_cost_usd=0.0 if transport_err else reservation.estimated_cost_usd
        )
        if status_code == 429:
            self.metron.record_retry_after(res_headers.get("Retry-After"))

        # 5. Record redacted, signed receipt (CART-F07 / BOSS VI)
        receipt = self.ledger.record_receipt(
            protocol=protocol,
            method=method.upper(),
            target=url,
            request_headers=req_headers,
            request_body=json_body,
            status_code=status_code,
            response_headers=res_headers,
            response_body=res_body,
            latency_ms=latency_ms,
            environment_id=self.environment_id,
        )

        self.metron.commit(
            reservation_id=reservation.reservation_id,
            actual_cost_usd=actual_cost,
            cost_status=cost_status,
            receipt_id=receipt.receipt_id,
            pricing_evidence=price_ev,
            actual_calls=1,
        )

        # 6. Classify observation under RFC 9110 & semantic envelope guard (CART-F03, F08)
        outcome_class, detail = classify_http_observation(status_code, res_headers, res_body, transport_err)
        path = urllib.parse.urlparse(url).path
        obs = Observation(
            observation_id=f"obs_{len(self.ledger.observations) + 1:04d}",
            receipt_id=receipt.receipt_id,
            protocol=protocol,
            method=method.upper(),
            endpoint=path,
            status_code=status_code,
            outcome_class=outcome_class,
            evidence_level=EvidenceLevel.OBSERVED,
            details={"reason": detail, "cost_status": cost_status.value},
        )
        self.ledger.add_observation(obs)
        return status_code, res_headers, res_body, receipt, obs
