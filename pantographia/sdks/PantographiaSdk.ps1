param([Parameter(Mandatory=$true)][string]$BaseUrl)
$uri = [Uri]$BaseUrl
if ($uri.Scheme -notin @("http", "https") -or $uri.UserInfo) { throw "Unsafe BaseUrl" }
$BaseUrl = $BaseUrl.TrimEnd("/")
$health = Invoke-RestMethod -Uri "$BaseUrl/health" -Method GET -TimeoutSec 5 -MaximumRedirection 0
$items = Invoke-RestMethod -Uri "$BaseUrl/v1/items?limit=1" -Method GET -TimeoutSec 5 -MaximumRedirection 0
$usd = Invoke-RestMethod -Uri "$BaseUrl/v1/units/usd" -Method GET -TimeoutSec 5 -MaximumRedirection 0
[PSCustomObject]@{
  health = $health
  items_count = $items.count
  usd = $usd
} | ConvertTo-Json -Compress -Depth 5
