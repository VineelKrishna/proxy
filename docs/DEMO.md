# Proxy Server Demonstration Guide

This document provides step-by-step instructions for demonstrating all features of the Custom Network Proxy Server.


## Preparation

### Prerequisites

1. Python 3.7+ installed
2. Terminal/Command Prompt access
3. Internet connection
4. curl installed (or PowerShell on Windows)

### Setup

**Linux/Mac:**
```bash
# Navigate to project directory
cd proxy-project

# Verify Python installation
python --version

# Check project structure
ls -la
```

**Windows (PowerShell):**
```powershell
# Navigate to project directory
cd "c:\Users\vinee\Desktop\New folder"

# Verify Python installation
python --version

# Check project structure
Get-ChildItem
```

---

## Server Startup

### Start the Proxy Server

**Terminal 1 (Server):**
```bash
python src/proxy_server.py
```

**Expected Output:**
```
============================================================
CUSTOM NETWORK PROXY SERVER
============================================================
Listening on: 127.0.0.1:8888
Thread pool size: 10
Socket timeout: 30s
Caching: Enabled
Cache size: 50 MB
Cache TTL: 3600s
Filters loaded: 3 domains, 1 IPs, 1 wildcards
Logs directory: logs
============================================================

Proxy server is ready. Press Ctrl+C to stop.
```

**Screenshot Opportunity**: Capture the server startup screen showing configuration.

---

## Basic HTTP Forwarding

### Test 1: Simple GET Request

**Linux/Mac:**
```bash
curl -x http://localhost:8888 http://example.com
```

**Windows (PowerShell):**
```powershell
Invoke-WebRequest -Uri "http://example.com" -Proxy "http://localhost:8888" -UseBasicParsing | Select-Object -ExpandProperty Content
```

**Expected**: HTML content from example.com displayed.

**What to observe:**
- Server terminal shows request being processed
- Response received successfully
- Check `logs/access.log` for entry

### Test 2: GET with Status Code

**Linux/Mac:**
```bash
curl -x http://localhost:8888 -s -o /dev/null -w "Status: %{http_code}\n" http://example.com
```

**Windows (PowerShell):**
```powershell
$response = Invoke-WebRequest -Uri "http://example.com" -Proxy "http://localhost:8888" -UseBasicParsing
Write-Host "Status: $($response.StatusCode)"
```

**Expected**: `Status: 200`

### Test 3: Different Domain

**Linux/Mac:**
```bash
curl -x http://localhost:8888 http://httpbin.org/get
```

**Windows (PowerShell):**
```powershell
Invoke-WebRequest -Uri "http://httpbin.org/get" -Proxy "http://localhost:8888" -UseBasicParsing | Select-Object -ExpandProperty Content
```

**Expected**: JSON response from httpbin.org

### Test 4: POST Request

**Linux/Mac:**
```bash
curl -x http://localhost:8888 -X POST -d "name=test&value=demo" http://httpbin.org/post
```

**Windows (PowerShell):**
```powershell
$body = @{name="test"; value="demo"}
Invoke-WebRequest -Uri "http://httpbin.org/post" -Method POST -Body $body -Proxy "http://localhost:8888" -UseBasicParsing | Select-Object -ExpandProperty Content
```

**Expected**: JSON response showing posted data

**Screenshot Opportunity**: Show successful HTTP requests and responses.

---

## HTTPS Tunneling

### Test 1: HTTPS to Google

**Linux/Mac:**
```bash
curl -x http://localhost:8888 https://www.google.com
```

**Windows (PowerShell):**
```powershell
Invoke-WebRequest -Uri "https://www.google.com" -Proxy "http://localhost:8888" -UseBasicParsing | Select-Object StatusCode, StatusDescription
```

**Expected**: Google homepage HTML (or redirect)

**What to observe:**
- CONNECT method logged in access.log
- Encrypted traffic tunneled through proxy
- No inspection of HTTPS content

### Test 2: HTTPS to GitHub

**Linux/Mac:**
```bash
curl -x http://localhost:8888 https://www.github.com
```

