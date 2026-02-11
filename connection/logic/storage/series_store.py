"""
series_store.py - Optimized data storage
"""

import threading
import numpy as np
import time
import gc
from typing import Dict, List, Optional
from ..core.performance import PerformanceConfig


class OptimizedSeriesStore:
    """High-performance data storage"""
    
    def __init__(self, max_points: int):
        self.max_points = max_points
        self.max_memory = PerformanceConfig.MAX_POINTS_MEMORY
        self.store: Dict[str, np.ndarray] = {}
        self.indices: Dict[str, int] = {}
        self.lock = threading.RLock()
        self.last_cleanup = time.time()
        self.last_gc = time.time()
        self.first_real_data_received = False

    def push(self, key: str, x: float, y: float, is_real_data: bool = True):
        """Push data point - only accept real data"""
        if not is_real_data:
            return
        
        if not self.first_real_data_received:
            self.first_real_data_received = True
        
        try:
            with self.lock:
                if key not in self.store:
                    self.store[key] = np.zeros((self.max_memory, 2), dtype=np.float32)
                    self.indices[key] = 0
                
                idx = self.indices[key]
                
                if idx >= self.max_memory:
                    self._decimate_data(key)
                    idx = self.indices[key]
                
                self.store[key][idx] = [x, y]
                self.indices[key] = idx + 1
                
                current_time = time.time()
                if current_time - self.last_cleanup > PerformanceConfig.GC_INTERVAL:
                    self._cleanup_old_data()
                
                if current_time - self.last_gc > (PerformanceConfig.GC_INTERVAL * 2):
                    self._force_gc()
                    
        except Exception as e:
            print(f"❌ Data push error for {key}: {e}")

    def _decimate_data(self, key: str):
        """Reduce data points"""
        try:
            data = self.store[key][:self.indices[key]]
            decimation = PerformanceConfig.DECIMATION_FACTOR
            keep_recent = self.max_points
            
            if len(data) > keep_recent:
                old_data = data[:-keep_recent:decimation]
                recent_data = data[-keep_recent:]
                decimated = np.vstack([old_data, recent_data])
                
                self.store[key] = np.zeros((self.max_memory, 2), dtype=np.float32)
                self.store[key][:len(decimated)] = decimated
                self.indices[key] = len(decimated)
        except Exception as e:
            print(f"❌ Decimation error for {key}: {e}")

    def _cleanup_old_data(self):
        """Periodic cleanup"""
        try:
            current_time = time.time()
            with self.lock:
                for key in list(self.store.keys()):
                    idx = self.indices.get(key, 0)
                    if idx > 0:
                        data = self.store[key][:idx]
                        if len(data) > 0:
                            cutoff = current_time - PerformanceConfig.DATA_RETENTION_TIME
                            mask = data[:, 0] > cutoff
                            filtered = data[mask]
                            
                            if len(filtered) < 100:
                                filtered = data[-100:]
                            
                            self.store[key] = np.zeros((self.max_memory, 2), dtype=np.float32)
                            self.store[key][:len(filtered)] = filtered
                            self.indices[key] = len(filtered)
                
                self.last_cleanup = current_time
        except Exception as e:
            print(f"❌ Cleanup error: {e}")
    
    def _force_gc(self):
        """Force garbage collection"""
        try:
            gc.collect()
            self.last_gc = time.time()
        except Exception as e:
            print(f"❌ GC error: {e}")

    def snapshot_tab(self, graphs: List[str]) -> Dict[str, Dict[str, np.ndarray]]:
        """Fast snapshot"""
        try:
            out = {}
            with self.lock:
                for gname in graphs:
                    out[gname] = {
                        "temperature": self._get_data_copy(f"{gname}:temp"),
                        "voltage": self._get_data_copy(f"{gname}:voltage"),
                        "lc": self._get_data_copy(f"{gname}:lc"),
                    }
            return out
        except Exception as e:
            print(f"❌ Snapshot error: {e}")
            return {}

    def _get_data_copy(self, key: str) -> np.ndarray:
        """Get copy of data"""
        try:
            if key in self.store:
                idx = self.indices.get(key, 0)
                return self.store[key][:idx].copy()
            return np.array([])
        except Exception as e:
            print(f"❌ Get data copy error for {key}: {e}")
            return np.array([])

    def last_values(self, names: List[str], metric: str) -> Dict[str, Optional[float]]:
        """Get last values"""
        try:
            out = {}
            with self.lock:
                for nm in names:
                    key = f"{nm}:{metric}"
                    if key in self.store:
                        idx = self.indices.get(key, 0)
                        if idx > 0:
                            out[nm] = float(self.store[key][idx - 1, 1])
                        else:
                            out[nm] = None
                    else:
                        out[nm] = None
            return out
        except Exception as e:
            print(f"❌ Last values error: {e}")
            return {nm: None for nm in names}

    def clear_all(self):
        """Clear all data"""
        try:
            with self.lock:
                self.store.clear()
                self.indices.clear()
                self.first_real_data_received = False
                gc.collect()
        except Exception as e:
            print(f"❌ Clear all error: {e}")
