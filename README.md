# Custom Network Proxy Server

A high-performance forward HTTP/HTTPS proxy server with advanced features including domain filtering, LRU caching, comprehensive logging, and concurrent connection handling.

## 🌟 Features

- **HTTP/HTTPS Support**: Full support for HTTP requests and HTTPS tunneling via CONNECT method
- **Concurrent Handling**: Thread pool architecture for efficient handling of multiple simultaneous connections
- **Domain Filtering**: Block specific domains, IPs, and wildcard patterns (e.g., `*.ads.example.com`)
- **LRU Caching**: Intelligent response caching with configurable size limits and TTL
- **Comprehensive Logging**: Detailed access and error logs with metrics tracking
- **Graceful Shutdown**: Proper signal handling (SIGINT/SIGTERM) with statistics reporting
- **Configurable**: JSON-based configuration for all server parameters
- **Pure Python**: No external dependencies - uses only Python standard library

## 🎥 Demo Video

Watch the full demonstration of the proxy server in action:

[View Demo Video](https://drive.google.com/file/d/1RDUFFKSil4s-qy-wVwZRMY0tM4nuGOwd/view?usp=sharing)

## 📋 Requirements

- Python 3.7 or higher

## 🚀 Quick Start

### 1. Installation

**Linux/Mac:**
```bash
# Clone or download the project
cd proxy-project
```

**Windows:**
```powershell
# Navigate to project directory
cd proxy-project
```

No external dependencies required - uses only Python standard library.

### 2. Start the Proxy Server

```bash
# Start with default configuration
python src/proxy_server.py

# Or specify a custom config file
python src/proxy_server.py config/my_config.json
```

The server will start on `127.0.0.1:8888` by default.

### 3. Configure Your Client

**Using curl (Linux/Mac):**
```bash
# HTTP request
curl -x http://localhost:8888 http://example.com

# HTTPS request
curl -x http://localhost:8888 https://www.google.com
```

**Using PowerShell (Windows):**
```powershell
# HTTP request
Invoke-WebRequest -Uri "http://example.com" -Proxy "http://localhost:8888" -UseBasicParsing

# HTTPS request
Invoke-WebRequest -Uri "https://www.google.com" -Proxy "http://localhost:8888" -UseBasicParsing
```

**Using web browser:**
1. Open browser settings
2. Navigate to Network/Proxy settings
3. Set HTTP Proxy: `127.0.0.1`, Port: `8888`
4. Set HTTPS Proxy: `127.0.0.1`, Port: `8888`

**Using environment variables:**

*Linux/Mac:*
```bash
export http_proxy="http://localhost:8888"
export https_proxy="http://localhost:8888"
```

*Windows (PowerShell):*
```powershell
$env:HTTP_PROXY="http://localhost:8888"
$env:HTTPS_PROXY="http://localhost:8888"
```

## ⚙️ Configuration

Edit `config/proxy_config.json` to customize server behavior:

```json
{
  "host": "127.0.0.1",           // Listening address
  "port": 8888,                   // Listening port
  "thread_pool_size": 10,         // Number of worker threads
  "socket_timeout": 30,           // Socket timeout in seconds
  "blocked_domains_file": "config/blocked_domains.txt",
  "enable_caching": true,         // Enable/disable caching
  "cache_size_mb": 50,            // Maximum cache size
  "cache_ttl_seconds": 3600,      // Cache entry lifetime
  "log_directory": "logs",        // Log file location
  "log_rotation_mb": 10           // Log rotation size
}
```

### Domain Filtering

Edit `config/blocked_domains.txt` to block specific domains:

```
# Blocked domains (one per line)
example-blocked.com
malicious-site.org

# Wildcard patterns
*.ads.example.com
*.tracker.com

# IP addresses
192.0.2.5
```

## 🧪 Testing

### Run All Tests

**On Linux/Mac (using bash):**
```bash
# Make scripts executable
chmod +x tests/*.sh

# Run individual test suites
./tests/test_basic.sh        # Basic HTTP forwarding
./tests/test_https.sh        # HTTPS tunneling
./tests/test_filtering.sh    # Domain blocking
./tests/test_concurrent.sh   # Concurrent connections
```

**On Windows (using PowerShell):**
```powershell
# Run basic tests
.\tests\test_basic.ps1
```

### Manual Testing Examples

**Linux/Mac (curl):**
```bash
# Test basic GET request
curl -x http://localhost:8888 http://example.com

# Test HTTPS tunneling
curl -x http://localhost:8888 https://www.github.com

# Test POST request
curl -x http://localhost:8888 -X POST -d "key=value" http://httpbin.org/post

# Test blocked domain (should return 403)
curl -x http://localhost:8888 http://example-blocked.com

# Test caching (second request should be faster)
time curl -x http://localhost:8888 http://example.com
time curl -x http://localhost:8888 http://example.com
```

**Windows (PowerShell):**
```powershell
# Test basic GET request
Invoke-WebRequest -Uri "http://example.com" -Proxy "http://localhost:8888" -UseBasicParsing

# Test HTTPS tunneling
Invoke-WebRequest -Uri "https://www.github.com" -Proxy "http://localhost:8888" -UseBasicParsing

# Test POST request
$body = @{key="value"}
Invoke-WebRequest -Uri "http://httpbin.org/post" -Method POST -Body $body -Proxy "http://localhost:8888" -UseBasicParsing

# Test blocked domain (should return 403)
try {
    Invoke-WebRequest -Uri "http://example-blocked.com" -Proxy "http://localhost:8888" -UseBasicParsing
} catch {
    Write-Host "Blocked: 403 Forbidden"
}

# Test caching (second request should be faster)
Measure-Command { Invoke-WebRequest -Uri "http://example.com" -Proxy "http://localhost:8888" -UseBasicParsing | Out-Null }
Measure-Command { Invoke-WebRequest -Uri "http://example.com" -Proxy "http://localhost:8888" -UseBasicParsing | Out-Null }
```

## 📊 Monitoring and Logs

### Log Files

- **Access Log**: `logs/access.log` - All requests with status, bytes transferred, and cache hits
- **Error Log**: `logs/error.log` - Errors and warnings

### Example Log Entry

```
2026-01-07 23:00:15 - 127.0.0.1:54321 | ALLOWED | GET example.com/ | Status: 200 | Bytes: 1256
2026-01-07 23:00:16 - 127.0.0.1:54322 | ALLOWED | GET example.com/ | Status: 200 | Bytes: 1256 [CACHED]
2026-01-07 23:00:17 - 127.0.0.1:54323 | BLOCKED | GET example-blocked.com/ | Status: 403 | Bytes: 0
```

### Metrics

When you stop the server (Ctrl+C), it displays comprehensive statistics:

```
PROXY SERVER METRICS
==================================================
Total Requests:    150
Blocked Requests:  5
Cache Hits:        45
Cache Misses:      100
Errors:            0
==================================================

Cache Statistics:
  Entries: 23
  Size: 12.45 MB
  Hit Rate: 31.03%
  Evictions: 2
```

## 🏗️ Architecture

### Component Overview

```
┌─────────────────────────────────────────────────┐
│           Proxy Server (Main)                   │
│  - Thread Pool Management                       │
│  - Configuration Loading                        │
│  - Signal Handling                              │
└─────────────────┬───────────────────────────────┘
                  │
        ┌─────────┴─────────┐
        │                   │
┌───────▼────────┐  ┌───────▼────────┐
│ Request Handler│  │ Request Handler│  ... (Thread Pool)
└───────┬────────┘  └───────┬────────┘
        │                   │
        └─────────┬─────────┘
                  │
    ┌─────────────┼─────────────┐
    │             │             │
┌───▼───┐  ┌──────▼──────┐  ┌──▼────┐
│ HTTP  │  │   Filter    │  │ Cache │
│Parser │  │  Manager    │  │Manager│
└───────┘  └─────────────┘  └───────┘
```

### Key Components

1. **proxy_server.py**: Main server with thread pool and configuration management
2. **request_handler.py**: Handles individual connections, HTTP/HTTPS forwarding
3. **http_parser.py**: Parses HTTP requests and responses
4. **filter_manager.py**: Domain/IP blocking with wildcard support
5. **cache_manager.py**: LRU cache with TTL and size limits
6. **logger.py**: Thread-safe logging with metrics

## 🔒 Security Considerations

- **No Authentication**: This is a basic proxy without authentication. Do not expose to public networks.
- **No TLS Interception**: HTTPS traffic is tunneled, not inspected (maintains end-to-end encryption)
- **Local Use**: Designed for localhost use. Binding to 0.0.0.0 exposes the proxy to your network.
- **Input Validation**: Basic validation is performed, but this is an educational project.

## 🎯 Use Cases

- **Development Testing**: Test applications behind a proxy
- **Traffic Analysis**: Monitor and log HTTP/HTTPS traffic
- **Content Filtering**: Block unwanted domains during development
- **Performance Testing**: Test application behavior with caching
- **Educational**: Learn about proxy servers, HTTP protocol, and network programming

## 🐛 Troubleshooting

### Port Already in Use
```
Error: Could not bind to 127.0.0.1:8888
```
**Solution**: Change the port in `config/proxy_config.json` or stop the process using port 8888.

### Connection Timeout
```
504 Gateway Timeout
```
**Solution**: Increase `socket_timeout` in configuration or check network connectivity.

### Domain Not Blocked
**Solution**: Ensure domain is in `config/blocked_domains.txt` and restart the server to reload filters.

### Cache Not Working
**Solution**: Verify `enable_caching` is `true` in configuration. Only GET requests with 200 status are cached.

### Proxy Environment Variables Interfering with Other Applications

If you set proxy environment variables and then stop the proxy server, applications like Git, npm, pip, etc. will fail to connect.

**Symptoms:**
```
fatal: unable to access 'https://github.com/...': Failed to connect to 127.0.0.1 port 8888
```

**Solution - Remove Proxy Environment Variables:**

*Linux/Mac (bash):*
```bash
# Remove proxy settings for current session
unset http_proxy
unset https_proxy
unset HTTP_PROXY
unset HTTPS_PROXY

# Verify they're removed
echo $http_proxy  # Should be empty
```

*Windows (PowerShell):*
```powershell
# Remove proxy settings for current session
Remove-Item Env:HTTP_PROXY -ErrorAction SilentlyContinue
Remove-Item Env:HTTPS_PROXY -ErrorAction SilentlyContinue
Remove-Item Env:http_proxy -ErrorAction SilentlyContinue
Remove-Item Env:https_proxy -ErrorAction SilentlyContinue

# Verify they're removed
$env:HTTP_PROXY  # Should be empty
```

**Alternative - Bypass Proxy for Specific Commands:**

*Git (temporary):*
```bash
# Linux/Mac
git config --global --unset http.proxy
git config --global --unset https.proxy

# Or for a single command
git -c http.proxy= push origin main
```

```powershell
# Windows
git config --global --unset http.proxy
git config --global --unset https.proxy

# Or for a single command
git -c http.proxy="" push origin main
```

**Best Practice:** Only set proxy environment variables when actively using the proxy server, or use the `-Proxy` parameter in PowerShell / `-x` flag in curl for individual commands instead of environment variables.

## 📚 Project Structure

```
proxy-project/
├── src/
│   ├── proxy_server.py      # Main server
│   ├── request_handler.py   # Request forwarding
│   ├── http_parser.py       # HTTP parsing
│   ├── filter_manager.py    # Domain filtering
│   ├── cache_manager.py     # LRU caching
│   └── logger.py            # Logging system
├── config/
│   ├── proxy_config.json    # Server configuration
│   └── blocked_domains.txt  # Blocked domains list
├── tests/
│   ├── test_basic.sh        # Basic HTTP tests
│   ├── test_https.sh        # HTTPS tests
│   ├── test_filtering.sh    # Filtering tests
│   ├── test_concurrent.sh   # Concurrency tests
│   └── test_basic.ps1       # Windows tests
├── docs/
│   ├── DESIGN.md            # Technical design document
│   └── DEMO.md              # Demo instructions
├── logs/                    # Runtime logs (created automatically)
└── README.md                # This file
```

## 📖 Additional Documentation

- **Design Document**: See `docs/DESIGN.md` for detailed architecture and implementation details
- **Demo Guide**: See `docs/DEMO.md` for step-by-step demonstration instructions