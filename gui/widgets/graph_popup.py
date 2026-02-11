"""
graph_popup.py - Optimized single graph popup
"""

import tkinter as tk
import time
from datetime import datetime
import numpy as np
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import traceback

from components.constants import UIConstants

class GraphPopupModal:
    """Optimized single graph popup"""
    
    def __init__(self, parent, tab_id, command, graph_name, mini_graph, alcon_system, capacitor_label=None):
        self.parent = parent
        self.tab_id = tab_id
        self.command = command
        self.graph_name = graph_name
        self.mini_graph = mini_graph
        self.alcon_system = alcon_system
        self.capacitor_label = capacitor_label
        
        self.window = tk.Toplevel(parent)
        title = capacitor_label or f"{tab_id} - {graph_name}"
        self.window.title(f"📊 {title}")
        self.window.geometry("800x550")
        self.window.minsize(600, 400)
        
        self.running = True
        self._last_update = 0
        self.update_interval = 0.2  # ✅ FASTER: 5 Hz updates
        
        print(f"✅ GraphPopupModal created for: {capacitor_label or graph_name}")
        
        self._create_ui()
        self._schedule_update()
        self.window.protocol("WM_DELETE_WINDOW", self.close)
    
    def _center_window(self):
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f'{width}x{height}+{x}+{y}')
    
    def _create_ui(self):
        try:
            main = tk.Frame(self.window, bg='white')
            main.pack(fill='both', expand=True, padx=8, pady=8)
            
            header = tk.Frame(main, bg='#2196F3', height=40)
            header.pack(fill='x', pady=(0, 8))
            
            title_text = self.capacitor_label or f"{self.graph_name}"
            tk.Label(
                header,
                text=f"📊 {title_text}",
                font=('Segoe UI', 10, 'bold'),
                bg='#2196F3',
                fg='white'
            ).pack(side='left', padx=12, pady=8)
            
            self.paused = False
            self.pause_btn = tk.Button(
                header,
                text="⏸️ Pause",
                command=self._toggle_pause,
                bg='#FF9800',
                fg='white',
                font=('Segoe UI', 9),
                padx=8,
                pady=2,
                cursor='hand2'
            )
            self.pause_btn.pack(side='right', padx=4)
            
            tk.Button(
                header,
                text="✖ Close",
                command=self.close,
                bg='#F44336',
                fg='white',
                font=('Segoe UI', 9),
                padx=8,
                pady=2,
                cursor='hand2'
            ).pack(side='right', padx=12)
            
            content = tk.Frame(main, bg='white')
            content.pack(fill='both', expand=True)
            
            left_panel = tk.Frame(content, bg='#F8F9FA', width=180)
            left_panel.pack(side='left', fill='y', padx=(0, 8))
            left_panel.pack_propagate(False)
            
            self._create_live_values(left_panel)
            
            graph_panel = tk.Frame(content, bg='white')
            graph_panel.pack(side='right', fill='both', expand=True)
            
            self._create_graph(graph_panel)
            
            self._center_window()
            
        except Exception as e:
            print(f"❌ Create UI error: {e}")
            traceback.print_exc()
    
    def _create_live_values(self, parent):
        try:
            tk.Label(
                parent,
                text="📈 Live Values",
                font=('Segoe UI', 10, 'bold'),
                bg='#2196F3',
                fg='white'
            ).pack(fill='x', pady=(0, 8))
            
            values = [
                ('LC Value', 'lc', '', '#4CAF50'),
                ('Voltage', 'voltage', 'V', '#1976D2'),
                ('Temperature', 'temp', '°C', '#F44336')
            ]
            
            self.value_labels = {}
            
            for label, key, unit, color in values:
                frame = tk.Frame(parent, bg='#F5F5F5', relief='solid', bd=1)
                frame.pack(fill='x', pady=3, padx=5)
                
                tk.Label(frame, text=label, font=('Segoe UI', 9),
                        bg='#F5F5F5', anchor='w', width=10).pack(side='left', padx=5)
                
                value_text = f"--{unit}" if unit else "--"
                value_label = tk.Label(frame, text=value_text, font=('Consolas', 10, 'bold'),
                                      bg='#F5F5F5', fg=color, width=10)
                value_label.pack(side='right', padx=5, pady=3)
                
                self.value_labels[key] = value_label
            
            status_frame = tk.Frame(parent, bg='#F8F9FA')
            status_frame.pack(fill='x', pady=10, padx=5)
            
            self.lc_status = tk.Label(
                status_frame,
                text="LC: --",
                font=('Segoe UI', 9),
                bg='#E8F5E8',
                fg='#2E7D32',
                padx=10,
                pady=5,
                width=15
            )
            self.lc_status.pack(fill='x', pady=2)
            
            self.update_info = tk.Label(
                status_frame,
                text="Updating...",
                font=('Segoe UI', 8),
                bg='#F8F9FA',
                fg='#666'
            )
            self.update_info.pack(fill='x', pady=(10, 0))
            
        except Exception as e:
            print(f"❌ Create live values error: {e}")
            traceback.print_exc()
    
    def _create_graph(self, parent):
        try:
            from matplotlib.figure import Figure
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            
            self.fig = Figure(figsize=(7, 5), dpi=90, facecolor='white')
            self.ax = self.fig.add_subplot(111)
            
            self.ax.set_facecolor('#FAFAFA')
            self.ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)
            
            title = self.capacitor_label or f"{self.graph_name}"
            self.ax.set_title(title, fontsize=11, fontweight='bold', pad=8)
            self.ax.set_xlabel('Time (s)', fontsize=9)
            self.ax.set_ylabel('LC & Voltage', fontsize=9)
            
            self.line_lc, = self.ax.plot([], [], '#4CAF50', linewidth=2, label='LC Value', alpha=0.8)
            self.line_voltage, = self.ax.plot([], [], '#1976D2', linewidth=1.5, label='Voltage (V)', alpha=0.7)
            self.line_temp, = self.ax.plot([], [], '#F44336', linewidth=1.5, label='Temp (Raw)', alpha=0.5, linestyle=':')
            
            self.ax_temp = self.ax.twinx()
            self.line_temp_scaled, = self.ax_temp.plot([], [], '#F44336', 
                                                       linewidth=2, label='Temp (°C)', alpha=0.8)
            self.ax_temp.set_ylabel('Temperature (°C)', fontsize=9, color='#F44336')
            self.ax_temp.tick_params(axis='y', labelcolor='#F44336')
            self.ax_temp.set_ylim(0, 100)
            
            lines1, labels1 = self.ax.get_legend_handles_labels()
            lines2, labels2 = self.ax_temp.get_legend_handles_labels()
            self.ax.legend(lines1 + lines2, labels1 + labels2, fontsize=9, loc='upper right')
            
            self.ax.axhline(y=10, color='red', linestyle='--', alpha=0.3, linewidth=1)
            self.ax.axhline(y=7.5, color='orange', linestyle='--', alpha=0.3, linewidth=0.8)
            self.ax.axhline(y=5, color='blue', linestyle=':', alpha=0.2, linewidth=0.5)
            
            self.ax.axhline(y=5, color='#1976D2', linestyle=':', alpha=0.2, linewidth=0.5)
            
            self.ax.set_xlim(0, 60)
            self.ax.set_ylim(0, 12)
            
            self.fig.tight_layout()
            
            self.canvas = FigureCanvasTkAgg(self.fig, master=parent)
            self.canvas.draw()
            
            self._setup_scrolling()
            self.canvas.get_tk_widget().pack(fill='both', expand=True)
            
        except Exception as e:
            print(f"❌ Create graph error: {e}")
            traceback.print_exc()
    
    def _setup_scrolling(self):
        def on_scroll(event):
            xlim = self.ax.get_xlim()
            center = (xlim[0] + xlim[1]) / 2
            width = xlim[1] - xlim[0]
            
            if event.button == 'up':
                new_width = width * 0.8
            elif event.button == 'down':
                new_width = width * 1.25
            else:
                return
            
            self.ax.set_xlim(center - new_width/2, center + new_width/2)
            self.ax_temp.set_xlim(center - new_width/2, center + new_width/2)
            self.canvas.draw_idle()
        
        self.canvas.mpl_connect('scroll_event', on_scroll)
        
        self.pan_start = None
        
        def on_press(event):
            if event.button == 3:
                self.pan_start = (event.xdata, event.ydata)
        
        def on_release(event):
            if event.button == 3:
                self.pan_start = None
        
        def on_motion(event):
            if self.pan_start and event.xdata and event.ydata:
                dx = event.xdata - self.pan_start[0]
                
                self.ax.set_xlim(self.ax.get_xlim()[0] - dx, self.ax.get_xlim()[1] - dx)
                self.ax_temp.set_xlim(self.ax_temp.get_xlim()[0] - dx, self.ax_temp.get_xlim()[1] - dx)
                
                self.pan_start = (event.xdata, event.ydata)
                self.canvas.draw_idle()
        
        self.canvas.mpl_connect('button_press_event', on_press)
        self.canvas.mpl_connect('button_release_event', on_release)
        self.canvas.mpl_connect('motion_notify_event', on_motion)
    
    def _toggle_pause(self):
        self.paused = not self.paused
        
        if self.paused:
            self.pause_btn.config(text="▶️ Resume", bg='#4CAF50')
            self.update_info.config(text="Paused")
        else:
            self.pause_btn.config(text="⏸️ Pause", bg='#FF9800')
            self.update_info.config(text="Updating...")
            self._schedule_update()
    
    def _schedule_update(self):
        if self.running and not self.paused:
            self._update_data()
            self.window.after(int(self.update_interval * 1000), self._schedule_update)
    
    def _update_data(self):
        if not self.running or self.paused:
            return
        
        try:
            current_time = time.time()
            
            if not hasattr(self, 'mini_graph') or not self.mini_graph:
                return
            
            lc_x = list(self.mini_graph.data_buffers['lc']['x'])
            lc_y = list(self.mini_graph.data_buffers['lc']['y'])
            voltage_x = list(self.mini_graph.data_buffers['voltage']['x'])
            voltage_y = list(self.mini_graph.data_buffers['voltage']['y'])
            temp_x = list(self.mini_graph.data_buffers['temperature']['x'])
            temp_y_raw = list(self.mini_graph.data_buffers['temperature']['y'])
            
            temp_y_actual = [temp * (100/12) for temp in temp_y_raw]
            
            if lc_y:
                lc_val = lc_y[-1]
                self.value_labels['lc'].config(text=f"{lc_val:.3f}")
                
                if lc_val > 10:
                    self.lc_status.config(
                        text=f"LC: ALERT ({lc_val:.2f})",
                        bg='#FFEBEE',
                        fg='#D32F2F'
                    )
                elif lc_val > 7.5:
                    self.lc_status.config(
                        text=f"LC: WARN ({lc_val:.2f})",
                        bg='#FFF3E0',
                        fg='#F57C00'
                    )
                else:
                    self.lc_status.config(
                        text=f"LC: OK ({lc_val:.2f})",
                        bg='#E8F5E8',
                        fg='#2E7D32'
                    )
            
            if voltage_y:
                volt_val = voltage_y[-1]
                self.value_labels['voltage'].config(text=f"{volt_val:.3f}V")
            
            if temp_y_actual:
                temp_val = temp_y_actual[-1]
                self.value_labels['temp'].config(text=f"{temp_val:.1f}°C")
            
            if len(lc_x) > 1 and len(lc_y) > 1:
                self.line_lc.set_data(lc_x, lc_y)
            
            if len(voltage_x) > 1 and len(voltage_y) > 1:
                self.line_voltage.set_data(voltage_x, voltage_y)
            
            if len(temp_x) > 1 and len(temp_y_raw) > 1:
                self.line_temp.set_data(temp_x, temp_y_raw)
                self.line_temp_scaled.set_data(temp_x, temp_y_actual)
            
            if lc_x or voltage_x or temp_x:
                all_x = []
                if lc_x: all_x.extend(lc_x)
                if voltage_x: all_x.extend(voltage_x)
                if temp_x: all_x.extend(temp_x)
                
                if all_x:
                    max_x = max(all_x)
                    current_xlim = self.ax.get_xlim()
                    
                    if max_x > current_xlim[1] - 10:
                        min_x = max(0, max_x - 60)
                        self.ax.set_xlim(min_x, max_x + 2)
                        self.ax_temp.set_xlim(min_x, max_x + 2)
                    
                    if lc_y or voltage_y:
                        all_lc_voltage = []
                        if lc_y: all_lc_voltage.extend(lc_y)
                        if voltage_y: all_lc_voltage.extend(voltage_y)
                        
                        if all_lc_voltage:
                            min_y = min(all_lc_voltage)
                            max_y = max(all_lc_voltage)
                            
                            padding = (max_y - min_y) * 0.2
                            if padding < 0.5:
                                padding = 0.5
                            
                            self.ax.set_ylim(min_y - padding, max_y + padding)
                    
                    if temp_y_actual:
                        min_temp = min(temp_y_actual)
                        max_temp = max(temp_y_actual)
                        
                        temp_padding = (max_temp - min_temp) * 0.2
                        if temp_padding < 5:
                            temp_padding = 5
                        
                        self.ax_temp.set_ylim(min_temp - temp_padding, max_temp + temp_padding)
            
            self.update_info.config(text=f"Updated: {datetime.now().strftime('%H:%M:%S')}")
            self.canvas.draw_idle()
            self._last_update = current_time
            
        except Exception as e:
            print(f"❌ Popup update error: {e}")
            self.update_info.config(text=f"Error: {str(e)[:30]}...")
    
    def close(self):
        self.running = False
        self.paused = True
        
        if self.window.winfo_exists():
            self.window.destroy()

