"""
global_writer.py - Global database writer
"""

import threading
import os
import time
from typing import Dict, List
from collections import deque
from Database.core.queries import db_queries


class GlobalDatabaseWriter:
    """Single DB writer for ALL devices - THREAD SAFE"""
    
    def __init__(self):
        self.device_queues: Dict[str, deque] = {}
        self.locks: Dict[str, threading.Lock] = {}
        self.stop_event = threading.Event()
        self.writer_thread = None

    
    def __init__(self):
        self.device_queues: Dict[str, deque] = {}
        self.locks: Dict[str, threading.Lock] = {}
        self.stop_event = threading.Event()
        self.writer_thread = None     
        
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
