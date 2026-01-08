"""
Filter manager for domain and IP blocking.
Supports exact match and wildcard patterns.
"""

import os
from threading import Lock


class FilterManager:
    """Thread-safe filter manager for blocking domains and IPs."""
    
    def __init__(self, blocked_file=None):
        """
        Initialize the filter manager.
        
        Args:
            blocked_file: Path to file containing blocked domains/IPs
        """
        self.blocked_domains = set()
        self.blocked_ips = set()
        self.wildcard_patterns = []
        self.lock = Lock()
        
        if blocked_file and os.path.exists(blocked_file):
            self.load_filters(blocked_file)
    
    def load_filters(self, filepath):
        """
        Load filtering rules from a file.
        
        Args:
            filepath: Path to the blocked domains/IPs file
        """
        with self.lock:
            self.blocked_domains.clear()
            self.blocked_ips.clear()
            self.wildcard_patterns.clear()
            
            try:
                with open(filepath, 'r') as f:
                    for line in f:
                        line = line.strip()
                        
                        # Skip comments and empty lines
                        if not line or line.startswith('#'):
                            continue
                        
                        # Canonicalize (lowercase, trim)
                        rule = line.lower().strip()
                        
                        # Check if it's a wildcard pattern
                        if rule.startswith('*.'):
                            # Wildcard pattern (e.g., *.ads.example.com)
                            suffix = rule[2:]  # Remove "*."
                            self.wildcard_patterns.append(suffix)
                        elif self._is_ip_address(rule):
                            # IP address
                            self.blocked_ips.add(rule)
                        else:
                            # Regular domain
                            self.blocked_domains.add(rule)
                
                print(f"[FilterManager] Loaded {len(self.blocked_domains)} domains, "
                      f"{len(self.blocked_ips)} IPs, "
                      f"{len(self.wildcard_patterns)} wildcard patterns")
            
            except Exception as e:
                print(f"[FilterManager] Error loading filters: {e}")
    
    def is_blocked(self, host):
        """
        Check if a host is blocked.
        
        Args:
            host: Hostname or IP address to check
        
        Returns:
            True if blocked, False otherwise
        """
        if not host:
            return False
        
        # Canonicalize host
        host = host.lower().strip()
        
        with self.lock:
            # Check exact domain match
            if host in self.blocked_domains:
                return True
            
            # Check IP match
            if host in self.blocked_ips:
                return True
            
            # Check wildcard patterns
            for pattern in self.wildcard_patterns:
                if host.endswith(pattern) or host == pattern:
                    return True
        
        return False
    
    def add_rule(self, rule):
        """
        Add a blocking rule dynamically.
        
        Args:
            rule: Domain or IP to block
        """
        rule = rule.lower().strip()
        
        with self.lock:
            if rule.startswith('*.'):
                suffix = rule[2:]
                self.wildcard_patterns.append(suffix)
            elif self._is_ip_address(rule):
                self.blocked_ips.add(rule)
            else:
                self.blocked_domains.add(rule)
    
    def remove_rule(self, rule):
        """
        Remove a blocking rule.
        
        Args:
            rule: Domain or IP to unblock
        """
        rule = rule.lower().strip()
        
        with self.lock:
            if rule.startswith('*.'):
                suffix = rule[2:]
                if suffix in self.wildcard_patterns:
                    self.wildcard_patterns.remove(suffix)
            elif rule in self.blocked_ips:
                self.blocked_ips.remove(rule)
            elif rule in self.blocked_domains:
                self.blocked_domains.remove(rule)
    
    @staticmethod
    def _is_ip_address(s):
        """
        Check if a string is an IP address.
        
        Args:
            s: String to check
        
        Returns:
            True if valid IP address, False otherwise
        """
        parts = s.split('.')
        if len(parts) != 4:
            return False
        
        try:
            for part in parts:
                num = int(part)
                if num < 0 or num > 255:
                    return False
            return True
        except ValueError:
            return False
    
    def get_stats(self):
        """Get filter statistics."""
        with self.lock:
            return {
                'blocked_domains': len(self.blocked_domains),
                'blocked_ips': len(self.blocked_ips),
                'wildcard_patterns': len(self.wildcard_patterns)
            }
