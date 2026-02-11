"""
theme_manager.py - Theme manager with consistent styling
"""

import tkinter.ttk as ttk
from .constants import UIConstants

class ThemeManager:
    """Theme manager with consistent styling"""
    
    def __init__(self, parent):
        self.parent = parent
        self.style = ttk.Style()
        self.setup_theme()
    
    def setup_theme(self):
        try:
            try:
                import sv_ttk
                sv_ttk.set_theme("light")
            except ImportError:
                self.style.theme_use('clam')
                self.configure_fallback_theme()
            
            self.style.configure('Modern.TNotebook', tabposition='nw', borderwidth=0)
            self.style.configure('Modern.TNotebook.Tab', padding=[12, 8], font=UIConstants.HEADER_FONT)
        except Exception as e:
            print(f"❌ Theme setup error: {e}")
    
    def configure_fallback_theme(self):
        try:
            self.parent.configure(bg=UIConstants.LIGHT_GRAY)
            self.style.configure('TFrame', background=UIConstants.LIGHT_GRAY)
            self.style.configure('TLabel', background=UIConstants.LIGHT_GRAY, foreground=UIConstants.DARK_GRAY)
            self.style.configure('TButton', background=UIConstants.SECONDARY_BLUE, 
                               foreground=UIConstants.WHITE, padding=6)
            self.style.map('TButton', background=[('active', UIConstants.PRIMARY_BLUE)])
        except Exception as e:
            print(f"❌ Fallback theme error: {e}")