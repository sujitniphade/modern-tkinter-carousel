"""
Device Models for Database
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import enum


class DeviceEventType(enum.Enum):
    """Device event type enumeration"""
    CONNECT = 'CONNECT'
    DISCONNECT = 'DISCONNECT'
    ERROR = 'ERROR'
    ALERT = 'ALERT'


class AlertSeverity(enum.Enum):
    """Alert severity enumeration"""
    INFO = 'INFO'
    WARNING = 'WARNING'
    ERROR = 'ERROR'
    CRITICAL = 'CRITICAL'


class AlertType(enum.Enum):
    """Alert type enumeration"""
    LC_HIGH = 'LC_HIGH'
    LC_LOW = 'LC_LOW'
    SPARK_HIGH = 'SPARK_HIGH'
    SPARK_LOW = 'SPARK_LOW'
    VOLTAGE_HIGH = 'VOLTAGE_HIGH'
    VOLTAGE_LOW = 'VOLTAGE_LOW'
    TEMP_HIGH = 'TEMP_HIGH'
    TEMP_LOW = 'TEMP_LOW'
    SPARK_CROSS_LC = 'SPARK_CROSS_LC'


@dataclass
class DeviceReading:
    """Device reading model"""
    id: Optional[int] = None
    device_id: str = ""
    timestamp: Optional[datetime] = None
    iteration_number: int = 0
    response_time_ms: float = 0.0
    raw_hex_response: str = ""
    device_status: int = 0
    created_at: Optional[datetime] = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'device_id': self.device_id,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'iteration_number': self.iteration_number,
            'response_time_ms': self.response_time_ms,
            'raw_hex_response': self.raw_hex_response,
            'device_status': self.device_status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


@dataclass
class DeviceEvent:
    """Device event model"""
    id: Optional[int] = None
    device_id: str = ""
    event_type: DeviceEventType = DeviceEventType.INFO
    event_time: Optional[datetime] = None
    description: Optional[str] = None
    severity: AlertSeverity = AlertSeverity.INFO
    
    def __post_init__(self):
        if isinstance(self.event_type, str):
            self.event_type = DeviceEventType(self.event_type)
        if isinstance(self.severity, str):
            self.severity = AlertSeverity(self.severity)
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'device_id': self.device_id,
            'event_type': self.event_type.value,
            'event_time': self.event_time.isoformat() if self.event_time else None,
            'description': self.description,
            'severity': self.severity.value
        }


@dataclass
class ThresholdAlert:
    """Threshold alert model"""
    id: Optional[int] = None
    device_id: str = ""
    graph_name: str = ""
    alert_type: AlertType = AlertType.LC_HIGH
    alert_value: float = 0.0
    threshold_value: float = 0.0
    alert_time: Optional[datetime] = None
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    
    def __post_init__(self):
        if isinstance(self.alert_type, str):
            self.alert_type = AlertType(self.alert_type)
    
    @property
    def duration(self) -> Optional[float]:
        """Get alert duration in seconds"""
        if not self.alert_time:
            return None
        end_time = self.resolved_at or datetime.now()
        return (end_time - self.alert_time).total_seconds()
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'device_id': self.device_id,
            'graph_name': self.graph_name,
            'alert_type': self.alert_type.value,
            'alert_value': self.alert_value,
            'threshold_value': self.threshold_value,
            'alert_time': self.alert_time.isoformat() if self.alert_time else None,
            'resolved': self.resolved,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'duration': self.duration
        }