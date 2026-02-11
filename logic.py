"""
logic.py - Optimized for maximum performance
"""

from datetime import datetime
import threading
import time
from queue import Queue, Empty, PriorityQueue
import numpy as np
from typing import Dict, Any, Optional, Callable, List, Tuple
from collections import deque
import socket
import json
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor, as_completed
import gc
import traceback
import contextlib
import os
import pickle

# Import config manager
from login.config_manager import config_manager

from Database.core.connection import connection_pool
from Database.core.queries import db_queries
MARIADB_AVAILABLE = True

from connection import (
    OptimizedDeviceConnector,
)

# Import queue module
import queue

# =====================
# PERFORMANCE CONFIGURATION
# =====================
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

# Create performance config instance
PerformanceConfig = PerformanceConfig()

@dataclass
class TabConfig:
    """Configuration for individual tab with comprehensive thresholds"""
    tab_id: str
    device_ip: str
    device_port: int
    command: str = "REaD DaTa"
    iteration_delay: float = 0.3
    db_table: str = "device_readings"
    
    # Database settings from config
    db_host: str = config_manager.get_database_config().get("host", "10.7.0.252")
    db_user: str = config_manager.get_database_config().get("user", "root")
    db_password: str = config_manager.get_database_config().get("password", "redhat")
    db_name: str = config_manager.get_database_config().get("name", "voltage_readings")
    
    # Network settings
    socket_timeout: float = PerformanceConfig.SOCKET_TIMEOUT
    buffer_size: int = PerformanceConfig.BUFFER_SIZE
    
    # Performance settings
    max_frames: int = PerformanceConfig.MAX_POINTS_MEMORY
    max_points: int = PerformanceConfig.MAX_POINTS_DISPLAY
    
    # Threshold settings
    lc_max_limit: float = 10.0
    
    # Spark thresholds - both positive and negative
    spark_threshold_positive: float = 7.5
    spark_threshold_negative: float = -7.5
    
    # Optional: Different thresholds per tab
    voltage_high_warning: float = 4.5
    voltage_low_warning: float = 0.5
    temp_high_warning: float = 60.0
    temp_low_warning: float = 20.0
    
    # Tab configuration
    graph_indices: List[int] = None
    
    def __post_init__(self):
        if self.graph_indices is None:
            self.graph_indices = list(range(1, 9))
        
        # Database table mapping
        table_map = {
            "CCU1": "device_readings",
            "CCU2": "device_2_readings",
            "CCU3": "device_3_readings",
            "CCU4": "device_4_readings"
        }
        self.db_table = table_map.get(self.tab_id, "device_readings")

# =====================
# DATA MODELS
# =====================
@dataclass
class GraphData:
    """Data model for graph readings"""
    graph_name: str
    graph_number: int
    voltage: Optional[float] = None
    temperature: Optional[float] = None
    lc_value: Optional[float] = None
    spark_value: Optional[float] = None
    lc_raw_hex: Optional[str] = None
    spark_raw_hex: Optional[str] = None
    timestamp: float = None
    is_real_data: bool = False
    
    def is_valid(self) -> bool:
        return (self.voltage is not None and 
                self.temperature is not None and 
                self.lc_value is not None and
                self.is_real_data)

@dataclass
class ThresholdAlert:
    """Threshold alert"""
    graph_name: str
    alert_type: str
    value: float
    threshold: float
    timestamp: float
    x_position: Optional[float] = None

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

