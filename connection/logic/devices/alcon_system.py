"""
alcon_system.py - Optimized ALCON system
"""

from typing import Dict, Tuple, Optional, Callable,List
import numpy as np
from datetime import datetime
import json

from ..config.tab_config import TabConfig
from ..config.system_settings import SystemSettings
from ..storage.series_store import OptimizedSeriesStore
from ..pipelines.data_pipeline import UltraFastDataPipeline
from ..devices.connection_manager import OptimizedDeviceConnector
from ..core.performance import PerformanceMetrics
from Database.core.connection import connection_pool
from Database.core.queries import db_queries

MARIADB_AVAILABLE = True

class OptimizedALconSystem:
    def __init__(self, config: TabConfig, system_settings: SystemSettings):
        self.config = config
        self.system_settings = system_settings
        self.series_store = OptimizedSeriesStore(max_points=config.max_points)
 
        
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
