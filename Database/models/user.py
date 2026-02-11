"""
User Models for Database
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import enum


class UserRole(enum.Enum):
    """User role enumeration"""
    ADMIN = 'admin'
    OPERATOR = 'operator'
    VIEWER = 'viewer'


@dataclass
class User:
    """User model"""
    id: Optional[int] = None
    username: str = ""
    password_hash: str = ""
    full_name: str = ""
    email: str = ""
    role: UserRole = UserRole.VIEWER
    is_active: bool = True
    created_at: Optional[datetime] = None
    last_login: Optional[datetime] = None
    login_attempts: int = 0
    locked_until: Optional[datetime] = None
    
    def __post_init__(self):
        if isinstance(self.role, str):
            self.role = UserRole(self.role.lower())
    
    @property
    def is_locked(self) -> bool:
        """Check if user account is locked"""
        if not self.locked_until:
            return False
        return datetime.now() < self.locked_until
    
    @property
    def is_admin(self) -> bool:
        """Check if user is admin"""
        return self.role == UserRole.ADMIN
    
    @property
    def is_operator(self) -> bool:
        """Check if user is operator"""
        return self.role == UserRole.OPERATOR
    
    @property
    def is_viewer(self) -> bool:
        """Check if user is viewer"""
        return self.role == UserRole.VIEWER
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'username': self.username,
            'full_name': self.full_name,
            'email': self.email,
            'role': self.role.value,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'login_attempts': self.login_attempts,
            'is_locked': self.is_locked
        }


@dataclass
class LoginLog:
    """Login log model"""
    id: Optional[int] = None
    user_id: int = 0
    username: str = ""
    success: bool = False
    login_time: Optional[datetime] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'username': self.username,
            'success': self.success,
            'login_time': self.login_time.isoformat() if self.login_time else None,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent
        }