# =====================
# SAFE EXECUTOR
# =====================
class SafeExecutor:
    """Safe execution wrapper"""
    
    @staticmethod
    def execute(func: Callable, *args, error_msg: str = "Operation failed", 
                default_return=None, log_trace: bool = True, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            if log_trace:
                print(f"❌ {error_msg}: {e}")
                traceback.print_exc()
            else:
                print(f"❌ {error_msg}: {e}")
            return default_return
    
    @staticmethod
    def execute_silent(func: Callable, *args, default_return=None, **kwargs):
        try:
            return func(*args, **kwargs)
        except:
            return default_return

# =====================
# HIGH-SPEED RAM BUFFER
# =====================
class HighSpeedRAMBuffer:
    """Ultra-fast buffer for real-time data"""
    
    def __init__(self, max_records=10000):  # Reduced from 20000 for speed
        self.buffer = deque(maxlen=max_records)
        self.write_lock = threading.Lock()
        self.read_lock = threading.RLock()
        
        self.total_writes = 0
        self.last_write_time = time.time()
        self.last_unsaved_idx = 0
        
    def push(self, formatted_data: Dict[str, GraphData], 
             iteration: int, response_time: float, raw_hex: str) -> bool:
        """Push data point - FAST"""
        try:
            record = {
                'timestamp': time.time(),
                'iteration': iteration,
                'response_time_ms': response_time,
                'formatted_data': formatted_data,
                'raw_hex': raw_hex,
                'saved_to_db': False
            }
            
            with self.write_lock:
                self.buffer.append(record)
                self.total_writes += 1
                self.last_write_time = time.time()
            
            return True
        except Exception as e:
            print(f"❌ RAM buffer push error: {e}")
            return False
    
    def get_latest(self, n: int = 100) -> List[Dict]:
        """Get last N records - thread-safe read"""
        try:
            with self.read_lock:
                buffer_len = len(self.buffer)
                if buffer_len == 0:
                    return []
                start_idx = max(0, buffer_len - n)
                return list(self.buffer)[start_idx:]
        except Exception as e:
            print(f"❌ RAM get_latest error: {e}")
            return []
    
    def get_unsaved(self, n: int = 1000) -> List[Dict]:
        """Get records not yet saved to DB"""
        try:
            with self.read_lock:
                unsaved = []
                buffer_list = list(self.buffer)
                start_idx = max(self.last_unsaved_idx, 0)
                
                for i in range(start_idx, len(buffer_list)):
                    record = buffer_list[i]
                    if not record.get('saved_to_db', False):
                        unsaved.append(record)
                        if len(unsaved) >= n:
                            break
                
                return unsaved
        except Exception as e:
            print(f"❌ RAM get_unsaved error: {e}")
            return []
    
    def mark_saved(self, records: List[Dict]):
        """Mark records as saved to DB"""
        try:
            with self.write_lock:
                saved_iterations = {r['iteration'] for r in records}
                for record in self.buffer:
                    if record['iteration'] in saved_iterations:
                        record['saved_to_db'] = True
                
                if records:
                    last_iteration = max(r['iteration'] for r in records)
                    buffer_list = list(self.buffer)
                    for i, record in enumerate(buffer_list):
                        if record['iteration'] == last_iteration:
                            self.last_unsaved_idx = i + 1
                            break
        except Exception as e:
            print(f"❌ RAM mark_saved error: {e}")

# =====================
# GLOBAL DATABASE WRITER
# =====================
class GlobalDatabaseWriter:
    """Single DB writer for ALL devices - THREAD SAFE"""
    
    def __init__(self):
        self.device_queues: Dict[str, deque] = {}
        self.locks: Dict[str, threading.Lock] = {}
        self.stop_event = threading.Event()
        self.writer_thread = None
        
        self.wal_dir = 'wal_data'
        os.makedirs(self.wal_dir, exist_ok=True)
        
        self.total_saved = 0
        self.total_failed = 0
        
    def register_device(self, device_id: str, db_manager):
        """Register a device"""
        if device_id not in self.device_queues:
            self.device_queues[device_id] = deque(maxlen=5000)
            self.locks[device_id] = threading.Lock()
            print(f"✅ Registered {device_id} with GlobalDBWriter")
    
    def start(self):
        """Start single writer thread"""
        self.stop_event.clear()
        self.writer_thread = threading.Thread(
            target=self._writer_loop,
            daemon=True,
            name="GlobalDBWriter"
        )
        self.writer_thread.start()
        print("🚀 Global DB Writer started")
    
    def _writer_loop(self):
        """Single loop for ALL devices"""
        while not self.stop_event.is_set():
            try:
                for device_id in list(self.device_queues.keys()):
                    self._process_device_queue(device_id)
                
                time.sleep(1.0)
                
            except Exception as e:
                print(f"❌ Global DB writer error: {e}")
                time.sleep(2.0)
    
    def _process_device_queue(self, device_id: str):
        """Process queue for one device"""
        try:
            with self.locks[device_id]:
                queue = self.device_queues[device_id]
                if not queue:
                    return
                
                batch_size = min(100, len(queue))
                batch = [queue.popleft() for _ in range(batch_size)]
            
            saved = 0
            for record in batch:
                try:
                    success = db_queries.save_device_reading(
                        device_id,
                        record['iteration'],
                        record['response_time_ms'],
                        record['raw_hex']
                    )
                    if success:
                        saved += 1
                        self.total_saved += 1
                    else:
                        self.total_failed += 1
                except Exception as e:
                    self.total_failed += 1
            
            if saved > 0:
                print(f"💾 {device_id}: Saved {saved}/{batch_size} records")
                
        except Exception as e:
            print(f"❌ Process queue error for {device_id}: {e}")
    
    def queue_record(self, device_id: str, record: Dict):
        """Queue a record for saving"""
        try:
            with self.locks[device_id]:
                self.device_queues[device_id].append(record)
        except Exception as e:
            print(f"❌ Queue error for {device_id}: {e}")
    
    def stop(self):
        """Stop writer and flush all queues"""
        self.stop_event.set()
        
        print("💾 Flushing all device queues...")
        for device_id in self.device_queues:
            self._process_device_queue(device_id)
        
        if self.writer_thread:
            self.writer_thread.join(timeout=3.0)
        
        print(f"✅ Global DB Writer stopped (Saved: {self.total_saved}, Failed: {self.total_failed})")

# Create global instance
global_db_writer = GlobalDatabaseWriter()

# =====================
# SYSTEM SETTINGS
# =====================
@dataclass
class SystemSettings:
    """System-wide settings"""
    lc_cal_value: float = 1.37
    default_port: int = 1
    default_iteration_delay: float = 0.3
    max_connections: int = 10
    
    def validate(self):
        """Validate settings"""
        errors = []
        if not (0.1 <= self.lc_cal_value <= 10.0):
            errors.append("LC calibration value must be between 0.1 and 10.0")
        if not (0.1 <= self.default_iteration_delay <= 5.0):
            errors.append("Iteration delay must be between 0.1 and 5.0 seconds")
        if self.default_port <= 0:
            errors.append("Port must be positive")
        return errors

@dataclass
class AppConfig:
    """Centralized configuration from JSON"""
    def __init__(self):
        self.system_settings = config_manager.get_system_settings()
        
        self.tabs_config = {}
        tab_configs = config_manager.get_all_tab_configs()
        
        for tab_id, config in tab_configs.items():
            self.tabs_config[tab_id] = TabConfig(
                tab_id=tab_id,
                device_ip=config.device_ip,
                device_port=config.device_port,
                graph_indices=config.graph_indices,
                lc_max_limit=config.lc_max_limit,
                spark_threshold_positive=config.spark_threshold_positive,
                spark_threshold_negative=config.spark_threshold_negative,
                iteration_delay=self.system_settings.default_iteration_delay
            )

# =====================
# HEX DATA PARSER
# =====================
class HexDataParser:
    """Hex data parser for large data responses"""
    
    def __init__(self, system_settings: SystemSettings):
        self.system_settings = system_settings
        self.gain_factor = 10
        self.lc_cal_value = system_settings.lc_cal_value
        self.expected_graphs = 97
        self.bytes_per_graph = 4
        self.hex_chars_per_graph = 8
        self.min_hex_chars = self.expected_graphs * self.hex_chars_per_graph
        
    def set_gain_factor(self, gain: int):
        """Set gain factor"""
        self.gain_factor = gain
        print(f"✅ Gain factor updated to: {gain}")
    
    def hex_to_decimal(self, hex_value: str) -> Optional[int]:
        """Convert hex string to decimal"""
        try:
            return int(hex_value, 16)
        except (ValueError, TypeError):
            return None
    
    def calculate_voltage(self, decimal_value: int) -> float:
        if decimal_value is None:
            return 0.0
        return (6000 / 1023) * decimal_value / 10
    
    def calculate_temperature(self, decimal_value: int) -> float:
        if decimal_value is None:
            return 0.0
        return (2500 / 1023) * decimal_value / 10
    
    def calculate_lc(self, decimal_value: int) -> float:
        """Calculate LC with current gain_factor"""
        if decimal_value is None:
            return 0.0        
        result = decimal_value * 2.44 / 10 * self.lc_cal_value 
        return result
    
    def validate_hex_response(self, hex_string: str) -> bool:
        """Validate hex response"""
        try:
            hex_clean = hex_string.replace(' ', '').strip()
            char_count = len(hex_clean)
            
            if char_count < self.min_hex_chars:
                return False
            
            return True
            
        except Exception as e:
            print(f"❌ Hex validation error: {e}")
            return False
    
    def parse_hex_response(self, hex_string: str) -> Dict[str, Dict[str, any]]:
        """Parse hex response - handle variable length responses"""
        try:
            hex_clean = hex_string.replace(' ', '').strip()
            
            if len(hex_clean) % 8 != 0:
                hex_clean = hex_clean[:-(len(hex_clean) % 8)]
            
            bytes_list = [hex_clean[i:i+2] for i in range(0, len(hex_clean), 2)]
            
            total_bytes = len(bytes_list)
            available_graphs = total_bytes // 4
            
            graphs_to_parse = min(available_graphs, self.expected_graphs)
            
            graphs_dict = {}
            start_index = 0
            
            for graph_num in range(1, graphs_to_parse + 1):
                graph_key = f"graph{graph_num}"
                graphs_dict[graph_key] = {}
                graph_data = graphs_dict[graph_key]

                if start_index + 3 >= len(bytes_list):
                    break
                
                lo1 = bytes_list[start_index]
                hi1 = bytes_list[start_index + 1]
                lo2 = bytes_list[start_index + 2]
                hi2 = bytes_list[start_index + 3]
                
                start_index += 4
                
                combined_hex1 = f"{hi1}{lo1}"
                combined_hex2 = f"{hi2}{lo2}"
                
                decimal_val1 = self.hex_to_decimal(combined_hex1)
                decimal_val2 = self.hex_to_decimal(combined_hex2)

                graph_data["position1_hex"] = combined_hex1
                graph_data["position2_hex"] = combined_hex2
                graph_data["position1_decimal"] = decimal_val1
                graph_data["position2_decimal"] = decimal_val2

                if graph_num == 1:
                    if decimal_val1 is not None:
                        graph_data["voltage_v"] = self.calculate_voltage(decimal_val1)
                    if decimal_val2 is not None:
                        graph_data["temperature_c"] = self.calculate_temperature(decimal_val2)
                else:
                    if decimal_val1 is not None:
                        graph_data["lc_value"] = self.calculate_lc(decimal_val1)
                        graph_data["lc_raw_decimal"] = decimal_val1
                    if decimal_val2 is not None:
                        graph_data["spark_value"] = decimal_val2
                        graph_data["spark_hex"] = combined_hex2
            
            return graphs_dict
            
        except Exception as e:
            print(f"❌ Hex parsing error: {e}")
            return {}
    
    def format_data_for_display(self, parsed_data: Dict[str, Dict[str, any]], 
                                is_real_data: bool = True) -> Dict[str, GraphData]:
        """Format parsed data for display"""
        try:
            if len(parsed_data) < self.expected_graphs:
                print(f"⚠️ Only {len(parsed_data)} graphs, display may be incomplete")
            
            formatted_data = {}
            current_time = time.time()
            
            graph1_data = parsed_data.get("graph1", {})
            shared_voltage = graph1_data.get("voltage_v")
            shared_temp = graph1_data.get("temperature_c")
            
            for k, graph_data in parsed_data.items():
                if not k.startswith("graph"):
                    continue
                    
                try:
                    gnum = int(k.replace("graph", ""))
                    gname = f"Graph{gnum}"
                    
                    if gnum == 1:
                        formatted_data[gname] = GraphData(
                            graph_name=gname,
                            graph_number=gnum,
                            voltage=shared_voltage,
                            temperature=shared_temp,
                            lc_value=None,
                            spark_value=None,
                            lc_raw_hex=None,
                            spark_raw_hex=None,
                            timestamp=current_time,
                            is_real_data=is_real_data
                        )
                    else:
                        formatted_data[gname] = GraphData(
                            graph_name=gname,
                            graph_number=gnum,
                            voltage=shared_voltage,
                            temperature=shared_temp,
                            lc_value=graph_data.get("lc_value"),
                            spark_value=graph_data.get("spark_value"),
                            lc_raw_hex=graph_data.get("position1_hex"),
                            spark_raw_hex=graph_data.get("position2_hex"),
                            timestamp=current_time,
                            is_real_data=is_real_data
                        )
                except Exception as e:
                    print(f"⚠️ Error formatting {k}: {e}")
                    continue
            
            if len(formatted_data) >= self.expected_graphs:
                formatted_data = self.shift_graph_values(formatted_data)
            else:
                print(f"⚠️ Skipping shift - only {len(formatted_data)} graphs")
            
            return formatted_data
            
        except Exception as e:
            print(f"❌ Data formatting error: {e}")
            return {}
    
    def shift_graph_values(self, formatted_data: Dict[str, 'GraphData']) -> Dict[str, 'GraphData']:
        """Shift LC and Spark values forward"""
        try:
            if not formatted_data or len(formatted_data) < self.expected_graphs:
                return formatted_data
            
            graph1_data = formatted_data.get('Graph1')
            if not graph1_data:
                return formatted_data
            
            shared_voltage = graph1_data.voltage
            shared_temp = graph1_data.temperature
            shared_timestamp = graph1_data.timestamp
            is_real = graph1_data.is_real_data
            
            shifted_data = {}
            
            for i in range(1, 97):
                current_graph = f"Graph{i}"
                next_graph = f"Graph{i+1}"
                
                if next_graph in formatted_data:
                    next_data = formatted_data[next_graph]
                    
                    shifted_data[current_graph] = GraphData(
                        graph_name=current_graph,
                        graph_number=i,
                        voltage=shared_voltage,
                        temperature=shared_temp,
                        lc_value=next_data.lc_value,
                        spark_value=next_data.spark_value,
                        lc_raw_hex=next_data.lc_raw_hex,
                        spark_raw_hex=next_data.spark_raw_hex,
                        timestamp=shared_timestamp,
                        is_real_data=is_real
                    )
                else:
                    if current_graph in formatted_data:
                        shifted_data[current_graph] = formatted_data[current_graph]
            
            if 'Graph97' in formatted_data:
                graph97_data = formatted_data['Graph97']
                shifted_data['Graph97'] = GraphData(
                    graph_name='Graph97',
                    graph_number=97,
                    voltage=shared_voltage,
                    temperature=shared_temp,
                    lc_value=graph97_data.lc_value,
                    spark_value=graph97_data.spark_value,
                    lc_raw_hex=graph97_data.lc_raw_hex,
                    spark_raw_hex=graph97_data.spark_raw_hex,
                    timestamp=shared_timestamp,
                    is_real_data=is_real
                )
            
            return shifted_data
            
        except Exception as e:
            print(f"❌ Shift graph values error: {e}")
            return formatted_data
    
    def format_hex_response(self, response_bytes: bytes) -> str:
        """Format bytes to hex string"""
        return ' '.join(f'{b:02X}' for b in response_bytes)

# =====================
# OPTIMIZED DATA STORAGE
# =====================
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

# =====================
# SIMPLIFIED DATABASE MANAGER
# =====================
class SimplifiedDatabaseManager:
    """Simplified DB manager"""
    
    def __init__(self, device_id: str, config: TabConfig):
        self.device_id = device_id
        self.config = config
        self.enabled = MARIADB_AVAILABLE
        
        self.connection_pool = connection_pool
        self.db_queries = db_queries
        
        self.batch_queue: List[Tuple] = []
        self.batch_lock = threading.Lock()
        self.last_batch_time = time.time()
        
        self.batch_size = 100
        self.batch_timeout = 2.0
        self.max_queue_size = 1000
        self.writer_thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()
        
        self.consecutive_errors = 0
        self.max_errors = 10
        self.total_records_saved = 0
        self.last_health_check = time.time()
        
        self.device_connected = True
        self.last_connection_change = None
    
    def _background_writer(self):
        """Background writer"""
        while not self.stop_event.is_set():
            try:
                should_write = False
                batch_size = 0
                
                with self.batch_lock:
                    batch_size = len(self.batch_queue)
                    time_elapsed = time.time() - self.last_batch_time
                    
                    should_write = (
                        batch_size >= self.batch_size or
                        (batch_size > 0 and time_elapsed >= self.batch_timeout)
                    )
                
                if should_write:
                    success = self._flush_batch()
                    if success:
                        self.consecutive_errors = 0
                    else:
                        self.consecutive_errors += 1
                        
                        if self.consecutive_errors >= self.max_errors:
                            time.sleep(5.0)
                            self.consecutive_errors = 0
                
                time.sleep(0.2)
                
            except Exception as e:
                print(f"❌ {self.device_id}: Background writer error: {e}")
                time.sleep(1.0)

    def connect(self) -> bool:
        """Initialize database"""
        if not self.enabled:
            print(f"⚠️ Database disabled for {self.device_id}")
            return False
        
        try:
            with self.connection_pool.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                cursor.close()
            
            self._start_background_writer()
            
            print(f"✅ Database ready for {self.device_id}")
            return True
            
        except Exception as e:
            print(f"❌ Database connection failed for {self.device_id}: {e}")
            return False

    def _start_background_writer(self):
        """Start background writer"""
        self.stop_event.clear()
        self.writer_thread = threading.Thread(
            target=self._background_writer,
            name=f"DBWriter-{self.device_id}",
            daemon=True
        )
        self.writer_thread.start()

    def save_reading(self, iteration_number: int, response_time_ms: float, 
                     raw_hex: str) -> bool:
        """Queue reading for batch processing"""
        try:
            with self.batch_lock:
                if len(self.batch_queue) >= self.max_queue_size:
                    self.batch_queue.pop(0)
                    print(f"⚠️ {self.device_id}: Queue full, dropped oldest record")
                
                self.batch_queue.append((
                    iteration_number,
                    response_time_ms,
                    raw_hex
                ))
            return True
        except Exception as e:
            print(f"❌ {self.device_id}: Error queuing record: {e}")
            return False

    def _flush_batch(self) -> bool:
        """Flush batch to database"""
        batch_to_save = []
        with self.batch_lock:
            if not self.batch_queue:
                return True
            
            take_count = min(len(self.batch_queue), self.batch_size)
            batch_to_save = self.batch_queue[:take_count]
            del self.batch_queue[:take_count]
            self.last_batch_time = time.time()
        
        if not batch_to_save:
            return True
        
        success_count = 0
        error_count = 0
        
        for iteration_number, response_time_ms, raw_hex in batch_to_save:
            try:
                success = self.db_queries.save_device_reading(
                    self.device_id, iteration_number, response_time_ms, raw_hex
                )
                if success:
                    success_count += 1
                    self.total_records_saved += 1
                else:
                    error_count += 1
            except Exception as e:
                error_count += 1
                print(f"❌ {self.device_id}: Batch save error: {e}")
        
        if error_count > 0:
            print(f"⚠️ {self.device_id}: Batch save: {success_count} success, {error_count} errors")
        
        return success_count > 0

    def log_device_disconnect(self):
        """Log disconnect"""
        if self.device_connected:
            self.device_connected = False
            self.last_connection_change = time.time()
            
            try:
                self.db_queries.save_device_event(
                    self.device_id, 'DISCONNECT', 'Device disconnected'
                )
                print(f"📉 {self.device_id}: Disconnect logged")
            except Exception as e:
                print(f"❌ {self.device_id}: Disconnect log error: {e}")

    def log_device_reconnect(self):
        """Log reconnect"""
        if not self.device_connected:
            self.device_connected = True
            self.last_connection_change = time.time()
            
            try:
                self.db_queries.save_device_event(
                    self.device_id, 'CONNECT', 'Device reconnected'
                )
                print(f"📈 {self.device_id}: Reconnect logged")
            except Exception as e:
                print(f"❌ {self.device_id}: Reconnect log error: {e}")

    def save_threshold_alert(self, graph_name: str, alert_type: str,
                            alert_value: float, threshold_value: float):
        """Save threshold alert"""
        try:
            return self.db_queries.save_threshold_alert(
                self.device_id, graph_name, alert_type, alert_value, threshold_value
            )
        except Exception as e:
            print(f"❌ {self.device_id}: Save threshold alert error: {e}")
            return False

    def close(self):
        """Cleanup"""
        try:
            print(f"💾 {self.device_id}: Closing database...")
            
            if self.writer_thread:
                self.stop_event.set()
                self.writer_thread.join(timeout=3.0)
                self.writer_thread = None
            
            with self.batch_lock:
                remaining = len(self.batch_queue)
            
            if remaining > 0:
                print(f"💾 {self.device_id}: Flushing {min(remaining, 100)} records...")
                with self.batch_lock:
                    self.batch_queue = self.batch_queue[-100:]
                self._flush_batch()
            
            print(f"✅ {self.device_id}: Database closed")
            
        except Exception as e:
            print(f"❌ {self.device_id}: Database close error: {e}")

# =====================
# ULTRA-FAST DATA PIPELINE
# =====================
class UltraFastDataPipeline:
    def __init__(self, config: TabConfig, series: OptimizedSeriesStore, 
                 connector: OptimizedDeviceConnector,
                 system_settings: SystemSettings):
        self.config = config
        self.series = series
        self.connector = connector
        self.parser = HexDataParser(system_settings)
        
        # ✅ OPTIMIZED: Smaller RAM buffer for speed
        self.ram_buffer = HighSpeedRAMBuffer(max_records=10000)
        
        # ✅ OPTIMIZED: Direct DB connection
        self.db_manager = SimplifiedDatabaseManager(
            device_id=config.tab_id,
            config=config
        )
        
        # ✅ OPTIMIZED: Single thread with event-driven approach
        self.collection_thread = None
        self.processing_thread = None
        self.stop_event = threading.Event()
        self._running = False
        
        # ✅ OPTIMIZED: Adaptive timing
        self._iteration_counter = 0
        self._last_valid_data = None
        
        # Callbacks
        self.data_callbacks: List[Callable] = []
        
        # ✅ OPTIMIZED: Lightweight threshold monitoring
        self.threshold_violations: Dict[str, Dict[str, bool]] = {}
        self.threshold_lock = threading.RLock()
        
        # ✅ OPTIMIZED: Reduced throttling
        self._last_callback_time = 0
        self._callback_interval = 0.05  # 50ms (was 100ms)
        
        # ✅ OPTIMIZED: Adaptive performance tracking
        self._last_rtt = 0
        self._consecutive_errors = 0
        self._processed_count = 0
        
        # ✅ OPTIMIZED: Event-driven approach
        self._data_queue = Queue(maxsize=50)  # Smaller queue for speed
        
    def start(self):
        """Start ultra-fast pipeline"""
        if self._running:
            return True
        
        try:
            self.stop_event.clear()
            self._running = True
            
            # Start DB manager
            if MARIADB_AVAILABLE:
                self.db_manager.connect()
            
            # Start TWO threads for parallelism:
            self.collection_thread = threading.Thread(
                target=self._data_collection_loop,
                daemon=True,
                name=f"Collector-{self.config.tab_id}"
            )
            
            self.processing_thread = threading.Thread(
                target=self._data_processing_loop,
                daemon=True,
                name=f"Processor-{self.config.tab_id}"
            )
            
            self.collection_thread.start()
            self.processing_thread.start()
            
            print(f"🚀 Ultra-fast pipeline started for {self.config.tab_id}")
            return True
            
        except Exception as e:
            print(f"❌ Pipeline start error: {e}")
            self._running = False
            return False
    
    def _data_collection_loop(self):
        """ULTRA-FAST: Only collects data, minimal processing"""
        print(f"📡 Data collector started for {self.config.tab_id}")
        
        while not self.stop_event.is_set() and self._running:
            try:
                # ✅ OPTIMIZED: Direct collection with timeout
                start_time = time.perf_counter()
                resp, rtt, is_real = self.connector.send_command()
                end_time = time.perf_counter()
                
                if not is_real or not resp:
                    time.sleep(0.001)
                    continue
                
                # ✅ OPTIMIZED: Queue raw data for parallel processing
                try:
                    self._data_queue.put({
                        'raw_data': resp,
                        'rtt': rtt,
                        'is_real': is_real,
                        'collection_time': end_time - start_time
                    }, timeout=0.01)
                except queue.Full:
                    pass  # Skip if queue is full
                
                # ✅ OPTIMIZED: Adaptive delay based on actual performance
                processing_time = end_time - start_time
                adaptive_delay = max(0.001, self.config.iteration_delay - processing_time)
                
                if adaptive_delay > 0.001:
                    time.sleep(adaptive_delay)
                
            except Exception as e:
                if not self.stop_event.is_set():
                    print(f"❌ Collector error: {e}")
                time.sleep(0.01)
        
        print(f"✅ Data collector stopped for {self.config.tab_id}")
    
    def _data_processing_loop(self):
        """ULTRA-FAST: Parallel processing of collected data"""
        print(f"⚡ Data processor started for {self.config.tab_id}")
        
        while not self.stop_event.is_set():
            try:
                # ✅ OPTIMIZED: Non-blocking get with timeout
                try:
                    data_packet = self._data_queue.get(timeout=0.1)
                except queue.Empty:
                    continue
                
                start_time = time.perf_counter()
                
                # Process the data packet
                self._process_data_packet(data_packet)
                
                processing_time = time.perf_counter() - start_time
                
                # Mark task as done
                self._data_queue.task_done()
                
                # Performance tracking
                self._processed_count += 1
                
                # ✅ OPTIMIZED: Adaptive processing based on load
                if processing_time > 0.05:  # 50ms threshold
                    print(f"⚠️ Slow processing: {processing_time:.3f}s")
                
            except Exception as e:
                if not self.stop_event.is_set():
                    print(f"❌ Processor error: {e}")
                time.sleep(0.01)
        
        print(f"✅ Data processor stopped for {self.config.tab_id}")
    
    def _process_data_packet(self, data_packet: dict):
        """ULTRA-FAST: Process single data packet"""
        try:
            resp = data_packet['raw_data']
            rtt = data_packet['rtt']
            is_real = data_packet['is_real']
            
            if not is_real or not resp:
                return
            
            # ✅ OPTIMIZED: Fast hex formatting
            hex_spaced = ' '.join(f'{b:02X}' for b in resp)
            
            # ✅ OPTIMIZED: Quick length check only
            hex_clean = hex_spaced.replace(' ', '')
            if len(hex_clean) < 776:  # Minimum for 97 graphs
                return  # Skip partial data
            
            # ✅ OPTIMIZED: Fast parsing with minimal validation
            parsed = self.parser.parse_hex_response(hex_spaced)
            
            if not parsed or len(parsed) < 10:  # Minimal validation
                return
            
            # ✅ OPTIMIZED: Fast formatting
            formatted = self.parser.format_data_for_display(parsed, is_real_data=is_real)
            
            if not formatted:
                return
            
            self._last_valid_data = formatted
            self._iteration_counter += 1
            iteration_number = self._iteration_counter
            
            # ✅ OPTIMIZED: Direct DB queuing (no intermediate buffer)
            if len(formatted) >= 97:  # Only save complete data
                global_db_writer.queue_record(self.config.tab_id, {
                    'iteration': iteration_number,
                    'response_time_ms': rtt,
                    'raw_hex': hex_spaced
                })
            
            # ✅ OPTIMIZED: Update series store (fast)
            self._update_series_store_fast(formatted, is_real_data=is_real)
            
            # ✅ OPTIMIZED: Notify GUI (fast, throttled)
            current_time = time.time()
            if current_time - self._last_callback_time >= self._callback_interval:
                self._notify_callbacks_fast(formatted, iteration_number, rtt)
                self._last_callback_time = current_time
            
            # ✅ OPTIMIZED: Check thresholds (every 20 iterations for speed)
            if iteration_number % 20 == 0:
                self._check_thresholds_fast(formatted)
            
        except Exception as e:
            print(f"❌ Process packet error: {e}")
    
    def _update_series_store_fast(self, formatted: Dict[str, GraphData], is_real_data: bool = True):
        """ULTRA-FAST: Update series store"""
        try:
            ts = time.time()
            
            # ✅ OPTIMIZED: Batch update for speed
            updates = []
            for gname, graph_data in formatted.items():
                if graph_data.voltage is not None:
                    updates.append((f"{gname}:voltage", ts, float(graph_data.voltage), is_real_data))
                
                if graph_data.temperature is not None:
                    updates.append((f"{gname}:temp", ts, float(graph_data.temperature), is_real_data))
                
                if graph_data.graph_number != 1 and graph_data.lc_value is not None:
                    updates.append((f"{gname}:lc", ts, float(graph_data.lc_value), is_real_data))
            
            # Apply all updates
            for update in updates:
                self.series.push(*update)
                
        except Exception as e:
            print(f"❌ Fast update series error: {e}")
    
    def _notify_callbacks_fast(self, formatted: Dict[str, GraphData], iteration: int, rtt: float):
        """ULTRA-FAST: Notify GUI callbacks"""
        for callback in self.data_callbacks:
            try:
                callback(formatted, iteration, rtt)
            except Exception as e:
                print(f"❌ Fast callback error: {e}")
    
    def _check_thresholds_fast(self, formatted: Dict[str, GraphData]):
        """ULTRA-FAST: Check thresholds"""
        try:
            current_time = time.time()
            
            with self.threshold_lock:
                for graph_name, graph_data in formatted.items():
                    if graph_name not in self.threshold_violations:
                        self.threshold_violations[graph_name] = {'LC': False, 'SPARK': False}
                    
                    # Quick LC check
                    if graph_data.lc_value is not None:
                        lc_violated = graph_data.lc_value > self.config.lc_max_limit
                        self.threshold_violations[graph_name]['LC'] = lc_violated
                    
                    # Quick Spark check
                    if graph_data.spark_value is not None:
                        spark_violated = (
                            graph_data.spark_value > self.config.spark_threshold_positive or
                            graph_data.spark_value < self.config.spark_threshold_negative
                        )
                        self.threshold_violations[graph_name]['SPARK'] = spark_violated
                        
        except Exception as e:
            print(f"❌ Fast threshold check error: {e}")

    def stop(self):
        """Stop pipeline with proper cleanup"""
        if not self._running:
            return
        
        try:
            print(f"🛑 Stopping pipeline for {self.config.tab_id}...")
            
            self.stop_event.set()
            self._running = False
            
            # Wait for threads
            if self.collection_thread and self.collection_thread.is_alive():
                self.collection_thread.join(timeout=2.0)
            
            if self.processing_thread and self.processing_thread.is_alive():
                self.processing_thread.join(timeout=2.0)
            
            # Close DB manager
            self.db_manager.close()
            
            print(f"✅ Pipeline stopped for {self.config.tab_id}")
            
        except Exception as e:
            print(f"❌ Pipeline stop error: {e}")
    
    def add_data_callback(self, callback: Callable):
        """Add data callback"""
        try:
            if callback not in self.data_callbacks:
                self.data_callbacks.append(callback)
        except Exception as e:
            print(f"❌ Add callback error: {e}")
    
    def has_threshold_violations(self) -> bool:
        """Check if any threshold violations exist"""
        try:
            with self.threshold_lock:
                for graph_violations in self.threshold_violations.values():
                    if any(graph_violations.values()):
                        return True
                return False
        except:
            return False
    
    def get_graph_violations(self, graph_name: str) -> Dict[str, bool]:
        """Get violations for a specific graph"""
        try:
            with self.threshold_lock:
                violations = self.threshold_violations.get(graph_name, {})
                return {
                    'LC': violations.get('LC', False),
                    'SPARK': violations.get('SPARK', False)
                }
        except:
            return {'LC': False, 'SPARK': False}
    
    def get_violation_count(self) -> int:
        """Get total violation count"""
        try:
            with self.threshold_lock:
                count = 0
                for graph_violations in self.threshold_violations.values():
                    count += sum(1 for v in graph_violations.values() if v)
                return count
        except:
            return 0
    
    def update_gain_factor(self, gain_factor: int):
        """Update gain factor in parser"""
        self.parser.set_gain_factor(gain_factor)
        print(f"📊 Pipeline gain factor updated to: {gain_factor}")
    
    @property
    def iteration_count(self) -> int:
        return self._iteration_counter
    
    @property
    def is_running(self) -> bool:
        return self._running

# =====================
# ENHANCED ALCON SYSTEM
# =====================
class OptimizedALconSystem:
    def __init__(self, config: TabConfig, system_settings: SystemSettings):
        self.config = config
        self.system_settings = system_settings
        self.series_store = OptimizedSeriesStore(max_points=config.max_points)
        
        self.device_connector = OptimizedDeviceConnector(config)
        
        self.data_pipeline = UltraFastDataPipeline(
            config=config, 
            series=self.series_store,
            connector=self.device_connector, 
            system_settings=system_settings
        )
        
        self.db_manager = self.data_pipeline.db_manager
        
        self._running = False
        self._connection_callbacks: List[Callable] = []
        
        self.auto_connect_enabled = True
        
        self.device_connector.add_connection_callback(self._on_connection_change)
        
    def add_connection_callback(self, callback: Callable):
        """Add connection callback"""
        self._connection_callbacks.append(callback)

    def _on_connection_change(self, connected: bool):
        """Handle connection change"""
        for callback in self._connection_callbacks:
            try:
                callback(connected)
            except Exception as e:
                print(f"❌ Connection callback error: {e}")
        
        if connected:
            self.db_manager.log_device_reconnect()
        else:
            self.db_manager.log_device_disconnect()
        
        print(f"📡 {self.config.tab_id}: Device {'connected' if connected else 'disconnected'}")

    def connect_device(self) -> Tuple[bool, Optional[str]]:
        """Connect to device"""
        success, device_id = self.device_connector.connect()
        return success, device_id

    def start_monitoring(self) -> bool:
        """Start monitoring"""
        if self._running:
            print(f"⚠️ Already running for {self.config.tab_id}")
            return True
        
        if not self.device_connector.connected:
            print(f"❌ {self.config.tab_id}: Device not connected. Cannot start monitoring.")
            return False
        
        try:
            if MARIADB_AVAILABLE:
                self.db_manager.connect()
            
            if self.device_connector.connected:
                self.device_connector.send_gain_once()
            
            success = self.data_pipeline.start()
            if success:
                self._running = True
                print(f"🚀 Monitoring started for {self.config.tab_id}")
            return success
            
        except Exception as e:
            print(f"❌ Start monitoring error: {e}")
            self._running = False
            return False

    def stop_monitoring(self):
        """Stop monitoring"""
        if not self._running:
            return
        
        try:
            self.data_pipeline.stop()
            self._running = False
            print(f"⏸️ Monitoring stopped for {self.config.tab_id}")
        except Exception as e:
            print(f"❌ Stop monitoring error: {e}")

    def add_data_callback(self, callback: Callable):
        """Add data callback"""
        self.data_pipeline.add_data_callback(callback)

    def get_tab_data(self) -> Dict[str, Dict[str, np.ndarray]]:
        """Get tab data"""
        graph_names = [f"Graph{i}" for i in self.config.graph_indices]
        return self.series_store.snapshot_tab(graph_names)

    def get_latest_values(self) -> Dict[str, Dict[str, Optional[float]]]:
        """Get latest values"""
        graph_names = [f"Graph{i}" for i in self.config.graph_indices]
        return self.data_pipeline.get_latest_data(graph_names)

    def set_thresholds(self, lc_max: float, spark_threshold_positive: float, spark_threshold_negative: float):
        """Update thresholds"""
        self.config.lc_max_limit = lc_max
        self.config.spark_threshold_positive = spark_threshold_positive
        self.config.spark_threshold_negative = spark_threshold_negative

    def clear_data(self):
        """Clear data"""
        self.series_store.clear_all()

    def export_data(self, filename: str):
        """Export data"""
        try:
            data = self.get_tab_data()
            export_data = {
                'timestamp': datetime.now().isoformat(),
                'tab': self.config.tab_id,
                'device_ip': self.config.device_ip,
                'device_id': self.device_connector.device_id,
                'graphs': {}
            }
            
            for gname, graph_data in data.items():
                export_data['graphs'][gname] = {
                    'temperature': graph_data['temperature'].tolist() if len(graph_data['temperature']) > 0 else [],
                    'voltage': graph_data['voltage'].tolist() if len(graph_data['voltage']) > 0 else [],
                    'lc': graph_data['lc'].tolist() if len(graph_data['lc']) > 0 else []
                }
            
            with open(filename, 'w') as f:
                json.dump(export_data, f, indent=2)
            print(f"📊 Data exported to {filename}")
        except Exception as e:
            print(f"❌ Export error: {e}")
            
    def has_threshold_violations(self) -> bool:
        """Check violations"""
        return self.data_pipeline.has_threshold_violations()

    def get_graph_violations(self, graph_name: str) -> Dict[str, bool]:
        """Get graph violations"""
        return self.data_pipeline.get_graph_violations(graph_name)

    def get_violation_count(self) -> int:
        """Get violation count"""
        return self.data_pipeline.get_violation_count()

    def update_gain_factor(self, gain_factor: int):
        """Update gain factor"""
        self.device_connector.gain_factor = gain_factor
        self.data_pipeline.update_gain_factor(gain_factor)

    def send_gain_command(self, gain_command: str) -> Tuple[bool, Optional[str]]:
        """Send gain command to device"""
        return self.device_connector.send_gain_command(gain_command)

    def query_gain(self) -> Tuple[bool, Optional[str]]:
        """Query current gain setting"""
        return self.device_connector.query_gain()

    @property
    def current_gain_factor(self) -> int:
        """Get current gain factor"""
        return self.device_connector.gain_factor

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def is_connected(self) -> bool:
        return self.device_connector.connected

    @property
    def device_id(self) -> Optional[str]:
        return self.device_connector.device_id

    @property
    def iteration_count(self) -> int:
        return self.data_pipeline.iteration_count

    @property
    def performance_metrics(self) -> PerformanceMetrics:
        return self.data_pipeline.metrics

# =====================
# STARTUP CONNECTION MANAGER
# =====================
class StartupConnectionManager:
    """Manage device connections at startup"""
    def __init__(self, app_config: AppConfig):
        self.app_config = app_config
        self.connection_results = {}

    def connect_all_async(self, callback: Callable):
        """Connect to all devices in parallel, non-blocking"""
        
        def _connect_device(tab_id: str, config: TabConfig):
            """Connect single device with retry"""
            connector = OptimizedDeviceConnector(config)
            
            try:
                success, device_id = connector.connect()
            except Exception as e:
                print(f"❌ Startup connection failed for {tab_id}: {e}")
                success, device_id = False, None
            
            return {
                'tab_id': tab_id,
                'success': success,
                'device_id': device_id,
                'connector': connector if success else None
            }
        
        def _collect_results():
            """Collect connection results from all threads"""
            results = {}
            
            with ThreadPoolExecutor(max_workers=4) as executor:
                futures = {}
                for tab_id, config in self.app_config.tabs_config.items():
                    future = executor.submit(_connect_device, tab_id, config)
                    futures[future] = tab_id
                
                for future in list(futures.keys()):
                    tab_id = futures[future]
                    try:
                        result = future.result(timeout=4.0)
                        results[tab_id] = result
                        print(f"✅ Connection result for {tab_id}: {result['success']}")
                    except Exception as e:
                        print(f"⚠️ Timeout/Error for {tab_id}: {e}")
                        results[tab_id] = {
                            'tab_id': tab_id,
                            'success': False,
                            'device_id': None,
                            'connector': None
                        }
                
                self.connection_results = results
                
                callback(results)
        
        thread = threading.Thread(target=_collect_results, daemon=True)
        thread.start()