**Windows (PowerShell):**
```powershell
Invoke-WebRequest -Uri "https://www.github.com" -Proxy "http://localhost:8888" -UseBasicParsing | Select-Object StatusCode
```

**Expected**: GitHub homepage HTML

### Test 3: HTTPS API Request

**Linux/Mac:**
```bash
curl -x http://localhost:8888 https://httpbin.org/get
```

**Windows (PowerShell):**
```powershell
Invoke-WebRequest -Uri "https://httpbin.org/get" -Proxy "http://localhost:8888" -UseBasicParsing | Select-Object -ExpandProperty Content
```

**Expected**: JSON response over HTTPS

**Screenshot Opportunity**: Show HTTPS requests working through proxy.

---

## Domain Blocking

### Test 1: Request to Blocked Domain

**Linux/Mac:**
```bash
curl -x http://localhost:8888 http://example-blocked.com
```

**Windows (PowerShell):**
```powershell
try {
    Invoke-WebRequest -Uri "http://example-blocked.com" -Proxy "http://localhost:8888" -UseBasicParsing
} catch {
    Write-Host "Status Code: $($_.Exception.Response.StatusCode.value__)"
    Write-Host "Error: Domain Blocked (403 Forbidden)"
}
```

**Expected Output:**
```html
<html><body><h1>403 Forbidden - Domain Blocked</h1></body></html>
```

**Status Code**: 403

**What to observe:**
- Request blocked before reaching destination
- Log shows "BLOCKED" action
- Error response returned to client

### Test 2: Wildcard Pattern Blocking

**Linux/Mac:**
```bash
curl -x http://localhost:8888 http://tracker.ads.example.com
```

**Windows (PowerShell):**
```powershell
try {
    Invoke-WebRequest -Uri "http://tracker.ads.example.com" -Proxy "http://localhost:8888" -UseBasicParsing
} catch {
    Write-Host "Blocked (matches *.ads.example.com pattern)"
}
```

**Expected**: 403 Forbidden (matches `*.ads.example.com` pattern)

### Test 3: Allowed Domain After Blocked

**Linux/Mac:**
```bash
curl -x http://localhost:8888 http://example.com
```

**Windows (PowerShell):**
```powershell
Invoke-WebRequest -Uri "http://example.com" -Proxy "http://localhost:8888" -UseBasicParsing | Select-Object StatusCode
```

