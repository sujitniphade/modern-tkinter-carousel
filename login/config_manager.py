"""
config_manager.py - JSON Configuration Manager
Single source for all configurations
"""

import json
import os
from typing import Dict, Any, Optional
import threading
from dataclasses import dataclass, field, asdict
from typing import List
import copy

@dataclass
class LabelingConfig:
    """Labeling configuration loaded from JSON"""
    ccu_labels: List[str] = field(default_factory=lambda: ["CCU1", "CCU2", "CCU3", "CCU4"])
    channel_labels: Dict[str, str] = field(default_factory=dict)
    capacitor_labels: Dict[str, List[str]] = field(default_factory=dict)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LabelingConfig':
        config_dict = {
            'ccu_labels': data.get('ccu_labels', ["CCU1", "CCU2", "CCU3", "CCU4"]),
            'channel_labels': data.get('channel_labels', {}),
            'capacitor_labels': data.get('capacitor_labels', {})
        }
        return cls(**config_dict)
    
    def get_ccu_label(self, index: int) -> str:
        """Get CCU label by index (0-based)"""
        if 0 <= index < len(self.ccu_labels):
            return self.ccu_labels[index]
        return f"CCU{index+1}"
    
    def get_channel_label(self, channel_id: str) -> str:
        """Get channel label by channel ID (CH1, CH2, etc.)"""
        return self.channel_labels.get(channel_id, channel_id)
    
    def get_capacitor_label(self, command: str, capacitor_index: int) -> str:
        """Get capacitor label by command and index"""
        try:
            if command in self.capacitor_labels and capacitor_index < len(self.capacitor_labels[command]):
                return self.capacitor_labels[command][capacitor_index]
        except:
            pass
        return f"Capacitor {capacitor_index + 1}"

@dataclass
class SystemSettings:
    """System-wide settings loaded from JSON"""
    lc_cal_value: float = 1.37
    lc_min_limit: float = 0.5
    lc_max_limit: float = 10.0
    default_port: int = 1
    default_iteration_delay: float = 0.3
    max_connections: int = 10
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SystemSettings':
        return cls(
            lc_cal_value=data.get('lc_cal_value', 1.37),
            lc_min_limit=data.get('lc_min_limit', 0.5),
            lc_max_limit=data.get('lc_max_limit', 10.0),
            default_port=data.get('default_port', 1),
            default_iteration_delay=data.get('default_iteration_delay', 0.3),
            max_connections=data.get('max_connections', 10)
        )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'lc_cal_value': self.lc_cal_value,
            'lc_min_limit': self.lc_min_limit,
            'lc_max_limit': self.lc_max_limit,
            'default_port': self.default_port,
            'default_iteration_delay': self.default_iteration_delay,
            'max_connections': self.max_connections
        }

@dataclass
class TabConfig:
    """Tab configuration loaded from JSON"""
    tab_id: str
    device_ip: str
    device_port: int
    graph_indices: List[int]
    lc_min_limit: float = 0.5
    lc_max_limit: float = 10.0
    spark_threshold_positive: float = 7.5
    spark_threshold_negative: float = -7.5
    
    # Default values for other settings
    command: str = "REaD DaTa"
    iteration_delay: float = 0.3
    db_table: str = "device_readings"
    db_host: str = "10.7.0.252"
    db_user: str = "root"
    db_password: str = "redhat"
    db_name: str = "voltage_readings"
    socket_timeout: float = 2.0
    buffer_size: int = 4096
    max_frames: int = 1000
    max_points: int = 300
    
    @classmethod
    def from_dict(cls, tab_id: str, data: Dict[str, Any]) -> 'TabConfig':
        config_dict = {
            'tab_id': tab_id,
            'device_ip': data.get('device_ip', '10.7.0.37'),
            'device_port': data.get('device_port', 1),
            'graph_indices': data.get('graph_indices', list(range(1, 9))),
            'lc_min_limit': data.get('lc_min_limit', 0.5),
            'lc_max_limit': data.get('lc_max_limit', 10.0),
            'spark_threshold_positive': data.get('spark_threshold_positive', 7.5),
            'spark_threshold_negative': data.get('spark_threshold_negative', -7.5)
        }
        return cls(**config_dict)
    
    def validate_lc(self, lc_value: float) -> Dict[str, bool]:
        """Validate LC value against min/max limits"""
        return {
            'within_range': self.lc_min_limit <= lc_value <= self.lc_max_limit,
            'above_max': lc_value > self.lc_max_limit,
            'below_min': lc_value < self.lc_min_limit,
            'is_valid': self.lc_min_limit <= lc_value <= self.lc_max_limit
        }

