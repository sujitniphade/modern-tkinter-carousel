"""
graph_renderer.py - High-performance graph renderer
"""

import time
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class GraphRenderer:
    """High-performance graph renderer"""
    
    def __init__(self, ax, canvas):
        self.ax = ax
        self.canvas = canvas
        self.lines = {}
        self.pending_updates = {}
        self.last_draw = 0
        self.draw_interval = 0.1  # ✅ FASTER: 10 Hz graph updates (was 0.5s)
        
    def add_line(self, name: str, color: str, label: str):
        try:
            line, = self.ax.plot([], [], color=color, linewidth=1.5, alpha=0.8, label=label)
            self.lines[name] = line
            self.pending_updates[name] = None
            return line
        except Exception as e:
            print(f"❌ Add line error: {e}")
            return None
        
    def update_line(self, name: str, x_data: np.ndarray, y_data: np.ndarray):
        try:
            if name in self.lines:
                self.pending_updates[name] = (x_data, y_data)
        except Exception as e:
            print(f"❌ Update line error: {e}")
    
    def draw(self, force: bool = False):
        try:
            current_time = time.time()
            
            if not force and current_time - self.last_draw < self.draw_interval:
                return
            
            needs_redraw = False
            
            for name, data in self.pending_updates.items():
                if data is not None and name in self.lines:
                    x_data, y_data = data
                    self.lines[name].set_data(x_data, y_data)
                    self.pending_updates[name] = None
                    needs_redraw = True
            
            if needs_redraw:
                all_x = []
                for name in self.lines:
                    line = self.lines[name]
                    if len(line.get_xdata()) > 0:
                        all_x.extend(line.get_xdata())
                
                if all_x:
                    max_x = max(all_x)
                    min_x = max(0, max_x - 30)
                    self.ax.set_xlim(min_x, max_x)
                
                self.ax.relim()
                self.ax.autoscale_view(scalex=False, scaley=True)
                self.canvas.draw_idle()
                self.last_draw = current_time
        except Exception as e:
            print(f"❌ Graph draw error: {e}")