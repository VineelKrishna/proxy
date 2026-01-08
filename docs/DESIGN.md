# Technical Design Document

## Overview

This document describes the architecture, design decisions, and implementation details of the Custom Network Proxy Server.


## System Architecture

### High-Level Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        Client Applications                    │
│              (Browser, curl, wget, custom apps)              │
└────────────────────────┬─────────────────────────────────────┘
                         │ HTTP/HTTPS Requests
                         ▼
┌──────────────────────────────────────────────────────────────┐
│                    Proxy Server (Main)                        │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  • TCP Socket Listener (127.0.0.1:8888)                │  │
│  │  • Configuration Manager                               │  │
│  │  • Thread Pool (10 workers)                            │  │
│  │  • Signal Handler (SIGINT/SIGTERM)                     │  │
│  └────────────────────────────────────────────────────────┘  │
└────────────────────────┬─────────────────────────────────────┘
                         │ Dispatch to Worker Thread
                         ▼
┌──────────────────────────────────────────────────────────────┐
│                    Request Handler                            │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  1. Parse HTTP Request                                 │  │
│  │  2. Check Filter Rules                                 │  │
│  │  3. Check Cache (GET requests)                         │  │
│  │  4. Forward to Destination (if not cached/blocked)     │  │
│  │  5. Stream Response to Client                          │  │
│  │  6. Update Cache (if applicable)                       │  │
│  │  7. Log Request                                        │  │
│  └────────────────────────────────────────────────────────┘  │
└────────────────────────┬─────────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        │                │                │
        ▼                ▼                ▼
┌──────────────┐  ┌─────────────┐  ┌────────────┐
│ HTTP Parser  │  │   Filter    │  │   Cache    │
│              │  │   Manager   │  │  Manager   │
│ • Parse      │  │             │  │            │
│   Headers    │  │ • Domain    │  │ • LRU      │
│ • Extract    │  │   Blocking  │  │   Eviction │
│   Host/Port  │  │ • IP Block  │  │ • TTL      │
│ • Build      │  │ • Wildcards │  │ • Size     │
│   Requests   │  │             │  │   Limits   │
└──────────────┘  └─────────────┘  └────────────┘
        │                │                │
        └────────────────┼────────────────┘
                         ▼
                  ┌─────────────┐
                  │   Logger    │
                  │             │
                  │ • Access    │
                  │   Log       │
                  │ • Error Log │
                  │ • Metrics   │
                  └─────────────┘
                         │
                         ▼
        ┌────────────────────────────────┐
        │  Destination Servers           │
        │  (example.com, google.com,     │
        │   httpbin.org, etc.)           │
        └────────────────────────────────┘
```

### Component Interaction Diagram

```mermaid
graph TD
    A[Client] -->|HTTP/HTTPS Request| B[Proxy Server Main]
    B -->|Add to Queue| C[Task Queue]
    C -->|Dispatch| D[Worker Thread]
    D -->|Create| E[Request Handler]
    E -->|Parse| F[HTTP Parser]
    E -->|Check| G[Filter Manager]
    E -->|Lookup| H[Cache Manager]
    E -->|Forward| I[Destination Server]
    I -->|Response| E
    E -->|Store| H
    E -->|Log| J[Logger]
    E -->|Send| A
    
    style B fill:#4CAF50
    style E fill:#2196F3
    style G fill:#FF9800
    style H fill:#9C27B0
    style J fill:#F44336
```

---

## Component Design

### 1. Proxy Server (`proxy_server.py`)

**Responsibilities:**
- Initialize and manage all components
- Create and bind TCP listening socket
- Manage thread pool of worker threads
- Accept incoming client connections
- Dispatch connections to worker threads via task queue
- Handle graceful shutdown on signals
- Display final statistics

**Key Design Decisions:**
- **Thread Pool Size**: Configurable (default 10) to balance concurrency and resource usage
- **Task Queue**: Unbounded queue to prevent connection drops during high load
- **Daemon Threads**: Worker threads are daemon threads for clean shutdown
- **Signal Handling**: Catches SIGINT and SIGTERM for graceful shutdown

**Configuration Loading:**
- JSON-based configuration file
- Fallback to defaults if config file missing
- Validation of critical parameters

### 2. Request Handler (`request_handler.py`)

**Responsibilities:**
- Handle individual client connections
- Parse incoming HTTP requests
- Determine request type (HTTP vs CONNECT)
- Check filtering rules
- Query cache for GET requests
- Forward requests to destination servers
- Stream responses back to clients
- Update cache for cacheable responses
- Log all requests

**Key Design Decisions:**
- **Connection Handling**: One handler instance per connection
- **Socket Timeout**: Configurable timeout prevents hanging connections
- **Streaming**: Responses are streamed (not buffered entirely) to handle large files
- **Connection Close**: Simplified by using `Connection: close` header

**HTTP vs HTTPS Handling:**
- **HTTP**: Parse, forward, and relay response
- **HTTPS (CONNECT)**: Establish tunnel and bidirectionally forward encrypted data

### 3. HTTP Parser (`http_parser.py`)

**Responsibilities:**
- Parse HTTP request lines
- Extract and parse headers
- Determine host and port from URI or Host header
- Handle both absolute and relative URIs
- Build HTTP requests for forwarding
- Parse response status lines
- Normalize URIs for caching

**Key Design Decisions:**
- **Partial Read Handling**: Accumulates data until complete headers received
- **Header Terminator**: Looks for `\r\n\r\n` to detect end of headers
- **URI Formats**: Supports both `http://example.com/path` and `/path` with Host header
- **CONNECT Format**: Special handling for `host:port` format

