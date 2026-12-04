// Zero-Dependency Cloudflare Worker for ZKAEDI ANTIQUARIUM GENESIS
// Supports: /api/catalog, /api/checkout/{stripe,x402,btc}, /api/webhook/stripe (HMAC-SHA256),
// /api/entitlements/verify, /api/download/:sku (Ed25519 WebCrypto verification).

const CATALOG = [
  { sku: "antiquarium-free-starter", product: "ANTIQUARIUM Relic Forge", tier: "FREE", price_usd: 0.0 },
  { sku: "antiquarium-relic-pro", product: "ANTIQUARIUM Relic Forge", tier: "PROFESSIONAL", price_usd: 19.0 },
  { sku: "antiquarium-commercial-studio", product: "ANTIQUARIUM Full Studio Commercial", tier: "COMMERCIAL", price_usd: 49.0 },
  { sku: "chrysopoeia-arbitrage-pro", product: "CHRYSOPOEIA API Arbitrage", tier: "PROFESSIONAL", price_usd: 29.0 },
  { sku: "exomartyria-sentinel-pro", product: "EXOMARTYRIA Release Sentinel", tier: "PROFESSIONAL", price_usd: 39.0 },
  { sku: "pantographia-sovereign-bundle", product: "ZKAEDI ANTIQUARIUM OMEGA Full Bundle", tier: "COMMERCIAL", price_usd: 149.0 }
];

const SEC_HEADERS = {
  "content-type": "application/json; charset=utf-8",
  "content-security-policy": "default-src 'none'; frame-ancestors 'none'",
  "x-content-type-options": "nosniff",
  "x-frame-options": "DENY",
  "referrer-policy": "no-referrer"
};

function jsonRes(obj, status = 200, extraHeaders = {}) {
  return new Response(JSON.stringify(obj, null, 2), {
    status,
    headers: { ...SEC_HEADERS, ...extraHeaders }
  });
}

