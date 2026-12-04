// ZKAEDI PANTOGRAPHIA v4.6 Hardened Go SDK & 1,024-Vector Differential Kernel
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"strings"
	"time"
)

func clampRange(v, lo, hi int32) int32 {
	if v < lo {
		return lo
	}
	if v > hi {
		return hi
	}
	return v
}

func wormholeWQ10(sQ10, dQ10, eQ10, mutA, mutB int32) int32 {
	if mutA != mutB || sQ10 < 0 || dQ10 < 0 || eQ10 < 0 {
		return 0
	}
	sc := clampRange(sQ10, 0, 1024)
	dc := clampRange(dQ10, 0, 1024)
	ec := clampRange(eQ10, 0, 1024)
	sd := (sc * dc) >> 10
	w := (sd * ec) >> 10
	if w > 1024 {
		return 1024
	}
	return w
}

func budgetReserveOk(spent, reserved, est, limit int32) int32 {
	if spent < 0 || reserved < 0 || est < 0 || limit < 0 {
		return 0
	}
	if spent > limit-reserved {
		return 0
	}
	if est > (limit - spent - reserved) {
		return 0
	}
	return 1
}

func eigScoreQ10(infoQ10, valQ10, confQ10, costQ10 int32) int32 {
	if infoQ10 < 0 || valQ10 < 0 || confQ10 < 0 || costQ10 < 0 {
		return 0
	}
	ic := clampRange(infoQ10, 0, 16384)
	vc := clampRange(valQ10, 0, 1024)
	cc := clampRange(confQ10, 0, 1024)
	mc := clampRange(costQ10, 0, 16384)
	num := (ic * vc) >> 10
	num = (num * cc) >> 10
	denom := 10 + (mc * 10)
	if denom <= 0 {
		return 0
	}
	return (num << 10) / denom
}

func httpGetJSON(client *http.Client, fullURL string) (any, error) {
	req, err := http.NewRequest("GET", fullURL, nil)
	if err != nil {
		return nil, err
	}
	req.Header.Set("Accept", "application/json")
	resp, err := client.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()
	if resp.StatusCode != 200 {
		return nil, fmt.Errorf("HTTP %d", resp.StatusCode)
	}
	body, err := io.ReadAll(io.LimitReader(resp.Body, 1<<20))
	if err != nil {
		return nil, err
	}
	var out any
	if err := json.Unmarshal(body, &out); err != nil {
		return nil, err
	}
	return out, nil
}

func main() {
	if len(os.Args) >= 3 && os.Args[1] == "--diff" {
		raw, err := os.ReadFile(os.Args[2])
		if err != nil {
			panic(err)
		}
		var vecs [][]int32
		if err := json.Unmarshal(raw, &vecs); err != nil {
			panic(err)
		}
		out := make([]int32, len(vecs))
		for i, v := range vecs {
			switch v[0] {
			case 0:
				out[i] = wormholeWQ10(v[1], v[2], v[3], v[4], v[5])
			case 1:
				out[i] = budgetReserveOk(v[1], v[2], v[3], v[4])
			default:
				out[i] = eigScoreQ10(v[1], v[2], v[3], v[4])
			}
		}
		b, _ := json.Marshal(out)
		fmt.Println(string(b))
		return
	}
	if len(os.Args) < 2 {
		fmt.Fprintln(os.Stderr, "Usage: pantographia_sdk_go <baseUrl> | --diff <vectors.json>")
		os.Exit(2)
	}
	u, err := url.Parse(os.Args[1])
	if err != nil || (u.Scheme != "http" && u.Scheme != "https") || u.User != nil {
		panic("Unsafe baseUrl")
	}
	base := strings.TrimRight(os.Args[1], "/")
	client := &http.Client{
		Timeout: 5 * time.Second,
		CheckRedirect: func(req *http.Request, via []*http.Request) error {
			return errors.New("Redirect blocked by SDK policy")
		},
	}
	health, err := httpGetJSON(client, base+"/health")
	if err != nil {
		panic(err)
	}
	itemsAny, err := httpGetJSON(client, base+"/v1/items?limit=1")
	if err != nil {
		panic(err)
	}
	itemsMap := itemsAny.(map[string]any)
	usd, err := httpGetJSON(client, base+"/v1/units/usd")
	if err != nil {
		panic(err)
	}
	res := map[string]any{
		"health":      health,
		"items_count": itemsMap["count"],
		"usd":         usd,
	}
	b, _ := json.Marshal(res)
	fmt.Println(string(b))
}
