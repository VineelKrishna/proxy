"""
Cache manager with LRU eviction policy.
Caches HTTP responses to improve performance.
"""

from collections import OrderedDict
from threading import Lock
import time


class CacheEntry:
    """Represents a cached HTTP response."""
    
    def __init__(self, status_code, headers, body):
        """
        Initialize a cache entry.
        
        Args:
            status_code: HTTP status code
            headers: Response headers dictionary
            body: Response body bytes
        """
        self.status_code = status_code
        self.headers = headers
        self.body = body
        self.timestamp = time.time()
        self.size = len(body) if body else 0
    
    def is_expired(self, ttl_seconds):
        """
        Check if the cache entry has expired.
        
        Args:
            ttl_seconds: Time-to-live in seconds
        
        Returns:
            True if expired, False otherwise
        """
        return (time.time() - self.timestamp) > ttl_seconds


class CacheManager:
    """Thread-safe LRU cache for HTTP responses."""
    
    def __init__(self, max_size_mb=50, ttl_seconds=3600):
        """
        Initialize the cache manager.
        
        Args:
            max_size_mb: Maximum cache size in megabytes
            ttl_seconds: Time-to-live for cache entries in seconds
        """
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.ttl_seconds = ttl_seconds
        self.cache = OrderedDict()
        self.current_size = 0
        self.lock = Lock()
        
        # Statistics
        self.hits = 0
        self.misses = 0
        self.evictions = 0
    
    def get(self, key):
        """
        Get a cached response.
        
        Args:
            key: Cache key (normalized URI)
        
        Returns:
            CacheEntry if found and not expired, None otherwise
        """
        with self.lock:
            if key not in self.cache:
                self.misses += 1
                return None
            
            entry = self.cache[key]
            
            # Check if expired
            if entry.is_expired(self.ttl_seconds):
                # Remove expired entry
                self._remove_entry(key)
                self.misses += 1
                return None
            
            # Move to end (most recently used)
            self.cache.move_to_end(key)
            self.hits += 1
            return entry
    
    def put(self, key, status_code, headers, body):
        """
        Store a response in the cache.
        
        Args:
            key: Cache key (normalized URI)
            status_code: HTTP status code
            headers: Response headers dictionary
            body: Response body bytes
        """
        # Only cache successful GET requests
        if status_code != 200:
            return
        
        entry = CacheEntry(status_code, headers, body)
        
        with self.lock:
            # If key already exists, remove old entry first
            if key in self.cache:
                self._remove_entry(key)
            
            # Evict entries if necessary
            while self.current_size + entry.size > self.max_size_bytes and self.cache:
                self._evict_lru()
            
            # Don't cache if entry is too large
            if entry.size > self.max_size_bytes:
                return
            
            # Add new entry
            self.cache[key] = entry
            self.current_size += entry.size
    
    def _remove_entry(self, key):
        """Remove an entry from the cache (must hold lock)."""
        if key in self.cache:
            entry = self.cache[key]
            self.current_size -= entry.size
            del self.cache[key]
    
    def _evict_lru(self):
        """Evict the least recently used entry (must hold lock)."""
        if not self.cache:
            return
        
        # Remove first item (least recently used)
        key, entry = self.cache.popitem(last=False)
        self.current_size -= entry.size
        self.evictions += 1
    
    def clear(self):
        """Clear all cache entries."""
        with self.lock:
            self.cache.clear()
            self.current_size = 0
    
    def get_stats(self):
        """Get cache statistics."""
        with self.lock:
            total_requests = self.hits + self.misses
            hit_rate = (self.hits / total_requests * 100) if total_requests > 0 else 0
            
            return {
                'entries': len(self.cache),
                'size_mb': self.current_size / (1024 * 1024),
                'hits': self.hits,
                'misses': self.misses,
                'hit_rate': f"{hit_rate:.2f}%",
                'evictions': self.evictions
            }