**Edge Cases Handled:**
- Missing Host header
- Malformed request lines
- Headers exceeding size limit (8KB)
- Connection closed mid-header

### 4. Filter Manager (`filter_manager.py`)

**Responsibilities:**
- Load blocking rules from configuration file
- Check if hosts/IPs are blocked
- Support exact domain matching
- Support wildcard patterns (`*.ads.example.com`)
- Support IP address blocking
- Thread-safe rule access

**Key Design Decisions:**
- **Canonicalization**: All domains converted to lowercase for consistent matching
- **Wildcard Matching**: Suffix-based matching for patterns like `*.example.com`
- **Thread Safety**: Lock protects rule sets during concurrent access
- **Dynamic Updates**: Support for adding/removing rules at runtime

**Matching Algorithm:**
1. Canonicalize input host (lowercase, trim)
2. Check exact domain match
3. Check exact IP match
4. Check wildcard suffix matches

### 5. Cache Manager (`cache_manager.py`)

**Responsibilities:**
- Store HTTP responses in memory
- Implement LRU eviction policy
- Enforce size limits
- Implement TTL (time-to-live)
- Track cache statistics
- Thread-safe cache operations

**Key Design Decisions:**
- **LRU Implementation**: Uses `OrderedDict` for O(1) access and eviction
- **Size Tracking**: Tracks total cache size in bytes
- **TTL Check**: Validates entry age on retrieval
- **Selective Caching**: Only caches GET requests with 200 status
- **Eviction**: Removes least recently used entries when size limit reached

**Cache Entry Structure:**
```python
{
    'status_code': 200,
    'headers': {...},
    'body': b'...',
    'timestamp': 1234567890.123,
    'size': 1256
}
```

### 6. Logger (`logger.py`)

**Responsibilities:**
- Log all requests to access log
- Log errors to error log
- Track metrics (requests, blocks, cache hits, errors)
- Thread-safe logging operations
- Support log rotation

**Key Design Decisions:**
- **Separate Logs**: Access and error logs kept separate
- **Structured Format**: Consistent log format for parsing
- **Thread Safety**: Lock protects log writes and metrics updates
- **Metrics Tracking**: Real-time statistics for monitoring

**Log Format:**
```
YYYY-MM-DD HH:MM:SS - client_ip:port | ACTION | METHOD host/path | Status: code | Bytes: size [CACHED]
```

---

## Concurrency Model

### Thread Pool Architecture

**Rationale:**
- **Resource Control**: Fixed thread count prevents resource exhaustion
- **Simplicity**: Easier to implement and debug than event-driven models
- **Scalability**: Handles moderate concurrent load efficiently
- **Python Compatibility**: Works well with Python's threading model

**Implementation:**
```
Main Thread:
  - Accept connections
  - Add to task queue
  
Worker Threads (N=10):
  - Pull from task queue
  - Process request
  - Close connection
```

**Advantages:**
- Predictable resource usage
- No thread creation overhead per connection
- Queue buffers load spikes

**Limitations:**
- Maximum N concurrent connections actively processing
- Additional connections wait in queue
- Not optimal for very high concurrency (1000+ simultaneous)

**Alternative Models Considered:**
1. **Thread-per-connection**: Simple but poor scalability
2. **Event-driven (asyncio)**: Better scalability but more complex
3. **Process pool**: Better CPU isolation but higher overhead

---

## Data Flow

### HTTP Request Flow

```mermaid
sequenceDiagram
    participant C as Client
    participant P as Proxy Server
    participant H as Request Handler
    participant F as Filter Manager
    participant CH as Cache Manager
    participant D as Destination Server
    participant L as Logger
    
    C->>P: TCP Connection
    P->>H: Dispatch to Worker
    H->>H: Read HTTP Headers
    H->>F: Check if blocked
    alt Domain Blocked
        F-->>H: Blocked
        H->>L: Log BLOCKED
        H->>C: 403 Forbidden
    else Domain Allowed
        F-->>H: Allowed
        H->>CH: Check Cache (GET only)
        alt Cache Hit
            CH-->>H: Cached Response
            H->>L: Log with [CACHED]
            H->>C: Send Cached Response
        else Cache Miss
            CH-->>H: Not Cached
            H->>D: Forward Request
            D-->>H: Response
            H->>C: Stream Response
            H->>CH: Store in Cache
            H->>L: Log Request
        end
    end
    H->>C: Close Connection
```

