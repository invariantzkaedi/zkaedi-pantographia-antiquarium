// Live HTTP/2 (h2c) + Binary Protobuf Wire gRPC Laboratory (Zero external packages)
import http2 from "node:http2";

function encodeVarint(n) {
  const out = [];
  let v = BigInt.asUintN(64, BigInt(n));
  while (v >= 0x80n) {
    out.push(Number((v & 0x7fn) | 0x80n));
    v >>= 7n;
  }
  out.push(Number(v));
  return Buffer.from(out);
}

function decodeVarint(buf, offset) {
  let res = 0n;
  let shift = 0n;
  let pos = offset;
  while (pos < buf.length) {
    const b = BigInt(buf[pos++]);
    res |= (b & 0x7fn) << shift;
    if ((b & 0x80n) === 0n) return { value: Number(BigInt.asIntN(32, res)), next: pos };
    shift += 7n;
  }
  throw new Error("Truncated varint");
}

function encodeStringField(fieldNo, str) {
  const sBuf = Buffer.from(str, "utf8");
  return Buffer.concat([encodeVarint((fieldNo << 3) | 2), encodeVarint(sBuf.length), sBuf]);
}

function encodeInt32Field(fieldNo, val) {
  return Buffer.concat([encodeVarint((fieldNo << 3) | 0), encodeVarint(val)]);
}

function decodeFields(buf) {
  const fields = {};
  let pos = 0;
  while (pos < buf.length) {
    const tag = decodeVarint(buf, pos);
    pos = tag.next;
    const fno = tag.value >> 3;
    const wt = tag.value & 7;
    if (wt === 0) {
      const val = decodeVarint(buf, pos);
      pos = val.next;
      fields[fno] = val.value;
    } else if (wt === 2) {
      const ln = decodeVarint(buf, pos);
      pos = ln.next;
      const slice = buf.subarray(pos, pos + ln.value);
      pos += ln.value;
      if (!fields[fno]) fields[fno] = [];
      fields[fno].push(slice.toString("utf8"));
    } else {
      throw new Error(`Unsupported wire type ${wt}`);
    }
  }
  return fields;
}

function wrapGrpcFrame(payload) {
  const hdr = Buffer.alloc(5);
  hdr.writeUInt8(0, 0);
  hdr.writeUInt32BE(payload.length, 1);
  return Buffer.concat([hdr, payload]);
}

function unwrapGrpcFrame(raw) {
  if (raw.length < 5) throw new Error("Frame shorter than 5 bytes");
  const flag = raw.readUInt8(0);
  const len = raw.readUInt32BE(1);
  if (flag !== 0 || raw.length !== 5 + len) {
    throw new Error(`Frame length mismatch: header=${len} actual=${raw.length - 5}`);
  }
  return raw.subarray(5);
}

function computeWormholeQ10(s, d, e, mutA, mutB) {
  if (mutA !== mutB || s < 0 || d < 0 || e < 0) return 0;
  const clamp = (v) => Math.max(0, Math.min(1024, v | 0));
  const sd = (clamp(s) * clamp(d)) >> 10;
  return Math.min(1024, (sd * clamp(e)) >> 10);
}

