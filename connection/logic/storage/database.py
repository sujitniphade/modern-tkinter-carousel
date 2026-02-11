"""
database.py - Simplified database manager
"""

import threading
import time
from typing import Optional, Tuple,List
from Database.core.connection import connection_pool
from Database.core.queries import db_queries

MARIADB_AVAILABLE = True


class SimplifiedDatabaseManager:
    """Simplified DB manager"""
    
    def __init__(self, device_id: str, config):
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