### HTTPS CONNECT Flow

```mermaid
sequenceDiagram
    participant C as Client
    participant P as Proxy Server
    participant H as Request Handler
    participant D as Destination Server
    participant L as Logger
    
    C->>P: CONNECT example.com:443
    P->>H: Dispatch to Worker
    H->>H: Parse CONNECT Request
    H->>D: TCP Connect to example.com:443
    D-->>H: Connection Established
    H->>C: 200 Connection Established
    H->>L: Log CONNECT
    
    loop Bidirectional Tunnel
        C->>H: Encrypted Data
        H->>D: Forward Data
        D->>H: Encrypted Data
        H->>C: Forward Data
    end
    
    Note over C,D: TLS handshake and encrypted traffic flows through tunnel
```

---

## HTTP Protocol Handling

### Request Parsing

**Challenge**: HTTP requests may arrive in multiple TCP packets.

**Solution**: Accumulate data until header terminator (`\r\n\r\n`) found:

```python
buffer = b''
while b'\r\n\r\n' not in buffer:
    chunk = socket.recv(4096)
    buffer += chunk
```

**Request Line Formats:**
- **Absolute**: `GET http://example.com/path HTTP/1.1`
- **Relative**: `GET /path HTTP/1.1` (requires Host header)
- **CONNECT**: `CONNECT example.com:443 HTTP/1.1`

### Header Handling

**Important Headers:**
- **Host**: Destination server (required for relative URIs)
- **Content-Length**: Body size for POST/PUT requests
- **Connection**: Modified to `close` for simplified handling
- **Proxy-Connection**: Removed before forwarding

### Body Forwarding

**For requests with bodies (POST, PUT):**
1. Read `Content-Length` header
2. Forward already-read body data
3. Read and forward remaining bytes

**Chunked Transfer Encoding**: Not implemented (transparent forwarding)

### Response Handling

**Streaming Approach:**
1. Read response headers
2. Forward headers to client immediately
3. Stream body in chunks (8KB)
4. Accumulate for caching if applicable

**Benefits:**
- Low memory usage for large responses
- Faster time-to-first-byte for client
- Handles responses larger than available RAM

---

## Filtering Mechanism

### Rule Types

1. **Exact Domain Match**
   - Example: `example-blocked.com`
   - Matches: `example-blocked.com`
   - Doesn't match: `sub.example-blocked.com`

2. **Wildcard Pattern**
   - Example: `*.ads.example.com`
   - Matches: `tracker.ads.example.com`, `ads.example.com`
   - Implementation: Suffix matching after removing `*.`

3. **IP Address**
   - Example: `192.0.2.5`
   - Matches: Exact IP address
   - Validation: Must be valid IPv4 format

### Matching Process

```python
def is_blocked(host):
    host = host.lower().strip()  # Canonicalize
    
    if host in blocked_domains:
        return True
    
    if host in blocked_ips:
        return True
    
    for pattern in wildcard_patterns:
        if host.endswith(pattern):
            return True
    
    return False
```

### Performance Considerations

- **Set Lookups**: O(1) average case for exact matches
- **Wildcard Iteration**: O(n) where n = number of wildcard patterns
- **Optimization**: Could use trie for large wildcard sets

---

## Caching Strategy

### LRU (Least Recently Used) Implementation

**Data Structure**: `OrderedDict`
- Maintains insertion/access order
- O(1) access, insertion, deletion
- `move_to_end()` for LRU tracking

**Cache Key**: Normalized URI (`http://example.com/path`)

### Caching Policy

**Cacheable Requests:**
- Method: GET only
- Status: 200 OK only
- No cache-control parsing (simplified)

**Eviction Triggers:**
1. Entry exceeds TTL (checked on retrieval)
2. Cache size exceeds limit (evict LRU)
3. Manual cache clear

### Size Management

```python
current_size = sum(entry.size for entry in cache.values())

if current_size + new_entry.size > max_size:
    evict_lru()  # Remove oldest entry
```

### TTL (Time-To-Live)

```python
if (current_time - entry.timestamp) > ttl_seconds:
    remove_entry()  # Expired
```

### Cache Statistics

- **Hit Rate**: `hits / (hits + misses)`
- **Evictions**: Count of LRU evictions
- **Size**: Current cache size in MB

---

## Error Handling

### Error Response Codes

