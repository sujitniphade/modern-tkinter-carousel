"""
data_pipeline.py - Ultra-fast data pipeline
"""

import threading
import time
import queue
from typing import Dict, List, Callable, Optional
from ..core.models import GraphData
from ..parsers.hex_parser import HexDataParser
from ..storage.ram_buffer import HighSpeedRAMBuffer
from ..storage.series_store import OptimizedSeriesStore
from ..storage.database import SimplifiedDatabaseManager
from ..devices.connection_manager import OptimizedDeviceConnector
from ..pipelines.global_writer import global_db_writer
from Database.core.connection import connection_pool
from Database.core.queries import db_queries
MARIADB_AVAILABLE = True
from queue import Queue, Empty, PriorityQueue


class UltraFastDataPipeline:
    def __init__(self, config, series: OptimizedSeriesStore, 
                 connector: OptimizedDeviceConnector,
                 system_settings):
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
