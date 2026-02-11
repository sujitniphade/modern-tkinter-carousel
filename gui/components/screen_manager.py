"""
screen_manager.py - Auto-detect and configure for screen resolution
"""

class ScreenManager:
    """Auto-detect and configure for screen resolution"""
    
    RESOLUTIONS = {
        'FHD': {'width': 1920, 'height': 1080, 'scale': 1.0},
        'HD': {'width': 1366, 'height': 768, 'scale': 0.85},
        'SVGA': {'width': 800, 'height': 600, 'scale': 0.65}
    }
    
    def __init__(self, root):
        self.root = root
        self.screen_width = root.winfo_screenwidth()
        self.screen_height = root.winfo_screenheight()
        self.resolution_type = self._detect_resolution()
        self.scale_factor = self.RESOLUTIONS[self.resolution_type]['scale']
    
    def _detect_resolution(self):
        """Detect closest resolution match"""
        if self.screen_width >= 1920:
            return 'FHD'
        elif self.screen_width >= 1280:
            return 'HD'
        else:
            return 'SVGA'
    
    def get_window_geometry(self):
        """Get optimal window size"""
        res = self.RESOLUTIONS[self.resolution_type]
        width = int(res['width'] * 0.95)
        height = int(res['height'] * 0.90)
        x = (self.screen_width - width) // 2
        y = (self.screen_height - height) // 2
        return f"{width}x{height}+{x}+{y}"
    
    def scale_font(self, base_size):
        """Scale font size"""
        return max(6, int(base_size * self.scale_factor))