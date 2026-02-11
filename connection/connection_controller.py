"""
connection/connection_controller.py
Centralized connection management for all devices
"""

import threading
from typing import Dict, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed

class ConnectionController:
    """Centralized connection management"""
    
    def __init__(self, app_config):
        self.app_config = app_config
        self.connectors: Dict[str, any] = {}
        self.connection_states: Dict[str, bool] = {}
        self.lock = threading.Lock()
        self.auto_connect_enabled = True

    def register_device(self, tab_id: str, connector):
        """Register device connector"""
        with self.lock:
            self.connectors[tab_id] = connector
            self.connection_states[tab_id] = connector.connected
            
            connector.add_connection_callback(
                lambda connected, tid=tab_id: self._update_connection_state(tid, connected)
            )
            print(f"✅ {tab_id}: Device registered with ConnectionController")

    def _update_connection_state(self, tab_id: str, connected: bool):
        """Update connection state"""
        with self.lock:
            self.connection_states[tab_id] = connected
            print(f"🔄 {tab_id}: Connection state updated to {connected}")

    def connect_single(self, tab_id: str, callback: Callable):
        """Connect single device"""
        def _connect():
            connector = self.connectors.get(tab_id)
            if not connector:
                callback(False, f"{tab_id} not found")
                return
            
            success, device_id = connector.connect()
            callback(success, device_id)
        
        threading.Thread(target=_connect, daemon=True, name=f"Connect-{tab_id}").start()

    def disconnect_single(self, tab_id: str, callback: Callable):
        """Disconnect single device"""
        def _disconnect():
            connector = self.connectors.get(tab_id)
            if connector:
                connector.close()
                callback(True)
            else:
                callback(False)
        
        threading.Thread(target=_disconnect, daemon=True, name=f"Disconnect-{tab_id}").start()

    def connect_all(self, callback: Callable):
        """Connect all devices in parallel"""
        def _connect_all():
            results = {}
            
            print(f"🔗 Connecting {len(self.connectors)} devices...")
            
            with ThreadPoolExecutor(max_workers=4) as executor:
                futures = {
                    executor.submit(self.connectors[tid].connect): tid
                    for tid in self.connectors.keys()
                }
                
                for future in as_completed(futures, timeout=15):
                    tab_id = futures[future]
                    try:
                        success, device_id = future.result(timeout=5)
                        results[tab_id] = (success, device_id if success else "Connection failed")
                        print(f"{'✅' if success else '❌'} {tab_id}: {device_id if success else 'Failed'}")
                    except Exception as e:
                        results[tab_id] = (False, f"Error: {str(e)}")
                        print(f"❌ {tab_id}: Error - {e}")
            
            callback(results)
        
        threading.Thread(target=_connect_all, daemon=True, name="ConnectAll").start()

    def disconnect_all(self, callback: Callable):
        """Disconnect all devices"""
        def _disconnect_all():
            print(f"🔌 Disconnecting {len(self.connectors)} devices...")
            
            for tab_id, connector in self.connectors.items():
                try:
                    connector.close()
                    print(f"✅ {tab_id}: Disconnected")
                except Exception as e:
                    print(f"❌ {tab_id}: Disconnect error - {e}")
            
            callback(True)
        
        threading.Thread(target=_disconnect_all, daemon=True, name="DisconnectAll").start()

    def get_status(self, tab_id: str) -> bool:
        """Get connection status"""
        with self.lock:
            return self.connection_states.get(tab_id, False)