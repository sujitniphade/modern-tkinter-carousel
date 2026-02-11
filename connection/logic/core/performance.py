"""
performance.py - Performance configuration and metrics
"""

from dataclasses import dataclass, field
import time
from login.config_manager import config_manager

@dataclass
class PerformanceMetrics:
    """Performance metrics"""
    fps: float = 0.0
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    queue_size: int = 0
    dropped_frames: int = 0
    db_queue_size: int = 0
    last_update: float = field(default_factory=time.time)
    threshold_violations: int = 0


class PerformanceConfig:
    """Centralized performance tuning parameters - OPTIMIZED"""
    
    def __init__(self):
        perf_config = config_manager.get_performance_config()        
        # ✅ Thread Settings
        self.WORKER_THREADS = 2  # Minimal threads
        self.MAX_QUEUE_SIZE = 50  # Small queue
        self.THREAD_TIMEOUT = 2.0
        
        # ✅ Display Settings
        self.MAX_POINTS_DISPLAY = 50  # Very limited points
        self.MAX_POINTS_MEMORY = 200  # Conservative memory
        self.DECIMATION_FACTOR = 2
        
        # ✅ Database Settings
        self.DB_BATCH_SIZE = 100  # Larger batches
        self.DB_BATCH_TIMEOUT = 2.0  # Less frequent writes
        self.DB_SAVE_INTERVAL = 5  # Save every 5th reading
        
        # ✅ Connection Settings
        self.SOCKET_TIMEOUT = 1.0
        self.BUFFER_SIZE = 4096
        self.CONNECTION_TIMEOUT = 3.0
        
        # ✅ Cleanup Settings
        self.GC_INTERVAL = 120  # Less frequent GC (2 minutes)
        self.DATA_RETENTION_TIME = 300  # 5 minutes
        
        self.DB_POOL_SIZE = 2
        self.DB_RECONNECT_DELAY = 2.0
        self.MAX_PREPARED_STATEMENTS = 0
        self.SOCKET_TIMEOUT = perf_config.socket_timeout
       
        self.RECONNECT_ATTEMPTS = 2
        self.RECONNECT_DELAY = 2.0
        self.CONNECTION_CHECK_INTERVAL = 0.5
 
        self.LC_MAX_THRESHOLD = 20.0
        self.SPARK_THRESHOLD = 10.5
         # ✅ VERY CONSERVATIVE settings for stability
        self.GUI_UPDATE_INTERVAL = 200  # 5 Hz
        self.GRAPH_UPDATE_INTERVAL = 500  # 2 Hz
        
        self.WORKER_THREADS = 2  # Minimal threads
        self.MAX_QUEUE_SIZE = 50  # Small queue
        self.THREAD_TIMEOUT = 2.0
        
        self.MAX_POINTS_DISPLAY = 50  # Very limited
        self.MAX_POINTS_MEMORY = 200  # Conservative memory
        
        self.DECIMATION_FACTOR = 2
        
        self.DB_BATCH_SIZE = 50  # Small batches
        self.DB_BATCH_TIMEOUT = 1.0
        
        self.SOCKET_TIMEOUT = perf_config.socket_timeout