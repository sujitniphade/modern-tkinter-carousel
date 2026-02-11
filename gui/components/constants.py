"""
constants.py - UI Constants for consistent styling
"""

class UIConstants:
    """UI Constants for consistent styling"""
    # Colors
    PRIMARY_BLUE = '#1565C0'
    SECONDARY_BLUE = '#1976D2'
    LIGHT_BLUE = '#E3F2FD'
    SUCCESS_GREEN = '#4CAF50'
    WARNING_ORANGE = '#FF9800'
    ERROR_RED = '#F44336'
    PURPLE = '#9C27B0'
    DARK_GRAY = '#333333'
    LIGHT_GRAY = '#FAFAFA'
    WHITE = '#FFFFFF'
    
    # Fonts
    TITLE_FONT = ('Segoe UI', 14, 'bold')
    HEADER_FONT = ('Segoe UI', 10, 'bold')
    NORMAL_FONT = ('Segoe UI', 9)
    MONOSPACE_FONT = ('Consolas', 9)
    
    # Dimensions
    HEADER_HEIGHT = 70
    TAB_HEADER_HEIGHT = 45
    STATUS_DISPLAY_WIDTH = 400
    STATUS_DISPLAY_HEIGHT = 50
    MINI_GRAPH_SIZE = (2.8, 2.0)
    
    # Icons
    ICON_START = "▶"
    ICON_STOP = "⏸"
    ICON_RESET = "🔄"
    ICON_STATS = "📊"
    ICON_EXPORT = "📁"
    ICON_SETTINGS = "⚙️"
    ICON_CONNECT = "🔗"
    ICON_DISCONNECT = "🔌"
    ICON_COMBINED = "📊"

    
class UISettings:
    """Centralized UI Settings - All colors, fonts, and constants"""


    # Colors
    PRIMARY_BLUE = '#1e3a8a'
    SECONDARY_BLUE = '#3b82f6'
    LIGHT_BLUE = '#dbeafe'
    SUCCESS_GREEN = '#10b981'
    WARNING_ORANGE = '#f59e0b'
    ERROR_RED = '#ef4444'
    WHITE = '#ffffff'
    GRAY_LIGHT = '#f3f4f6'
    GRAY_MEDIUM = '#9ca3af'
    GRAY_DARK = '#64748b'
    HIGHLIGHT_GREEN = '#86efac'
    DARK_RED = '#7f1d1d'
    LC_ALERT_COLOR = '#ff0000'  # Red for LC alerts
    SPARK_ALERT_COLOR = '#ff4500'  # Orange-red for Spark alerts

    # Fonts
    HEADER_FONT = ('Segoe UI', 12, 'bold')
    SUBHEADER_FONT = ('Segoe UI', 10, 'bold')
    NORMAL_FONT = ('Segoe UI', 9)
    SMALL_FONT = ('Segoe UI', 8)
    BUTTON_FONT = ('Segoe UI', 9, 'bold')

    # Graph Colors
    GRAPH_COLORS = ['#4CAF50', '#FF9800', '#9C27B0', '#FF5722', 
                    '#2196F3', '#FFC107', '#E91E63', '#00BCD4']

    # Layout
    HEADER_HEIGHT = 55
    CONTROL_HEIGHT = 65
    FILTER_HEIGHT = 70

    # Animation
    LOADER_SPEED = 80
    LOADER_SYMBOLS = ['◐', '◓', '◑', '◒']
    LOADER_COLORS = ['#3b82f6', '#2563eb', '#1d4ed8', '#1e40af']