**Expected**: 200 OK (to verify filtering doesn't block everything)

**Screenshot Opportunity**: Show 403 response for blocked domain.

---

## Caching Demonstration

### Test 1: First Request (Cache Miss)

**Linux/Mac:**
```bash
time curl -x http://localhost:8888 -s http://example.com > /dev/null
```

**Windows (PowerShell):**
```powershell
Measure-Command {
    Invoke-WebRequest -Uri "http://example.com" -Proxy "http://localhost:8888" -UseBasicParsing | Out-Null
}
```

**Note the time taken** (e.g., 0.5 seconds or 500 milliseconds)

**Check logs:**

**Linux/Mac:**
```bash
tail -n 1 logs/access.log
```

**Windows (PowerShell):**
```powershell
Get-Content logs\access.log -Tail 1
```

**Expected**: No `[CACHED]` marker

### Test 2: Second Request (Cache Hit)

**Linux/Mac:**
```bash
time curl -x http://localhost:8888 -s http://example.com > /dev/null
```

**Windows (PowerShell):**
```powershell
Measure-Command {
    Invoke-WebRequest -Uri "http://example.com" -Proxy "http://localhost:8888" -UseBasicParsing | Out-Null
}
```

**Note the time taken** (should be faster, e.g., 0.05 seconds or 50 milliseconds)

**Check logs:**

**Linux/Mac:**
```bash
tail -n 1 logs/access.log
```

**Windows (PowerShell):**
```powershell
Get-Content logs\access.log -Tail 1
```

**Expected**: `[CACHED]` marker present

### Test 3: Verify Cache Header

**Linux/Mac:**
```bash
curl -x http://localhost:8888 -I http://example.com | grep X-Cache
```

**Windows (PowerShell):**
```powershell
$response = Invoke-WebRequest -Uri "http://example.com" -Proxy "http://localhost:8888" -UseBasicParsing -Method Head
$response.Headers['X-Cache']
```

**Expected**: `X-Cache: HIT` or `HIT`

**Screenshot Opportunity**: Show timing difference and cache hit in logs.

---

## Concurrent Connections

### Test 1: Multiple Parallel Requests

**On Linux/Mac:**
```bash
bash tests/test_concurrent.sh
```

**On Windows (PowerShell):**
```powershell
1..10 | ForEach-Object -Parallel {
    Invoke-WebRequest -Uri "http://httpbin.org/delay/1" -Proxy "http://localhost:8888" -UseBasicParsing
}
```

**What to observe:**
- Multiple requests processed simultaneously
- Thread pool handling concurrent connections
- All requests complete successfully

### Test 2: Verify in Logs

**Linux/Mac:**
```bash
grep "httpbin.org/delay" logs/access.log | wc -l
```

**Windows (PowerShell):**
```powershell
(Get-Content logs\access.log | Select-String "httpbin.org/delay").Count
```

**Expected**: Count matches number of requests sent

**Screenshot Opportunity**: Show multiple concurrent requests completing.

---

## Log Inspection

### Access Log Format

**Linux/Mac:**
```bash
cat logs/access.log
```

**Windows (PowerShell):**
```powershell
Get-Content logs\access.log
```

**Example Entries:**
```
2026-01-07 23:15:30 - 127.0.0.1:54321 | ALLOWED | GET example.com/ | Status: 200 | Bytes: 1256
2026-01-07 23:15:31 - 127.0.0.1:54322 | ALLOWED | GET example.com/ | Status: 200 | Bytes: 1256 [CACHED]
2026-01-07 23:15:32 - 127.0.0.1:54323 | BLOCKED | GET example-blocked.com/ | Status: 403 | Bytes: 0
2026-01-07 23:15:33 - 127.0.0.1:54324 | ALLOWED | CONNECT www.google.com:443 | Status: 200 | Bytes: 0
```

**What to observe:**
- Timestamp for each request
- Client IP and port
- Action (ALLOWED/BLOCKED)
- HTTP method and destination
- Status code and bytes transferred
- Cache hit indicator

### Error Log

**Linux/Mac:**
```bash
cat logs/error.log
```

**Windows (PowerShell):**
```powershell
Get-Content logs\error.log
```

**Should be empty or contain only informational messages if all tests passed.**

**Screenshot Opportunity**: Show well-formatted access log with various request types.

---

## Metrics and Statistics

### Stop the Server

**In Server Terminal (Terminal 1):**
Press `Ctrl+C`

**Expected Output:**
```
[Server] Shutdown signal received, stopping server...
[Server] Stopping proxy server...
[Server] Waiting for worker threads to finish...

[Server] Final Statistics:
==================================================
PROXY SERVER METRICS
==================================================
Total Requests:    25
Blocked Requests:  3
Cache Hits:        8
Cache Misses:      14
Errors:            0
==================================================

Cache Statistics:
  Entries: 5
  Size: 3.45 MB
  Hit Rate: 36.36%
  Evictions: 0

[Server] Proxy server stopped.
```

**What to observe:**
- Total request count
- Number of blocked requests
- Cache hit rate
- No errors (if tests ran successfully)

**Screenshot Opportunity**: Capture final statistics display.

---

## Video Recording Guidelines

### Recommended Structure (< 3 minutes)

**Segment 1: Introduction (15 seconds)**
- Show project structure
- Highlight key files
- Brief overview of features

**Segment 2: Server Startup (15 seconds)**
- Start proxy server
- Show configuration details
- Highlight filters loaded

**Segment 3: HTTP Forwarding (30 seconds)**
- Execute 2-3 HTTP requests
- Show responses
- Check access log

**Segment 4: HTTPS Tunneling (30 seconds)**
- Execute HTTPS request
- Show CONNECT in logs
- Verify encrypted traffic works

**Segment 5: Domain Blocking (30 seconds)**
- Request blocked domain
- Show 403 response
- Highlight BLOCKED in logs

**Segment 6: Caching (30 seconds)**
- First request (cache miss)
- Second request (cache hit)
- Show timing difference
- Display [CACHED] in logs

**Segment 7: Concurrent Requests (20 seconds)**
- Run concurrent test script
- Show multiple requests completing
- Display log entries

**Segment 8: Metrics & Conclusion (20 seconds)**
- Stop server with Ctrl+C
- Show final statistics
- Highlight cache hit rate

### Recording Tips

1. **Use screen recording software**: OBS Studio, QuickTime, or Windows Game Bar
2. **Clean terminal**: Clear terminal before starting
3. **Readable font size**: Increase terminal font for visibility
4. **Narration**: Explain what you're doing (optional but helpful)
5. **Smooth transitions**: Don't rush between commands
6. **Show results**: Let responses display fully before moving on
7. **Highlight key points**: Point out important log entries

### Alternative: Terminal Recording

Use `asciinema` for terminal-only recording:

```bash
# Install asciinema
pip install asciinema

# Start recording
asciinema rec demo.cast

# Perform demonstration
# ... run all tests ...

# Stop recording
exit

# Play back
asciinema play demo.cast
```

---

## Quick Demo Script

For a rapid demonstration, run these commands in sequence:

**Linux/Mac:**
```bash
# Terminal 1: Start server
python src/proxy_server.py

# Terminal 2: Run tests
# HTTP
curl -x http://localhost:8888 http://example.com

# HTTPS
curl -x http://localhost:8888 https://www.google.com

# Blocked
curl -x http://localhost:8888 http://example-blocked.com

# Caching (run twice)
curl -x http://localhost:8888 http://httpbin.org/get
curl -x http://localhost:8888 http://httpbin.org/get

# Check logs
tail -n 10 logs/access.log

# Terminal 1: Stop server (Ctrl+C)
# View statistics
```

**Windows (PowerShell):**
```powershell
# Terminal 1: Start server
python src/proxy_server.py

# Terminal 2: Run tests
# HTTP
Invoke-WebRequest -Uri "http://example.com" -Proxy "http://localhost:8888" -UseBasicParsing

# HTTPS
Invoke-WebRequest -Uri "https://www.google.com" -Proxy "http://localhost:8888" -UseBasicParsing

# Blocked (will show error - expected)
try { Invoke-WebRequest -Uri "http://example-blocked.com" -Proxy "http://localhost:8888" -UseBasicParsing } catch { "Blocked!" }

# Caching (run twice)
Invoke-WebRequest -Uri "http://httpbin.org/get" -Proxy "http://localhost:8888" -UseBasicParsing
Invoke-WebRequest -Uri "http://httpbin.org/get" -Proxy "http://localhost:8888" -UseBasicParsing

# Check logs
Get-Content logs\access.log -Tail 10

# Terminal 1: Stop server (Ctrl+C)
# View statistics
```

---

## Troubleshooting Demo Issues

### Issue: Port already in use
**Solution**: Change port in `config/proxy_config.json` to 8889 or another free port.

### Issue: curl not found
**Solution**: Use PowerShell's `Invoke-WebRequest` or install curl.

### Issue: Connection refused
**Solution**: Verify server is running and listening on correct port.

### Issue: Blocked domain not blocking
**Solution**: Restart server to reload filter rules.

---

## Sample Screenshots to Include

1. **Server startup screen** with configuration
2. **Successful HTTP request** with response
3. **HTTPS request** working through proxy
4. **403 Forbidden** response for blocked domain
5. **Access log** showing different request types
6. **Cache hit** with [CACHED] marker
7. **Concurrent requests** completing
8. **Final statistics** after shutdown

---

## Presentation Tips

- **Explain the architecture** briefly before demo
- **Highlight key features** as you demonstrate them
- **Show the logs** to prove functionality
- **Emphasize the metrics** at the end
- **Mention potential extensions** in conclusion

---

**Good luck with your demonstration! 🎬**
