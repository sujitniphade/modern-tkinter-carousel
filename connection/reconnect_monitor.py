"""
connection/reconnect_monitor.py
Global reconnection monitoring for all devices
"""

import threading
import time
from typing import Dict

class GlobalReconnectMonitor:
    """Single reconnect monitor for ALL devices"""
    
    def __init__(self):
        self.devices: Dict[str, any] = {}
        self.stop_event = threading.Event()
        self.monitor_thread = None
    
    def register_device(self, device_id: str, connector):
        """Register device connector"""
        self.devices[device_id] = connector
        print(f"✅ Registered {device_id} with GlobalReconnectMonitor")
    
    def start(self):
        """Start monitor thread"""
        self.stop_event.clear()
        self.monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True,
            name="GlobalReconnectMonitor"
        )
        self.monitor_thread.start()
        print("🚀 Global Reconnect Monitor started")
    
    def _monitor_loop(self):
        """Monitor ALL devices in single thread"""
        while not self.stop_event.is_set():
            try:
                for device_id, connector in list(self.devices.items()):
                    if not connector.connected:
                        self._try_reconnect(device_id, connector)
                
                time.sleep(3.0)  # Check every 3 seconds
                
            except Exception as e:
                print(f"❌ Global reconnect monitor error: {e}")
                time.sleep(5.0)
    
    def _try_reconnect(self, device_id: str, connector):
        """Try reconnecting a device"""
        try:
            current_time = time.time()
            backoff = min(10.0, 2.0 * (1.5 ** connector.reconnect_count))
            
            if current_time - connector.last_reconnect > backoff:
                print(f"🔄 Auto-reconnecting {device_id}...")
                success, _ = connector.connect()
                
                if success:
                    print(f"✅ {device_id} reconnected")
                    connector.reconnect_count = 0
                else:
                    connector.reconnect_count += 1
                    
        except Exception as e:
            print(f"❌ Reconnect error for {device_id}: {e}")
    
    def stop(self):
        """Stop monitor"""
        self.stop_event.set()
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2.0)
        print("✅ Global Reconnect Monitor stopped")

# Create global instance
global_reconnect_monitor = GlobalReconnectMonitor()