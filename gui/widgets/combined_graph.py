"""
combined_graph.py - Combined graph with checkboxes
"""

import tkinter as tk
import time
import datetime
import numpy as np
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from components.constants import UIConstants

class CombinedGraphPopup:
    """Combined graph with checkboxes"""
    
    def __init__(self, parent, tab_id, command, mini_graphs_dict, alcon_system, capacitor_labels=None):
        self.parent = parent
        self.tab_id = tab_id
        self.command = command
        self.mini_graphs_dict = mini_graphs_dict
        self.alcon_system = alcon_system
        self.capacitor_labels = capacitor_labels or {}
        
        self.window = tk.Toplevel(parent)
        self.window.title(f"{tab_id} - {command} - Combined Graph")
        self.window.geometry("1200x700")
        self.window.configure(bg='#FFFFFF')
        self.window.minsize(900, 550)
        
        self.window.transient(parent)
        self.window.grab_set()
        
        self.running = True
        self._last_update = 0
        self.update_interval = 0.4  # ✅ FASTER: 2.5 Hz updates
        
        self.live_values = {}
        for i in range(1, 9):
            ch_id = f"CH{i}"
            self.live_values[ch_id] = {'lc_value': 0.0}
        
        self.global_voltage = 0.0
        self.global_temperature = 0.0
        
        self.show_lc = {}
        for i in range(1, 9):
            ch_id = f"CH{i}"
            self.show_lc[ch_id] = tk.IntVar(value=1)
        
        self.show_voltage = tk.IntVar(value=1)
        self.show_temperature = tk.IntVar(value=1)
        
        self._create_ui()
        self._center_window()
        
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self._schedule_update()
        
        print(f"✅ Combined Graph Popup opened for {tab_id}/{command}")
    
    def _center_window(self):
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f'{width}x{height}+{x}+{y}')
    
    def _create_ui(self):
        try:
            main_paned = tk.PanedWindow(self.window, orient='horizontal', bg='#FFFFFF')
            main_paned.pack(fill='both', expand=True, padx=5, pady=5)
            
            left_panel = tk.Frame(main_paned, bg='#F5F5F5')
            main_paned.add(left_panel, width=300)
            
            right_panel = tk.Frame(main_paned, bg='#FFFFFF')
            main_paned.add(right_panel)
            
            self._create_left_panel(left_panel)
            self._create_graph_area(right_panel)
            self._create_status_bar(self.window)
            
        except Exception as e:
            print(f"❌ Create UI error: {e}")
            import traceback
            traceback.print_exc()
    
    def _create_left_panel(self, parent):
        try:
            container = tk.Frame(parent, bg='#F5F5F5')
            container.pack(fill='both', expand=True)
            
            canvas = tk.Canvas(container, bg='#F5F5F5', highlightthickness=0)
            scrollbar = tk.Scrollbar(container, orient='vertical', command=canvas.yview)
            scrollable_frame = tk.Frame(canvas, bg='#F5F5F5')
            
            scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
            
            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw", width=285)
            canvas.configure(yscrollcommand=scrollbar.set)
            
            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
            
            header_frame = tk.Frame(scrollable_frame, bg='#1976D2', height=35)
            header_frame.pack(fill='x', pady=(0, 10))
            header_frame.pack_propagate(False)
            
            tk.Label(
                header_frame,
                text="📊 Combined Graph Controls",
                font=('Segoe UI', 10, 'bold'),
                bg='#1976D2',
                fg='#FFFFFF'
            ).pack(expand=True)
            
            global_frame = tk.Frame(scrollable_frame, bg='#F5F5F5', pady=10)
            global_frame.pack(fill='x', padx=10)
            
            voltage_frame = tk.Frame(global_frame, bg='#F5F5F5')
            voltage_frame.pack(fill='x', pady=(0, 8))
            
            tk.Checkbutton(
                voltage_frame,
                text="Voltage",
                variable=self.show_voltage,
                command=self._update_graph_visibility,
                bg='#F5F5F5',
                font=('Segoe UI', 9),
                anchor='w'
            ).pack(side='left')
            
            self.voltage_label = tk.Label(
                voltage_frame,
                text="0.000 V",
                font=('Consolas', 10),
                bg='#FFFFFF',
                fg='#1976D2',
                relief='solid',
                bd=1,
                width=10,
                anchor='center'
            )
            self.voltage_label.pack(side='right')
            
            temp_frame = tk.Frame(global_frame, bg='#F5F5F5')
            temp_frame.pack(fill='x')
            
            tk.Checkbutton(
                temp_frame,
                text="Temperature",
                variable=self.show_temperature,
                command=self._update_graph_visibility,
                bg='#F5F5F5',
                font=('Segoe UI', 9),
                anchor='w'
            ).pack(side='left')
            
            self.temp_label = tk.Label(
                temp_frame,
                text="0.0 °C",
                font=('Consolas', 10),
                bg='#FFFFFF',
                fg='#F44336',
                relief='solid',
                bd=1,
                width=10,
                anchor='center'
            )
            self.temp_label.pack(side='right')
            
            separator = tk.Frame(scrollable_frame, bg='#DDD', height=1)
            separator.pack(fill='x', padx=10, pady=8)
            
            channels_frame = tk.Frame(scrollable_frame, bg='#F5F5F5', pady=5)
            channels_frame.pack(fill='x', padx=10)
            
            tk.Label(
                channels_frame,
                text="Capacitor Channels:",
                font=('Segoe UI', 10, 'bold'),
                bg='#F5F5F5',
                anchor='w'
            ).pack(fill='x', pady=(0, 8))
            
            self.lc_value_labels = {}
            for channel_num in range(1, 9):
                ch_id = f"CH{channel_num}"
                
                channel_frame = tk.Frame(channels_frame, bg='#F5F5F5')
                channel_frame.pack(fill='x', pady=2)
                
                color_box = tk.Frame(
                    channel_frame,
                    bg=self._get_channel_color(channel_num),
                    width=8,
                    height=8
                )
                color_box.pack(side='left', padx=(0, 6))
                
                display_text = self.capacitor_labels.get(ch_id, f"Cap {channel_num}")
                cb = tk.Checkbutton(
                    channel_frame,
                    text=display_text,
                    variable=self.show_lc[ch_id],
                    command=self._update_graph_visibility,
                    bg='#F5F5F5',
                    font=('Segoe UI', 9),
                    anchor='w'
                )
                cb.pack(side='left', fill='x', expand=True)
                
                self.lc_value_labels[ch_id] = tk.Label(
                    channel_frame,
                    text="0.000",
                    font=('Consolas', 9),
                    bg='#FFFFFF',
                    fg='#2E7D32',
                    relief='solid',
                    bd=1,
                    width=8,
                    anchor='center'
                )
                self.lc_value_labels[ch_id].pack(side='right')
            
            separator2 = tk.Frame(scrollable_frame, bg='#DDD', height=1)
            separator2.pack(fill='x', padx=10, pady=8)
            
            button_frame = tk.Frame(scrollable_frame, bg='#F5F5F5', pady=10)
            button_frame.pack(fill='x', padx=10)
            
            tk.Button(
                button_frame,
                text="✅ Select All",
                command=self._select_all_channels,
                bg='#4CAF50',
                fg='#FFFFFF',
                font=('Segoe UI', 9),
                padx=10,
                pady=4,
                cursor='hand2'
            ).pack(side='left', fill='x', expand=True, padx=(0, 4))
            
            tk.Button(
                button_frame,
                text="❌ Deselect All",
                command=self._deselect_all_channels,
                bg='#F44336',
                fg='#FFFFFF',
                font=('Segoe UI', 9),
                padx=10,
                pady=4,
                cursor='hand2'
            ).pack(side='right', fill='x', expand=True, padx=(4, 0))
            
        except Exception as e:
            print(f"❌ Create left panel error: {e}")
            import traceback
            traceback.print_exc()
    
    def _create_graph_area(self, parent):
        try:
            from matplotlib.figure import Figure
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            
            self.fig = Figure(figsize=(9, 6), dpi=100, facecolor='#FFFFFF')
            self.ax = self.fig.add_subplot(111)
            
            self.ax.set_facecolor('#FAFAFA')
            self.ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)
            
            title_text = f"{self.command} - Combined Graph"
            self.ax.set_title(title_text, fontsize=13, fontweight='bold', pad=8)
            self.ax.set_xlabel('Time (seconds)', fontsize=10)
            self.ax.set_ylabel('Value', fontsize=10)
            
            self.ax.tick_params(axis='both', which='major', labelsize=9)
            
            self.lines = {}
            
            colors = [
                '#4CAF50', '#FF9800', '#9C27B0', '#FF5722',
                '#2196F3', '#FFC107', '#E91E63', '#00BCD4'
            ]
            
            for i, color in enumerate(colors, 1):
                ch_id = f"CH{i}"
                label = self.capacitor_labels.get(ch_id, f'Capacitor {i}')
                self.lines[f'lc_{ch_id}'], = self.ax.plot(
                    [], [], color=color, linewidth=1.5, 
                    label=label, alpha=0.7, marker='', markersize=0
                )
            
            self.lines['voltage'], = self.ax.plot(
                [], [], color='#1976D2', linewidth=2.0,
                label='Voltage', alpha=0.8, linestyle='-'
            )
            
            self.lines['temperature'], = self.ax.plot(
                [], [], color='#F44336', linewidth=2.0,
                label='Temperature', alpha=0.8, linestyle='--'
            )
            
            self.ax.axhline(y=10, color='red', linestyle='--', alpha=0.3, linewidth=1)
            self.ax.axhline(y=7.5, color='orange', linestyle='--', alpha=0.3, linewidth=1)
            self.ax.axhline(y=5, color='green', linestyle=':', alpha=0.3, linewidth=0.5)
            
            self.ax.legend(
                fontsize=9, 
                loc='upper right', 
                ncol=2,
                framealpha=0.95
            )
            
            self.fig.tight_layout()
            
            self.canvas = FigureCanvasTkAgg(self.fig, master=parent)
            self.canvas.draw()
            
            self._setup_scrolling()
            self.canvas.get_tk_widget().pack(fill='both', expand=True)
            
        except Exception as e:
            print(f"❌ Create graph area error: {e}")
            import traceback
            traceback.print_exc()
    
    def _setup_scrolling(self):
        def on_scroll(event):
            base_scale = 1.1
            cur_xlim = self.ax.get_xlim()
            cur_ylim = self.ax.get_ylim()
            
            xdata = event.xdata
            ydata = event.ydata
            
            if xdata is None or ydata is None:
                return
            
            if event.button == 'up':
                scale_factor = 1 / base_scale
            elif event.button == 'down':
                scale_factor = base_scale
            else:
                scale_factor = 1
            
            new_width = (cur_xlim[1] - cur_xlim[0]) * scale_factor
            new_height = (cur_ylim[1] - cur_ylim[0]) * scale_factor
            
            relx = (cur_xlim[1] - xdata) / (cur_xlim[1] - cur_xlim[0])
            rely = (cur_ylim[1] - ydata) / (cur_ylim[1] - cur_ylim[0])
            
            new_xlim = (xdata - new_width * (1 - relx), xdata + new_width * relx)
            new_ylim = (ydata - new_height * (1 - rely), ydata + new_height * rely)
            
            self.ax.set_xlim(new_xlim)
            self.ax.set_ylim(new_ylim)
            self.canvas.draw_idle()
        
        self.canvas.mpl_connect('scroll_event', on_scroll)
        
        def on_press(event):
            if event.button == 3:
                self.pan_start = (event.xdata, event.ydata)
        
        def on_release(event):
            if event.button == 3:
                self.pan_start = None
        
        def on_motion(event):
            if self.pan_start is not None and event.xdata is not None and event.ydata is not None:
                dx = event.xdata - self.pan_start[0]
                dy = event.ydata - self.pan_start[1]
                
                cur_xlim = self.ax.get_xlim()
                cur_ylim = self.ax.get_ylim()
                
                self.ax.set_xlim(cur_xlim[0] - dx, cur_xlim[1] - dx)
                self.ax.set_ylim(cur_ylim[0] - dy, cur_ylim[1] - dy)
                
                self.pan_start = (event.xdata, event.ydata)
                self.canvas.draw_idle()
        
        self.pan_start = None
        self.canvas.mpl_connect('button_press_event', on_press)
        self.canvas.mpl_connect('button_release_event', on_release)
        self.canvas.mpl_connect('motion_notify_event', on_motion)
    
    def _create_status_bar(self, parent):
        try:
            status_frame = tk.Frame(parent, bg='#E8EAF6', height=28)
            status_frame.pack(fill='x', pady=(4, 0))
            status_frame.pack_propagate(False)
            
            self.status_label = tk.Label(
                status_frame,
                text="🟢 Live | Updating every 0.4s",
                font=('Segoe UI', 9),
                bg='#E8EAF6',
                fg='#333',
                anchor='w'
            )
            self.status_label.pack(side='left', padx=8)
            
            self.update_time_label = tk.Label(
                status_frame,
                text="Last update: --:--:--",
                font=('Segoe UI', 9),
                bg='#E8EAF6',
                fg='#666',
                anchor='w'
            )
            self.update_time_label.pack(side='left', padx=16)
            
            self.voltage_status_label = tk.Label(
                status_frame,
                text="Voltage: 0.000V",
                font=('Segoe UI', 9),
                bg='#E8EAF6',
                fg='#1976D2',
                anchor='w'
            )
            self.voltage_status_label.pack(side='left', padx=16)
            
            self.temp_status_label = tk.Label(
                status_frame,
                text="Temperature: 0.0°C",
                font=('Segoe UI', 9),
                bg='#E8EAF6',
                fg='#F44336',
                anchor='w'
            )
            self.temp_status_label.pack(side='left', padx=16)
            
            self.channel_label = tk.Label(
                status_frame,
                text="Active channels: 10/10",
                font=('Segoe UI', 9),
                bg='#E8EAF6',
                fg='#666',
                anchor='w'
            )
            self.channel_label.pack(side='right', padx=8)
            
        except Exception as e:
            print(f"❌ Create status bar error: {e}")
    
    def _get_channel_color(self, channel_num):
        colors = [
            '#4CAF50', '#FF9800', '#9C27B0', '#FF5722',
            '#2196F3', '#FFC107', '#E91E63', '#00BCD4'
        ]
        return colors[(channel_num - 1) % len(colors)]
    
    def _select_all_channels(self):
        for var in self.show_lc.values():
            var.set(1)
        self.show_voltage.set(1)
        self.show_temperature.set(1)
        self._update_graph_visibility()
        self._update_status()
    
    def _deselect_all_channels(self):
        for var in self.show_lc.values():
            var.set(0)
        self.show_voltage.set(0)
        self.show_temperature.set(0)
        self._update_graph_visibility()
        self._update_status()
    
    def _update_status(self):
        try:
            if hasattr(self, 'channel_label') and self.channel_label.winfo_exists():
                active_lc = sum(var.get() for var in self.show_lc.values())
                total_active = active_lc + self.show_voltage.get() + self.show_temperature.get()
                self.channel_label.config(text=f"Active channels: {total_active}/10")
        except Exception as e:
            print(f"❌ Update status error: {e}")
    
    def _schedule_update(self):
        if self.running:
            self._update_graph_data()
            self.window.after(int(self.update_interval * 1000), self._schedule_update)
    
    def _update_graph_data(self):
        if not self.running:
            return
        
        try:
            current_time = time.time()
            
            if current_time - self._last_update < self.update_interval:
                return
            
            self._last_update = current_time
            
            all_x_data = []
            latest_values = {}
            
            first_ch = list(self.mini_graphs_dict.keys())[0] if self.mini_graphs_dict else None
            
            for ch_id, mini_graph in self.mini_graphs_dict.items():
                lc_x = list(mini_graph.data_buffers['lc']['x'])
                lc_y = list(mini_graph.data_buffers['lc']['y'])
                
                lc_val = lc_y[-1] if lc_y else 0
                latest_values[ch_id] = {
                    'lc_value': lc_val,
                    'lc_x': lc_x,
                    'lc_y': lc_y
                }
                
                if lc_x:
                    all_x_data.extend(lc_x[-50:])
                
                if ch_id == first_ch:
                    voltage_x = list(mini_graph.data_buffers['voltage']['x'])
                    voltage_y = list(mini_graph.data_buffers['voltage']['y'])
                    if voltage_y:
                        self.global_voltage = voltage_y[-1]
                    
                    temp_x = list(mini_graph.data_buffers['temperature']['x'])
                    temp_y_raw = list(mini_graph.data_buffers['temperature']['y'])
                    temp_y = [t * (100/12) for t in temp_y_raw] if temp_y_raw else []
                    if temp_y:
                        self.global_temperature = temp_y[-1]
            
            self._update_global_measurements()
            self._update_lc_values(latest_values)
            self._update_status_bar()
            self._update_graph_lines(latest_values, first_ch)
            self._update_axes_limits(all_x_data, latest_values)
            
            self.canvas.draw_idle()
            
        except Exception as e:
            print(f"❌ Combined graph update error: {e}")
            import traceback
            traceback.print_exc()
    
    def _update_global_measurements(self):
        try:
            if hasattr(self, 'voltage_label') and self.voltage_label.winfo_exists():
                self.voltage_label.config(text=f"{self.global_voltage:.3f} V")
            
            if hasattr(self, 'temp_label') and self.temp_label.winfo_exists():
                self.temp_label.config(text=f"{self.global_temperature:.1f} °C")
        
        except Exception as e:
            print(f"❌ Update global measurements error: {e}")
    
    def _update_lc_values(self, latest_values):
        try:
            for ch_id, mini_graph in self.mini_graphs_dict.items():
                if ch_id in self.lc_value_labels:
                    lc_data = list(mini_graph.data_buffers['lc']['y'])
                    lc_val = lc_data[-1] if lc_data else 0
                    
                    if lc_val <= 7.5:
                        color = '#2E7D32'
                    elif lc_val <= 10.0:
                        color = '#FF9800'
                    else:
                        color = '#F44336'
                    
                    self.lc_value_labels[ch_id].config(
                        text=f"{lc_val:.3f}",
                        fg=color
                    )
        
        except Exception as e:
            print(f"❌ Update LC values error: {e}")
    
    def _update_graph_lines(self, latest_values, first_ch):
        try:
            for i in range(1, 9):
                ch_id = f"CH{i}"
                line_key = f'lc_{ch_id}'
                
                if ch_id in latest_values and line_key in self.lines:
                    lc_x = latest_values[ch_id]['lc_x']
                    lc_y = latest_values[ch_id]['lc_y']
                    
                    if lc_x and lc_y:
                        self.lines[line_key].set_data(lc_x, lc_y)
            
            if first_ch and 'voltage' in self.lines:
                mini_graph = self.mini_graphs_dict[first_ch]
                voltage_x = list(mini_graph.data_buffers['voltage']['x'])
                voltage_y = list(mini_graph.data_buffers['voltage']['y'])
                
                if voltage_x and voltage_y:
                    self.lines['voltage'].set_data(voltage_x, voltage_y)
            
            if first_ch and 'temperature' in self.lines:
                mini_graph = self.mini_graphs_dict[first_ch]
                temp_x = list(mini_graph.data_buffers['temperature']['x'])
                temp_y_raw = list(mini_graph.data_buffers['temperature']['y'])
                temp_y = [t * (100/12) for t in temp_y_raw]
                
                if temp_x and temp_y:
                    self.lines['temperature'].set_data(temp_x, temp_y)
        
        except Exception as e:
            print(f"❌ Update graph lines error: {e}")
    
    def _update_status_bar(self):
        try:
            import datetime
            
            current_time_str = datetime.datetime.now().strftime("%H:%M:%S")
            
            if hasattr(self, 'update_time_label'):
                self.update_time_label.config(text=f"Last update: {current_time_str}")
            
            if hasattr(self, 'voltage_status_label'):
                self.voltage_status_label.config(text=f"Voltage: {self.global_voltage:.3f}V")
            
            if hasattr(self, 'temp_status_label'):
                self.temp_status_label.config(text=f"Temperature: {self.global_temperature:.1f}°C")
            
            self._update_status()
        
        except Exception as e:
            print(f"❌ Update status bar error: {e}")
    
    def _update_axes_limits(self, all_x_data, latest_values):
        try:
            if not all_x_data:
                return
            
            time_range = 60
            
            max_x = max(all_x_data) if all_x_data else 0
            min_x = max(0, max_x - time_range)
            
            x_buffer = time_range * 0.02
            self.ax.set_xlim(min_x - x_buffer, max_x + x_buffer)
            
            all_y = []
            
            for i in range(1, 9):
                ch_id = f"CH{i}"
                if self.show_lc[ch_id].get() and ch_id in latest_values:
                    lc_y = latest_values[ch_id]['lc_y']
                    if lc_y:
                        all_y.extend(lc_y[-50:])
            
            if self.show_voltage.get() == 1:
                first_ch = list(self.mini_graphs_dict.keys())[0] if self.mini_graphs_dict else None
                if first_ch:
                    mini_graph = self.mini_graphs_dict[first_ch]
                    voltage_y = list(mini_graph.data_buffers['voltage']['y'])
                    if voltage_y:
                        all_y.extend(voltage_y[-50:])
            
            if self.show_temperature.get() == 1:
                first_ch = list(self.mini_graphs_dict.keys())[0] if self.mini_graphs_dict else None
                if first_ch:
                    mini_graph = self.mini_graphs_dict[first_ch]
                    temp_y_raw = list(mini_graph.data_buffers['temperature']['y'])
                    temp_y = [t * (100/12) for t in temp_y_raw]
                    if temp_y:
                        all_y.extend(temp_y[-50:])
            
            if all_y:
                min_y = min(all_y)
                max_y = max(all_y)
                
                padding = (max_y - min_y) * 0.1
                if padding == 0:
                    padding = abs(min_y) * 0.1 if min_y != 0 else 1
                
                self.ax.set_ylim(min_y - padding, max_y + padding)
        
        except Exception as e:
            print(f"❌ Update axes limits error: {e}")
    
    def _update_graph_visibility(self):
        try:
            for i in range(1, 9):
                ch_id = f"CH{i}"
                line_key = f'lc_{ch_id}'
                if line_key in self.lines:
                    self.lines[line_key].set_visible(self.show_lc[ch_id].get() == 1)
            
            if 'voltage' in self.lines:
                self.lines['voltage'].set_visible(self.show_voltage.get() == 1)
            
            if 'temperature' in self.lines:
                self.lines['temperature'].set_visible(self.show_temperature.get() == 1)
            
            visible_lines = []
            visible_labels = []
            
            if self.show_voltage.get() == 1 and 'voltage' in self.lines:
                visible_lines.append(self.lines['voltage'])
                visible_labels.append('Voltage')
            
            if self.show_temperature.get() == 1 and 'temperature' in self.lines:
                visible_lines.append(self.lines['temperature'])
                visible_labels.append('Temperature')
            
            for i in range(1, 9):
                ch_id = f"CH{i}"
                line_key = f'lc_{ch_id}'
                if (self.show_lc[ch_id].get() == 1 and line_key in self.lines and
                    line_key not in visible_lines):
                    visible_lines.append(self.lines[line_key])
                    visible_labels.append(self.capacitor_labels.get(ch_id, f'Capacitor {i}'))
            
            if visible_lines:
                self.ax.legend(
                    visible_lines, visible_labels, 
                    fontsize=9, 
                    loc='upper right', 
                    ncol=2,
                    framealpha=0.95
                )
            else:
                self.ax.legend().set_visible(False)
            
            self._update_status()
            self.canvas.draw_idle()
            
        except Exception as e:
            print(f"❌ Update graph visibility error: {e}")
            import traceback
            traceback.print_exc()
    
    def close(self):
        self.running = False
        
        if self.window.winfo_exists():
            self.window.grab_release()
            self.window.destroy()
        
        print(f"✅ Combined Graph Popup closed for {self.tab_id}/{self.command}")
