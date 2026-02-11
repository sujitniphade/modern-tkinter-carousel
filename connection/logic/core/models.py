"""
models.py - Data models
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
import time


@dataclass
class GraphData:
    """Data model for graph readings"""
    graph_name: str
    graph_number: int
    voltage: Optional[float] = None
    temperature: Optional[float] = None
    lc_value: Optional[float] = None
    spark_value: Optional[float] = None
    lc_raw_hex: Optional[str] = None
    spark_raw_hex: Optional[str] = None
    timestamp: float = None
    is_real_data: bool = False
    
    def is_valid(self) -> bool:
        return (self.voltage is not None and 
                self.temperature is not None and 
                self.lc_value is not None and
                self.is_real_data)


@dataclass
class ThresholdAlert:
    """Threshold alert"""
    graph_name: str
    alert_type: str
    value: float
    threshold: float
    timestamp: float
    x_position: Optional[float] = None

@dataclass
class PerformanceMetrics:
    """Performance metrics"""
    fps: float = 0.0
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    queue_size: int = 0
    dropped_frames: int = 0
    db_queue_size: int = 0
    last_update: float = field(default_factory=time.time)
    threshold_violations: int = 0
