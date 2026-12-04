// ZKAEDI PANTOGRAPHIA v4.0 Hardened JavaScript SDK (E3+ Verified Contracts Only)
export class PantographiaClient {
  constructor(baseUrl) {
    const u = new URL(baseUrl);
    if (!["http:", "https:"].includes(u.protocol) || u.username || u.password) throw new Error("Unsafe baseUrl");
    this.baseUrl = baseUrl.replace(/\/+$/, "");
  }
  async _get(path) {
    const res = await fetch(`${this.baseUrl}${path}`, {
      headers: { Accept: "application/json" },
      redirect: "error",
      signal: AbortSignal.timeout(5000),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  }
  async getHealth() { return await this._get("/health"); }
  async listItems(limit = 2) {
    const lim = Math.max(1, Math.min(100, Math.trunc(Number(limit))));
    return await this._get(`/v1/items?limit=${lim}`);
  }
  async quoteUsd() { return await this._get("/v1/units/usd"); }
}
if (process.argv[2]) {
  const c = new PantographiaClient(process.argv[2]);
  const [health, items, usd] = await Promise.all([c.getHealth(), c.listItems(1), c.quoteUsd()]);
  console.log(JSON.stringify({ health, items_count: items.count, usd }));
}
