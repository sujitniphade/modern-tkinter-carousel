"""
batched_updater.py - Batches GUI updates for responsiveness
"""

import threading
import time
from queue import Queue, Empty
from logic import SafeExecutor

class BatchedGUIUpdater:
    """Batches GUI updates for responsiveness"""
    
    def __init__(self, root):
        self.root = root
        self.update_queue: Queue = Queue(maxsize=100)
        self.running = False
        self.update_interval = 50  # ✅ FASTER: 20 Hz updates (was 100ms)
        self.dropped_updates = 0
        self.last_update = time.time()
        self.update_thread = None
    
    def start(self):
        self.running = True
        self._start_update_thread()
    
    def _start_update_thread(self):
        def process_updates():
            while self.running:
                try:
                    updates_processed = 0
                    max_updates = 20  # ✅ FASTER: Process more updates per batch
                    start_time = time.time()
                    
                    while not self.update_queue.empty() and updates_processed < max_updates:
                        if time.time() - start_time > 0.03:  # ✅ FASTER: 30ms limit
                            break
                        
                        try:
                            callback, args, kwargs = self.update_queue.get_nowait()
                            self.root.after(0, lambda c=callback, a=args, k=kwargs: 
                                          SafeExecutor.execute_silent(c, *a, **k))
                            updates_processed += 1
                        except Empty:
                            break
                        except Exception as e:
                            print(f"❌ GUI update error: {e}")
                    
                    time.sleep(0.02)  # ✅ FASTER: 50 Hz check (was 50ms)
                    
                except Exception as e:
                    print(f"❌ Update thread error: {e}")
                    time.sleep(0.1)
        
        self.update_thread = threading.Thread(
            target=process_updates, 
            daemon=True, 
            name="GUI-Update-Thread"
        )
        self.update_thread.start()
    
    def stop(self):
        self.running = False
        if self.update_thread:
            self.update_thread.join(timeout=2.0)
            self.update_thread = None
    
    def schedule_update(self, callback, *args, **kwargs):
        try:
            self.update_queue.put((callback, args, kwargs), timeout=0.01)
        except:
            self.dropped_updates += 1
            if self.dropped_updates % 100 == 0:
                print(f"⚠️ Dropped {self.dropped_updates} GUI updates")