@dataclass
class PerformanceConfig:
    """Performance configuration loaded from JSON"""
    gui_update_interval: int = 50
    graph_update_interval: int = 50
    worker_threads: int = 4
    max_points_display: int = 300
    max_points_memory: int = 1000
    socket_timeout: float = 2.0
    connection_timeout: float = 3.0
    db_batch_size: int = 100
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PerformanceConfig':
        return cls(**data)

@dataclass
class AppConfig:
    """Complete application configuration"""
    system_settings: SystemSettings
    tabs_config: Dict[str, TabConfig]
    performance_config: PerformanceConfig
    database_config: Dict[str, Any]

class ConfigManager:
    """JSON configuration manager with singleton pattern"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.config_file = "config.json"
            self.config = self._load_config()
            self.app_config = self._create_app_config()
            self.labeling_config = self._create_labeling_config()
            self.initialized = True
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from JSON file"""
        try:
            if not os.path.exists(self.config_file):
                print(f"⚠️ Config file {self.config_file} not found, creating default...")
                default_config = self._get_default_config()
                self._save_config(default_config)
                print(f"✅ Default config created at {self.config_file}")
                return default_config
            
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                print(f"✅ Config loaded from {self.config_file}")
                return config
        except json.JSONDecodeError as e:
            print(f"❌ JSON decoding error: {e}")
            print("⚠️ Creating default config due to error...")
            default_config = self._get_default_config()
            self._save_config(default_config)
            return default_config
        except Exception as e:
            print(f"❌ Config loading error: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            "database": {
                "host": "10.7.0.252",
                "user": "root",
                "password": "redhat",
                "name": "voltage_readings",
                "pool_size": 2
            },
            "system_settings": {
                "lc_cal_value": 1.995,
                "lc_min_limit": 0.5,
                "lc_max_limit": 10.0,
                "default_port": 1,
                "default_iteration_delay": 0.3,
                "max_connections": 10
            },
            "labeling": {
                "channel_labels": {
                    "CH1": "Ch1", "CH2": "Ch2", "CH3": "Ch3", "CH4": "Ch4",
                    "CH5": "Ch5", "CH6": "Ch6", "CH7": "Ch7", "CH8": "Ch8",
                    "CH9": "Ch9", "CH10": "Ch10", "CH11": "Ch11", "CH12": "Ch12"
                },
                "capacitor_labels": {
                    "CH1": ["Capacitor 1", "Capacitor 2", "Capacitor 3", "Capacitor 4", 
                           "Capacitor 5", "Capacitor 6", "Capacitor 7", "Capacitor 8"],
                    "CH2": ["Capacitor 9", "Capacitor 10", "Capacitor 11", "Capacitor 12",
                           "Capacitor 13", "Capacitor 14", "Capacitor 15", "Capacitor 16"],
                    "CH3": ["Capacitor 17", "Capacitor 18", "Capacitor 19", "Capacitor 20",
                           "Capacitor 21", "Capacitor 22", "Capacitor 23", "Capacitor 24"],
                    "CH4": ["Capacitor 25", "Capacitor 26", "Capacitor 27", "Capacitor 28",
                           "Capacitor 29", "Capacitor 30", "Capacitor 31", "Capacitor 32"],
                    "CH5": ["Capacitor 33", "Capacitor 34", "Capacitor 35", "Capacitor 36",
                           "Capacitor 37", "Capacitor 38", "Capacitor 39", "Capacitor 40"],
                    "CH6": ["Capacitor 41", "Capacitor 42", "Capacitor 43", "Capacitor 44",
                           "Capacitor 45", "Capacitor 46", "Capacitor 47", "Capacitor 48"],
                    "CH7": ["Capacitor 49", "Capacitor 50", "Capacitor 51", "Capacitor 52",
                           "Capacitor 53", "Capacitor 54", "Capacitor 55", "Capacitor 56"],
                    "CH8": ["Capacitor 57", "Capacitor 58", "Capacitor 59", "Capacitor 60",
                           "Capacitor 61", "Capacitor 62", "Capacitor 63", "Capacitor 64"],
                    "CH9": ["Capacitor 65", "Capacitor 66", "Capacitor 67", "Capacitor 68",
                           "Capacitor 69", "Capacitor 70", "Capacitor 71", "Capacitor 72"],
                    "CH10": ["Capacitor 73", "Capacitor 74", "Capacitor 75", "Capacitor 76",
                            "Capacitor 77", "Capacitor 78", "Capacitor 79", "Capacitor 80"],
                    "CH11": ["Capacitor 81", "Capacitor 82", "Capacitor 83", "Capacitor 84",
                            "Capacitor 85", "Capacitor 86", "Capacitor 87", "Capacitor 88"],
                    "CH12": ["Capacitor 89", "Capacitor 90", "Capacitor 91", "Capacitor 92",
                            "Capacitor 93", "Capacitor 94", "Capacitor 95", "Capacitor 96"]
                }
            },
            "device_configs": {
                "CCU1": {
                    "device_ip": "10.7.0.36",
                    "device_port": 1,
                    "graph_indices": [1, 2, 3, 4, 5, 6, 7, 8],
                    "lc_max_limit": 10.0,
                    "spark_threshold_positive": 7.5,
                    "spark_threshold_negative": 0
                },
                "CCU2": {
                    "device_ip": "10.7.0.37",
                    "device_port": 1,
                    "graph_indices": [9, 10, 11, 12, 13, 14, 15, 16],
                    "lc_max_limit": 10.0,
                    "spark_threshold_positive": 7.5,
                    "spark_threshold_negative": 0
                },
                "CCU3": {
                    "device_ip": "10.7.0.38",
                    "device_port": 1,
                    "graph_indices": [17, 18, 19, 20, 21, 22, 23, 24],
                    "lc_max_limit": 10.0,
                    "spark_threshold_positive": 7.5,
                    "spark_threshold_negative": 0
                },
                "CCU4": {
                    "device_ip": "10.7.0.40",
                    "device_port": 1,
                    "graph_indices": [25, 26, 27, 28, 29, 30, 31, 32],
                    "lc_max_limit": 10.0,
                    "spark_threshold_positive": 7.5,
                    "spark_threshold_negative": 0
                }
            },
            "performance_config": {
                "gui_update_interval": 50,
                "graph_update_interval": 50,
                "worker_threads": 4,
                "max_points_display": 300,
                "max_points_memory": 1000,
                "socket_timeout": 2.0,
                "connection_timeout": 3.0,
                "db_batch_size": 100
            }
        }
    
    def _create_default_app_config(self) -> AppConfig:
        """Create default AppConfig"""
        system_settings = SystemSettings()
        perf_config = PerformanceConfig()
        db_config = {
            "host": "10.7.0.252",
            "user": "root",
            "password": "redhat",
            "name": "voltage_readings",
            "pool_size": 2
        }
        
        tabs_config = {}
        for i in range(1, 5):
            tab_id = f"CCU{i}"
            tabs_config[tab_id] = TabConfig(
                tab_id=tab_id,
                device_ip=f"10.7.0.{35 + i}",
                device_port=1,
                graph_indices=list(range((i-1)*8 + 1, i*8 + 1))
            )
        
        return AppConfig(
            system_settings=system_settings,
            tabs_config=tabs_config,
            performance_config=perf_config,
            database_config=db_config
        )
    
    def _create_app_config(self) -> AppConfig:
        """Create AppConfig from loaded JSON"""
        try:
            # System settings
            system_settings_dict = self.config.get('system_settings', {})
            system_settings = SystemSettings(
                lc_cal_value=system_settings_dict.get('lc_cal_value', 1.995),
                lc_min_limit=system_settings_dict.get('lc_min_limit', 0.5),
                lc_max_limit=system_settings_dict.get('lc_max_limit', 10.0),
                default_port=system_settings_dict.get('default_port', 1),
                default_iteration_delay=system_settings_dict.get('default_iteration_delay', 0.3),
                max_connections=system_settings_dict.get('max_connections', 10)
            )
            
            # Performance config
            perf_config = PerformanceConfig.from_dict(self.config.get('performance_config', {}))
            
            # Database config
            db_config = self.config.get('database', {})
            
            # Tab configurations - handle missing tabs
            tabs_config = {}
            device_configs = self.config.get('device_configs', {})
            
            # Define expected tabs
            expected_tabs = ['CCU1', 'CCU2', 'CCU3', 'CCU4']
            
            for tab_id in expected_tabs:
                tab_data = device_configs.get(tab_id, {})
                
                # Calculate default IP if not provided
                default_ip = f"10.7.0.{35 + int(tab_id[-1])}"
                
                # Create TabConfig with all fields
                tab_config = TabConfig(
                    tab_id=tab_id,
                    device_ip=tab_data.get('device_ip', default_ip),
                    device_port=tab_data.get('device_port', 1),
                    graph_indices=tab_data.get('graph_indices', list(range(1, 9))),
                    lc_min_limit=tab_data.get('lc_min_limit', 0.5),
                    lc_max_limit=tab_data.get('lc_max_limit', 10.0),
                    spark_threshold_positive=tab_data.get('spark_threshold_positive', 7.5),
                    spark_threshold_negative=tab_data.get('spark_threshold_negative', -7.5),
                    command="REaD DaTa",
                    iteration_delay=system_settings.default_iteration_delay,
                    db_table=f"device_{tab_id.lower()}_readings",
                    db_host=db_config.get('host', '10.7.0.252'),
                    db_user=db_config.get('user', 'root'),
                    db_password=db_config.get('password', 'redhat'),
                    db_name=db_config.get('name', 'voltage_readings'),
                    socket_timeout=perf_config.socket_timeout,
                    buffer_size=4096,
                    max_frames=perf_config.max_points_memory,
                    max_points=perf_config.max_points_display
                )
                tabs_config[tab_id] = tab_config
                
                print(f"✅ Created config for {tab_id}: IP={tab_config.device_ip}, Port={tab_config.device_port}")
            
            return AppConfig(
                system_settings=system_settings,
                tabs_config=tabs_config,
                performance_config=perf_config,
                database_config=db_config
            )
            
        except Exception as e:
            print(f"❌ Error creating AppConfig: {e}")
            import traceback
            traceback.print_exc()
            # Return default config
            return self._create_default_app_config()
    
    def _save_config(self, config: Dict[str, Any]) -> bool:
        """Save configuration to JSON file"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"❌ Config save error: {e}")
            return False
    
    def update_device_ip(self, tab_id: str, new_ip: str) -> bool:
        """Update device IP in config"""
        try:
            if 'device_configs' not in self.config:
                self.config['device_configs'] = {}
            if tab_id not in self.config['device_configs']:
                self.config['device_configs'][tab_id] = {}
                
            self.config['device_configs'][tab_id]['device_ip'] = new_ip
            
            # Update in-memory AppConfig
            if tab_id in self.app_config.tabs_config:
                self.app_config.tabs_config[tab_id].device_ip = new_ip
            
            # Save to file
            return self._save_config(self.config)
        except Exception as e:
            print(f"❌ Update device IP error: {e}")
            return False
    
    def update_lc_cal_value(self, new_value: float) -> bool:
        """Update LC calibration value"""
        try:
            if 'system_settings' not in self.config:
                self.config['system_settings'] = {}
                
            self.config['system_settings']['lc_cal_value'] = new_value
            self.app_config.system_settings.lc_cal_value = new_value
            return self._save_config(self.config)
        except Exception as e:
            print(f"❌ Update LC cal value error: {e}")
            return False
    
    def get_tab_config(self, tab_id: str) -> Optional[TabConfig]:
        """Get tab configuration"""
        return self.app_config.tabs_config.get(tab_id)
    
    def get_all_tab_configs(self) -> Dict[str, TabConfig]:
        """Get all tab configurations"""
        return self.app_config.tabs_config
    
    def get_system_settings(self) -> SystemSettings:
        """Get system settings"""
        return self.app_config.system_settings
    
    def get_performance_config(self) -> PerformanceConfig:
        """Get performance configuration"""
        return self.app_config.performance_config
    
    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration"""
        return self.app_config.database_config
    
    def reload_config(self) -> bool:
        """Reload configuration from file"""
        try:
            new_config = self._load_config()
            if new_config:
                self.config = new_config
                self.app_config = self._create_app_config()
                self.labeling_config = self._create_labeling_config()
                print("✅ Config reloaded successfully")
                return True
            return False
        except Exception as e:
            print(f"❌ Reload config error: {e}")
            return False
    
    def _create_labeling_config(self) -> LabelingConfig:
        """Create LabelingConfig from loaded JSON"""
        try:
            labeling_data = self.config.get('labeling', {})
            return LabelingConfig.from_dict(labeling_data)
        except Exception as e:
            print(f"❌ Error creating LabelingConfig: {e}")
            return LabelingConfig()
    
    def get_labeling_config(self) -> LabelingConfig:
        """Get labeling configuration"""
        return self.labeling_config
    
    def update_ccu_label(self, index: int, new_label: str) -> bool:
        """Update CCU label"""
        try:
            if 'labeling' not in self.config:
                self.config['labeling'] = {'ccu_labels': ["CCU1", "CCU2", "CCU3", "CCU4"]}
            
            if 'ccu_labels' not in self.config['labeling']:
                self.config['labeling']['ccu_labels'] = ["CCU1", "CCU2", "CCU3", "CCU4"]
            
            if 0 <= index < len(self.config['labeling']['ccu_labels']):
                self.config['labeling']['ccu_labels'][index] = new_label
                self.labeling_config.ccu_labels[index] = new_label
                return self._save_config(self.config)
            return False
        except Exception as e:
            print(f"❌ Update CCU label error: {e}")
            return False
    
    def update_channel_label(self, channel_id: str, new_label: str) -> bool:
        """Update channel label"""
        try:
            if 'labeling' not in self.config:
                self.config['labeling'] = {}
            if 'channel_labels' not in self.config['labeling']:
                self.config['labeling']['channel_labels'] = {}
            
            self.config['labeling']['channel_labels'][channel_id] = new_label
            self.labeling_config.channel_labels[channel_id] = new_label
            return self._save_config(self.config)
        except Exception as e:
            print(f"❌ Update channel label error: {e}")
            return False
    
    def update_capacitor_label(self, command: str, capacitor_index: int, new_label: str) -> bool:
        """Update capacitor label"""
        try:
            if 'labeling' not in self.config:
                self.config['labeling'] = {}
            if 'capacitor_labels' not in self.config['labeling']:
                self.config['labeling']['capacitor_labels'] = {}
            
            if command not in self.config['labeling']['capacitor_labels']:
                self.config['labeling']['capacitor_labels'][command] = [f"Capacitor {i+1}" for i in range(8)]
            
            if 0 <= capacitor_index < len(self.config['labeling']['capacitor_labels'][command]):
                self.config['labeling']['capacitor_labels'][command][capacitor_index] = new_label
                
                if command not in self.labeling_config.capacitor_labels:
                    self.labeling_config.capacitor_labels[command] = [f"Capacitor {i+1}" for i in range(8)]
                self.labeling_config.capacitor_labels[command][capacitor_index] = new_label
                
                return self._save_config(self.config)
            return False
        except Exception as e:
            print(f"❌ Update capacitor label error: {e}")
            return False
    
    def get_capacitor_labels(self) -> Dict[int, str]:
        """Get capacitor labels mapping"""
        try:
            capacitor_labels = self.config.get('labeling', {}).get('capacitor_labels', {})
            labels_dict = {}
            cap_number = 1
            
            # Process channel-based labels
            for channel_key in sorted(capacitor_labels.keys(), 
                                    key=lambda x: int(x.replace('CH', '')) if x.replace('CH', '').isdigit() else 0):
                channel_labels = capacitor_labels[channel_key]
                
                for label in channel_labels:
                    if cap_number <= 96:
                        labels_dict[cap_number] = label
                        cap_number += 1
            
            # Fill any missing labels
            for i in range(1, 97):
                if i not in labels_dict:
                    labels_dict[i] = f"Capacitor {i}"
            
            print(f"✅ Loaded {len(labels_dict)} capacitor labels")
            return labels_dict
            
        except Exception as e:
            print(f"❌ Get capacitor labels error: {e}")
            # Return default labels
            return {i: f"Capacitor {i}" for i in range(1, 97)}
    
    def get_device_config(self, device_id: str) -> Dict:
        """Get device config with all thresholds"""
        try:
            device_configs = self.config.get('device_configs', {})
            
            if device_id not in device_configs:
                print(f"⚠️ Device config not found for {device_id}, using defaults")
                system_settings = self.get_system_settings()
                return {
                    'device_ip': '127.0.0.1',
                    'device_port': 1,
                    'graph_indices': list(range(1, 9)),
                    'lc_min_limit': system_settings.lc_min_limit,
                    'lc_max_limit': system_settings.lc_max_limit,
                    'spark_threshold_positive': 7.5,
                    'spark_threshold_negative': -7.5,
                    'voltage_high_warning': 4.5,
                    'voltage_low_warning': 0.5,
                    'temp_high_warning': 60.0,
                    'temp_low_warning': 20.0,
                    'iteration_delay': system_settings.default_iteration_delay
                }
            
            base_config = device_configs[device_id]
            system_settings = self.get_system_settings()
            
            return {
                'device_ip': base_config.get('device_ip', '127.0.0.1'),
                'device_port': base_config.get('device_port', 1),
                'graph_indices': base_config.get('graph_indices', list(range(1, 9))),
                'lc_min_limit': base_config.get('lc_min_limit', system_settings.lc_min_limit),
                'lc_max_limit': base_config.get('lc_max_limit', system_settings.lc_max_limit),
                'spark_threshold_positive': base_config.get('spark_threshold_positive', 7.5),
                'spark_threshold_negative': base_config.get('spark_threshold_negative', -7.5),
                'voltage_high_warning': base_config.get('voltage_high_warning', 4.5),
                'voltage_low_warning': base_config.get('voltage_low_warning', 0.5),
                'temp_high_warning': base_config.get('temp_high_warning', 60.0),
                'temp_low_warning': base_config.get('temp_low_warning', 20.0),
                'iteration_delay': base_config.get('iteration_delay', system_settings.default_iteration_delay)
            }
            
        except Exception as e:
            print(f"❌ Get device config error for {device_id}: {e}")
            # Return safe defaults
            return {
                'device_ip': '127.0.0.1',
                'device_port': 1,
                'graph_indices': list(range(1, 9)),
                'lc_min_limit': 0.5,
                'lc_max_limit': 10.0,
                'spark_threshold_positive': 7.5,
                'spark_threshold_negative': -7.5,
                'voltage_high_warning': 4.5,
                'voltage_low_warning': 0.5,
                'temp_high_warning': 60.0,
                'temp_low_warning': 20.0,
                'iteration_delay': 0.3
            }
    
    def get_lc_limits(self) -> tuple:
        """Get LC min/max limits from system settings"""
        try:
            system_settings = self.config.get('system_settings', {})
            lc_min = system_settings.get('lc_min_limit', 0.5)
            lc_max = system_settings.get('lc_max_limit', 10.0)
            return lc_min, lc_max
        except Exception as e:
            print(f"❌ Get LC limits error: {e}")
            return 0.5, 10.0
    
    def update_device_port(self, tab_id: str, new_port: int) -> bool:
        """Update device port in config"""
        try:
            if 'device_configs' not in self.config:
                self.config['device_configs'] = {}
            if tab_id not in self.config['device_configs']:
                self.config['device_configs'][tab_id] = {}
                
            self.config['device_configs'][tab_id]['device_port'] = new_port
            
            # Update in-memory AppConfig
            if tab_id in self.app_config.tabs_config:
                self.app_config.tabs_config[tab_id].device_port = new_port
            
            # Save to file
            return self._save_config(self.config)
        except Exception as e:
            print(f"❌ Update device port error: {e}")
            return False
    
    def update_device_settings(self, tab_id: str, new_ip: str = None, new_port: int = None) -> bool:
        """Update both device IP and port in config"""
        try:
            if 'device_configs' not in self.config:
                self.config['device_configs'] = {}
            if tab_id not in self.config['device_configs']:
                self.config['device_configs'][tab_id] = {}
            
            updated = False
            
            if new_ip is not None:
                self.config['device_configs'][tab_id]['device_ip'] = new_ip
                if tab_id in self.app_config.tabs_config:
                    self.app_config.tabs_config[tab_id].device_ip = new_ip
                updated = True
            
            if new_port is not None:
                self.config['device_configs'][tab_id]['device_port'] = new_port
                if tab_id in self.app_config.tabs_config:
                    self.app_config.tabs_config[tab_id].device_port = new_port
                updated = True
            
            if updated:
                return self._save_config(self.config)
            
            return False
        except Exception as e:
            print(f"❌ Update device settings error: {e}")
            return False
    
    def update_lc_limits(self, lc_min: float, lc_max: float) -> bool:
        """Update LC min/max limits in config"""
        try:
            if lc_max <= lc_min:
                raise ValueError("LC max must be greater than min")
            
            if 'system_settings' not in self.config:
                self.config['system_settings'] = {}
            
            self.config['system_settings']['lc_min_limit'] = lc_min
            self.config['system_settings']['lc_max_limit'] = lc_max
            
            # Update in-memory AppConfig
            self.app_config.system_settings.lc_min_limit = lc_min
            self.app_config.system_settings.lc_max_limit = lc_max
            
            return self._save_config(self.config)
            
        except Exception as e:
            print(f"❌ Update LC limits error: {e}")
            return False

# Global instance
config_manager = ConfigManager()
