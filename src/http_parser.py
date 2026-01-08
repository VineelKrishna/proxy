"""
HTTP request and response parser for the proxy server.
Handles parsing of HTTP headers, request lines, and bodies.
"""

import re
from urllib.parse import urlparse


class HTTPParser:
    """Parser for HTTP requests and responses."""
    
    @staticmethod
    def parse_request_line(request_line):
        """
        Parse the HTTP request line.
        
        Args:
            request_line: First line of HTTP request (e.g., "GET / HTTP/1.1")
        
        Returns:
            Tuple of (method, uri, version) or None if invalid
        """
        parts = request_line.strip().split(' ')
        if len(parts) != 3:
            return None
        
        method, uri, version = parts
        return method.upper(), uri, version
    
    @staticmethod
    def parse_headers(header_lines):
        """
        Parse HTTP headers.
        
        Args:
            header_lines: List of header lines
        
        Returns:
            Dictionary of headers (lowercase keys)
        """
        headers = {}
        for line in header_lines:
            if ':' in line:
                key, value = line.split(':', 1)
                headers[key.strip().lower()] = value.strip()
        return headers
    
    @staticmethod
    def extract_host_port(uri, headers):
        """
        Extract host and port from URI or Host header.
        
        Args:
            uri: Request URI (may be absolute or relative)
            headers: Dictionary of HTTP headers
        
        Returns:
            Tuple of (host, port, path) or None if invalid
        """
        # Check if URI is absolute (e.g., http://example.com/path)
        if uri.startswith('http://') or uri.startswith('https://'):
            parsed = urlparse(uri)
            host = parsed.hostname
            port = parsed.port or (443 if parsed.scheme == 'https' else 80)
            path = parsed.path or '/'
            if parsed.query:
                path += '?' + parsed.query
            return host, port, path
        
        # For CONNECT method (e.g., "example.com:443")
        if ':' in uri and '/' not in uri:
            parts = uri.split(':')
            if len(parts) == 2:
                try:
                    return parts[0], int(parts[1]), None
                except ValueError:
                    return None
        
        # Relative URI - use Host header
        if 'host' in headers:
            host_header = headers['host']
            if ':' in host_header:
                host, port_str = host_header.rsplit(':', 1)
                try:
                    port = int(port_str)
                except ValueError:
                    port = 80
            else:
                host = host_header
                port = 80
            
            path = uri if uri else '/'
            return host, port, path
        
        return None
    
    @staticmethod
    def read_headers_from_socket(sock, max_size=8192):
        """
        Read HTTP headers from a socket.
        Handles partial reads and accumulates until \\r\\n\\r\\n is found.
        
        Args:
            sock: Socket to read from
            max_size: Maximum header size in bytes
        
        Returns:
            Tuple of (request_line, headers_dict, remaining_data) or None if error
        """
        buffer = b''
        
        while b'\r\n\r\n' not in buffer:
            if len(buffer) > max_size:
                return None  # Headers too large
            
            try:
                chunk = sock.recv(4096)
                if not chunk:
                    return None  # Connection closed
                buffer += chunk
            except Exception:
                return None
        
        # Split headers and body
        header_end = buffer.find(b'\r\n\r\n')
        header_data = buffer[:header_end].decode('utf-8', errors='ignore')
        remaining_data = buffer[header_end + 4:]
        
        # Parse headers
        lines = header_data.split('\r\n')
        if not lines:
            return None
        
        request_line = lines[0]
        header_lines = lines[1:]
        
        headers = HTTPParser.parse_headers(header_lines)
        
        return request_line, headers, remaining_data
    
    @staticmethod
    def build_request(method, path, headers, version="HTTP/1.1"):
        """
        Build an HTTP request from components.
        
        Args:
            method: HTTP method
            path: Request path
            headers: Dictionary of headers
            version: HTTP version
        
        Returns:
            Bytes of the HTTP request
        """
        request_line = f"{method} {path} {version}\r\n"
        
        header_lines = []
        for key, value in headers.items():
            header_lines.append(f"{key}: {value}\r\n")
        
        request = request_line + ''.join(header_lines) + '\r\n'
        return request.encode('utf-8')
    
    @staticmethod
    def parse_response_status(response_line):
        """
        Parse HTTP response status line.
        
        Args:
            response_line: First line of HTTP response
        
        Returns:
            Tuple of (version, status_code, reason) or None if invalid
        """
        parts = response_line.strip().split(' ', 2)
        if len(parts) < 2:
            return None
        
        version = parts[0]
        try:
            status_code = int(parts[1])
        except ValueError:
            return None
        
        reason = parts[2] if len(parts) > 2 else ''
        return version, status_code, reason
    
    @staticmethod
    def normalize_uri(host, path):
        """
        Create a normalized URI for caching.
        
        Args:
            host: Hostname
            path: Request path
        
        Returns:
            Normalized URI string
        """
        return f"http://{host.lower()}{path}"
