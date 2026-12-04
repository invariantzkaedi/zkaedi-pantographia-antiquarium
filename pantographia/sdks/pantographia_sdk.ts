// ZKAEDI PANTOGRAPHIA v4.0 Hardened TypeScript SDK (E3+ Verified Contracts Only)
export interface HealthResponse { status: string; env: string; version: string; }
export interface ItemsResponse { env: string; version: string; count: number; items: Array<Record<string, unknown>>; }

export class PantographiaClient {
  private readonly baseUrl: string;
  constructor(baseUrl: string) {
    const u = new URL(baseUrl);
    if (!["http:", "https:"].includes(u.protocol) || u.username || u.password) throw new Error("Unsafe baseUrl");
    this.baseUrl = baseUrl.replace(/\/+$/, "");
  }
  private async getJson<T>(path: string): Promise<T> {
    const res = await fetch(`${this.baseUrl}${path}`, {
      headers: { Accept: "application/json" },
      redirect: "error",
      signal: AbortSignal.timeout(5000),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return (await res.json()) as T;
  }
  async getHealth(): Promise<HealthResponse> { return await this.getJson<HealthResponse>("/health"); }
  async listItems(limit: number = 2): Promise<ItemsResponse> {
    const lim = Math.max(1, Math.min(100, Math.trunc(limit)));
    return await this.getJson<ItemsResponse>(`/v1/items?limit=${lim}`);
  }
  async quoteUsd(): Promise<Record<string, unknown>> { return await this.getJson<Record<string, unknown>>("/v1/units/usd"); }
}
if (process.argv[2]) {
  const c = new PantographiaClient(process.argv[2]);
  const health = await c.getHealth();
  const items = await c.listItems(1);
  const usd = await c.quoteUsd();
  console.log(JSON.stringify({ health, items_count: items.count, usd }));
}
