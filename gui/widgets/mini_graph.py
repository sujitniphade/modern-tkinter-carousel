"""
mini_graph.py - Mini graph widget
"""

import tkinter as tk
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np
from collections import deque
import time
from datetime import datetime

from components.constants import UIConstants
from components.graph_renderer import GraphRenderer

class MiniGraph:
    """Mini graph widget - OPTIMIZED with capacitor labels"""

    def __init__(self, parent, ch_id: str, system_settings, capacitor_label: str = None):
        self.ch_id = ch_id
        self.parent = parent
        self.system_settings = system_settings
        self.capacitor_label = capacitor_label or ch_id
        self.current_gain_factor = 100
        
        # Auto-scaling
        self.auto_scale = True
        self.scale_update_counter = 0
        self.scale_update_interval = 10  # ✅ FASTER: Update scale every 10 frames
        self.min_y = float('inf')
        self.max_y = float('-inf')
        self.initial_scale_set = False
        
        # Create figure
        self.fig = Figure(figsize=UIConstants.MINI_GRAPH_SIZE, dpi=70, facecolor=UIConstants.WHITE)
        self.ax = self.fig.add_subplot(111)
        
        self.ax.set_title(self.capacitor_label, fontsize=9, fontweight='bold', pad=5)
        self.ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)
        
        self.canvas = FigureCanvasTkAgg(self.fig, master=parent)
        self.renderer = GraphRenderer(self.ax, self.canvas)
        
        # Add lines
        self.renderer.add_line('voltage', 'blue', 'Voltage')
        self.renderer.add_line('temperature', 'red', 'Temp')
        self.renderer.add_line('lc', 'green', 'LC')
        
        # Add alert markers
        self.lc_alert_marker, = self.ax.plot([], [], marker='s', markersize=8, 
                                            color='red', linestyle='', label='LC Alert', zorder=10, visible=False)
        self.spark_alert_marker, = self.ax.plot([], [], marker='s', markersize=8, 
                                               color='red', linestyle='', label='Spark Alert', zorder=10, visible=False)
        
        self.spark_crossing_markers = []
        self.crossing_points = []
        self.lc_threshold_line = None
        self.lc_threshold_value = 10.0
        self.lc_highlight_segments = []
        self.lc_normal_segments = []
        
        self.data_buffers = {}
        for metric in ['voltage', 'temperature', 'lc', 'spark']:
            self.data_buffers[metric] = {
                'x': deque(maxlen=50),
                'y': deque(maxlen=50)
            }
        
        # Add value display texts
        self.value_texts = {}
        text_configs = [
            ('voltage', 0.95, 'V:--.--', '#1976D2'),
            ('temperature', 0.85, 'T:--.--', '#FF5722'),
            ('lc', 0.75, 'LC:--.--', '#4CAF50'),
            ('spark', 0.65, 'S:--.-', '#FF9800'),
            ('gain', 0.75, 'Gain:100', '#9C27B0'),
            ('scale', 0.55, 'Scale:Auto', '#795548')
        ]
        
        for name, y_pos, default, color in text_configs:
            self.value_texts[name] = self.ax.text(
                0.02, y_pos, default, transform=self.ax.transAxes,
                fontsize=6, fontweight='bold', color=color,
                bbox=dict(boxstyle='round,pad=0.2', facecolor=UIConstants.WHITE, alpha=0.8)
            )
        
        self.ax.set_ylim(-1, 1)
        
        # Add reference lines
        self.ax.axhline(y=10, color='red', linestyle='--', alpha=0.5, linewidth=0.5)
        self.ax.axhline(y=7.5, color='orange', linestyle='--', alpha=0.5, linewidth=0.5)
        self.ax.axhline(y=5, color='blue', linestyle=':', alpha=0.3, linewidth=0.5)
        self.ax.axhline(y=1, color='blue', linestyle=':', alpha=0.3, linewidth=0.5)
        
        self.ax.tick_params(labelsize=6)
        self.ax.legend(fontsize=6, loc='upper right')
        self.fig.tight_layout(pad=0.5)
        self.ax.set_xlabel('Time (s)', fontsize=8)
        
        # Initialize timing variables
        self.last_update = time.time()
        self.start_time = time.time()
        self.first_valid_data_time = None
        self.has_valid_data = False
        self._last_draw_time = 0
        self._needs_redraw = False

    def _update_y_scale(self):
        try:
            if not self.auto_scale:
                return
            
            live_values = []
            
            volt_text = self.value_texts['voltage'].get_text()
            if 'V:' in volt_text and '--' not in volt_text:
                try:
                    volt_str = volt_text.split(':')[1]
                    if volt_str.strip():
                        voltage = float(volt_str)
                        live_values.append(voltage)
                except:
                    pass
            
            temp_text = self.value_texts['temperature'].get_text()
            if 'T:' in temp_text and '--' not in temp_text:
                try:
                    temp_str = temp_text.split(':')[1].replace('°C', '')
                    if temp_str.strip():
                        temperature = float(temp_str)
                        temp_display_value = temperature * (12 / 100)
                        live_values.append(temp_display_value)
                except:
                    pass
            
            lc_text = self.value_texts['lc'].get_text()
            if 'LC:' in lc_text and '--' not in lc_text:
                try:
                    lc_str = lc_text.split(':')[1]
                    if lc_str.strip():
                        lc_value = float(lc_str)
                        live_values.append(lc_value)
                except:
                    pass
            
            spark_text = self.value_texts['spark'].get_text()
            if 'S:' in spark_text and '--' not in spark_text:
                try:
                    spark_str = spark_text.split(':')[1]
                    if spark_str.strip():
                        spark_value = float(spark_str)
                        live_values.append(spark_value)
                except:
                    pass
            
            if not live_values:
                all_y_values = []
                for metric in ['voltage', 'temperature', 'lc', 'spark']:
                    y_data = list(self.data_buffers[metric]['y'])
                    if y_data:
                        all_y_values.extend(y_data[-10:])
                
                if len(all_y_values) < 2:
                    return
                
                live_values = all_y_values
            
            current_min = min(live_values)
            current_max = max(live_values)
            
            if current_min < self.min_y:
                self.min_y = current_min
            if current_max > self.max_y:
                self.max_y = current_max
            
            data_range = self.max_y - self.min_y
            
            if data_range == 0:
                center = self.min_y
                if center == 0:
                    y_min = -0.5
                    y_max = 0.5
                else:
                    y_min = center - abs(center) * 0.1
                    y_max = center + abs(center) * 0.1
            else:
                padding_percent = 0.15 if data_range < 5 else 0.1
                padding = data_range * padding_percent
                
                y_min = self.min_y - padding
                y_max = self.max_y + padding
            
            if y_max - y_min < 0.1:
                center = (y_min + y_max) / 2
                y_min = center - 0.5
                y_max = center + 0.5
            
            if y_min < -1000 or y_max > 1000:
                y_min = min(live_values) * 0.9
                y_max = max(live_values) * 1.1
            
            current_ylim = self.ax.get_ylim()
            if abs(current_ylim[0] - y_min) > data_range * 0.1 or abs(current_ylim[1] - y_max) > data_range * 0.1:
                smooth_factor = 0.3
                new_y_min = current_ylim[0] + (y_min - current_ylim[0]) * smooth_factor
                new_y_max = current_ylim[1] + (y_max - current_ylim[1]) * smooth_factor
                
                self.ax.set_ylim(new_y_min, new_y_max)
            else:
                self.ax.set_ylim(y_min, y_max)
            
            scale_info = f"Scale:{y_min:.1f}-{y_max:.1f}"
            self.value_texts['scale'].set_text(scale_info)
            
            self._update_reference_lines(y_min, y_max)
            self.initial_scale_set = True
            self._needs_redraw = True
            
        except Exception as e:
            print(f"❌ Update Y scale error for {self.ch_id}: {e}")

    def _update_reference_lines(self, y_min, y_max):
        try:
            for line in self.ax.lines:
                if (line.get_linestyle() in ['--', ':'] and 
                    line not in [self.lc_threshold_line] and
                    line.get_label() not in ['_nolegend_', '']):
                    line.remove()
            
            if hasattr(self, 'lc_threshold_line') and self.lc_threshold_line:
                self.lc_threshold_line.set_ydata([self.lc_threshold_value, self.lc_threshold_value])
            
            range_size = y_max - y_min
            
            if range_size > 2:
                quartile = y_min + range_size * 0.25
                self.ax.axhline(y=quartile, color='blue', linestyle=':', 
                            alpha=0.2, linewidth=0.3)
            
            if range_size > 4:
                midpoint = y_min + range_size * 0.5
                self.ax.axhline(y=midpoint, color='green', linestyle=':', 
                            alpha=0.2, linewidth=0.3)
            
            if range_size > 6:
                three_quarter = y_min + range_size * 0.75
                self.ax.axhline(y=three_quarter, color='orange', linestyle=':', 
                            alpha=0.2, linewidth=0.3)
            
            if y_min <= 0 <= y_max:
                self.ax.axhline(y=0, color='gray', linestyle=':', 
                            alpha=0.3, linewidth=0.5, label='_nolegend_')
                
        except Exception as e:
            print(f"❌ Update reference lines error: {e}")

    def update_gain_factor(self, gain_factor: int):
        self.current_gain_factor = gain_factor
        self.value_texts['gain'].set_text(f'Gain:{gain_factor}')

    def update_all_metrics(self, data, lc_violation, spark_violation):
        try:
            current_time = time.time()
            
            if not hasattr(self, '_last_update_time'):
                self._last_update_time = 0
                self.start_time = current_time
                self.first_valid_data_time = current_time
                self.has_valid_data = True
            
            if current_time - self._last_update_time < 0.3:  # ✅ FASTER: 3 Hz updates
                return
            
            self._last_update_time = current_time
            relative_time = current_time - self.start_time
            
            # Update data buffers
            if data.lc_value is not None:
                self.data_buffers['lc']['x'].append(relative_time)
                self.data_buffers['lc']['y'].append(data.lc_value)
            
            if data.spark_value is not None:
                self.data_buffers['spark']['x'].append(relative_time)
                self.data_buffers['spark']['y'].append(data.spark_value)
            
            if data.voltage is not None:
                self.data_buffers['voltage']['x'].append(relative_time)
                self.data_buffers['voltage']['y'].append(data.voltage)
            
            if data.temperature is not None:
                self.data_buffers['temperature']['x'].append(relative_time)                
                self.data_buffers['temperature']['y'].append(data.temperature * (12 / 100))
            
            # Update value displays
            self.value_texts['lc'].set_text(f'LC:{data.lc_value:.3f}' if data.lc_value else 'LC:--')
            self.value_texts['spark'].set_text(f'S:{data.spark_value:.1f}' if data.spark_value else 'S:--')
            self.value_texts['voltage'].set_text(f'V:{data.voltage:.3f}' if data.voltage else 'V:--')
            self.value_texts['temperature'].set_text(f'T:{data.temperature:.1f}°C' if data.temperature else 'T:--')
            
            # Update Y-scale
            self.scale_update_counter += 1
            if self.scale_update_counter >= self.scale_update_interval:
                self._update_y_scale()
                self.scale_update_counter = 0
            
            self._needs_redraw = True
            
        except Exception as e:
            print(f"❌ Update metrics error: {e}")

    def draw(self):
        try:
            if not hasattr(self, '_last_draw_time'):
                self._last_draw_time = 0
                self._needs_redraw = False
            
            current_time = time.time()
            
            if current_time - self._last_draw_time < 1.0:  # ✅ FASTER: 1 Hz draw (was 2s)
                return
            
            if not self._needs_redraw:
                return
            
            if not self.has_valid_data:
                return
            
            for metric in ['voltage', 'temperature', 'lc', 'spark']:
                if len(self.data_buffers[metric]['x']) >= 2:
                    x_data = np.array(list(self.data_buffers[metric]['x']), dtype=np.float32)
                    y_data = np.array(list(self.data_buffers[metric]['y']), dtype=np.float32)
                    self.renderer.update_line(metric, x_data, y_data)
            
            all_x = list(self.data_buffers['lc']['x'])
            if all_x:
                max_x = max(all_x)
                min_x = max(0, max_x - 30)
                self.ax.set_xlim(min_x, max_x)
            
            self.renderer.draw(force=False)
            self._last_draw_time = current_time
            self._needs_redraw = False
            
        except Exception as e:
            print(f"❌ Draw error: {e}")

    def reset_scale(self):
        self.min_y = float('inf')
        self.max_y = float('-inf')
        self.initial_scale_set = False
        self.ax.set_ylim(0, 12)

    def enable_auto_scale(self, enable: bool = True):
        self.auto_scale = enable
        if not enable:
            self.ax.set_ylim(0, 12)

    def pack(self, **kwargs):
        self.canvas.get_tk_widget().pack(**kwargs)

    def bind_click(self, callback):
        def on_click(event):
            callback(event, self)
        
        self.canvas.get_tk_widget().bind('<Button-1>', on_click)
    
    def set_thresholds(self, lc_threshold: float):
        self.lc_threshold_value = lc_threshold

    def cleanup(self):
        try:
            self._needs_redraw = False
            
            for marker in self.spark_crossing_markers:
                try:
                    marker.remove()
                except:
                    pass
            
            self.spark_crossing_markers.clear()
            self.crossing_points.clear()
            
            for metric in self.data_buffers:
                self.data_buffers[metric]['x'].clear()
                self.data_buffers[metric]['y'].clear()
            
        except Exception as e:
            print(f"❌ Cleanup error: {e}")
