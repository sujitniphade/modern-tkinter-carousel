"""
logic - Core logic module for ALCON monitoring system
"""

# Import main classes for easy access
from .core.models import GraphData, ThresholdAlert, PerformanceMetrics
from .core.performance import PerformanceConfig
from .core.executor import SafeExecutor

from .config.system_settings import SystemSettings
from .config.tab_config import TabConfig

from .parsers.hex_parser import HexDataParser

from .storage.ram_buffer import HighSpeedRAMBuffer
from .storage.series_store import OptimizedSeriesStore
from .storage.database import SimplifiedDatabaseManager

from .pipelines.global_writer import GlobalDatabaseWriter
from .pipelines.data_pipeline import UltraFastDataPipeline

from .devices.alcon_system import OptimizedALconSystem
from .devices.connection_manager import StartupConnectionManager

__all__ = [
    'GraphData',
    'ThresholdAlert',
    'PerformanceMetrics',
    'PerformanceConfig',
    'SafeExecutor',
    'SystemSettings',
    'TabConfig',
    'HexDataParser',
    'HighSpeedRAMBuffer',
    'OptimizedSeriesStore',
    'SimplifiedDatabaseManager',
    'GlobalDatabaseWriter',
    'UltraFastDataPipeline',
    'OptimizedALconSystem',
    'StartupConnectionManager',
]