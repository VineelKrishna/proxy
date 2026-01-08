# Test scripts for Windows PowerShell
# Basic HTTP forwarding tests

$PROXY = "http://localhost:8888"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Basic HTTP Forwarding Tests (Windows)" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Test 1: Simple GET request" -ForegroundColor Yellow
Write-Host "----------------------------"
try {
    $response = Invoke-WebRequest -Uri "http://example.com" -Proxy $PROXY -UseBasicParsing
    Write-Host "Status: $($response.StatusCode)" -ForegroundColor Green
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
}
Write-Host ""

Write-Host "Test 2: GET request to httpbin" -ForegroundColor Yellow
Write-Host "-------------------------------"
try {
    $response = Invoke-WebRequest -Uri "http://httpbin.org/get" -Proxy $PROXY -UseBasicParsing
    Write-Host "Status: $($response.StatusCode)" -ForegroundColor Green
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
}
Write-Host ""

Write-Host "Test 3: POST request with data" -ForegroundColor Yellow
Write-Host "-------------------------------"
try {
    $body = @{test="data"} | ConvertTo-Json
    $response = Invoke-WebRequest -Uri "http://httpbin.org/post" -Method POST -Body $body -Proxy $PROXY -UseBasicParsing
    Write-Host "Status: $($response.StatusCode)" -ForegroundColor Green
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
}
Write-Host ""

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Basic tests completed!" -ForegroundColor Cyan
Write-Host "Check logs\access.log for details" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
