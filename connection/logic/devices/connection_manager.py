"""
connection_manager.py - Startup connection manager
"""

import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Callable
from ..devices.alcon_system import OptimizedDeviceConnector
from config.tab_config import TabConfig

class StartupConnectionManager:
    """Manage device connections at startup"""
    def __init__(self, app_config):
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