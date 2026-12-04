// End-to-End Local Verification Harness for Cloudflare Worker + Stripe/x402/BTC Payment Rails
import crypto from "node:crypto";
import worker from "./worker.mjs";

const { privateKey, publicKey } = crypto.generateKeyPairSync("ed25519");
const spkiDer = publicKey.export({ type: "spki", format: "der" });
const pubSpkiB64 = Buffer.from(spkiDer).toString("base64");
const stripeSecret = "whsec_zkaedi_test_secret_32bytes_min";

const env = {
  DEPLOYMENT_MODE: "READY_TO_DEPLOY_TESTED_LOCALLY",
  STRIPE_WEBHOOK_SECRET: stripeSecret,
  ED25519_PUBKEY_SPKI_B64: pubSpkiB64,
  PAYEE_BTC_ADDRESS: "bc1qzkaediantiquarium000000000000000000000000",
  PAYEE_BASE_USDC_ADDRESS: "0x1111111111111111111111111111111111111111"
};

function must(cond, msg) {
  if (!cond) throw new Error(`Edge payment check failed: ${msg}`);
}

// 1. Catalog
const catRes = await worker.fetch(new Request("https://edge.local/api/catalog"), env);
must(catRes.status === 200, "catalog status");
const cat = await catRes.json();
must(cat.products.length === 6, "catalog length");

// 2. x402 HTTP 402 Base USDC invoice
const xRes = await worker.fetch(new Request("https://edge.local/api/checkout/x402", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ sku: "antiquarium-commercial-studio" })
}), env);
must(xRes.status === 402, "x402 402 status");
must(xRes.headers.get("x-payment-protocol") === "x402-v2-base-usdc", "x402 header");
const xBody = await xRes.json();
must(xBody.maxAmountRequired === "49000000", "x402 atomic USDC amount");

// 3. Bitcoin BIP-21 quote
const btcRes = await worker.fetch(new Request("https://edge.local/api/checkout/btc", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ sku: "antiquarium-commercial-studio", btc_usd_reference: 98000 })
}), env);
must(btcRes.status === 200, "btc status");
const btcBody = await btcRes.json();
must(btcBody.bip21_uri.startsWith("bitcoin:bc1q"), "bip21 prefix");

// 4. Stripe Webhook HMAC verification + negative controls (tamper, replay window, duplicate event)
const whBody = JSON.stringify({ id: "evt_test_001", type: "checkout.session.completed", sku: "antiquarium-commercial-studio" });
const nowSec = Math.floor(Date.now() / 1000);
const goodMac = crypto.createHmac("sha256", stripeSecret).update(`${nowSec}.${whBody}`).digest("hex");
const whOk = await worker.fetch(new Request("https://edge.local/api/webhook/stripe", {
  method: "POST",
  headers: { "stripe-signature": `t=${nowSec},v1=${goodMac}` },
  body: whBody
}), env);
must(whOk.status === 200, "stripe valid webhook");

const whDup = await worker.fetch(new Request("https://edge.local/api/webhook/stripe", {
  method: "POST",
  headers: { "stripe-signature": `t=${nowSec},v1=${goodMac}` },
  body: whBody
}), env);
must(whDup.status === 409, "stripe replay blocked");

const whBad = await worker.fetch(new Request("https://edge.local/api/webhook/stripe", {
  method: "POST",
  headers: { "stripe-signature": `t=${nowSec},v1=${"0".repeat(64)}` },
  body: whBody
}), env);
must(whBad.status === 400, "stripe invalid HMAC rejected");

const oldTs = nowSec - 999;
const oldMac = crypto.createHmac("sha256", stripeSecret).update(`${oldTs}.${whBody}`).digest("hex");
const whOld = await worker.fetch(new Request("https://edge.local/api/webhook/stripe", {
  method: "POST",
  headers: { "stripe-signature": `t=${oldTs},v1=${oldMac}` },
  body: whBody
}), env);
must(whOld.status === 400, "stripe expired timestamp rejected");

// 5. Entitlement-gated download (403 unpaid vs 200 Ed25519-signed)
const dlUnpaid = await worker.fetch(new Request("https://edge.local/api/download/antiquarium-commercial-studio"), env);
must(dlUnpaid.status === 403, "unpaid commercial blocked");

const entStr = JSON.stringify({ order_id: "EDGE-001", sku: "antiquarium-commercial-studio", tier: "COMMERCIAL" });
const entSig = crypto.sign(null, Buffer.from(entStr, "utf8"), privateKey).toString("base64");
const dlPaid = await worker.fetch(new Request("https://edge.local/api/download/antiquarium-commercial-studio", {
  headers: { "x-antiquarium-entitlement": entStr, "x-antiquarium-signature": entSig }
}), env);
must(dlPaid.status === 200, "signed commercial download allowed");

console.log(JSON.stringify({
  EDGE_AND_PAYMENTS_TEST_PASSED: true,
  checks: ["catalog_200", "x402_402", "btc_bip21_200", "stripe_hmac_200", "stripe_replay_409", "stripe_tamper_400", "stripe_stale_400", "download_unpaid_403", "download_ed25519_200"]
}));
