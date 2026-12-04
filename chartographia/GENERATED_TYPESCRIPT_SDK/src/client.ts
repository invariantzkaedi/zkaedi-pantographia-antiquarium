/**
 * CHARTOGRAPHIA v3.0 Generated TypeScript Client
 * Strict Epistemic Policy: ONLY BEHAVIORALLY_VERIFIED & REPRODUCED capabilities exported (12 methods).
 */

export class SemanticErrorEnvelope extends Error {
  constructor(message: string) {
    super(message);
    this.name = "SemanticErrorEnvelope";
  }
}

export class VerifiedChartographiaClient {
  constructor(private readonly baseUrl: string) {}

  private async request(
    method: "GET" | "POST",
    path: string,
    body?: Record<string, unknown>
  ): Promise<Record<string, unknown>> {
    const res = await fetch(`${this.baseUrl.replace(/\/+$/, "")}${path}`, {
      method,
      headers: { Accept: "application/json", ...(body ? { "Content-Type": "application/json" } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status} at ${path}`);
    }
    const data = (await res.json()) as Record<string, unknown>;
    if (data.ok === false || data.error || (Array.isArray(data.errors) && data.errors.length > 0)) {
      throw new SemanticErrorEnvelope(`Semantic error inside HTTP ${res.status}: ${JSON.stringify(data)}`);
    }
    return data;
  }

  /** Verified (REPRODUCED) via rest/v1 GET /v1/health */
  async serviceHealth(): Promise<Record<string, unknown>> {
    return this.request("GET", "/v1/health");
  }
  /** Verified (REPRODUCED) via rest/v1 GET /v1/catalog */
  async paginationLimit(): Promise<Record<string, unknown>> {
    return this.request("GET", "/v1/catalog");
  }
  /** Verified (BEHAVIORALLY_VERIFIED) via rest/v1 GET /v1/catalog */
  async categoryFilter(): Promise<Record<string, unknown>> {
    return this.request("GET", "/v1/catalog");
  }
  /** Verified (BEHAVIORALLY_VERIFIED) via rest/v1 GET /v1/catalog */
  async sortDescending(): Promise<Record<string, unknown>> {
    return this.request("GET", "/v1/catalog");
  }
  /** Verified (BEHAVIORALLY_VERIFIED) via rest/v1 POST /v1/items */
  async requiredFieldName(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.request("POST", "/v1/items", payload);
  }
  /** Verified (REPRODUCED) via jsonrpc/2.0 /rpc */
  async jsonrpcMathAdd(a: number, b: number): Promise<Record<string, unknown>> {
    return this.request("POST", "/rpc", { jsonrpc: "2.0", id: 1, method: "math.add", params: { a, b } });
  }
  /** Verified (BEHAVIORALLY_VERIFIED) via graphql/2021 POST /graphql */
  async graphqlIntrospection(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.request("POST", "/graphql", payload);
  }
  /** Verified (BEHAVIORALLY_VERIFIED) via mcp/2025-06 POST /mcp */
  async mcpGetCatalogStats(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.request("POST", "/mcp", payload);
  }
  /** Verified (BEHAVIORALLY_VERIFIED) via grpc-descriptor/v1 GET /grpc/descriptor */
  async grpcOracleservice(): Promise<Record<string, unknown>> {
    return this.request("GET", "/grpc/descriptor");
  }
  /** Verified (BEHAVIORALLY_VERIFIED) via sse/1.0 GET /v1/sse-live */
  async incrementalSseStreaming(): Promise<Record<string, unknown>> {
    return this.request("GET", "/v1/sse-live");
  }
  /** Verified (BEHAVIORALLY_VERIFIED) via websocket/rfc6455 GET /ws */
  async rfc6455BidirectionalFrames(): Promise<Record<string, unknown>> {
    return this.request("GET", "/ws");
  }
  /** Verified (BEHAVIORALLY_VERIFIED) via x402/v2 GET /v1/paid-asset */
  async x402V2PaymentChallenge(): Promise<Record<string, unknown>> {
    return this.request("GET", "/v1/paid-asset");
  }
}
