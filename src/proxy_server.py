"""
Custom Network Proxy Server
A forward HTTP/HTTPS proxy with filtering, caching, and logging capabilities.

Usage:
    python proxy_server.py [config_file]
    
    If no config file is specified, uses config/proxy_config.json
"""

import socket
import json
import sys
import os
import signal
from threading import Thread
from queue import Queue
import time

# Import proxy components
from logger import ProxyLogger
from filter_manager import FilterManager
from cache_manager import CacheManager
from request_handler import RequestHandler


class ProxyServer:
    """Main proxy server with thread pool for concurrent connections."""
    
    def __init__(self, config_file="config/proxy_config.json"):
        """
        Initialize the proxy server.
        
        Args:
            config_file: Path to configuration file
        """
        # Load configuration
        self.config = self._load_config(config_file)
        
        # Initialize components
        self.logger = ProxyLogger(
            log_directory=self.config.get('log_directory', 'logs'),
            rotation_mb=self.config.get('log_rotation_mb', 10)
        )
        
        self.filter_manager = FilterManager(
            blocked_file=self.config.get('blocked_domains_file')
        )
        
        self.cache_manager = None
        if self.config.get('enable_caching', True):
            self.cache_manager = CacheManager(
                max_size_mb=self.config.get('cache_size_mb', 50),
                ttl_seconds=self.config.get('cache_ttl_seconds', 3600)
            )
        
        # Server configuration
        self.host = self.config.get('host', '127.0.0.1')
        self.port = self.config.get('port', 8888)
        self.socket_timeout = self.config.get('socket_timeout', 30)
        self.thread_pool_size = self.config.get('thread_pool_size', 10)
        
        # Server state
        self.server_socket = None
        self.running = False
        self.worker_threads = []
        self.task_queue = Queue()
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _load_config(self, config_file):
        """
        Load configuration from JSON file.
        
        Args:
            config_file: Path to config file
        
        Returns:
            Dictionary of configuration values
        """
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
                print(f"[Config] Loaded configuration from {config_file}")
                return config
        except FileNotFoundError:
            print(f"[Config] Warning: Config file {config_file} not found, using defaults")
            return {}
        except json.JSONDecodeError as e:
            print(f"[Config] Error parsing config file: {e}")
            return {}
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        print("\n[Server] Shutdown signal received, stopping server...")
        self.stop()
    
    def _worker_thread(self):
        """Worker thread that processes client connections from the queue."""
        while self.running:
            try:
                # Get task from queue with timeout
                task = self.task_queue.get(timeout=1)
                if task is None:
                    break
                
                client_socket, client_addr = task
                
                # Handle the request
                handler = RequestHandler(
                    client_socket, client_addr,
                    self.filter_manager, self.cache_manager,
                    self.logger, self.socket_timeout
                )
                handler.handle()
                
                self.task_queue.task_done()
            
            except:
                continue
    
    def start(self):
        """Start the proxy server."""
        try:
            # Create server socket
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(100)
            
            self.running = True
            
            print("\n" + "="*60)
            print("CUSTOM NETWORK PROXY SERVER")
            print("="*60)
            print(f"Listening on: {self.host}:{self.port}")
            print(f"Thread pool size: {self.thread_pool_size}")
            print(f"Socket timeout: {self.socket_timeout}s")
            print(f"Caching: {'Enabled' if self.cache_manager else 'Disabled'}")
            
            if self.cache_manager:
                print(f"Cache size: {self.config.get('cache_size_mb', 50)} MB")
                print(f"Cache TTL: {self.config.get('cache_ttl_seconds', 3600)}s")
            
            filter_stats = self.filter_manager.get_stats()
            print(f"Filters loaded: {filter_stats['blocked_domains']} domains, "
                  f"{filter_stats['blocked_ips']} IPs, "
                  f"{filter_stats['wildcard_patterns']} wildcards")
            
            print(f"Logs directory: {self.config.get('log_directory', 'logs')}")
            print("="*60)
            print("\nProxy server is ready. Press Ctrl+C to stop.\n")
            
            # Start worker threads
            for i in range(self.thread_pool_size):
                thread = Thread(target=self._worker_thread, daemon=True)
                thread.start()
                self.worker_threads.append(thread)
            
            # Main accept loop
            while self.running:
                try:
                    self.server_socket.settimeout(1.0)
                    client_socket, client_addr = self.server_socket.accept()
                    
                    # Add to task queue
                    self.task_queue.put((client_socket, client_addr))
                
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.running:
                        self.logger.log_error("Error accepting connection", e)
        
        except OSError as e:
            print(f"[Server] Error: Could not bind to {self.host}:{self.port}")
            print(f"[Server] {e}")
            print(f"[Server] Make sure the port is not already in use.")
            sys.exit(1)
        
        except Exception as e:
            self.logger.log_error("Fatal server error", e)
            sys.exit(1)
    
    def stop(self):
        """Stop the proxy server gracefully."""
        if not self.running:
            return
        
        print("\n[Server] Stopping proxy server...")
        self.running = False
        
        # Stop accepting new connections
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        
        # Signal worker threads to stop
        for _ in range(self.thread_pool_size):
            self.task_queue.put(None)
        
        # Wait for worker threads
        print("[Server] Waiting for worker threads to finish...")
        for thread in self.worker_threads:
            thread.join(timeout=2)
        
        # Print final statistics
        print("\n[Server] Final Statistics:")
        self.logger.print_metrics()
        
        if self.cache_manager:
            cache_stats = self.cache_manager.get_stats()
            print("Cache Statistics:")
            print(f"  Entries: {cache_stats['entries']}")
            print(f"  Size: {cache_stats['size_mb']:.2f} MB")
            print(f"  Hit Rate: {cache_stats['hit_rate']}")
            print(f"  Evictions: {cache_stats['evictions']}\n")
        
        print("[Server] Proxy server stopped.\n")


def main():
    """Main entry point."""
    # Get config file from command line or use default
    config_file = sys.argv[1] if len(sys.argv) > 1 else "config/proxy_config.json"
    
    # Create and start proxy server
    proxy = ProxyServer(config_file)
    proxy.start()


if __name__ == "__main__":
    main()
