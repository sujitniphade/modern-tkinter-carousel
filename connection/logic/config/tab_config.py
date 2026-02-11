"""
tab_config.py - Tab configuration
"""

from dataclasses import dataclass, field
from typing import List, Optional
from login.config_manager import config_manager
from ..core.performance import PerformanceConfig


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