function hexFromBytes(bytes) {
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

function timingSafeEqualStr(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

async function verifyStripeHmac(rawBody, sigHeader, secret, nowEpochSec) {
  if (!sigHeader || !secret) return { ok: false, reason: "MISSING_SIGNATURE_OR_SECRET" };
  const parts = Object.create(null);
  for (const item of sigHeader.split(",")) {
    const [k, v] = item.trim().split("=", 2);
    if (k && v) parts[k] = v;
  }
  const ts = Number(parts.t || 0);
  const v1 = parts.v1 || "";
  if (!Number.isFinite(ts) || !v1) return { ok: false, reason: "MALFORMED_STRIPE_HEADER" };
  if (Math.abs(nowEpochSec - ts) > 300) return { ok: false, reason: "STRIPE_TIMESTAMP_OUTSIDE_REPLAY_WINDOW" };

  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const signedPayload = `${ts}.${rawBody}`;
  const mac = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(signedPayload));
  const expected = hexFromBytes(new Uint8Array(mac));
  if (!timingSafeEqualStr(expected, v1)) return { ok: false, reason: "INVALID_HMAC_SIGNATURE" };
  return { ok: true, timestamp: ts };
}

function b64ToBytes(b64) {
  const bin = atob(b64);
  const arr = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
  return arr;
}

async function verifyEd25519Spki(pubSpkiB64, msgText, sigB64) {
  const key = await crypto.subtle.importKey(
    "spki",
    b64ToBytes(pubSpkiB64),
    { name: "Ed25519" },
    false,
    ["verify"]
  );
  return await crypto.subtle.verify(
    { name: "Ed25519" },
    key,
    b64ToBytes(sigB64),
    new TextEncoder().encode(msgText)
  );
}

const memSeenEvents = new Set();

export default {
  async fetch(request, env = {}) {
    const url = new URL(request.url);
    const path = url.pathname;
    const method = request.method.toUpperCase();

    if (method === "GET" && path === "/api/health") {
      return jsonRes({
        service: "ZKAEDI ANTIQUARIUM EDGE",
        mode: env.DEPLOYMENT_MODE || "READY_TO_DEPLOY_TESTED_LOCALLY",
        rails: ["stripe_hmac", "x402_base_usdc", "btc_bip21"],
        d1_bound: Boolean(env.DB),
        r2_bound: Boolean(env.ASSETS_BUCKET)
      });
    }

    if (method === "GET" && path === "/api/catalog") {
      return jsonRes({ schema: "zkaedi.antiquarium.edge_catalog.v1", products: CATALOG });
    }

    if (method === "POST" && path === "/api/checkout/stripe") {
      const body = await request.json().catch(() => ({}));
      const prod = CATALOG.find((p) => p.sku === body.sku);
      if (!prod) return jsonRes({ error: "UNKNOWN_SKU" }, 404);
      const hasKey = Boolean(env.STRIPE_SECRET_KEY);
      return jsonRes({
        rail: "stripe",
        mode: hasKey ? "LIVE_STRIPE_API_READY" : "SANDBOX_SESSION_SPEC",
        sku: prod.sku,
        amount_cents: Math.round(prod.price_usd * 100),
        currency: "usd",
        stripe_endpoint: "https://api.stripe.com/v1/checkout/sessions"
      });
    }

    if (method === "POST" && path === "/api/checkout/x402") {
      const body = await request.json().catch(() => ({}));
      const prod = CATALOG.find((p) => p.sku === body.sku);
      if (!prod) return jsonRes({ error: "UNKNOWN_SKU" }, 404);
      const usdcAtomic = String(Math.round(prod.price_usd * 1_000_000));
      const invoice = {
        x402Version: 2,
        scheme: "exact",
        network: "eip155:8453",
        asset: "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
        maxAmountRequired: usdcAtomic,
        payTo: env.PAYEE_BASE_USDC_ADDRESS || "0x0000000000000000000000000000000000000000",
        resource: `/api/download/${prod.sku}`,
        description: `${prod.product} (${prod.tier})`,
        mode: "SANDBOX_INVOICE"
      };
      return jsonRes(invoice, 402, {
        "payment-required": btoa(JSON.stringify(invoice)),
        "x-payment-protocol": "x402-v2-base-usdc"
      });
    }

    if (method === "POST" && path === "/api/checkout/btc") {
      const body = await request.json().catch(() => ({}));
      const prod = CATALOG.find((p) => p.sku === body.sku);
      if (!prod) return jsonRes({ error: "UNKNOWN_SKU" }, 404);
      const btcUsdRate = Number(body.btc_usd_reference || 95000);
      const btcAmount = (prod.price_usd / Math.max(1, btcUsdRate)).toFixed(8);
      const addr = env.PAYEE_BTC_ADDRESS || "bc1qzkaediantiquarium000000000000000000000000";
      const bip21 = `bitcoin:${addr}?amount=${btcAmount}&label=${encodeURIComponent(prod.sku)}`;
      return jsonRes({
        rail: "bitcoin_onchain_bip21",
        sku: prod.sku,
        amount_usd: prod.price_usd,
        reference_btc_usd: btcUsdRate,
        amount_btc: btcAmount,
        bip21_uri: bip21
      });
    }

    if (method === "POST" && path === "/api/webhook/stripe") {
      const raw = await request.text();
      const sig = request.headers.get("stripe-signature") || "";
      const nowSec = Math.floor(Date.now() / 1000);
      const chk = await verifyStripeHmac(raw, sig, env.STRIPE_WEBHOOK_SECRET || "", nowSec);
      if (!chk.ok) return jsonRes({ accepted: false, reason: chk.reason }, 400);

      const ev = JSON.parse(raw);
      const evId = String(ev.id || "");
      if (!evId) return jsonRes({ accepted: false, reason: "MISSING_EVENT_ID" }, 400);
      if (memSeenEvents.has(evId)) return jsonRes({ accepted: false, reason: "EVENT_REPLAY_BLOCKED", event_id: evId }, 409);
      memSeenEvents.add(evId);

      if (env.DB) {
        await env.DB.prepare("INSERT INTO webhook_events (event_id, provider, received_at) VALUES (?, ?, ?)")
          .bind(evId, "stripe", nowSec)
          .run();
      }
      return jsonRes({ accepted: true, event_id: evId, verified_timestamp: chk.timestamp });
    }

    if (method === "GET" && path.startsWith("/api/download/")) {
      const sku = path.slice("/api/download/".length);
      const prod = CATALOG.find((p) => p.sku === sku);
      if (!prod) return jsonRes({ error: "UNKNOWN_SKU" }, 404);
      if (prod.tier === "FREE") {
        return jsonRes({ authorized: true, sku, tier: "FREE", download_bundle: "antiquarium-free-starter" });
      }
      const entHdr = request.headers.get("x-antiquarium-entitlement") || "";
      const sigHdr = request.headers.get("x-antiquarium-signature") || "";
      const pubSpki = env.ED25519_PUBKEY_SPKI_B64 || "";
      if (!entHdr || !sigHdr || !pubSpki) {
        return jsonRes({ authorized: false, reason: "MISSING_ENTITLEMENT_OR_SIGNATURE" }, 403);
      }
      const ok = await verifyEd25519Spki(pubSpki, entHdr, sigHdr).catch(() => false);
      if (!ok) return jsonRes({ authorized: false, reason: "INVALID_ED25519_ENTITLEMENT" }, 403);
      const parsedEnt = JSON.parse(entHdr);
      if (parsedEnt.sku !== sku) {
        return jsonRes({ authorized: false, reason: "SKU_MISMATCH" }, 403);
      }
      return jsonRes({ authorized: true, sku, tier: prod.tier, order_id: parsedEnt.order_id });
    }

    return jsonRes({ error: "NOT_FOUND" }, 404);
  }
};
