"""
status_monitor.py - Tab connection and alert status monitor
"""

import threading
import time
import tkinter as tk
from .constants import UIConstants

class TabStatusMonitor:
    """Tab connection and alert status monitor - OPTIMIZED"""
    
    def __init__(self, parent, connection_controller, tab_manager):
        self.parent = parent
        self.connection_controller = connection_controller
        self.tab_manager = tab_manager
        self.blink_state = True
        self.tab_status = {}
        self.tab_symbols = {}
        self.tab_labels = {}
        self.status_labels = {}
        self.canvas = None
        self.running = False
        self.animation_frame = 0
        
        for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
            self.tab_status[tab_id] = {'connected': False, 'alert': False, 'alert_count': 0}
    
    def _animate_status(self):
        if not self.running:
            return
        
        try:
            self.animation_frame += 1
            
            if self.animation_frame % 2 == 0:
                self.blink_state = not self.blink_state
            
            updates_needed = []
            
            for tab_name in self.tab_status.keys():
                status = self.tab_status[tab_name]
                
                if not status['connected']:
                    updates_needed.append((tab_name, 'disconnected', None))
                elif status['alert']:
                    updates_needed.append(tab_name, 'alert', status['alert_count'])
                else:
                    updates_needed.append((tab_name, 'connected', None))
            
            for tab_name, state, count in updates_needed:
                if state == 'disconnected':
                    self._draw_disconnected(tab_name)
                elif state == 'alert':
                    self._draw_alert(tab_name, count)
                else:
                    self._draw_connected(tab_name)
            
            self.parent.after(1000, self._animate_status)
            
        except Exception as e:
            print(f"❌ Status animation error: {e}")
            self.parent.after(1000, self._animate_status)
  
    def create_status_display(self, parent_frame):
        try:
            self.canvas = tk.Canvas(parent_frame, width=UIConstants.STATUS_DISPLAY_WIDTH, 
                                   height=UIConstants.STATUS_DISPLAY_HEIGHT, 
                                   bg=UIConstants.PRIMARY_BLUE, highlightthickness=0)
            self.canvas.pack(side='left', padx=(20, 10))
            
            self.tab_positions = {'CCU1': 50, 'CCU2': 150, 'CCU3': 250, 'CCU4': 350}
            
            for tab_name, x in self.tab_positions.items():
                self.tab_symbols[tab_name] = self.canvas.create_text(
                    x, 25, text="●", font=("Arial", 24, "bold"),
                    fill="#757575", state="normal"
                )
                
                self.tab_labels[tab_name] = self.canvas.create_text(
                    x, 45, text=tab_name, font=("Arial", 9, "bold"),
                    fill=UIConstants.WHITE, state="normal"
                )
                
                self.status_labels[tab_name] = self.canvas.create_text(
                    x, 10, text="", font=("Arial", 8),
                    fill=UIConstants.WHITE, state="normal"
                )
            
            self.running = True
            self._animate_status()
            
        except Exception as e:
            print(f"❌ Status display creation error: {e}")
    
    def _draw_connected(self, tab_name):
        if tab_name in self.tab_symbols:
            self.canvas.itemconfig(self.tab_symbols[tab_name], text="●", fill=UIConstants.SUCCESS_GREEN)
            self.canvas.itemconfig(self.status_labels[tab_name], text="CONNECTED", fill=UIConstants.SUCCESS_GREEN)
    
    def _draw_alert(self, tab_name, alert_count=0):
        if tab_name in self.tab_symbols:
            alert_text = f"ALERT ({alert_count})" if alert_count > 0 else "ALERT"
            
            if self.blink_state:
                self.canvas.itemconfig(self.tab_symbols[tab_name], text="⚠", fill=UIConstants.WARNING_ORANGE)
                self.canvas.itemconfig(self.status_labels[tab_name], text=alert_text, fill=UIConstants.WARNING_ORANGE)
            else:
                self.canvas.itemconfig(self.tab_symbols[tab_name], text="●", fill=UIConstants.WARNING_ORANGE)
    
    def _draw_disconnected(self, tab_name):
        if tab_name in self.tab_symbols:
            if self.blink_state:
                self.canvas.itemconfig(self.tab_symbols[tab_name], text="✖", fill=UIConstants.ERROR_RED)
                self.canvas.itemconfig(self.status_labels[tab_name], text="DISCONNECTED", fill=UIConstants.ERROR_RED)
            else:
                self.canvas.itemconfig(self.tab_symbols[tab_name], text="●", fill=UIConstants.ERROR_RED)
    
    def update_tab_status(self, tab_name, connected=None, alert=None, alert_count=0):
        if tab_name in self.tab_status:
            if connected is not None:
                self.tab_status[tab_name]['connected'] = connected
            if alert is not None:
                self.tab_status[tab_name]['alert'] = alert
                self.tab_status[tab_name]['alert_count'] = alert_count
    
    def stop(self):
        self.running = False