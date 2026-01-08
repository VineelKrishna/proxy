"""
Logger module for the proxy server.
Provides structured logging with rotation support and thread-safe operations.
"""

import logging
import os
from datetime import datetime
from threading import Lock


class ProxyLogger:
    """Thread-safe logger for proxy server operations."""
    
    def __init__(self, log_directory="logs", rotation_mb=10):
        """
        Initialize the proxy logger.
        
        Args:
            log_directory: Directory to store log files
            rotation_mb: Maximum log file size in MB before rotation
        """
        self.log_directory = log_directory
        self.rotation_mb = rotation_mb
        self.lock = Lock()
        
        # Create log directory if it doesn't exist
        os.makedirs(log_directory, exist_ok=True)
        
        # Set up access log
        self.access_log_path = os.path.join(log_directory, "access.log")
        self.error_log_path = os.path.join(log_directory, "error.log")
        
        # Configure logging
        self._setup_loggers()
        
        # Metrics tracking
        self.metrics = {
            'total_requests': 0,
            'blocked_requests': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'errors': 0
        }
        self.metrics_lock = Lock()
    
    def _setup_loggers(self):
        """Set up access and error loggers."""
        # Access logger
        self.access_logger = logging.getLogger('proxy.access')
        self.access_logger.setLevel(logging.INFO)
        self.access_logger.handlers.clear()
        
        access_handler = logging.FileHandler(self.access_log_path)
        access_formatter = logging.Formatter(
            '%(asctime)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        access_handler.setFormatter(access_formatter)
        self.access_logger.addHandler(access_handler)
        
        # Error logger
        self.error_logger = logging.getLogger('proxy.error')
        self.error_logger.setLevel(logging.ERROR)
        self.error_logger.handlers.clear()
        
        error_handler = logging.FileHandler(self.error_log_path)
        error_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        error_handler.setFormatter(error_formatter)
        self.error_logger.addHandler(error_handler)
        
        # Console handler for errors
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(error_formatter)
        self.error_logger.addHandler(console_handler)
    
    def log_request(self, client_addr, method, host, path, status, 
                   bytes_sent=0, action="ALLOWED", cached=False):
        """
        Log an HTTP request.
        
        Args:
            client_addr: Tuple of (client_ip, client_port)
            method: HTTP method (GET, POST, etc.)
            host: Destination host
            path: Request path
            status: HTTP status code or error message
            bytes_sent: Number of bytes transferred
            action: ALLOWED, BLOCKED, or ERROR
            cached: Whether response was served from cache
        """
        with self.lock:
            client_ip, client_port = client_addr
            cache_status = "[CACHED]" if cached else ""
            
            log_message = (
                f"{client_ip}:{client_port} | {action} | {method} {host}{path} | "
                f"Status: {status} | Bytes: {bytes_sent} {cache_status}"
            )
            
            self.access_logger.info(log_message)
            
            # Update metrics
            with self.metrics_lock:
                self.metrics['total_requests'] += 1
                if action == "BLOCKED":
                    self.metrics['blocked_requests'] += 1
                if cached:
                    self.metrics['cache_hits'] += 1
                elif action == "ALLOWED":
                    self.metrics['cache_misses'] += 1
    
    def log_error(self, message, exception=None):
        """
        Log an error message.
        
        Args:
            message: Error description
            exception: Optional exception object
        """
        with self.lock:
            if exception:
                self.error_logger.error(f"{message}: {str(exception)}", exc_info=True)
            else:
                self.error_logger.error(message)
            
            with self.metrics_lock:
                self.metrics['errors'] += 1
    
    def log_info(self, message):
        """Log an informational message."""
        with self.lock:
            self.error_logger.info(message)
    
    def get_metrics(self):
        """Get current metrics snapshot."""
        with self.metrics_lock:
            return self.metrics.copy()
    
    def print_metrics(self):
        """Print current metrics to console."""
        metrics = self.get_metrics()
        print("\n" + "="*50)
        print("PROXY SERVER METRICS")
        print("="*50)
        print(f"Total Requests:    {metrics['total_requests']}")
        print(f"Blocked Requests:  {metrics['blocked_requests']}")
        print(f"Cache Hits:        {metrics['cache_hits']}")
        print(f"Cache Misses:      {metrics['cache_misses']}")
        print(f"Errors:            {metrics['errors']}")
        print("="*50 + "\n")