const server = http2.createServer();
server.on("stream", (stream, headers) => {
  const path = headers[":path"] || "";
  const chunks = [];
  stream.on("data", (c) => chunks.push(c));
  stream.on("end", () => {
    const raw = Buffer.concat(chunks);
    const sendGrpc = (status, msgPayload = Buffer.alloc(0), grpcMsg = "") => {
      stream.respond({ ":status": 200, "content-type": "application/grpc" }, { waitForTrailers: true });
      stream.on("wantTrailers", () => {
        const trailers = { "grpc-status": String(status) };
        if (grpcMsg) trailers["grpc-message"] = grpcMsg;
        stream.sendTrailers(trailers);
      });
      if (msgPayload.length > 0) stream.write(wrapGrpcFrame(msgPayload));
      stream.end();
    };

    try {
      const payload = unwrapGrpcFrame(raw);
      if (path === "/grpc.reflection.v1.ServerReflection/ServerReflectionInfo") {
        const reflResp = Buffer.concat([
          encodeStringField(1, "pantographia.v1.OracleService"),
          encodeStringField(1, "grpc.reflection.v1.ServerReflection"),
        ]);
        sendGrpc(0, reflResp);
      } else if (path === "/pantographia.v1.OracleService/ComputeWormhole") {
        const f = decodeFields(payload);
        const w = computeWormholeQ10(f[1] || 0, f[2] || 0, f[3] || 0, f[4] || 0, f[5] || 0);
        const respPb = Buffer.concat([encodeInt32Field(1, w), encodeStringField(2, "VERIFIED_HTTP2_PB")]);
        sendGrpc(0, respPb);
      } else {
        sendGrpc(12, Buffer.alloc(0), `Unimplemented method: ${path}`);
      }
    } catch (err) {
      sendGrpc(13, Buffer.alloc(0), err.message);
    }
  });
});

function grpcCall(client, path, frameBuf) {
  return new Promise((resolve, reject) => {
    const req = client.request({
      ":method": "POST",
      ":path": path,
      "content-type": "application/grpc",
      "te": "trailers",
    });
    const out = [];
    let statusHeaders = {};
    let trailers = {};
    req.on("response", (h) => { statusHeaders = h; });
    req.on("data", (d) => out.push(d));
    req.on("trailers", (t) => { trailers = t; });
    req.on("end", () => {
      resolve({
        httpStatus: statusHeaders[":status"],
        contentType: statusHeaders["content-type"],
        grpcStatus: trailers["grpc-status"],
        grpcMessage: trailers["grpc-message"] || "",
        body: Buffer.concat(out),
      });
    });
    req.on("error", reject);
    req.end(frameBuf);
  });
}

await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const { port } = server.address();
const client = http2.connect(`http://127.0.0.1:${port}`);

try {
  // 1. Server reflection discovery
  const rRefl = await grpcCall(client, "/grpc.reflection.v1.ServerReflection/ServerReflectionInfo", wrapGrpcFrame(encodeStringField(1, "list_services")));
  const reflFields = decodeFields(unwrapGrpcFrame(rRefl.body));

  // 2. Unary Protobuf RPC ComputeWormhole(900, 1024, 900, 0, 0) -> 791
  const reqPb = Buffer.concat([
    encodeInt32Field(1, 900),
    encodeInt32Field(2, 1024),
    encodeInt32Field(3, 900),
    encodeInt32Field(4, 0),
    encodeInt32Field(5, 0),
  ]);
  const rRpc = await grpcCall(client, "/pantographia.v1.OracleService/ComputeWormhole", wrapGrpcFrame(reqPb));
  const rpcFields = decodeFields(unwrapGrpcFrame(rRpc.body));

  // 3. Negative control: unimplemented RPC -> grpc-status 12
  const rUnimpl = await grpcCall(client, "/pantographia.v1.OracleService/MissingMethod", wrapGrpcFrame(Buffer.alloc(0)));

  // 4. Negative control: malformed frame length -> grpc-status 13
  const badFrame = Buffer.from([0, 0, 0, 0, 200, 1, 2]);
  const rBad = await grpcCall(client, "/pantographia.v1.OracleService/ComputeWormhole", badFrame);

  const verified = (
    rRefl.grpcStatus === "0" &&
    (reflFields[1] || []).includes("pantographia.v1.OracleService") &&
    rRpc.grpcStatus === "0" &&
    rpcFields[1] === 791 &&
    rUnimpl.grpcStatus === "12" &&
    rBad.grpcStatus === "13"
  );

  console.log(JSON.stringify({
    verified,
    transport: "HTTP/2 h2c + binary Protobuf + gRPC trailers",
    reflection_services: reflFields[1] || [],
    unary_wormhole_q10: rpcFields[1],
    unimplemented_grpc_status: rUnimpl.grpcStatus,
    malformed_frame_grpc_status: rBad.grpcStatus,
  }));
} finally {
  client.close();
  server.close();
}
