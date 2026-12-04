"""Phase III — POLYGLOTTA: 12-Protocol Family Adapters & Conformance Runner.

Covers all 12 protocol families live:
REST, GraphQL, gRPC (node:http2 binary Protobuf), JSON-RPC, WebSocket, SSE,
MCP, A2A, SOAP, OData, MQTT, AMQP.
"""

from __future__ import annotations

import base64
import json
import os
import shutil
import socket
import struct
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

from .foundation import (
    AuthorizationPolicy,
    BudgetGovernor,
    EvidenceLedger,
    EvidenceLevel,
    SafeHttpClient,
    classify_sse_timing,
    utc_now_iso,
)
from .lab_servers import AmqpLabServer, HttpMultiLab, MqttLabServer, WSLabServer


class PolyglottaRunner:
    PROTOCOL_FAMILIES = (
        "REST",
        "GraphQL",
        "gRPC",
        "JSON-RPC",
        "WebSocket",
        "SSE",
        "MCP",
        "A2A",
        "MQTT",
        "AMQP",
        "SOAP",
        "OData",
    )

    def __init__(self, budget: BudgetGovernor, ledger: EvidenceLedger) -> None:
        self.budget = budget
        self.ledger = ledger

    def _run_http_protocols(
        self,
        client: SafeHttpClient,
        base_url: str,
        secondary_url: str,
    ) -> Dict[str, Dict[str, Any]]:
        results: Dict[str, Dict[str, Any]] = {}

        # 1. REST
        r_ok = client.request("GET", f"{base_url}/v1/items?limit=1", phase="discovery", bypass_rate_limit=True)
        r_sec = client.request("GET", f"{secondary_url}/v1/items?limit=1", phase="discovery", bypass_rate_limit=True)
        r_err = client.request("GET", f"{base_url}/v1/items?limit=bad", phase="schema", bypass_rate_limit=True)
        r_404 = client.request("GET", f"{base_url}/nonexistent", phase="discovery", bypass_rate_limit=True)
        rest_pass = (
            r_ok.get("status") == 200
            and r_sec.get("status") == 200
            and r_err.get("status") == 400
            and r_404.get("status") == 404
        )
        results["REST"] = {
            "protocol": "REST",
            "status": "VERIFIED" if rest_pass else "FAILED",
            "source_provenance": "LAB_FIXTURE",
            "evidence_level": int(EvidenceLevel.E4_REPRODUCED if rest_pass else EvidenceLevel.E1_OBSERVED),
            "success_test": {"status": r_ok.get("status"), "count": (r_ok.get("parsed_json") or {}).get("count")},
            "failure_test": {"bad_param_status": r_err.get("status"), "missing_route_status": r_404.get("status")},
            "reproduced_on_secondary": r_sec.get("status") == 200,
        }

        # 2. GraphQL
        g_intro = client.request(
            "POST", f"{base_url}/graphql",
            phase="schema",
            body_bytes=json.dumps({"query": "{ __schema { queryType { name } types { name kind } } }"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            bypass_rate_limit=True,
        )
        g_ok = client.request(
            "POST", f"{base_url}/graphql",
            phase="capabilities",
            body_bytes=json.dumps({"query": "{ ping }"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            bypass_rate_limit=True,
        )
        g_bad = client.request(
            "POST", f"{base_url}/graphql",
            phase="schema",
            body_bytes=json.dumps({"query": "{ unknownField }"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            bypass_rate_limit=True,
        )
        gql_pass = (
            g_intro.get("status") == 200
            and "__schema" in str(g_intro.get("parsed_json"))
            and g_ok.get("status") == 200
            and g_bad.get("status") == 400
        )
        results["GraphQL"] = {
            "protocol": "GraphQL",
            "status": "VERIFIED" if gql_pass else "FAILED",
            "source_provenance": "LAB_FIXTURE",
            "evidence_level": int(EvidenceLevel.E3_EXECUTED if gql_pass else EvidenceLevel.E1_OBSERVED),
            "success_test": {"introspection_types": len((((g_intro.get("parsed_json") or {}).get("data") or {}).get("__schema") or {}).get("types") or [])},
            "failure_test": {"unknown_field_status": g_bad.get("status")},
        }

        # 3. JSON-RPC
        j_disc = client.request(
            "POST", f"{base_url}/rpc", phase="discovery",
            body_bytes=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "rpc.discover", "params": {}}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, bypass_rate_limit=True,
        )
        j_ok = client.request(
            "POST", f"{base_url}/rpc", phase="capabilities",
            body_bytes=json.dumps({"jsonrpc": "2.0", "id": 2, "method": "math.add", "params": {"a": 19, "b": 23}}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, bypass_rate_limit=True,
        )
        j_err = client.request(
            "POST", f"{base_url}/rpc", phase="schema",
            body_bytes=json.dumps({"jsonrpc": "2.0", "id": 3, "method": "no.such.method", "params": {}}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, bypass_rate_limit=True,
        )
        jrpc_pass = (
            (j_ok.get("parsed_json") or {}).get("result") == 42
            and ((j_err.get("parsed_json") or {}).get("error") or {}).get("code") == -32601
            and "math.add" in str(j_disc.get("parsed_json"))
        )
        results["JSON-RPC"] = {
            "protocol": "JSON-RPC",
            "status": "VERIFIED" if jrpc_pass else "FAILED",
            "source_provenance": "LAB_FIXTURE",
            "evidence_level": int(EvidenceLevel.E3_EXECUTED if jrpc_pass else EvidenceLevel.E1_OBSERVED),
            "success_test": {"math_add": (j_ok.get("parsed_json") or {}).get("result")},
            "failure_test": {"error_code": ((j_err.get("parsed_json") or {}).get("error") or {}).get("code")},
        }

        # 4. SSE (live incremental vs fake buffered negative control)
        def _read_sse(path: str) -> Dict[str, Any]:
            resv = self.budget.reserve("capabilities", 0.0)
            req = urllib.request.Request(f"{base_url}{path}", method="GET")
            events: List[Dict[str, Any]] = []
            t0 = time.perf_counter()
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                ct = resp.headers.get("Content-Type", "")
                st = resp.status
                while True:
                    line = resp.readline(4096)
                    if not line:
                        break
                    s = line.decode("utf-8", errors="replace").strip()
                    if s.startswith("data:"):
                        events.append({"t_ms": round((time.perf_counter() - t0) * 1000.0, 3), "raw": s})
            self.budget.commit(resv, 0.0)
            return classify_sse_timing(st, ct, events)

        sse_live = _read_sse("/stream/live")
        sse_fake = _read_sse("/stream/fake")
        sse_pass = sse_live["incremental_streaming_verified"] and not sse_fake["incremental_streaming_verified"]
        results["SSE"] = {
            "protocol": "SSE",
            "status": "VERIFIED" if sse_pass else "FAILED",
            "source_provenance": "LAB_FIXTURE",
            "evidence_level": int(EvidenceLevel.E4_REPRODUCED if sse_pass else EvidenceLevel.E1_OBSERVED),
            "success_test": sse_live,
            "failure_test": sse_fake,
        }

        # 5. MCP
        m_init = client.request(
            "POST", f"{base_url}/mcp", phase="recon",
            body_bytes=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, bypass_rate_limit=True,
        )
        m_tools = client.request(
            "POST", f"{base_url}/mcp", phase="discovery",
            body_bytes=json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, bypass_rate_limit=True,
        )
        m_bad = client.request(
            "POST", f"{base_url}/mcp", phase="schema",
            body_bytes=json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/invalid", "params": {}}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, bypass_rate_limit=True,
        )
        mcp_pass = (
            "serverInfo" in str(m_init.get("parsed_json"))
            and "lab_echo" in str(m_tools.get("parsed_json"))
            and ((m_bad.get("parsed_json") or {}).get("error") or {}).get("code") == -32601
        )
        results["MCP"] = {
            "protocol": "MCP",
            "status": "VERIFIED" if mcp_pass else "FAILED",
            "source_provenance": "LAB_FIXTURE",
            "evidence_level": int(EvidenceLevel.E3_EXECUTED if mcp_pass else EvidenceLevel.E1_OBSERVED),
            "success_test": {"tools_discovered": len(((m_tools.get("parsed_json") or {}).get("result") or {}).get("tools") or [])},
            "failure_test": {"unknown_method_code": ((m_bad.get("parsed_json") or {}).get("error") or {}).get("code")},
        }

        # 6. A2A
        a_card = client.request("GET", f"{base_url}/.well-known/agent-card.json", phase="recon", bypass_rate_limit=True)
        a_task = client.request(
            "POST", f"{base_url}/a2a/tasks", phase="capabilities",
            body_bytes=json.dumps({"task_id": "t-101"}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, bypass_rate_limit=True,
        )
        a_bad = client.request(
            "POST", f"{base_url}/a2a/tasks", phase="schema",
            body_bytes=json.dumps({}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, bypass_rate_limit=True,
        )
        a2a_pass = (
            a_card.get("status") == 200
            and (a_task.get("parsed_json") or {}).get("status") == "completed"
            and a_bad.get("status") == 422
        )
        results["A2A"] = {
            "protocol": "A2A",
            "status": "VERIFIED" if a2a_pass else "FAILED",
            "source_provenance": "LAB_FIXTURE",
            "evidence_level": int(EvidenceLevel.E3_EXECUTED if a2a_pass else EvidenceLevel.E1_OBSERVED),
            "success_test": {"agent_name": (a_card.get("parsed_json") or {}).get("name"), "task_status": (a_task.get("parsed_json") or {}).get("status")},
            "failure_test": {"missing_task_id_status": a_bad.get("status")},
        }

        # 7. SOAP
        s_wsdl = client.request("GET", f"{base_url}/soap?wsdl", phase="discovery", bypass_rate_limit=True)
        s_ok = client.request(
            "POST", f"{base_url}/soap", phase="capabilities",
            body_bytes=b'<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body><Echo/></soap:Body></soap:Envelope>',
            headers={"Content-Type": "text/xml"}, bypass_rate_limit=True,
        )
        s_fault = client.request(
            "POST", f"{base_url}/soap", phase="schema",
            body_bytes=b"<bad/>",
            headers={"Content-Type": "text/xml"}, bypass_rate_limit=True,
        )
        soap_pass = (
            s_wsdl.get("status") == 200
            and "definitions" in s_wsdl.get("preview", "")
            and s_ok.get("status") == 200
            and s_fault.get("status") == 500
            and "Fault" in s_fault.get("preview", "")
        )
        results["SOAP"] = {
            "protocol": "SOAP",
            "status": "VERIFIED" if soap_pass else "FAILED",
            "source_provenance": "LAB_FIXTURE",
            "evidence_level": int(EvidenceLevel.E3_EXECUTED if soap_pass else EvidenceLevel.E1_OBSERVED),
            "success_test": {"wsdl_status": s_wsdl.get("status"), "echo_status": s_ok.get("status")},
            "failure_test": {"fault_status": s_fault.get("status")},
        }

        # 8. OData
        o_meta = client.request("GET", f"{base_url}/odata/$metadata", phase="discovery", bypass_rate_limit=True)
        o_top = client.request("GET", f"{base_url}/odata/Services?$top=1", phase="capabilities", bypass_rate_limit=True)
        o_base = client.request("GET", f"{base_url}/odata/Services?$top=2", phase="capabilities", bypass_rate_limit=True)
        odata_pass = (
            o_meta.get("status") == 200
            and "Edmx" in o_meta.get("preview", "")
            and len((o_top.get("parsed_json") or {}).get("value") or []) == 1
            and len((o_base.get("parsed_json") or {}).get("value") or []) == 2
        )
        results["OData"] = {
            "protocol": "OData",
            "status": "VERIFIED" if odata_pass else "FAILED",
            "source_provenance": "LAB_FIXTURE",
            "evidence_level": int(EvidenceLevel.E3_EXECUTED if odata_pass else EvidenceLevel.E1_OBSERVED),
            "success_test": {"top_1_count": len((o_top.get("parsed_json") or {}).get("value") or []), "top_2_count": len((o_base.get("parsed_json") or {}).get("value") or [])},
            "failure_test": {"metadata_verified": "Edmx" in o_meta.get("preview", "")},
        }
        return results

    def _run_websocket_lab(self) -> Dict[str, Any]:
        with WSLabServer() as ws:
            resv = self.budget.reserve("capabilities", 0.0)
            nonce = base64.b64encode(os.urandom(16)).decode("ascii")
            expected_accept = base64.b64encode(
                __import__("hashlib").sha1((nonce + WSLabServer.GUID).encode("ascii")).digest()
            ).decode("ascii")
            s = socket.create_connection(("127.0.0.1", ws.port), timeout=4.0)
            try:
                req = (
                    f"GET /ws HTTP/1.1\r\nHost: 127.0.0.1:{ws.port}\r\n"
                    f"Upgrade: websocket\r\nConnection: Upgrade\r\n"
                    f"Sec-WebSocket-Key: {nonce}\r\nSec-WebSocket-Version: 13\r\n\r\n"
                )
                s.sendall(req.encode("ascii"))
                hdr_bytes = s.recv(2048).decode("utf-8", errors="replace")
                handshake_ok = "101 Switching Protocols" in hdr_bytes and expected_accept in hdr_bytes

                payload = b"pantographia-ws"
                mask = os.urandom(4)
                masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
                frame = bytes([0x81, 0x80 | len(payload)]) + mask + masked
                s.sendall(frame)
                rhdr = s.recv(2)
                rlen = rhdr[1] & 0x7F
                rbody = s.recv(rlen).decode("utf-8", errors="replace")
                echo_ok = rbody == "echo:pantographia-ws"
            finally:
                s.close()
                self.budget.commit(resv, 0.0)

            # Negative control: missing Sec-WebSocket-Key -> 400
            s_bad = socket.create_connection(("127.0.0.1", ws.port), timeout=4.0)
            try:
                s_bad.sendall(f"GET /ws HTTP/1.1\r\nHost: 127.0.0.1:{ws.port}\r\n\r\n".encode("ascii"))
                bad_resp = s_bad.recv(1024).decode("utf-8", errors="replace")
                bad_ok = "400 Bad Request" in bad_resp
            finally:
                s_bad.close()

        ok = handshake_ok and echo_ok and bad_ok
        return {
            "protocol": "WebSocket",
            "status": "VERIFIED" if ok else "FAILED",
            "source_provenance": "LAB_FIXTURE",
            "evidence_level": int(EvidenceLevel.E3_EXECUTED if ok else EvidenceLevel.E1_OBSERVED),
            "success_test": {"handshake_101": handshake_ok, "echo_verified": echo_ok},
            "failure_test": {"missing_key_400": bad_ok},
        }

    def _run_mqtt_lab(self) -> Dict[str, Any]:
        with MqttLabServer() as mqtt:
            resv = self.budget.reserve("capabilities", 0.0)
            s = socket.create_connection(("127.0.0.1", mqtt.port), timeout=4.0)
            try:
                # MQTT 3.1.1 CONNECT packet
                var_hdr = b"\x00\x04MQTT\x04\x02\x00\x3c"
                cid = b"\x00\x0bpantographia"
                rem = len(var_hdr) + len(cid)
                s.sendall(bytes([0x10, rem]) + var_hdr + cid)
                connack = s.recv(4)
                conn_ok = connack == b"\x20\x02\x00\x00"
                s.sendall(b"\xc0\x00")
                pingresp = s.recv(2)
                ping_ok = pingresp == b"\xd0\x00"
            finally:
                s.close()
                self.budget.commit(resv, 0.0)

            # Negative control: invalid protocol header rejected with RC=1
            s_bad = socket.create_connection(("127.0.0.1", mqtt.port), timeout=4.0)
            try:
                s_bad.sendall(b"\x10\x08\x00\x04BADP\x04\x02")
                bad_ack = s_bad.recv(4)
                bad_ok = bad_ack == b"\x20\x02\x00\x01"
            finally:
                s_bad.close()

        ok = conn_ok and ping_ok and bad_ok
        return {
            "protocol": "MQTT",
            "status": "VERIFIED" if ok else "FAILED",
            "source_provenance": "LAB_FIXTURE",
            "evidence_level": int(EvidenceLevel.E3_EXECUTED if ok else EvidenceLevel.E1_OBSERVED),
            "success_test": {"connack_0": conn_ok, "pingresp": ping_ok},
            "failure_test": {"invalid_proto_rejected": bad_ok},
        }

    def _run_amqp_lab(self) -> Dict[str, Any]:
        with AmqpLabServer() as amqp:
            resv = self.budget.reserve("capabilities", 0.0)
            s = socket.create_connection(("127.0.0.1", amqp.port), timeout=4.0)
            try:
                s.sendall(AmqpLabServer.PROTO_HDR)
                frame = s.recv(64)
                ftype, chan, plen = struct.unpack("!BHI", frame[:7])
                cls_id, mth_id = struct.unpack("!HH", frame[7:11])
                start_ok = ftype == 1 and chan == 0 and cls_id == 10 and mth_id == 10 and frame[-1] == 0xCE
            finally:
                s.close()
                self.budget.commit(resv, 0.0)

            s_bad = socket.create_connection(("127.0.0.1", amqp.port), timeout=4.0)
            try:
                s_bad.sendall(b"BAD!\x00\x00\x00\x00")
                bad_hdr = s_bad.recv(8)
                bad_ok = bad_hdr == AmqpLabServer.PROTO_HDR
            finally:
                s_bad.close()

        ok = start_ok and bad_ok
        return {
            "protocol": "AMQP",
            "status": "VERIFIED" if ok else "FAILED",
            "source_provenance": "LAB_FIXTURE",
            "evidence_level": int(EvidenceLevel.E3_EXECUTED if ok else EvidenceLevel.E1_OBSERVED),
            "success_test": {"connection_start_frame": start_ok},
            "failure_test": {"bad_header_negotiation_rejected": bad_ok},
        }

    def _check_grpc(self) -> Dict[str, Any]:
        lab_js = Path(__file__).resolve().parent / "grpc_http2_lab.mjs"
        resv = self.budget.reserve("capabilities", 0.0)
        try:
            proc = subprocess.run(["node", str(lab_js)], capture_output=True, text=True, timeout=15)
        finally:
            self.budget.commit(resv, 0.0)

        if proc.returncode != 0 or not proc.stdout.strip():
            return {
                "protocol": "gRPC",
                "status": "FAILED",
                "reason": proc.stderr.strip()[:300] or "grpc_http2_lab failed",
                "source_provenance": "LAB_FIXTURE_HTTP2_NODE",
                "evidence_level": int(EvidenceLevel.E1_OBSERVED),
                "success_test": None,
                "failure_test": {"returncode": proc.returncode},
            }

        res = json.loads(proc.stdout.strip().splitlines()[-1])
        ok = bool(res.get("verified"))
        return {
            "protocol": "gRPC",
            "status": "VERIFIED" if ok else "FAILED",
            "source_provenance": "LAB_FIXTURE_HTTP2_NODE",
            "evidence_level": int(EvidenceLevel.E4_REPRODUCED if ok else EvidenceLevel.E1_OBSERVED),
            "success_test": {
                "transport": res.get("transport"),
                "reflection_services": res.get("reflection_services"),
                "unary_wormhole_q10": res.get("unary_wormhole_q10"),
            },
            "failure_test": {
                "unimplemented_grpc_status": res.get("unimplemented_grpc_status"),
                "malformed_frame_grpc_status": res.get("malformed_frame_grpc_status"),
            },
        }

    def run_all_protocols(self) -> Dict[str, Any]:
        with HttpMultiLab("v1", "lab-primary") as lab_p, HttpMultiLab("v1", "lab-secondary") as lab_s:
            policy = AuthorizationPolicy(
                policy_id="polyglotta_lab_policy",
                allowed_schemes=("http",),
                allowed_hosts=("127.0.0.1",),
                allowed_methods=("GET", "POST", "DELETE", "OPTIONS"),
                allow_loopback_http=True,
                allowed_loopback_ports=(lab_p.port, lab_s.port),
                allow_side_effects=True,
                allow_redirects=False,
            )
            client = SafeHttpClient(policy, self.budget, self.ledger, timeout=5.0, max_retries=1)
            matrix: Dict[str, Dict[str, Any]] = {}
            matrix.update(self._run_http_protocols(client, lab_p.base_url, lab_s.base_url))
            matrix["WebSocket"] = self._run_websocket_lab()
            matrix["MQTT"] = self._run_mqtt_lab()
            matrix["AMQP"] = self._run_amqp_lab()
            matrix["gRPC"] = self._check_grpc()

        for proto in self.PROTOCOL_FAMILIES:
            self.ledger.append("POLYGLOTTA_PROTOCOL_CHECK", {
                "protocol": proto,
                "status": matrix[proto]["status"],
                "evidence_level": matrix[proto]["evidence_level"],
            })

        verified_count = sum(1 for v in matrix.values() if v["status"] == "VERIFIED")
        not_supported_count = sum(1 for v in matrix.values() if v["status"] == "NOT_SUPPORTED")
        protocol_matrix = {
            "schema": "zkaedi.pantographia.protocol_matrix.v4",
            "generated_at": utc_now_iso(),
            "total_families": len(self.PROTOCOL_FAMILIES),
            "verified_families": verified_count,
            "not_supported_families": not_supported_count,
            "failed_families": sum(1 for v in matrix.values() if v["status"] == "FAILED"),
            "protocols": {k: matrix[k] for k in sorted(matrix.keys())},
        }
        capability_matrix = {
            "schema": "zkaedi.pantographia.capability_matrix.v4",
            "generated_at": utc_now_iso(),
            "capabilities": [
                {
                    "capability_id": f"proto:{k}",
                    "protocol": k,
                    "status": v["status"],
                    "evidence_level": v["evidence_level"],
                    "source_provenance": v.get("source_provenance", "LAB_FIXTURE"),
                }
                for k, v in sorted(matrix.items())
            ],
        }
        return {"protocol_matrix": protocol_matrix, "capability_matrix": capability_matrix}
