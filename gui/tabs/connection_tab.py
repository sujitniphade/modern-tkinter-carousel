



"""
connection_tab.py 
"""
# Existing imports
import tkinter as tk
from tkinter import ttk
import matplotlib
matplotlib.use('TkAgg')
# =====================
# CONSTANTS AND CONFIG
# =====================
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
    
class ConnectionTab:
    """Connection management tab"""
    def __init__(self, parent, connection_controller):
        self.parent = parent
        self.controller = connection_controller
        self.status_widgets = {}

    def create_tab(self, notebook):
        conn_frame = ttk.Frame(notebook)
        notebook.add(conn_frame, text='🔌 Connections')
        
        global_frame = tk.Frame(conn_frame, bg=UIConstants.LIGHT_BLUE, height=50)
        global_frame.pack(fill='x', padx=10, pady=10)
        global_frame.pack_propagate(False)
        
        ttk.Button(
            global_frame,
            text="🔗 Connect All",
            command=self._connect_all
        ).pack(side='left', padx=5)
        
        ttk.Button(
            global_frame,
            text="🔌 Disconnect All",
            command=self._disconnect_all
        ).pack(side='left', padx=5)
        
        ttk.Button(
            global_frame,
            text="🔄 Check All",
            command=self._check_all_connections
        ).pack(side='left', padx=5)
        
        devices_frame = ttk.LabelFrame(conn_frame, text="Devices", padding=15)
        devices_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
            self._create_device_row(devices_frame, tab_id)
        
        self._update_status_loop()

    def _create_device_row(self, parent, tab_id: str):
        """Create device row"""
        row = tk.Frame(parent, bg=UIConstants.WHITE, relief='solid', bd=1)
        row.pack(fill='x', pady=3)
        
        tk.Label(row, text=tab_id, font=UIConstants.HEADER_FONT,
                bg=UIConstants.WHITE, width=8).pack(side='left', padx=10)
        
        status_canvas = tk.Canvas(row, width=20, height=20, bg=UIConstants.WHITE, 
                                highlightthickness=0)
        status_canvas.pack(side='left', padx=5)
        
        status_label = tk.Label(row, text="Checking...", 
                            font=UIConstants.NORMAL_FONT, bg=UIConstants.WHITE)
        status_label.pack(side='left', padx=5)
        
        btn_frame = tk.Frame(row, bg=UIConstants.WHITE)
        btn_frame.pack(side='right', padx=10)
        
        connect_btn = ttk.Button(
            btn_frame,
            text="Connect",
            width=10,
            command=lambda: self._connect_device(tab_id)
        )
        connect_btn.pack(side='left', padx=2)
        
        disconnect_btn = ttk.Button(
            btn_frame,
            text="Disconnect",
            width=10,
            command=lambda: self._disconnect_device(tab_id)
        )
        disconnect_btn.pack(side='left', padx=2)
        
        self.status_widgets[tab_id] = {
            'canvas': status_canvas,
            'label': status_label,
            'connect_btn': connect_btn,
            'disconnect_btn': disconnect_btn
        }

    def _connect_device(self, tab_id: str):
        def callback(success, device_id):
            if success:
                self._update_device_status(tab_id, True, device_id)
            else:
                self._update_device_status(tab_id, False, "Failed")
        
        self.controller.connect_single(tab_id, callback)

    def _disconnect_device(self, tab_id: str):
        def callback(success):
            self._update_device_status(tab_id, False, "Disconnected")
        
        self.controller.disconnect_single(tab_id, callback)

    def _connect_all(self):
        def callback(results):
            for tab_id, (success, device_id) in results.items():
                self._update_device_status(tab_id, success, device_id)
        
        self.controller.connect_all(callback)

    def _disconnect_all(self):
        def callback(success):
            for tab_id in self.status_widgets.keys():
                self._update_device_status(tab_id, False, "Disconnected")
        
        self.controller.disconnect_all(callback)

    def _check_all_connections(self):
        """Check all connections"""
        for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
            connected = self.controller.get_status(tab_id)
            if connected:
                self._update_device_status(tab_id, True, "Connected")
            else:
                self._update_device_status(tab_id, False, "Offline")

    def _update_device_status(self, tab_id: str, connected: bool, info: str):
        """Update device status display"""
        widgets = self.status_widgets.get(tab_id)
        if not widgets:
            return
        
        canvas = widgets['canvas']
        label = widgets['label']
        
        canvas.delete('all')
        
        if connected:
            canvas.create_oval(4, 4, 16, 16, fill=UIConstants.SUCCESS_GREEN, outline=UIConstants.SUCCESS_GREEN)
            label.config(text=f"✅ {info}", fg=UIConstants.SUCCESS_GREEN)
            widgets['connect_btn'].config(state='disabled')
            widgets['disconnect_btn'].config(state='normal')
        else:
            canvas.create_oval(4, 4, 16, 16, fill=UIConstants.ERROR_RED, outline=UIConstants.ERROR_RED)
            label.config(text=f"❌ {info}", fg=UIConstants.ERROR_RED)
            widgets['connect_btn'].config(state='normal')
            widgets['disconnect_btn'].config(state='disabled')

    def _update_status_loop(self):
        """Periodically update status"""
        for tab_id in self.status_widgets.keys():
            connected = self.controller.get_status(tab_id)
            
            if connected:
                self._update_device_status(tab_id, True, "Connected")
            else:
                self._update_device_status(tab_id, False, "Offline")
        
        self.parent.after(2000, self._update_status_loop)

