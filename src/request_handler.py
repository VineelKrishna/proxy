"""
Request handler for the proxy server.
Handles HTTP request forwarding and HTTPS CONNECT tunneling.
"""

import socket
import select
from http_parser import HTTPParser


class RequestHandler:
    """Handles individual client connections and request forwarding."""
    
    def __init__(self, client_socket, client_addr, filter_manager, 
                 cache_manager, logger, socket_timeout=30):
        """
        Initialize the request handler.
        
        Args:
            client_socket: Client socket connection
            client_addr: Client address tuple (ip, port)
            filter_manager: FilterManager instance
            cache_manager: CacheManager instance
            logger: ProxyLogger instance
            socket_timeout: Socket timeout in seconds
        """
        self.client_socket = client_socket
        self.client_addr = client_addr
        self.filter_manager = filter_manager
        self.cache_manager = cache_manager
        self.logger = logger
        self.socket_timeout = socket_timeout
    
    def handle(self):
        """Main request handling logic."""
        try:
            # Set socket timeout
            self.client_socket.settimeout(self.socket_timeout)
            
            # Read HTTP headers from client
            result = HTTPParser.read_headers_from_socket(self.client_socket)
            if not result:
                self.logger.log_error(f"Failed to read headers from {self.client_addr}")
                self._send_error_response(400, "Bad Request")
                return
            
            request_line, headers, body_data = result
            
            # Parse request line
            parsed = HTTPParser.parse_request_line(request_line)
            if not parsed:
                self.logger.log_error(f"Invalid request line from {self.client_addr}: {request_line}")
                self._send_error_response(400, "Bad Request")
                return
            
            method, uri, version = parsed
            
            # Extract host and port
            host_info = HTTPParser.extract_host_port(uri, headers)
            if not host_info:
                self.logger.log_error(f"Cannot determine host from {self.client_addr}")
                self._send_error_response(400, "Bad Request - No Host")
                return
            
            host, port, path = host_info
            
            # Check if host is blocked
            if self.filter_manager.is_blocked(host):
                self.logger.log_request(
                    self.client_addr, method, host, path or '', 
                    403, 0, "BLOCKED"
                )
                self._send_error_response(403, "Forbidden - Domain Blocked")
                return
            
            # Handle CONNECT method (HTTPS tunneling)
            if method == "CONNECT":
                self._handle_connect(host, port)
            else:
                # Handle regular HTTP request
                self._handle_http(method, host, port, path, headers, body_data)
        
        except Exception as e:
            self.logger.log_error(f"Error handling request from {self.client_addr}", e)
        
        finally:
            try:
                self.client_socket.close()
            except:
                pass
    
    def _handle_http(self, method, host, port, path, headers, body_data):
        """
        Handle regular HTTP request.
        
        Args:
            method: HTTP method
            host: Destination host
            port: Destination port
            path: Request path
            headers: Request headers dictionary
            body_data: Any body data already read
        """
        # Check cache for GET requests
        if method == "GET" and self.cache_manager:
            cache_key = HTTPParser.normalize_uri(host, path)
            cached = self.cache_manager.get(cache_key)
            
            if cached:
                # Serve from cache
                self._send_cached_response(cached)
                self.logger.log_request(
                    self.client_addr, method, host, path,
                    cached.status_code, cached.size, "ALLOWED", cached=True
                )
                return
        
        # Forward request to destination server
        try:
            # Connect to destination
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.settimeout(self.socket_timeout)
            server_socket.connect((host, port))
            
            # Modify headers for forwarding
            forward_headers = headers.copy()
            forward_headers['connection'] = 'close'  # Simplify connection handling
            
            # Build and send request
            request = HTTPParser.build_request(method, path, forward_headers)
            server_socket.sendall(request)
            
            # Send body if present
            if body_data:
                server_socket.sendall(body_data)
            
            # Read remaining body based on Content-Length
            if 'content-length' in headers:
                try:
                    content_length = int(headers['content-length'])
                    remaining = content_length - len(body_data)
                    
                    while remaining > 0:
                        chunk = self.client_socket.recv(min(4096, remaining))
                        if not chunk:
                            break
                        server_socket.sendall(chunk)
                        remaining -= len(chunk)
                except ValueError:
                    pass
            
            # Read response from server
            response_data = b''
            total_bytes = 0
            
            # Read response headers
            header_buffer = b''
            while b'\r\n\r\n' not in header_buffer:
                chunk = server_socket.recv(4096)
                if not chunk:
                    break
                header_buffer += chunk
            
            if not header_buffer:
                self._send_error_response(502, "Bad Gateway - No Response")
                server_socket.close()
                return
            
            # Split headers and initial body
            header_end = header_buffer.find(b'\r\n\r\n')
            response_headers = header_buffer[:header_end + 4]
            response_body = header_buffer[header_end + 4:]
            
            # Send headers to client
            self.client_socket.sendall(response_headers)
            total_bytes += len(response_headers)
            
            # Parse response status for logging and caching
            response_lines = response_headers.decode('utf-8', errors='ignore').split('\r\n')
            status_code = 0
            if response_lines:
                status_info = HTTPParser.parse_response_status(response_lines[0])
                if status_info:
                    _, status_code, _ = status_info
            
            # Send body to client and collect for caching
            cache_body = b''
            if response_body:
                self.client_socket.sendall(response_body)
                total_bytes += len(response_body)
                cache_body += response_body
            
            # Stream remaining response
            while True:
                chunk = server_socket.recv(8192)
                if not chunk:
                    break
                self.client_socket.sendall(chunk)
                total_bytes += len(chunk)
                cache_body += chunk
            
            server_socket.close()
            
            # Cache GET requests with 200 status
            if method == "GET" and status_code == 200 and self.cache_manager:
                cache_key = HTTPParser.normalize_uri(host, path)
                response_headers_dict = HTTPParser.parse_headers(response_lines[1:])
                self.cache_manager.put(cache_key, status_code, response_headers_dict, cache_body)
            
            # Log successful request
            self.logger.log_request(
                self.client_addr, method, host, path,
                status_code, total_bytes, "ALLOWED"
            )
        
        except socket.timeout:
            self.logger.log_error(f"Timeout connecting to {host}:{port}")
            self._send_error_response(504, "Gateway Timeout")
        
        except socket.gaierror:
            self.logger.log_error(f"DNS resolution failed for {host}")
            self._send_error_response(502, "Bad Gateway - DNS Error")
        
        except ConnectionRefusedError:
            self.logger.log_error(f"Connection refused to {host}:{port}")
            self._send_error_response(502, "Bad Gateway - Connection Refused")
        
        except Exception as e:
            self.logger.log_error(f"Error forwarding to {host}:{port}", e)
            self._send_error_response(502, "Bad Gateway")
    
    def _handle_connect(self, host, port):
        """
        Handle HTTPS CONNECT tunneling.
        
        Args:
            host: Destination host
            port: Destination port
        """
        try:
            # Connect to destination
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.settimeout(self.socket_timeout)
            server_socket.connect((host, port))
            
            # Send success response to client
            response = b"HTTP/1.1 200 Connection Established\r\n\r\n"
            self.client_socket.sendall(response)
            
            # Log CONNECT request
            self.logger.log_request(
                self.client_addr, "CONNECT", host, f":{port}",
                200, 0, "ALLOWED"
            )
            
            # Bidirectional forwarding
            self._tunnel_data(self.client_socket, server_socket)
            
            server_socket.close()
        
        except socket.timeout:
            self.logger.log_error(f"Timeout connecting to {host}:{port}")
            self._send_error_response(504, "Gateway Timeout")
        
        except Exception as e:
            self.logger.log_error(f"Error in CONNECT tunnel to {host}:{port}", e)
            self._send_error_response(502, "Bad Gateway")
    
    def _tunnel_data(self, client_sock, server_sock):
        """
        Bidirectional data tunneling for CONNECT method.
        
        Args:
            client_sock: Client socket
            server_sock: Server socket
        """
        client_sock.setblocking(False)
        server_sock.setblocking(False)
        
        sockets = [client_sock, server_sock]
        
        try:
            while True:
                readable, _, exceptional = select.select(sockets, [], sockets, 60)
                
                if exceptional:
                    break
                
                if not readable:
                    break
                
                for sock in readable:
                    try:
                        data = sock.recv(8192)
                        if not data:
                            return
                        
                        # Forward to the other socket
                        if sock is client_sock:
                            server_sock.sendall(data)
                        else:
                            client_sock.sendall(data)
                    
                    except:
                        return
        
        except:
            pass
    
    def _send_error_response(self, status_code, message):
        """
        Send an HTTP error response to the client.
        
        Args:
            status_code: HTTP status code
            message: Error message
        """
        try:
            response = (
                f"HTTP/1.1 {status_code} {message}\r\n"
                f"Content-Type: text/html\r\n"
                f"Connection: close\r\n"
                f"\r\n"
                f"<html><body><h1>{status_code} {message}</h1></body></html>"
            )
            self.client_socket.sendall(response.encode('utf-8'))
        except:
            pass
    
    def _send_cached_response(self, cache_entry):
        """
        Send a cached response to the client.
        
        Args:
            cache_entry: CacheEntry object
        """
        try:
            # Build response
            response = f"HTTP/1.1 {cache_entry.status_code} OK\r\n"
            
            # Add headers
            for key, value in cache_entry.headers.items():
                response += f"{key}: {value}\r\n"
            
            response += "X-Cache: HIT\r\n"
            response += "\r\n"
            
            # Send headers
            self.client_socket.sendall(response.encode('utf-8'))
            
            # Send body
            if cache_entry.body:
                self.client_socket.sendall(cache_entry.body)
        
        except Exception as e:
            self.logger.log_error("Error sending cached response", e)
