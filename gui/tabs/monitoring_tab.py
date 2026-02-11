"""
monitoring_tab.py - Monitoring tab panel
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import time
import numpy as np
from collections import deque
import json
import traceback
import threading
from typing import Callable
from components.constants import UIConstants
from widgets.mini_graph import MiniGraph
from widgets.graph_popup import GraphPopupModal
from widgets.combined_graph import CombinedGraphPopup
from logic import (
    AppConfig,
    SafeExecutor,
    OptimizedALconSystem
)
import socket
from logic import GraphData
from login.config_manager import config_manager


class TabPanel:
    """High-performance tab panel"""
    
    def __init__(self, parent, tab_id: str, graph_callback: Callable, 
                gui_updater, connection_controller):
        
        self.parent = parent
        self.tab_id = tab_id
        self.graph_callback = graph_callback
        self.gui_updater = gui_updater
        self.connection_controller = connection_controller
        
        self.app_config = AppConfig()
        self.tab_config = self.app_config.tabs_config[tab_id]
        
        self.capacitor_labels = self._load_capacitor_labels()
        
        self.alcon_system = OptimizedALconSystem(
            self.tab_config, 
            self.app_config.system_settings
        )
        
        self.alcon_system.add_connection_callback(self._on_connection_change)
        
        self.initialized = False
        self._running = False
        self.current_gain_factor = 1
        self._last_connection_state = False
        self._data_callback_registered = False
        self._last_data_update = 0
        self._last_graph_refresh = 0
        
        self.command_panels = {}
        self.live_value_widgets = {}
        self.mini_graphs = {}
        self.live_value_labels = {}
        self.tab_header_buttons = {}
        
        self.graph_refresh_timer = None
        self._update_queue = []
        
        self.parent.after(1000, self.auto_connect_device)
        
    def _open_combined_graph_popup(self, command):
        try:
            if command not in self.mini_graphs:
                messagebox.showwarning("Error", f"No graphs available for {command}")
                return
            
            CombinedGraphPopup(
                self.parent,
                self.tab_id,
                command,
                self.mini_graphs[command],
                self.alcon_system
            )
            
        except Exception as e:
            print(f"❌ Combined graph popup error: {e}")
            traceback.print_exc()

    def _load_capacitor_labels(self):
        try:
            config_path = "config.json"
            with open(config_path, 'r') as f:
                config_data = json.load(f)
            
            if 'capacitor_labels' in config_data:
                capacitor_labels = config_data['capacitor_labels']
                
                label_map = {}
                
                for command_key, labels_list in capacitor_labels.items():
                    for i, label in enumerate(labels_list):
                        ch_id = f"CH{i+1}"
                        label_map[f"{command_key}_{ch_id}"] = label
                
                return label_map
            else:
                return {f"CH{i}": f"Capacitor {i}" for i in range(1, 97)}
                    
        except Exception as e:
            print(f"❌ Load capacitor labels error: {e}")
            return {f"CH{i}": f"Capacitor {i}" for i in range(1, 97)}

    def auto_connect_device(self):
        try:
            success, device_id = self.alcon_system.connect_device()
            if success:
                print(f"✅ {self.tab_id}: Auto-connected successfully")
        except Exception as e:
            print(f"❌ Auto-connect error for {self.tab_id}: {e}")

    def _on_connection_change(self, connected: bool):
        try:
            self._last_connection_state = connected
            
            if hasattr(self.parent, 'tab_status_monitor'):
                self.parent.tab_status_monitor.update_tab_status(
                    self.tab_id, connected=connected
                )
            
            self.gui_updater.schedule_update(self.update_button_states)
            
        except Exception as e:
            print(f"❌ Connection change handler error: {e}")

    def create_panel(self, frame):
        if self.initialized:
            return
        
        try:
            self.show_loading(frame)
            frame.after(500, lambda: self.initialize_content(frame))  # ✅ FASTER: Reduced delay
        except Exception as e:
            print(f"❌ Create panel error: {e}")

    def show_loading(self, frame):
        try:
            self.loading_frame = tk.Frame(frame, bg=UIConstants.WHITE)
            self.loading_frame.pack(fill='both', expand=True)
            
            loading_container = tk.Frame(self.loading_frame, bg=UIConstants.WHITE)
            loading_container.pack(expand=True)
            
            tk.Label(loading_container, text=f"Loading {self.tab_id} Interface...",
                    font=UIConstants.HEADER_FONT, bg=UIConstants.WHITE, 
                    fg=UIConstants.DARK_GRAY).pack(pady=20)
            
            self.loading_canvas = tk.Canvas(loading_container, width=60, height=60,
                                            bg=UIConstants.WHITE, highlightthickness=0)
            self.loading_canvas.pack(pady=15)
            self._animate_loading()
        except Exception as e:
            print(f"❌ Show loading error: {e}")

    def _animate_loading(self):
        try:
            if not hasattr(self, 'loading_canvas') or not self.loading_canvas.winfo_exists():
                return
            
            self.loading_canvas.delete('all')
            angle = (int(time.time() * 4) % 12) * 30
            
            for i in range(12):
                a = angle + i * 30
                rad = np.radians(a)
                x1 = 30 + 15 * np.cos(rad)
                y1 = 30 + 15 * np.sin(rad)
                alpha = 1.0 - (i / 12.0) * 0.8
                
                color = f"#{int(25 + 100*alpha):02x}{int(118 + 100*alpha):02x}{int(210):02x}"
                self.loading_canvas.create_oval(x1-3, y1-3, x1+3, y1+3, fill=color, outline=color)
            
            if hasattr(self, 'loading_frame') and self.loading_frame.winfo_exists():
                self.parent.after(50, self._animate_loading)
        except Exception as e:
            print(f"❌ Animate loading error: {e}")

    def initialize_content(self, frame):
        try:
            if hasattr(self, 'loading_frame'):
                SafeExecutor.execute_silent(self.loading_frame.destroy)
            
            self.create_tab_header(frame)
            self.create_command_tabs(frame)
            self.initialized = True
            
            if not self._data_callback_registered:
                self.alcon_system.add_data_callback(self.on_data_update)
                self._data_callback_registered = True
                print(f"✅ Data callback registered for {self.tab_id}")
            
            self.update_button_states()
            self.start_graph_refresh()
            
        except Exception as e:
            print(f"❌ Initialize content error for {self.tab_id}: {e}")

    def open_quick_ip_settings(self):
        try:
            settings_window = tk.Toplevel(self.parent)
            settings_window.title(f"{self.tab_id} - Quick IP/Port Settings")
            settings_window.geometry("450x400")
            settings_window.configure(bg=UIConstants.WHITE)
            settings_window.resizable(False, False)
            
            settings_window.transient(self.parent)
            settings_window.grab_set()
            
            header = tk.Frame(settings_window, bg=UIConstants.SECONDARY_BLUE, height=50)
            header.pack(fill='x')
            header.pack_propagate(False)
            
            tk.Label(header, text=f"{self.tab_id} Quick Settings",
                    font=('Segoe UI', 12, 'bold'), 
                    bg=UIConstants.SECONDARY_BLUE, 
                    fg=UIConstants.WHITE).pack(expand=True)
            
            content = tk.Frame(settings_window, bg=UIConstants.WHITE)
            content.pack(fill='both', expand=True, padx=25, pady=25)
            
            current_frame = tk.LabelFrame(content, text="Current Settings", 
                                        font=('Segoe UI', 10, 'bold'),
                                        bg=UIConstants.WHITE, padx=10, pady=10)
            current_frame.pack(fill='x', pady=(0, 15))
            
            tk.Label(current_frame, text=f"IP: {self.tab_config.device_ip}",
                    font=('Consolas', 10, 'bold'), bg=UIConstants.WHITE).pack(anchor='w')
            tk.Label(current_frame, text=f"Port: {self.tab_config.device_port}",
                    font=('Consolas', 10, 'bold'), bg=UIConstants.WHITE).pack(anchor='w')
            
            ip_frame = tk.Frame(content, bg=UIConstants.WHITE)
            ip_frame.pack(fill='x', pady=(0, 10))
            
            tk.Label(ip_frame, text="New IP Address:", 
                    font=('Segoe UI', 10), bg=UIConstants.WHITE,
                    width=12, anchor='w').pack(side='left')
            
            current_ip = self.tab_config.device_ip
            ip_var = tk.StringVar(value=current_ip)
            
            ip_entry = tk.Entry(ip_frame, textvariable=ip_var, width=18,
                            font=('Consolas', 10), bg='#F5F5F5')
            ip_entry.pack(side='left', padx=5)
            
            port_frame = tk.Frame(content, bg=UIConstants.WHITE)
            port_frame.pack(fill='x', pady=(0, 20))
            
            tk.Label(port_frame, text="New Port:", 
                    font=('Segoe UI', 10), bg=UIConstants.WHITE,
                    width=12, anchor='w').pack(side='left')
            
            current_port = self.tab_config.device_port
            port_var = tk.StringVar(value=str(current_port))
            
            port_entry = tk.Entry(port_frame, textvariable=port_var, width=10,
                                font=('Consolas', 10), bg='#F5F5F5')
            port_entry.pack(side='left', padx=5)
            
            status_label = tk.Label(content, text="", font=('Segoe UI', 9),
                                bg=UIConstants.WHITE, fg='#666', height=2)
            status_label.pack(pady=5)
            
            def update_config_only():
                try:
                    new_ip = ip_var.get().strip()
                    new_port_str = port_var.get().strip()
                    
                    if not new_ip:
                        status_label.config(text="❌ IP address required", 
                                        fg=UIConstants.ERROR_RED)
                        return
                    
                    try:
                        socket.inet_aton(new_ip)
                    except socket.error:
                        status_label.config(text="❌ Invalid IP address format", 
                                        fg=UIConstants.ERROR_RED)
                        return
                    
                    if not new_port_str:
                        status_label.config(text="❌ Port number required", 
                                        fg=UIConstants.ERROR_RED)
                        return
                    
                    try:
                        new_port = int(new_port_str)
                        if not (1 <= new_port <= 65535):
                            status_label.config(text="❌ Port must be 1-65535", 
                                            fg=UIConstants.ERROR_RED)
                            return
                    except ValueError:
                        status_label.config(text="❌ Port must be a number", 
                                        fg=UIConstants.ERROR_RED)
                        return
                    
                    ip_success = config_manager.update_device_ip(self.tab_id, new_ip)
                    port_success = config_manager.update_device_port(self.tab_id, new_port)
                    
                    if ip_success and port_success:
                        self.tab_config.device_ip = new_ip
                        self.tab_config.device_port = new_port
                        
                        status_label.config(
                            text=f"✅ Config updated: {new_ip}:{new_port}\n" +
                                "Use 'Connect' button in Connections tab to connect",
                            fg=UIConstants.SUCCESS_GREEN
                        )
                        
                        print(f"✅ {self.tab_id}: Config updated to {new_ip}:{new_port}")
                        
                        if hasattr(self, '_update_tab_header_display'):
                            self._update_tab_header_display(new_ip, new_port)
                        
                        settings_window.after(3000, settings_window.destroy)
                    else:
                        status_label.config(text="❌ Failed to update config", 
                                        fg=UIConstants.ERROR_RED)
                        
                except Exception as e:
                    status_label.config(text=f"❌ Error: {str(e)[:40]}", 
                                    fg=UIConstants.ERROR_RED)
                    print(f"❌ Update config error: {e}")
            
            button_frame = tk.Frame(content, bg=UIConstants.WHITE)
            button_frame.pack(fill='x', pady=10)
            
            update_btn = tk.Button(button_frame, text="💾 Update Config", 
                        command=update_config_only,
                        bg=UIConstants.SUCCESS_GREEN, fg=UIConstants.WHITE,
                        font=('Segoe UI', 10, 'bold'),
                        padx=25, pady=8, cursor='hand2')
            update_btn.pack(side='left', padx=5)
            
            cancel_btn = tk.Button(button_frame, text="✖ Cancel", 
                        command=settings_window.destroy,
                        bg=UIConstants.ERROR_RED, fg=UIConstants.WHITE,
                        font=('Segoe UI', 10, 'bold'),
                        padx=25, pady=8, cursor='hand2')
            cancel_btn.pack(side='right', padx=5)
            
            info_frame = tk.Frame(content, bg='#E8F5E8', relief='solid', bd=1)
            info_frame.pack(fill='x', pady=(15, 0))
            
            tk.Label(info_frame, 
                    text="ℹ️ This only updates config.json\n" +
                        "Use 'Connect/Disconnect' buttons for actual connection",
                    font=('Segoe UI', 9), 
                    bg='#E8F5E8', 
                    fg='#2E7D32',
                    justify='left').pack(padx=10, pady=8)
            
            settings_window.update_idletasks()
            width = settings_window.winfo_width()
            height = settings_window.winfo_height()
            x = (settings_window.winfo_screenwidth() // 2) - (width // 2)
            y = (settings_window.winfo_screenheight() // 2) - (height // 2)
            settings_window.geometry(f'{width}x{height}+{x}+{y}')
            
            ip_entry.focus_set()
            ip_entry.select_range(0, tk.END)
            
        except Exception as e:
            print(f"❌ Open quick IP settings error: {e}")
            messagebox.showerror("Error", f"Cannot open settings: {str(e)}")

    def _update_tab_header_display(self, new_ip, new_port):
        try:
            title_text = f"{self.tab_id} - {new_ip}:{new_port}"
            
            for child in self.parent.winfo_children():
                if hasattr(child, 'winfo_children'):
                    for subchild in child.winfo_children():
                        if isinstance(subchild, tk.Frame):
                            for widget in subchild.winfo_children():
                                if isinstance(widget, tk.Label) and self.tab_id in widget.cget("text"):
                                    widget.config(text=title_text)
                                    return
            
        except Exception as e:
            print(f"❌ Update tab header error: {e}")

    def _open_combined_graph_for_current_tab(self):
        try:
            if not hasattr(self, 'command_notebook') or not self.command_notebook:
                messagebox.showwarning("Warning", "Please wait for tab initialization")
                return
                
            try:
                current_tab_index = self.command_notebook.index(self.command_notebook.select())
                current_command = self.command_notebook.tab(current_tab_index, "text")
            except:
                messagebox.showwarning("Warning", "Please select a command tab first")
                return
            
            if current_command not in self.mini_graphs:
                messagebox.showwarning("Warning", f"No graphs available for {current_command}")
                return
            
            if not self.mini_graphs[current_command]:
                messagebox.showwarning("Warning", f"Graphs not initialized for {current_command}")
                return
            
            command_capacitor_labels = {}
            for i in range(1, 9):
                ch_id = f"CH{i}"
                label_key = f"{current_command}_{ch_id}"
                command_capacitor_labels[ch_id] = self.capacitor_labels.get(
                    label_key, f"Capacitor {i}"
                )
            
            CombinedGraphPopup(
                self.parent,
                self.tab_id,
                current_command,
                self.mini_graphs[current_command],
                self.alcon_system,
                command_capacitor_labels
            )
            
            print(f"✅ {self.tab_id}/{current_command}: Combined graph opened")
            
        except Exception as e:
            print(f"❌ Open combined graph error: {e}")
            traceback.print_exc()
            messagebox.showerror("Error", f"Failed to open combined graph:\n{str(e)}")
    
    def create_tab_header(self, frame):
        try:
            header_frame = tk.Frame(frame, bg=UIConstants.LIGHT_BLUE, 
                                height=UIConstants.TAB_HEADER_HEIGHT, 
                                relief='flat', bd=0)
            header_frame.pack(fill='x', padx=5, pady=(5, 0))
            header_frame.pack_propagate(False)
            
            left_container = tk.Frame(header_frame, bg=UIConstants.LIGHT_BLUE)
            left_container.pack(side='left', padx=10, pady=5)
            
            title_frame = tk.Frame(left_container, bg=UIConstants.LIGHT_BLUE)
            title_frame.pack(side='left')
            
            title_text = f"{self.tab_id} - {self.tab_config.device_ip}:{self.tab_config.device_port}"
            tk.Label(title_frame, text=title_text,
                    font=UIConstants.HEADER_FONT, bg=UIConstants.LIGHT_BLUE, 
                    fg=UIConstants.PRIMARY_BLUE).pack(anchor='w')
            
            self.connection_status = tk.Label(title_frame, text="● Disconnected",
                                        font=('Segoe UI', 8), bg=UIConstants.LIGHT_BLUE, 
                                        fg=UIConstants.ERROR_RED)
            self.connection_status.pack(anchor='w')
            
            self.gain_label = tk.Label(title_frame, text=f"Gain: {self.current_gain_factor}",
                                    font=('Segoe UI', 7, 'bold'), bg=UIConstants.LIGHT_BLUE, 
                                    fg=UIConstants.PURPLE)
            self.gain_label.pack(anchor='w')
            
            self.perf_label = tk.Label(title_frame, text="FPS: 0.0",
                                    font=('Segoe UI', 7), bg=UIConstants.LIGHT_BLUE, 
                                    fg='#666')
            self.perf_label.pack(anchor='w')
            
            button_container = tk.Frame(header_frame, bg=UIConstants.LIGHT_BLUE)
            button_container.pack(side='right', padx=10, pady=5)
            
            buttons = [
                (UIConstants.ICON_START + " Start", self.start_all_monitoring, UIConstants.SUCCESS_GREEN),
                (UIConstants.ICON_STOP + " Stop", self.stop_all_monitoring, UIConstants.WARNING_ORANGE),
                (UIConstants.ICON_RESET + " Reset", self.reset_all_monitoring, UIConstants.SECONDARY_BLUE),
                (UIConstants.ICON_COMBINED + " Combined", self._open_combined_graph_for_current_tab, UIConstants.PURPLE),
                (UIConstants.ICON_SETTINGS + " Quick IP", self.open_quick_ip_settings, '#795548')
            ]
            
            for text, cmd, color in buttons:
                btn = tk.Button(button_container, text=text, command=cmd,
                                bg=color, fg=UIConstants.WHITE, font=('Segoe UI', 8, 'bold'),
                                relief='flat', padx=8, pady=4, cursor='hand2',
                                activebackground=color, activeforeground=UIConstants.WHITE,
                                state='disabled')
                btn.pack(side='left', padx=2)
                self.tab_header_buttons[text] = btn
                
                btn.bind('<Enter>', lambda e, b=btn, c=color: 
                        b.config(bg=self._darken_color(c)) if b['state'] == 'normal' else None)
                btn.bind('<Leave>', lambda e, b=btn, c=color: 
                        b.config(bg=c) if b['state'] == 'normal' else None)
            
            print(f"✅ {self.tab_id}: Tab header created with all working buttons")
            
        except Exception as e:
            print(f"❌ Create tab header error: {e}")
            traceback.print_exc()

    def start_all_monitoring(self):
        try:
            if not self.alcon_system.is_connected:
                messagebox.showwarning("Not Connected", 
                    f"{self.tab_id}: Device is not connected.\n\n"
                    f"IP: {self.tab_config.device_ip}\n"
                    f"Port: {self.tab_config.device_port}\n\n"
                    "Please connect the device first from the 'Connections' tab.")
                return
            
            if self.alcon_system.is_running:
                messagebox.showinfo("Already Running", 
                    f"{self.tab_id} is already monitoring.")
                return
            
            success = self.alcon_system.start_monitoring()
            
            if success:
                self.update_button_states()
                print(f"✅ {self.tab_id}: Monitoring started successfully")
                self.parent.after(500, self._auto_query_gain)  # ✅ FASTER: Reduced delay
            else:
                messagebox.showerror("Error", 
                    f"Failed to start monitoring for {self.tab_id}.\n"
                    "Check device connection and try again.")
            
        except Exception as e:
            print(f"❌ Start monitoring error: {e}")
            messagebox.showerror("Error", f"Failed to start monitoring: {str(e)}")

    def _auto_query_gain(self):
        try:
            if self.alcon_system.is_connected and self.alcon_system.is_running:
                success, response = self.alcon_system.query_gain()
                if success and response and "GaiN:" in response:
                    try:
                        gain_str = response.split(":")[1]
                        self.current_gain_factor = int(gain_str)
                        self.alcon_system.update_gain_factor(self.current_gain_factor)
                        self._safe_update_gain_display()
                    except:
                        pass
        except Exception as e:
            print(f"❌ Auto query gain error: {e}")

    def _safe_update_gain_display(self):
        try:
            if hasattr(self, 'gain_label') and self.gain_label.winfo_exists():
                self.gain_label.config(text=f"Gain: {self.current_gain_factor}")
            
            for command in self.command_panels:
                if self.command_panels[command]['initialized']:
                    if command in self.live_value_widgets:
                        widgets = self.live_value_widgets[command]
                        if 'current_gain_label' in widgets:
                            label = widgets['current_gain_label']
                            if label.winfo_exists():
                                label.config(text=f"{self.current_gain_factor}")
                    
                    if command in self.mini_graphs:
                        for ch_id, mini_graph in self.mini_graphs[command].items():
                            mini_graph.update_gain_factor(self.current_gain_factor)
        except Exception as e:
            print(f"❌ Update gain display error: {e}")

    def stop_all_monitoring(self):
        try:
            if self.alcon_system.is_running:
                self.alcon_system.stop_monitoring()
                self.update_button_states()
                print(f"⏸️ {self.tab_id}: Stopped monitoring")
        except Exception as e:
            print(f"❌ Stop monitoring error: {e}")

    def reset_all_monitoring(self):
        try:
            self.alcon_system.clear_data()
            
            for command in self.command_panels:
                if self.command_panels[command]['initialized'] and command in self.mini_graphs:
                    for ch_id, mini_graph in self.mini_graphs[command].items():
                        for metric in ['voltage', 'temperature', 'lc', 'spark']:
                            mini_graph.data_buffers[metric]['x'].clear()
                            mini_graph.data_buffers[metric]['y'].clear()
                        
                        mini_graph.crossing_points.clear()
                        for marker in mini_graph.spark_crossing_markers:
                            if hasattr(marker, 'remove'):
                                marker.remove()
                        mini_graph.spark_crossing_markers.clear()
            
            messagebox.showinfo("Reset", f"Reset all data for {self.tab_id}")
        except Exception as e:
            print(f"❌ Reset error: {e}")

    def show_all_stats(self):
        try:
            latest_values = self.alcon_system.get_latest_values()
            metrics = self.alcon_system.performance_metrics
            
            stats_window = tk.Toplevel(self.parent)
            stats_window.title(f"{self.tab_id} Statistics")
            stats_window.geometry("700x500")
            stats_window.configure(bg=UIConstants.WHITE)
            
            header = tk.Frame(stats_window, bg=UIConstants.SECONDARY_BLUE, height=60)
            header.pack(fill='x')
            header.pack_propagate(False)
            
            tk.Label(header, text=f"{self.tab_id} Performance Statistics",
                    font=('Segoe UI', 14, 'bold'), 
                    bg=UIConstants.SECONDARY_BLUE, 
                    fg=UIConstants.WHITE).pack(expand=True)
            
            content = tk.Frame(stats_window, bg=UIConstants.WHITE)
            content.pack(fill='both', expand=True, padx=20, pady=20)
            
            perf_frame = ttk.LabelFrame(content, text="Performance Metrics", padding=10)
            perf_frame.pack(fill='x', pady=(0, 10))
            
            perf_text = f"""
    FPS: {metrics.fps:.2f}
    Queue Size: {metrics.queue_size}
    Dropped Frames: {metrics.dropped_frames}
    DB Queue: {metrics.db_queue_size}
    Iterations: {self.alcon_system.iteration_count}
    Connected: {'Yes' if self.alcon_system.is_connected else 'No'}
    Monitoring: {'Yes' if self.alcon_system.is_running else 'No'}
    Gain Factor: {self.current_gain_factor}
    Threshold Alerts: {'Active' if self.alcon_system.has_threshold_violations() else 'None'}
    LC Cal Value: {self.app_config.system_settings.lc_cal_value:.4f}
    """
            tk.Label(perf_frame, text=perf_text, font=('Consolas', 9),
                    justify='left', bg=UIConstants.WHITE).pack(anchor='w')
            
            ttk.Button(stats_window, text="Close", 
                    command=stats_window.destroy).pack(pady=10)
        except Exception as e:
            print(f"❌ Show stats error: {e}")

    def export_all_data(self):
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".json",
                filetypes=[("JSON files", "*.json"), ("CSV files", "*.csv"), 
                        ("All files", "*.*")],
                title=f"Export {self.tab_id} Data"
            )
            if filename:
                self.alcon_system.export_data(filename)
                messagebox.showinfo("Export", f"Data exported to {filename}")
        except Exception as e:
            print(f"❌ Export error: {e}")

    def _darken_color(self, color: str) -> str:
        color_map = {
            UIConstants.SUCCESS_GREEN: '#45a049',
            UIConstants.WARNING_ORANGE: '#e68900',
            UIConstants.SECONDARY_BLUE: UIConstants.PRIMARY_BLUE,
            UIConstants.PURPLE: '#7B1FA2',
            '#607D8B': '#455A64',
            '#795548': '#5D4037'
        }
        return color_map.get(color, color)

    def create_command_tabs(self, frame):
        try:
            self.command_notebook = ttk.Notebook(frame)
            self.command_notebook.pack(fill='both', expand=True, padx=8, pady=6)
            self.command_notebook.bind("<<NotebookTabChanged>>", self.on_command_change)
            
            for i in range(1, 13):
                cmd = f"CH{i}"
                cmd_frame = tk.Frame(self.command_notebook, bg=UIConstants.WHITE)
                self.command_notebook.add(cmd_frame, text=cmd)
                self.command_panels[cmd] = {
                    'frame': cmd_frame,
                    'initialized': False,
                    'graphs': {}
                }
                self.mini_graphs[cmd] = {}
                self.live_value_widgets[cmd] = {}
                self.live_value_labels[cmd] = {}
                
        except Exception as e:
            print(f"❌ Create command tabs error: {e}")

    def on_command_change(self, event):
        try:
            selected_tab = event.widget.select()
            tab_text = event.widget.tab(selected_tab, "text")
            
            if tab_text in self.command_panels and not self.command_panels[tab_text]['initialized']:
                self.initialize_command(tab_text)
        except Exception as e:
            print(f"❌ Command tab change error: {e}")

    def initialize_command(self, command):
        try:
            frame = self.command_panels[command]['frame']
            
            loading = tk.Frame(frame, bg=UIConstants.WHITE)
            loading.pack(fill='both', expand=True)
            
            tk.Label(loading, text=f"Initializing {command}...",
                    font=UIConstants.NORMAL_FONT, bg=UIConstants.WHITE).pack(pady=20)
            
            def finish_loading():
                try:
                    loading.destroy()
                    self.create_command_content(frame, command)
                    self.command_panels[command]['initialized'] = True
                    print(f"✅ {self.tab_id}/{command}: Tab initialized")
                except Exception as e:
                    print(f"❌ Finish loading error for {command}: {e}")
            
            frame.after(200, finish_loading)  # ✅ FASTER: Reduced delay
        except Exception as e:
            print(f"❌ Initialize command error: {e}")

    def create_command_content(self, frame, command):
        try:
            main_container = tk.Frame(frame, bg=UIConstants.WHITE)
            main_container.pack(fill='both', expand=True, padx=5, pady=5)
            main_container.grid_rowconfigure(0, weight=1)
            main_container.grid_columnconfigure(0, weight=4)
            main_container.grid_columnconfigure(1, weight=1)
            
            graph_section = ttk.LabelFrame(main_container, text=f"{command} Capacitor Graphs", padding=8)
            graph_section.grid(row=0, column=0, sticky='nsew', padx=(0, 5))
            self.create_graph_grid(graph_section, command)
            
            control_section = ttk.LabelFrame(main_container, text=f"{command} Controls", padding=8)
            control_section.grid(row=0, column=1, sticky='nsew')
            self.create_control_panel(control_section, command)
        except Exception as e:
            print(f"❌ Create command content error: {e}")

    def create_graph_grid(self, parent, command):
        try:
            for i in range(2):
                parent.grid_rowconfigure(i, weight=1)
            for i in range(4):
                parent.grid_columnconfigure(i, weight=1)
            
            for i in range(8):
                row = i // 4
                col = i % 4
                ch_id = f"CH{i+1}"
                
                label_key = f"{command}_{ch_id}"
                capacitor_label = self.capacitor_labels.get(label_key, f"Capacitor {i+1}")
                
                if i >= len(self.tab_config.graph_indices):
                    actual_graph_num = i + 2
                else:
                    actual_graph_num = self.tab_config.graph_indices[i]
                
                graph_name = f"Graph{actual_graph_num}"
                
                container = tk.Frame(parent, relief='solid', bd=1, bg=UIConstants.WHITE)
                container.grid(row=row, column=col, padx=2, pady=2, sticky='nsew')
                
                mini_graph_instance = MiniGraph(
                    container, ch_id, self.app_config.system_settings, capacitor_label
                )
                mini_graph_instance.pack(fill='both', expand=True)
                mini_graph_instance.update_gain_factor(self.current_gain_factor)
                
                mini_graph_instance.bind_click(
                    lambda e, cmd=command, gname=graph_name, mg=mini_graph_instance: 
                    self._open_graph_popup(cmd, gname, mg)
                )
                
                mini_graph_instance.set_thresholds(self.tab_config.lc_max_limit)
                
                self.mini_graphs[command][ch_id] = mini_graph_instance
                self.command_panels[command]['graphs'][ch_id] = mini_graph_instance
                
        except Exception as e:
            print(f"❌ Create graph grid error: {e}")
            traceback.print_exc()
    
    def _open_graph_popup(self, command: str, graph_name: str, mini_graph: 'MiniGraph'):
        try:
            ch_id = mini_graph.ch_id
            capacitor_label = mini_graph.capacitor_label
            
            GraphPopupModal(
                self.parent,
                self.tab_id,
                command,
                graph_name,
                mini_graph,
                self.alcon_system,
                capacitor_label
            )
        except Exception as e:
            print(f"❌ Open graph popup error: {e}")
            traceback.print_exc()

    def create_control_panel(self, parent, command):
        try:
            gain_frame = ttk.LabelFrame(parent, text="GaiN Commands", padding=4)
            gain_frame.pack(fill="x", pady=(4, 4))

            gain_var = tk.StringVar(value="SET GaiN:1")

            radio_frame = tk.Frame(gain_frame, bg=UIConstants.WHITE)
            radio_frame.pack(fill='x', padx=2, pady=2)

            gain_values = [("GaiN:1", "SET GaiN:1"), ("GaiN:10", "SET GaiN:10"), ("GaiN:100", "SET GaiN:100")]
            for text, value in gain_values:
                ttk.Radiobutton(
                    radio_frame,
                    text=text,
                    variable=gain_var,
                    value=value,
                    style="Small.TRadiobutton"
                ).pack(side='left', padx=(0, 6))

            def send_gain_command():
                selected_gain = gain_var.get()
                self._send_gain_command(selected_gain, command)

            send_btn = tk.Button(
                radio_frame,
                text="Send",
                command=send_gain_command,
                bg=UIConstants.SECONDARY_BLUE,
                fg=UIConstants.WHITE,
                font=('Segoe UI', 8, 'bold'),
                padx=6,
                pady=1,
                cursor='hand2'
            )
            send_btn.pack(side='left')

            cmd_display_frame = tk.Frame(gain_frame, bg='#F5F5F5', relief='sunken', bd=1)
            cmd_display_frame.pack(fill='x', padx=3, pady=(2, 3))

            tk.Label(
                cmd_display_frame,
                text="Last Sent:",
                font=('Segoe UI', 8, 'bold'),
                bg='#F5F5F5',
                fg='#666'
            ).pack(side='left', padx=4)

            last_command_label = tk.Label(
                cmd_display_frame,
                text="None",
                font=('Consolas', 8),
                bg='#F5F5F5',
                fg='#666',
                anchor='w'
            )
            last_command_label.pack(side='left', fill='x', expand=True)

            gain_status_frame = tk.Frame(gain_frame, bg='#F5F5F5', relief='sunken', bd=1)
            gain_status_frame.pack(fill='x', padx=3, pady=(0, 3))

            tk.Label(
                gain_status_frame,
                text="Current Gain:",
                font=('Segoe UI', 8, 'bold'),
                bg='#F5F5F5',
                fg='#666'
            ).pack(side='left', padx=4)

            current_gain_label = tk.Label(
                gain_status_frame,
                text=f"{self.current_gain_factor}",
                font=('Consolas', 8, 'bold'),
                bg='#F5F5F5',
                fg=UIConstants.SUCCESS_GREEN,
                anchor='w'
            )
            current_gain_label.pack(side='left', fill='x', expand=True)

            self.live_value_widgets[command]['gain_var'] = gain_var
            self.live_value_widgets[command]['last_command_label'] = last_command_label
            self.live_value_widgets[command]['current_gain_label'] = current_gain_label

            values_frame = ttk.LabelFrame(parent, text="Live Channel Values", padding=6)
            values_frame.pack(fill="x", pady=(5, 8))

            env_frame = tk.Frame(values_frame, bg=UIConstants.WHITE)
            env_frame.pack(fill='x', padx=3, pady=2)

            def make_env_box(parent, label, bg, fg, unit, val):
                frame = tk.Frame(parent, bg=bg, height=38, relief='flat', bd=1)
                frame.pack(side='left', expand=True, fill='x', padx=2)
                frame.pack_propagate(False)

                tk.Label(
                    frame,
                    text=label,
                    font=('Segoe UI', 9, 'bold'),
                    bg=bg,
                    fg=fg,
                    anchor='w'
                ).pack(side='left', padx=8, pady=2)

                value_lbl = tk.Label(
                    frame,
                    text=f"{val}{unit}",
                    font=('Consolas', 12, 'bold'),
                    bg=bg,
                    fg=fg,
                    anchor='center'
                )
                value_lbl.pack(side='right', padx=8, pady=2)

                return value_lbl

            voltage_label = make_env_box(
                env_frame, "VOLT", "#E3F2FD", UIConstants.PRIMARY_BLUE, "V", "0.000"
            )
            temp_label = make_env_box(
                env_frame, "TEMP", "#FFEBEE", "#C62828", "°C", "0.0"
            )

            self.live_value_widgets[command]['voltage_label'] = voltage_label
            self.live_value_widgets[command]['temp_label'] = temp_label

            lc_values_frame = ttk.LabelFrame(parent, text="Live Capacitor Values", padding=4)
            lc_values_frame.pack(fill="x", pady=(0, 5))

            left_col = tk.Frame(lc_values_frame, bg=UIConstants.WHITE)
            right_col = tk.Frame(lc_values_frame, bg=UIConstants.WHITE)

            left_col.pack(side="left", fill="both", expand=True, padx=(0, 2))
            right_col.pack(side="right", fill="both", expand=True, padx=(2, 0))

            for i in range(8):
                ch_id = f"CH{i+1}"
                
                label_key = f"{command}_{ch_id}"
                capacitor_name = self.capacitor_labels.get(label_key, f"Capacitor {i+1}")
                short_name = capacitor_name[:15] + "..." if len(capacitor_name) > 15 else capacitor_name
                
                parent_col = left_col if i < 4 else right_col

                ch_frame = tk.Frame(
                    parent_col,
                    bg=UIConstants.WHITE,
                    height=42,
                    relief='solid',
                    bd=1
                )
                ch_frame.pack(fill='x', pady=1, padx=2)
                ch_frame.pack_propagate(False)

                tk.Label(
                    ch_frame,
                    text=short_name,
                    font=('Segoe UI', 8),
                    bg=UIConstants.WHITE,
                    fg=UIConstants.PRIMARY_BLUE,
                    anchor='w',
                    width=15
                ).pack(side='left', padx=4, fill='x', expand=True)

                lc_label = tk.Label(
                    ch_frame,
                    text="0.000",
                    font=('Consolas', 10, 'bold'),
                    bg='#F1F8E9',
                    fg='#2E7D32',
                    width=8,
                    relief='sunken',
                    bd=1,
                    anchor='e'
                )
                lc_label.pack(side='left', padx=2)

                hex_label = tk.Label(
                    ch_frame,
                    text="0x0000",
                    font=('Consolas', 8),
                    bg='#FFF3E0',
                    fg='#E65100',
                    width=8,
                    relief='sunken',
                    bd=1,
                    anchor='center'
                )
                hex_label.pack(side='right', padx=4)

                self.live_value_labels[command][ch_id] = {
                    'lc_label': lc_label,
                    'hex_label': hex_label,
                    'capacitor_name': capacitor_name,
                    'last_value': 0.0
                }

            print(f"✅ {self.tab_id}/{command}: Control panel created with labels from JSON")

        except Exception as e:
            print(f"❌ Create control panel error: {e}")
            traceback.print_exc()

    def _send_gain_command(self, gain_command: str, command: str):
        try:
            if command not in self.live_value_widgets:
                return
                
            widgets = self.live_value_widgets[command]
            if 'last_command_label' not in widgets or 'current_gain_label' not in widgets:
                return
                
            last_cmd_label = widgets['last_command_label']
            curr_gain_label = widgets['current_gain_label']
            
            if not last_cmd_label.winfo_exists():
                return
                
            last_cmd_label.config(text=f"{gain_command} → Sending...", fg=UIConstants.WARNING_ORANGE)
            
            def send_command_thread():
                try:
                    success, response = self.alcon_system.send_gain_command(gain_command)
                    
                    if success:
                        if "SET GaiN:" in gain_command:
                            try:
                                gain_str = gain_command.split(":")[1]
                                self.current_gain_factor = int(gain_str)
                                self.alcon_system.update_gain_factor(self.current_gain_factor)
                                
                                success_text = f"{gain_command} → Success"
                                
                                def update_gui():
                                    try:
                                        if last_cmd_label.winfo_exists():
                                            last_cmd_label.config(text=success_text, fg=UIConstants.SUCCESS_GREEN)
                                        if curr_gain_label.winfo_exists():
                                            curr_gain_label.config(text=f"{self.current_gain_factor}", fg=UIConstants.SUCCESS_GREEN)
                                        self._safe_update_gain_display()
                                    except:
                                        pass
                                
                                self.parent.after(0, update_gui)
                                
                            except (ValueError, IndexError):
                                self.parent.after(0, lambda: last_cmd_label.config(
                                    text=f"{gain_command} → Sent",
                                    fg=UIConstants.SUCCESS_GREEN
                                ) if last_cmd_label.winfo_exists() else None)
                    else:
                        self.parent.after(0, lambda: last_cmd_label.config(
                            text=f"{gain_command} → Error: {response}",
                            fg=UIConstants.ERROR_RED
                        ) if last_cmd_label.winfo_exists() else None)
                        
                except Exception as e:
                    self.parent.after(0, lambda: last_cmd_label.config(
                        text=f"{gain_command} → Error: {str(e)[:30]}",
                        fg=UIConstants.ERROR_RED
                    ) if last_cmd_label.winfo_exists() else None)
            
            threading.Thread(target=send_command_thread, daemon=True).start()
            
        except Exception as e:
            print(f"❌ Send GaiN command error: {e}")

    def on_data_update(self, formatted_data, iteration, response_time):
        try:
            current_time = time.time()
            
            if current_time - self._last_data_update < 0.3:  # ✅ FASTER: 3 Hz updates
                return
            
            self._last_data_update = current_time
            
            if not self._is_tab_visible():
                return
            
            if "Graph1" in formatted_data:
                self._safe_update_main_live_values(formatted_data["Graph1"])
            
            try:
                current_tab_index = self.command_notebook.index(self.command_notebook.select())
                current_command = self.command_notebook.tab(current_tab_index, "text")
            except:
                return
            
            if current_command not in self.command_panels:
                return
            
            if not self.command_panels[current_command]['initialized']:
                return
            
            command_index = list(self.command_panels.keys()).index(current_command)
            
            for i in range(8):
                ch_id = f"CH{i+1}"
                graph_number = (command_index * 8) + i + 1
                graph_name = f"Graph{graph_number}"
                
                if graph_name not in formatted_data:
                    continue
                
                data = formatted_data[graph_name]
                
                graph_violations = self.alcon_system.get_graph_violations(graph_name)
                lc_violation = graph_violations.get('LC', False)
                spark_violation = graph_violations.get('SPARK', False)
                
                if current_command in self.mini_graphs and ch_id in self.mini_graphs[current_command]:
                    self.mini_graphs[current_command][ch_id].update_all_metrics(
                        data, lc_violation, spark_violation
                    )
                
                self._safe_update_channel_display(
                    current_command, ch_id, data, lc_violation, spark_violation
                )
            
        except Exception as e:
            print(f"❌ Data update error: {e}")
            
    def _safe_update_main_live_values(self, data: GraphData):
        try:
            for command in self.command_panels:
                if not self.command_panels[command]['initialized']:
                    continue
                    
                if command not in self.live_value_widgets:
                    continue
                
                widgets = self.live_value_widgets[command]
                
                if data.voltage is not None and 'voltage_label' in widgets:
                    voltage_label = widgets['voltage_label']
                    if voltage_label.winfo_exists():
                        voltage_text = f"{data.voltage:.3f}V"
                        voltage_color = UIConstants.PRIMARY_BLUE
                        
                        if hasattr(self.tab_config, 'voltage_high_warning'):
                            if data.voltage > self.tab_config.voltage_high_warning:
                                voltage_color = UIConstants.ERROR_RED
                            elif data.voltage < self.tab_config.voltage_low_warning:
                                voltage_color = UIConstants.WARNING_ORANGE
                        
                        voltage_label.config(text=voltage_text, fg=voltage_color)
                
                if data.temperature is not None and 'temp_label' in widgets:
                    temp_label = widgets['temp_label']
                    if temp_label.winfo_exists():
                        temp_text = f"{data.temperature:.1f}°C"
                        temp_color = '#C62828'
                        
                        if hasattr(self.tab_config, 'temp_high_warning'):
                            if data.temperature > self.tab_config.temp_high_warning:
                                temp_color = UIConstants.ERROR_RED
                            elif data.temperature < self.tab_config.temp_low_warning:
                                temp_color = UIConstants.SECONDARY_BLUE
                        
                        temp_label.config(text=temp_text, fg=temp_color)
                                
        except Exception as e:
            print(f"❌ {self.tab_id}: Update main live values error: {e}")
            
    def _safe_update_channel_display(self, command: str, ch_id: str, data: GraphData, 
                                lc_violation: bool, spark_violation: bool):
        try:
            if command in self.command_panels and self.command_panels[command]['initialized']:
                if command in self.mini_graphs and ch_id in self.mini_graphs[command]:
                    mini_graph = self.mini_graphs[command][ch_id]
                    mini_graph.update_all_metrics(data, lc_violation, spark_violation)
                
                if command in self.live_value_labels and ch_id in self.live_value_labels[command]:
                    widgets = self.live_value_labels[command][ch_id]
                    
                    if data.lc_value is not None:
                        lc_color = '#2E7D32'
                        bg_color = '#F1F8E9'
                        
                        if lc_violation:
                            lc_color = UIConstants.ERROR_RED
                            bg_color = '#FFEBEE'
                        elif data.lc_value > (self.tab_config.lc_max_limit * 0.75):
                            lc_color = UIConstants.WARNING_ORANGE
                            bg_color = '#FFF3E0'
                        
                        lc_label = widgets['lc_label']
                        if lc_label.winfo_exists():
                            lc_label.config(
                                text=f"{data.lc_value:.3f}", 
                                fg=lc_color,
                                bg=bg_color
                            )
                        
                        if 'hex_label' in widgets and data.lc_raw_hex:
                            hex_label = widgets['hex_label']
                            if hex_label.winfo_exists():
                                hex_display = f"0x{data.lc_raw_hex}"
                                hex_label.config(
                                    text=hex_display,
                                    fg='#E65100',
                                    bg='#FFF3E0'
                                )
                        
                        widgets['last_value'] = data.lc_value
                                
        except Exception as e:
            print(f"❌ Channel display update error for {ch_id}: {e}")

    def update_button_states(self):
        try:
            is_running = self.alcon_system.is_running
            is_connected = self.alcon_system.is_connected
            
            if hasattr(self, 'connection_status') and self.connection_status.winfo_exists():
                if is_running:
                    self.connection_status.config(text="● Monitoring", fg=UIConstants.SUCCESS_GREEN)
                elif is_connected:
                    self.connection_status.config(text="● Connected", fg=UIConstants.SECONDARY_BLUE)
                else:
                    self.connection_status.config(text="● Disconnected", fg=UIConstants.ERROR_RED)
            
            for text, btn in self.tab_header_buttons.items():
                if not btn.winfo_exists():
                    continue
                
                if "Start" in text:
                    btn.config(state='normal' if is_connected and not is_running else 'disabled')
                
                elif "Stop" in text:
                    btn.config(state='normal' if is_running else 'disabled')
                
                elif "Reset" in text:
                    btn.config(state='normal')
                
                elif "Combined" in text:
                    has_graphs = False
                    try:
                        if hasattr(self, 'command_notebook') and self.command_notebook:
                            current_tab_index = self.command_notebook.index(self.command_notebook.select())
                            current_command = self.command_notebook.tab(current_tab_index, "text")
                            has_graphs = current_command in self.mini_graphs and bool(self.mini_graphs[current_command])
                    except:
                        pass
                    btn.config(state='normal' if has_graphs else 'disabled')
                
                elif "Quick IP" in text or "Settings" in text:
                    btn.config(state='normal')
                
                else:
                    btn.config(state='normal')
            
            print(f"🔄 {self.tab_id}: Buttons updated - Running:{is_running}, Connected:{is_connected}")
                    
        except Exception as e:
            print(f"❌ Button state update error: {e}")
            traceback.print_exc()

    def start_graph_refresh(self):
        try:
            self._running = True
            self._last_graph_refresh = 0
            self.refresh_all_graphs()
        except Exception as e:
            print(f"❌ Start graph refresh error: {e}")

    def refresh_all_graphs(self):
        try:
            if not self.initialized or not self._running:
                return
            
            if not self._is_tab_visible():
                self.graph_refresh_timer = self.parent.after(3000, self.refresh_all_graphs)  # ✅ FASTER: 3s check
                return
            
            current_time = time.time()
            
            if current_time - self._last_graph_refresh < 2.0:  # ✅ FASTER: 0.5 Hz updates
                self.graph_refresh_timer = self.parent.after(2000, self.refresh_all_graphs)
                return
            
            self._last_graph_refresh = current_time
            
            try:
                current_tab_index = self.command_notebook.index(self.command_notebook.select())
                current_tab_id = self.command_notebook.tab(current_tab_index, "text")
            except:
                self.graph_refresh_timer = self.parent.after(2000, self.refresh_all_graphs)
                return
            
            if current_tab_id in self.mini_graphs:
                for ch_id, mini_graph in self.mini_graphs[current_tab_id].items():
                    mini_graph.draw()
            
            if self.initialized and self._running:
                self.graph_refresh_timer = self.parent.after(2000, self.refresh_all_graphs)
                
        except Exception as e:
            print(f"❌ Refresh error: {e}")
            if self.initialized and self._running:
                self.graph_refresh_timer = self.parent.after(2000, self.refresh_all_graphs)
                
    def _is_tab_visible(self) -> bool:
        """Check if this tab panel is currently visible in the sub-notebook"""
        try:
            # First check if we have access to tab_manager
            if not hasattr(self.parent, 'tab_manager'):
                return True  # If no manager, assume visible
            
            tab_manager = self.parent.tab_manager
            
            # Check if sub_notebook exists
            if not hasattr(tab_manager, 'sub_notebook') or not tab_manager.sub_notebook:
                return True
            
            sub_notebook = tab_manager.sub_notebook
            
            # Check if this tab_id is currently selected in sub_notebook
            try:
                current_tab = sub_notebook.select()
                if not current_tab:
                    return False
                
                tab_widget = sub_notebook.nametowidget(current_tab)
                current_tab_index = sub_notebook.index(current_tab)
                tab_text = sub_notebook.tab(current_tab_index, "text")
                
                return tab_text == self.tab_id
                
            except Exception as e:
                print(f"⚠️ Tab visibility check error: {e}")
                return True
                
        except Exception as e:
            print(f"❌ _is_tab_visible error: {e}")
            return True
        
    def cleanup(self):
        try:
            self._running = False
            
            if self.graph_refresh_timer:
                self.parent.after_cancel(self.graph_refresh_timer)
                self.graph_refresh_timer = None
            
            for command in self.mini_graphs:
                for ch_id, mini_graph in self.mini_graphs[command].items():
                    try:
                        mini_graph.cleanup()
                    except:
                        pass
            
            print(f"✅ {self.tab_id}: Cleanup completed")
            
        except Exception as e:
            print(f"❌ Cleanup error: {e}")

