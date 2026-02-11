"""
executor.py - Safe execution wrapper
"""

from typing import Callable, Any
import traceback


class SafeExecutor:
    """Safe execution wrapper"""
    
    @staticmethod
    def execute(func: Callable, *args, error_msg: str = "Operation failed", 
                default_return=None, log_trace: bool = True, **kwargs) -> Any:
        try:
            return func(*args, **kwargs)
        except Exception as e:
            if log_trace:
                print(f"❌ {error_msg}: {e}")
                traceback.print_exc()
            else:
                print(f"❌ {error_msg}: {e}")
            return default_return
    
    @staticmethod
    def execute_silent(func: Callable, *args, default_return=None, **kwargs) -> Any:
        try:
            return func(*args, **kwargs)
        except:
            return default_return