| Code | Reason | Cause |
|------|--------|-------|
| 400 | Bad Request | Malformed HTTP request |
| 403 | Forbidden | Domain blocked by filter |
| 502 | Bad Gateway | Cannot connect to destination |
| 504 | Gateway Timeout | Destination server timeout |

### Exception Handling Strategy

**Per-Connection Isolation:**
- Exceptions in one connection don't affect others
- Each handler has try-except wrapper
- Errors logged but don't crash server

**Socket Errors:**
- `socket.timeout`: Return 504 Gateway Timeout
- `socket.gaierror`: Return 502 Bad Gateway (DNS error)
- `ConnectionRefusedError`: Return 502 Bad Gateway

**Graceful Degradation:**
- Cache errors: Serve from origin
- Filter load errors: Allow all (fail-open)
- Log errors: Continue operation

---

## Security Considerations

### Threat Model

**In Scope:**
- Local development/testing use
- Trusted client applications
- Educational purposes

**Out of Scope:**
- Public internet exposure
- Untrusted clients
- Production deployments

### Security Features

1. **No TLS Interception**: HTTPS traffic tunneled, not inspected
2. **Input Validation**: Basic validation of HTTP requests
3. **Resource Limits**: Thread pool and cache size limits
4. **Localhost Binding**: Default configuration binds to 127.0.0.1

### Known Vulnerabilities

1. **No Authentication**: Anyone with network access can use proxy
2. **No Rate Limiting**: Vulnerable to resource exhaustion
3. **No Request Validation**: Minimal validation of forwarded requests
4. **Log Injection**: User-controlled data in logs (sanitization needed)
5. **SSRF**: Can be used to access internal network resources

### Recommendations for Production Use

- Add authentication (Basic, Bearer token, etc.)
- Implement rate limiting per client
- Add request size limits
- Sanitize log inputs
- Restrict destination hosts (whitelist)
- Add TLS for proxy connections
- Implement access control lists

---

## Limitations

### Protocol Support

- **HTTP/1.1 Only**: No HTTP/2 or HTTP/3 support
- **No Chunked Encoding**: Transparent forwarding only
- **No WebSockets**: Not designed for upgrade protocols
- **No FTP/SOCKS**: HTTP/HTTPS only

### Performance

- **Thread Pool Limit**: Maximum concurrent connections = pool size
- **Memory Caching**: Cache limited by available RAM
- **No Persistent Connections**: Closes connections after each request
- **Single Process**: No multi-process scaling

### Features

- **No Cache-Control**: Doesn't parse cache headers
- **No Compression**: Doesn't compress/decompress responses
- **No Authentication**: No user authentication
- **No SSL/TLS Termination**: HTTPS is tunneled, not terminated

### Scalability

- **Moderate Load**: Designed for 10-100 concurrent connections
- **Not for Production**: Educational/development use only
- **No Load Balancing**: Single server instance

---

## Extension Points

### Potential Enhancements

1. **Authentication**
   ```python
   # Add to request_handler.py
   def check_auth(self, headers):
       auth = headers.get('proxy-authorization')
       if not self.validate_credentials(auth):
           self._send_error_response(407, "Proxy Authentication Required")
           return False
       return True
   ```

2. **Cache-Control Parsing**
   ```python
   # Add to cache_manager.py
   def is_cacheable(self, headers):
       cache_control = headers.get('cache-control', '')
       if 'no-cache' in cache_control or 'private' in cache_control:
           return False
       return True
   ```

3. **Request/Response Modification**
   ```python
   # Add to request_handler.py
   def modify_request(self, headers):
       headers['X-Forwarded-For'] = self.client_addr[0]
       headers['X-Forwarded-Proto'] = 'http'
       return headers
   ```

4. **Metrics HTTP Endpoint**
   ```python
   # Add special handling for /_proxy/metrics
   if path == '/_proxy/metrics':
       self._send_metrics_json()
       return
   ```

5. **Content Filtering**
   ```python
   # Add to filter_manager.py
   def check_content_type(self, headers):
       content_type = headers.get('content-type', '')
       return content_type not in self.blocked_content_types
   ```

6. **Persistent Connections**
   - Implement connection pooling to destination servers
   - Support HTTP/1.1 keep-alive
   - Reuse connections for multiple requests

7. **Async I/O (asyncio)**
   - Rewrite using asyncio for better scalability
   - Handle 1000+ concurrent connections
   - Lower resource usage per connection

---

## Conclusion

This proxy server demonstrates fundamental networking concepts with a clean, modular architecture. The thread pool model provides a good balance between simplicity and performance for educational and development use cases.

The design prioritizes:
- **Clarity**: Easy to understand and modify
- **Modularity**: Components can be enhanced independently
- **Robustness**: Proper error handling and graceful degradation
- **Extensibility**: Clear extension points for additional features

For production use, significant enhancements would be needed in security, scalability, and protocol support.
