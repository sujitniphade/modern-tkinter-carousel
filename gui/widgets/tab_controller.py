"""
tab_controller.py - Control tab visibility with checkboxes
"""

import tkinter as tk
import time
from tkinter import messagebox
import traceback

from components.constants import UIConstants

class MonitoringTabController:
    """Control tab visibility with checkboxes"""
    
    def __init__(self, notebook, sub_notebook, tab_manager, main_app=None):
        self.notebook = notebook
        self.sub_notebook = sub_notebook  # This might be None initially
        self.tab_manager = tab_manager
        self.main_app = main_app
        
        self.tab_states = {
            'CCU1': tk.IntVar(value=1),
            'CCU2': tk.IntVar(value=1),
            'CCU3': tk.IntVar(value=1),
            'CCU4': tk.IntVar(value=1)
        }
        self.tab_frames = {}
        self.tab_indices = {}
        self.tab_widgets = {}
        self.checkbox_widgets = {}
        #  check variables
        self._connection_check_timer = None
        # Control buttons
        self.start_all_btn = None
        self.stop_all_btn = None
        
        # Store references to panels for lazy loading
        self.tab_panels_cache = {}
    
    def set_sub_notebook(self, sub_notebook):
        """Set sub_notebook reference after it's created"""
        self.sub_notebook = sub_notebook
        print(f"✅ Sub-notebook reference set for tab controller")
    
    def create_checkbox_header(self, parent):
        header = tk.Frame(parent, bg=UIConstants.LIGHT_BLUE, height=50)
        header.pack(fill='x', padx=5, pady=5)
        header.pack_propagate(False)
        
        # Left side: Visible Tabs label and checkboxes
        left_frame = tk.Frame(header, bg=UIConstants.LIGHT_BLUE)
        left_frame.pack(side='left', padx=10, pady=5)
        
        tk.Label(left_frame, text="Visible Tabs:", font=UIConstants.HEADER_FONT,
                bg=UIConstants.LIGHT_BLUE).pack(side='left', padx=(0, 10))
        
        # Create checkboxes
        for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
            cb_frame = tk.Frame(left_frame, bg=UIConstants.LIGHT_BLUE)
            cb_frame.pack(side='left', padx=5)
            
            var = tk.IntVar(value=1)
            self.tab_states[tab_id] = var
            
            cb = tk.Checkbutton(
                cb_frame,
                text=tab_id,
                variable=var,
                command=lambda tid=tab_id: self._toggle_tab(tid),
                bg=UIConstants.LIGHT_BLUE,
                font=UIConstants.NORMAL_FONT,
                selectcolor=UIConstants.LIGHT_BLUE,
                activebackground=UIConstants.LIGHT_BLUE,
                indicatoron=True  # Ensure checkbox indicator is shown
            )
            cb.pack()
            self.checkbox_widgets[tab_id] = cb
            self.tab_states[tab_id] = var
        
        # Right side: Control buttons
        right_frame = tk.Frame(header, bg=UIConstants.LIGHT_BLUE)
        right_frame.pack(side='right', padx=10, pady=5)
        
        # Start All button
        self.start_all_btn = tk.Button(
            right_frame,
            text="▶ Start All",
            command=self._start_all_tabs,
            bg=UIConstants.SUCCESS_GREEN,
            fg=UIConstants.WHITE,
            font=('Segoe UI', 9, 'bold'),
            padx=15,
            pady=5,
            relief='raised',
            bd=2,
            cursor='hand2',
            state='normal',
            activebackground='#45a049'
        )
        self.start_all_btn.pack(side='left', padx=(0, 5))
        
        # Stop All button
        self.stop_all_btn = tk.Button(
            right_frame,
            text="⏸ Stop All",
            command=self._stop_all_tabs,
            bg=UIConstants.ERROR_RED,
            fg=UIConstants.WHITE,
            font=('Segoe UI', 9, 'bold'),
            padx=15,
            pady=5,
            relief='raised',
            bd=2,
            cursor='hand2',
            state='normal',
            activebackground='#d32f2f'
        )
        self.stop_all_btn.pack(side='left')
        
        # Setup hover effects
        self._setup_button_hover_effects()
        self._start_connection_check()
        
        # Store tab panel references
        self._cache_tab_panels()
        
        # Initialize all tabs as visible
        for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
            if self.sub_notebook:
                self._show_tab(tab_id)
        
        print("✅ Tab controller initialized with all tabs visible")
        

    def _start_connection_check(self):
        """Start periodic connection check"""
        self._check_device_connections()
        self._connection_check_timer = self.notebook.after(5000, self._start_connection_check)

    def _cache_tab_panels(self):
        """Cache references to tab panels"""
        if hasattr(self.tab_manager, 'tab_panels'):
            for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
                if tab_id in self.tab_manager.tab_panels:
                    self.tab_panels_cache[tab_id] = self.tab_manager.tab_panels[tab_id]
    
    
    
    def _show_tab(self, tab_id: str):
        """Show a tab in the sub-notebook"""
        try:
            # Check if sub_notebook exists
            if not self.sub_notebook:
                print(f"❌ Sub-notebook is None for {tab_id}")
                return
            
            # Check if tab already exists
            tab_exists = False
            for i in range(self.sub_notebook.index('end')):
                if self.sub_notebook.tab(i, 'text') == tab_id:
                    tab_exists = True
                    break
            
            if tab_exists:
                print(f"⚠️ Tab {tab_id} already exists")
                return
            
            # Get or create tab panel
            panel = None
            frame = None
            
            if tab_id in self.tab_panels_cache:
                # Use cached panel
                tab_data = self.tab_panels_cache[tab_id]
                frame = tab_data.get('frame')
                panel = tab_data.get('panel')
            elif hasattr(self.tab_manager, 'tab_panels') and tab_id in self.tab_manager.tab_panels:
                # Get from tab manager
                tab_data = self.tab_manager.tab_panels[tab_id]
                frame = tab_data.get('frame')
                panel = tab_data.get('panel')
                self.tab_panels_cache[tab_id] = tab_data
            
            if frame and panel:
                # Add to notebook
                self.sub_notebook.add(frame, text=tab_id)
                
                # Initialize panel if needed
                if not panel.initialized:
                    panel.create_panel(frame)
                
                print(f"✅ Tab {tab_id} shown successfully")
                self.sub_notebook.update_idletasks()
            
        except Exception as e:
            print(f"❌ Show tab error for {tab_id}: {e}")
            traceback.print_exc()
            
    
    def _toggle_tab(self, tab_id: str):
        """Toggle tab visibility - with sub_notebook check"""
        if not self.sub_notebook:
            print(f"⚠️ Sub-notebook not initialized for {tab_id}")
            return
            
        is_visible = self.tab_states[tab_id].get() == 1
        
        print(f"🔄 Toggling tab {tab_id}: {'Show' if is_visible else 'Hide'}")
        
        if is_visible:
            self._show_tab(tab_id)
        else:
            self._hide_tab(tab_id)
        
        # Update button states after toggling
        self.update_button_states()

    def _hide_tab(self, tab_id: str):
        """Hide a tab from the sub-notebook"""
        try:
            if not self.sub_notebook:
                print(f"❌ Sub-notebook is None for {tab_id}")
                return
            
            # Find the tab index
            tab_found = False
            tab_index = -1
            
            for i in range(self.sub_notebook.index('end')):
                tab_text = self.sub_notebook.tab(i, 'text')
                if tab_text == tab_id:
                    tab_found = True
                    tab_index = i
                    break
            
            if not tab_found:
                print(f"⚠️ Tab {tab_id} not found in sub-notebook")
                return
            
            # Get the panel
            panel = None
            if tab_id in self.tab_panels_cache:
                panel = self.tab_panels_cache[tab_id].get('panel')
            elif hasattr(self.tab_manager, 'tab_panels') and tab_id in self.tab_manager.tab_panels:
                panel = self.tab_manager.tab_panels[tab_id].get('panel')
            
            # Stop monitoring if running
            if panel and hasattr(panel, 'alcon_system'):
                if panel.alcon_system.is_running:
                    print(f"🛑 Stopping monitoring for {tab_id}")
                    panel.alcon_system.stop_monitoring()
            
            # Remove from notebook
            self.sub_notebook.forget(tab_index)
            print(f"✅ Tab {tab_id} hidden successfully")
            
            # Force GUI update
            self.sub_notebook.update_idletasks()
            
        except Exception as e:
            print(f"❌ Hide tab error for {tab_id}: {e}")
            traceback.print_exc()
    
    def _check_device_connections(self):
        """Check connection status of all visible tabs"""
        try:
            any_connected = False
            all_connected = True
            
            for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
                panel = self._get_tab_panel(tab_id)
                if panel and hasattr(panel, 'alcon_system'):
                    if panel.alcon_system.is_connected:
                        any_connected = True
                    else:
                        all_connected = False
            
            # Update button states based on connection status
            if self.start_all_btn and self.stop_all_btn:
                if any_connected:
                    self.start_all_btn.config(state='normal')
                    self.stop_all_btn.config(state='normal')
                    
                    # Check if any tab is running
                    any_running = False
                    for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
                        panel = self._get_tab_panel(tab_id)
                        if panel and panel.alcon_system.is_connected and panel.alcon_system.is_running:
                            any_running = True
                            break
                    
                    if any_running:
                        self.start_all_btn.config(state='disabled')
                    else:
                        self.start_all_btn.config(state='normal')
                        self.stop_all_btn.config(state='disabled')
                else:
                    # No devices connected
                    self.start_all_btn.config(state='disabled')
                    self.stop_all_btn.config(state='disabled')
            
            self._update_button_states_visually()
            
        except Exception as e:
            print(f"❌ Connection check error: {e}")
    
    def _update_button_states_visually(self):
        """Update button appearance based on state"""
        if not self.start_all_btn or not self.stop_all_btn:
            return
        
        # Start All button
        if self.start_all_btn['state'] == 'normal':
            self.start_all_btn.config(
                bg=UIConstants.SUCCESS_GREEN,
                cursor='hand2',
                activebackground='#45a049'
            )
        else:
            self.start_all_btn.config(
                bg='#AAAAAA',
                cursor='arrow',
                activebackground='#AAAAAA'
            )
        
        # Stop All button
        if self.stop_all_btn['state'] == 'normal':
            self.stop_all_btn.config(
                bg=UIConstants.ERROR_RED,
                cursor='hand2',
                activebackground='#d32f2f'
            )
        else:
            self.stop_all_btn.config(
                bg='#AAAAAA',
                cursor='arrow',
                activebackground='#AAAAAA'
            )
    
    def _start_all_tabs(self):
        """Start monitoring on all CONNECTED visible tabs"""
        try:
            connected_visible_tabs = []
            
            for tab_id, var in self.tab_states.items():
                if var.get() == 1:  # Tab is visible
                    panel = self._get_tab_panel(tab_id)
                    if panel and hasattr(panel, 'alcon_system'):
                        if panel.alcon_system.is_connected:
                            connected_visible_tabs.append(tab_id)
            
            if not connected_visible_tabs:
                messagebox.showwarning("No Connected Devices", 
                    "No connected devices found.\n\n"
                    "Please ensure:\n"
                    "1. Devices are connected from 'Connections' tab\n"
                    "2. Device IP/Port is correct\n"
                    "3. Network connection is stable")
                return
            
            # Start all connected visible devices
            started_count = 0
            failed_tabs = []
            
            for tab_id in connected_visible_tabs:
                panel = self._get_tab_panel(tab_id)
                if panel and hasattr(panel, 'alcon_system'):
                    if panel.alcon_system.is_connected and not panel.alcon_system.is_running:
                        success = panel.alcon_system.start_monitoring()
                        if success:
                            started_count += 1
                        else:
                            failed_tabs.append(tab_id)
            
            # Update button states
            self._check_device_connections()
            
            # Show result message
            if started_count > 0:
                if failed_tabs:
                    messagebox.showinfo("Start All - Partial Success", 
                        f"✅ Started monitoring on {started_count} device(s)\n"
                        f"❌ Failed to start: {', '.join(failed_tabs)}")
                else:
                    messagebox.showinfo("Start All - Success", 
                        f"✅ Started monitoring on {started_count} device(s)")
            else:
                messagebox.showerror("Start All - Failed", 
                    f"❌ Failed to start monitoring on all devices\n"
                    f"Failed: {', '.join(failed_tabs)}")
            
        except Exception as e:
            print(f"❌ Start all tabs error: {e}")
            messagebox.showerror("Error", f"Failed to start all tabs: {e}")
    
    def _stop_all_tabs(self):
        """Stop monitoring on all running visible tabs"""
        try:
            running_visible_tabs = []
            
            for tab_id, var in self.tab_states.items():
                if var.get() == 1:  # Tab is visible
                    panel = self._get_tab_panel(tab_id)
                    if panel and hasattr(panel, 'alcon_system'):
                        if panel.alcon_system.is_running:
                            running_visible_tabs.append(tab_id)
            
            if not running_visible_tabs:
                messagebox.showinfo("No Running Devices", 
                    "No devices are currently monitoring.")
                return
            
            # Stop all running devices
            stopped_count = 0
            failed_tabs = []
            
            for tab_id in running_visible_tabs:
                panel = self._get_tab_panel(tab_id)
                if panel and hasattr(panel, 'alcon_system'):
                    if panel.alcon_system.is_running:
                        try:
                            panel.alcon_system.stop_monitoring()
                            stopped_count += 1
                        except:
                            failed_tabs.append(tab_id)
            
            # Update button states
            self._check_device_connections()
            
            # Show result message
            if stopped_count > 0:
                if failed_tabs:
                    messagebox.showinfo("Stop All - Partial Success", 
                        f"✅ Stopped monitoring on {stopped_count} device(s)\n"
                        f"❌ Failed to stop: {', '.join(failed_tabs)}")
                else:
                    messagebox.showinfo("Stop All - Success", 
                        f"✅ Stopped monitoring on {stopped_count} device(s)")
            else:
                messagebox.showerror("Stop All - Failed", 
                    f"❌ Failed to stop monitoring on all devices")
            
        except Exception as e:
            print(f"❌ Stop all tabs error: {e}")
            messagebox.showerror("Error", f"Failed to stop all tabs: {e}")
    
    def cleanup(self):
        """Cleanup resources"""
        if self._connection_check_timer:
            try:
                self.notebook.after_cancel(self._connection_check_timer)
                self._connection_check_timer = None
            except:
                pass
    
    def _get_tab_panel(self, tab_id: str):
        """Get tab panel from cache or create it"""
        if tab_id in self.tab_panels_cache:
            return self.tab_panels_cache[tab_id].get('panel')
        
        # Try to get from tab manager
        if hasattr(self.tab_manager, 'tab_panels') and tab_id in self.tab_manager.tab_panels:
            panel = self.tab_manager.tab_panels[tab_id].get('panel')
            self.tab_panels_cache[tab_id] = self.tab_manager.tab_panels[tab_id]
            return panel
        
        return None
    
    def _setup_button_hover_effects(self):
        """Setup hover effects for buttons"""
        if self.start_all_btn:
            self.start_all_btn.bind('<Enter>', 
                lambda e: self.start_all_btn.config(bg='#45a049', relief='sunken') 
                if self.start_all_btn['state'] == 'normal' else None)
            self.start_all_btn.bind('<Leave>', 
                lambda e: self.start_all_btn.config(bg=UIConstants.SUCCESS_GREEN, relief='raised') 
                if self.start_all_btn['state'] == 'normal' else None)
        
        if self.stop_all_btn:
            self.stop_all_btn.bind('<Enter>', 
                lambda e: self.stop_all_btn.config(bg='#d32f2f', relief='sunken') 
                if self.stop_all_btn['state'] == 'normal' else None)
            self.stop_all_btn.bind('<Leave>', 
                lambda e: self.stop_all_btn.config(bg=UIConstants.ERROR_RED, relief='raised') 
                if self.stop_all_btn['state'] == 'normal' else None)
    
    def update_button_states(self):
        """Update button states based on current tab states"""
        try:
            visible_tabs = [tab_id for tab_id, var in self.tab_states.items() if var.get() == 1]
            
            if not visible_tabs:
                if self.start_all_btn:
                    self.start_all_btn.config(state='disabled')
                if self.stop_all_btn:
                    self.stop_all_btn.config(state='disabled')
                return
            
            # Check if any visible tab is running
            any_running = False
            for tab_id in visible_tabs:
                panel = self._get_tab_panel(tab_id)
                if panel and hasattr(panel, 'alcon_system') and panel.alcon_system.is_running:
                    any_running = True
                    break
            
            # Update button states
            if self.start_all_btn:
                self.start_all_btn.config(state='normal' if not any_running else 'disabled')
            if self.stop_all_btn:
                self.stop_all_btn.config(state='normal' if any_running else 'disabled')
                
        except Exception as e:
            print(f"❌ Update button states error: {e}")
