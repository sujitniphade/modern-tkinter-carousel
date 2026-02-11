"""
auth_manager.py - Authentication and Session Management
"""

import threading
from typing import Optional, Dict
from datetime import datetime, timedelta

from Database.core.queries import db_queries

class AuthenticationManager:
    """Manage user authentication and sessions"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.current_user: Optional[Dict] = None
            self.session_start: Optional[datetime] = None
            self.session_timeout = timedelta(hours=8)
            self.initialized = True
            
    def login(self, username: str, password: str) -> tuple[bool, str]:
        """
        Login user
        Returns: (success, message)
        """
        success, user_data, message = db_queries.authenticate_user(username, password)
        
        if success:
            self.current_user = user_data
            self.session_start = datetime.now()
            print(f"✅ User logged in: {username} ({user_data['role']})")
        
        return success, message
    
    def logout(self):
        """Logout current user"""
        if self.current_user:
            print(f"👋 User logged out: {self.current_user['username']}")
        self.current_user = None
        self.session_start = None
    
    def is_logged_in(self) -> bool:
        """Check if user is logged in"""
        if not self.current_user or not self.session_start:
            return False
        
        # Check session timeout
        if datetime.now() - self.session_start > self.session_timeout:
            self.logout()
            return False
        
        return True
    
    def get_current_user(self) -> Optional[Dict]:
        """Get current logged-in user"""
        return self.current_user if self.is_logged_in() else None
    
    def has_permission(self, required_role: str) -> bool:
        """Check if current user has required role"""
        if not self.is_logged_in():
            return False
        
        role_hierarchy = {'admin': 3, 'operator': 2, 'viewer': 1}
        user_level = role_hierarchy.get(self.current_user['role'], 0)
        required_level = role_hierarchy.get(required_role, 0)
        
        return user_level >= required_level


# Global singleton
auth_manager = AuthenticationManager()