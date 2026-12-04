// ZKAEDI PANTOGRAPHIA v4.0 Generated Go Contract (NOT_SUPPORTED_COMPILE: go not installed)
package pantographia
type HealthResponse struct { Status string `json:"status"`; Env string `json:"env"`; Version string `json:"version"` }
var ContractEndpoints = []string{"GET /health", "GET /v1/items", "GET /v1/units/usd"}
