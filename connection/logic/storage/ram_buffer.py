"""
ram_buffer.py - High-speed RAM buffer
"""

import threading
from collections import deque
from typing import Dict, List
import time
from ..core.models import GraphData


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

