
"""
debug.py 
"""
# Existing imports
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import platform
from datetime import datetime, timedelta  # <-- Add timedelta if not already there
import time
import threading
from queue import Queue, Empty
import socket
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np
from typing import Dict, Any, Optional, Callable, List, Tuple
from collections import deque

from connection import (   
    CommandManager,   
)
# Import config manager
from login.config_manager import config_manager

# Import database components  <-- ADD THESE LINES
from Database.core.connection import connection_pool
from Database.core.queries import db_queries
from components.constants import UIConstants

class DebugTab:
    """Debug tab for sending commands to selected device"""
    def __init__(self, parent, tab_manager):
        self.parent = parent
        self.tab_manager = tab_manager
        self.output_text = None
        self.command_var = None
        self.device_var = None
        self.ip_var = tk.StringVar()
        self.port_var = tk.StringVar(value="1")
        self.custom_ip_var = tk.StringVar()
        self.custom_port_var = tk.StringVar(value="1")
        
        # Gain factor display
        self.current_gain_var = tk.StringVar(value="Unknown")
        
        self.ip_label = None
        self.port_label = None

    def create_tab(self, notebook):
        debug_frame = ttk.Frame(notebook)
        notebook.add(debug_frame, text='🔧 Debug')
        
        # Selector Frame
        selector_frame = tk.Frame(debug_frame, bg=UIConstants.LIGHT_BLUE, height=120)
        selector_frame.pack(fill='x', padx=10, pady=10)
        selector_frame.pack_propagate(False)
        
        # Pre-configured Devices
        preconfig_frame = ttk.LabelFrame(selector_frame, text="Pre-configured Devices", padding=10)
        preconfig_frame.pack(side='left', fill='both', expand=True, padx=5)
        
        tk.Label(preconfig_frame, text="Target Device:", 
                font=UIConstants.HEADER_FONT, bg=UIConstants.WHITE).pack(side='left', padx=5)
        
        self.device_var = tk.StringVar(value="CCU1")
        device_menu = ttk.Combobox(
            preconfig_frame,
            textvariable=self.device_var,
            values=["CCU1", "CCU2", "CCU3", "CCU4"],
            state="readonly",
            width=10,
            font=UIConstants.NORMAL_FONT
        )
        device_menu.pack(side='left', padx=5)
        
        device_menu.bind('<<ComboboxSelected>>', self._update_ip_from_device)
        self._update_ip_from_device()
        
        ip_frame = tk.Frame(preconfig_frame, bg=UIConstants.WHITE)
        ip_frame.pack(side='left', padx=10)
        
        tk.Label(ip_frame, text="IP:", font=UIConstants.NORMAL_FONT, bg=UIConstants.WHITE).pack(side='left')
        self.ip_label = tk.Label(ip_frame, text="", font=UIConstants.MONOSPACE_FONT, 
                               bg=UIConstants.WHITE, fg=UIConstants.SECONDARY_BLUE, width=15)
        self.ip_label.pack(side='left', padx=5)
        
        tk.Label(ip_frame, text="Port:", font=UIConstants.NORMAL_FONT, bg=UIConstants.WHITE).pack(side='left')
        self.port_label = tk.Label(ip_frame, text="", font=UIConstants.MONOSPACE_FONT,
                                 bg=UIConstants.WHITE, fg=UIConstants.SECONDARY_BLUE, width=5)
        self.port_label.pack(side='left', padx=5)
        
        # Custom Device
        custom_frame = ttk.LabelFrame(selector_frame, text="Custom Device", padding=10)
        custom_frame.pack(side='right', fill='both', expand=True, padx=5)
        
        tk.Label(custom_frame, text="IP Address:", 
                font=UIConstants.NORMAL_FONT, bg=UIConstants.WHITE).pack(side='left', padx=5)
        
        custom_ip_entry = ttk.Entry(
            custom_frame,
            textvariable=self.custom_ip_var,
            width=15,
            font=UIConstants.MONOSPACE_FONT
        )
        custom_ip_entry.pack(side='left', padx=5)
        custom_ip_entry.insert(0, "10.7.0.37")
        
        tk.Label(custom_frame, text="Port:", 
                font=UIConstants.NORMAL_FONT, bg=UIConstants.WHITE).pack(side='left', padx=5)
        
        custom_port_entry = ttk.Entry(
            custom_frame,
            textvariable=self.custom_port_var,
            width=6,
            font=UIConstants.MONOSPACE_FONT
        )
        custom_port_entry.pack(side='left', padx=5)
        
        # Command Frame
        command_frame = tk.Frame(debug_frame, bg=UIConstants.WHITE)
        command_frame.pack(fill='x', padx=10, pady=10)
        
        tk.Label(command_frame, text="Command:", 
                font=UIConstants.HEADER_FONT, bg=UIConstants.WHITE).pack(side='left', padx=5)
        
        self.command_var = tk.StringVar()
        command_entry = ttk.Entry(
            command_frame,
            textvariable=self.command_var,
            width=40,
            font=UIConstants.MONOSPACE_FONT
        )
        command_entry.pack(side='left', padx=5)
        
        btn_frame = tk.Frame(command_frame, bg=UIConstants.WHITE)
        btn_frame.pack(side='right', padx=5)
        
        ttk.Button(
            btn_frame,
            text="Send to Device",
            command=self._send_to_device
        ).pack(side='left', padx=2)
        
        ttk.Button(
            btn_frame,
            text="Send to Custom IP",
            command=self._send_to_custom
        ).pack(side='left', padx=2)
        
        # Built-in Commands
        builtin_frame = ttk.LabelFrame(debug_frame, text="Built-in Commands", padding=10)
        builtin_frame.pack(fill='x', padx=10, pady=10)
        
        builtin_commands = ["*IDN?", "REaD DaTa", "REaD VO", "REaD TemP", "REaD locals", "SET GaiN:?"]
        
        for cmd in builtin_commands:
            btn = ttk.Button(builtin_frame, text=cmd, 
                            command=lambda c=cmd: self._use_builtin_command(c))
            btn.pack(side='left', padx=2, pady=2)
        
        # Gain Commands
        gain_frame = ttk.LabelFrame(debug_frame, text="GaiN Commands", padding=10)
        gain_frame.pack(fill='x', padx=10, pady=10)
        
        # Gain info display
        gain_info_frame = tk.Frame(gain_frame, bg=UIConstants.WHITE)
        gain_info_frame.pack(fill='x', pady=(0, 5))
        
        tk.Label(gain_info_frame, text="Current Gain:", 
                font=UIConstants.HEADER_FONT, bg=UIConstants.WHITE).pack(side='left', padx=5)
        
        gain_display = tk.Label(gain_info_frame, textvariable=self.current_gain_var,
                               font=UIConstants.MONOSPACE_FONT, bg=UIConstants.WHITE, fg=UIConstants.PURPLE)
        gain_display.pack(side='left', padx=5)
        
        gain_commands = ["SET GaiN:1", "SET GaiN:10", "SET GaiN:100"]
        self.gain_var = tk.StringVar(value="SET GaiN:1")
        
        for cmd in gain_commands:
            rb = ttk.Radiobutton(gain_frame, text=cmd, variable=self.gain_var, 
                                value=cmd, command=self._use_gain_command)
            rb.pack(side='left', padx=10)
        
        # Output Frame
        output_frame = ttk.LabelFrame(debug_frame, text="Response Output", padding=10)
        output_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        text_frame = tk.Frame(output_frame)
        text_frame.pack(fill='both', expand=True)
        
        self.output_text = tk.Text(
            text_frame, 
            wrap='word', 
            font=UIConstants.MONOSPACE_FONT, 
            bg='black', 
            fg=UIConstants.WHITE,
            height=15
        )
        scrollbar = ttk.Scrollbar(text_frame, orient='vertical', 
                                command=self.output_text.yview)
        self.output_text.configure(yscrollcommand=scrollbar.set)
        
        self.output_text.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Button Frame
        button_frame = tk.Frame(output_frame)
        button_frame.pack(pady=(10, 0))
        
        ttk.Button(button_frame, text="📋 Clear Output", 
                command=self._clear_output).pack(side='left', padx=5)
        
        ttk.Button(button_frame, text="💾 Save Output", 
                command=self._save_output).pack(side='left', padx=5)
        
        ttk.Button(button_frame, text="🔄 Test Connection", 
                command=self._test_connection).pack(side='left', padx=5)
        
        ttk.Button(button_frame, text="🎯 Query Gain", 
                command=self._query_gain).pack(side='left', padx=5)
    
    def _update_ip_from_device(self, event=None):
        """Update IP display when device selection changes"""
        try:
            tab_id = self.device_var.get()
            if tab_id in self.tab_manager.tab_panels:
                panel = self.tab_manager.tab_panels[tab_id].get('panel')
                if panel and hasattr(panel, 'tab_config'):
                    ip = panel.tab_config.device_ip
                    port = panel.tab_config.device_port
                    
                    if hasattr(self, 'ip_label') and self.ip_label is not None:
                        self.ip_label.config(text=ip)
                    
                    if hasattr(self, 'port_label') and self.port_label is not None:
                        self.port_label.config(text=str(port))
                        
                    self.ip_var.set(ip)
                    self.port_var.set(str(port))
                    
                    # Update gain factor display
                    if hasattr(panel, 'alcon_system'):
                        gain_factor = panel.alcon_system.current_gain_factor
                        self.current_gain_var.set(f"{gain_factor}")
        except Exception as e:
            print(f"❌ Update IP error: {e}")
        
    def _send_to_device(self):
        """Send command to pre-configured device"""
        tab_id = self.device_var.get()
        command = self.command_var.get().strip()
        
        if not command:
            messagebox.showwarning("No Command", "Please enter a command")
            return
        
        self._append_output(f"\n{'='*60}")
        self._append_output(f"Target: {tab_id}")
        self._append_output(f"IP: {self.ip_var.get()}:{self.port_var.get()}")
        self._append_output(f"Command: {command}")
        self._append_output(f"{'='*60}")
        
        if tab_id not in self.tab_manager.tab_panels:
            self._append_output("❌ Tab not loaded")
            return
        
        panel = self.tab_manager.tab_panels[tab_id].get('panel')
        if not panel:
            self._append_output("❌ Panel not available")
            return
        
        ip = panel.tab_config.device_ip
        port = panel.tab_config.device_port
        
        def _send():
            try:
                success, response = CommandManager.send_custom_command(
                    ip, port, command, timeout=3.0
                )
                
                self.parent.after(0, lambda: self._append_output(f"\n{response}\n"))
                
                # If command is a gain command, update gain factor
                if "SET GaiN:" in command and not "?" in command:
                    try:
                        # Extract gain value from command
                        gain_str = command.split(":")[1]
                        gain_value = int(gain_str)
                        panel.alcon_system.update_gain_factor(gain_value)
                        self.current_gain_var.set(f"{gain_value}")
                    except:
                        pass
                    
            except Exception as e:
                self.parent.after(0, lambda: self._append_output(f"\n❌ Error: {e}\n"))
        
        threading.Thread(target=_send, daemon=True).start()
    
    def _send_to_custom(self):
        """Send command to custom IP/Port"""
        ip = self.custom_ip_var.get().strip()
        port_str = self.custom_port_var.get().strip()
        command = self.command_var.get().strip()
        
        if not ip:
            messagebox.showwarning("No IP", "Please enter an IP address")
            return
        
        if not port_str:
            messagebox.showwarning("No Port", "Please enter a port")
            return
        
        try:
            port = int(port_str)
        except ValueError:
            messagebox.showerror("Invalid Port", "Port must be a number")
            return
        
        if not command:
            messagebox.showwarning("No Command", "Please enter a command")
            return
        
        self._append_output(f"\n{'='*60}")
        self._append_output(f"Target: Custom Device")
        self._append_output(f"IP: {ip}:{port}")
        self._append_output(f"Command: {command}")
        self._append_output(f"{'='*60}")
        
        def _send():
            try:
                success, response = CommandManager.send_custom_command(
                    ip, port, command, timeout=3.0
                )
                
                self.parent.after(0, lambda: self._append_output(f"\n{response}\n"))
                
            except Exception as e:
                self.parent.after(0, lambda: self._append_output(f"\n❌ Error: {e}\n"))
        
        threading.Thread(target=_send, daemon=True).start()
    
    def _use_builtin_command(self, command):
        """Use built-in command"""
        self.command_var.set(command)
        if command == "SET GaiN:?":
            self._query_gain()
    
    def _use_gain_command(self):
        """Use gain command"""
        command = self.gain_var.get()
        self.command_var.set(command)
    
    def _query_gain(self):
        """Query current gain setting"""
        tab_id = self.device_var.get()
        
        if tab_id not in self.tab_manager.tab_panels:
            self._append_output("❌ Tab not loaded")
            return
        
        panel = self.tab_manager.tab_panels[tab_id].get('panel')
        if not panel:
            self._append_output("❌ Panel not available")
            return
        
        self._append_output(f"\n🔍 Querying gain from {tab_id}...")
        
        def _query():
            try:
                success, response = panel.alcon_system.query_gain()
                
                if success:
                    self.parent.after(0, lambda: self._append_output(f"✅ Current Gain: {response}\n"))
                    # Update gain factor in system
                    if response:
                        try:
                            # Try to extract gain value from response
                            if "GaiN:" in response:
                                gain_str = response.split(":")[1]
                                gain_value = int(gain_str)
                                panel.alcon_system.update_gain_factor(gain_value)
                                self.current_gain_var.set(f"{gain_value}")
                        except:
                            pass
                else:
                    self.parent.after(0, lambda: self._append_output(f"❌ Failed to query gain: {response}\n"))
                    
            except Exception as e:
                self.parent.after(0, lambda: self._append_output(f"❌ Query error: {e}\n"))
        
        threading.Thread(target=_query, daemon=True).start()
    
    def _append_output(self, text):
        """Append text to output"""
        self.output_text.insert('end', text + '\n')
        self.output_text.see('end')
    
    def _clear_output(self):
        """Clear output"""
        if self.output_text:
            self.output_text.delete('1.0', 'end')
    
    def _save_output(self):
        """Save output to file"""
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("Log files", "*.log"), ("All files", "*.*")],
                title="Save Debug Output"
            )
            
            if filename and self.output_text:
                with open(filename, 'w') as f:
                    f.write(self.output_text.get('1.0', 'end'))
                self._append_output(f"\n✅ Output saved to {filename}\n")
        except Exception as e:
            self._append_output(f"\n❌ Save error: {e}\n")
    
    def _test_connection(self):
        """Test connection to selected device"""
        tab_id = self.device_var.get()
        
        if tab_id in self.tab_manager.tab_panels:
            panel = self.tab_manager.tab_panels[tab_id].get('panel')
            if panel:
                ip = panel.tab_config.device_ip
                port = panel.tab_config.device_port
                
                self._append_output(f"\n🔍 Testing connection to {ip}:{port}...")
                
                def _test():
                    success, message = CommandManager.check_device_status(ip, port)
                    self.parent.after(0, lambda: self._append_output(f"{message}\n"))
                
                threading.Thread(target=_test, daemon=True).start()
