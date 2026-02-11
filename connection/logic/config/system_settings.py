"""
system_settings.py - System-wide settings
"""

from dataclasses import dataclass
from login.config_manager import config_manager


@dataclass
class SystemSettings:
    """System-wide settings"""
    lc_cal_value: float = 1.37
    default_port: int = 1
    default_iteration_delay: float = 0.3
    max_connections: int = 10
    
    def validate(self):
        """Validate settings"""
        errors = []
        if not (0.1 <= self.lc_cal_value <= 10.0):
            errors.append("LC calibration value must be between 0.1 and 10.0")
        if not (0.1 <= self.default_iteration_delay <= 5.0):
            errors.append("Iteration delay must be between 0.1 and 5.0 seconds")
        if self.default_port <= 0:
            errors.append("Port must be positive")
        return errors