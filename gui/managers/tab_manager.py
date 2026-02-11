"""
tab_manager.py - Tab manager with proper connection handling
"""

import tkinter as tk
from tkinter import ttk, messagebox
import traceback
import time
from logic import AppConfig,SafeExecutor
from components.constants import UIConstants
from widgets.tab_controller import MonitoringTabController
from tabs.monitoring_tab import TabPanel
from .priority_manager import TabPriorityManager

class TabManager:
    """Tab manager with proper connection handling"""
    
    def __init__(self, parent, gui_updater, connection_controller):
        self.parent = parent
        self.gui_updater = gui_updater
        self.connection_controller = connection_controller
        self.priority_manager = TabPriorityManager()
        self.app_config = AppConfig()
        self.tab_panels = {}
        self.main_notebook = None
        self.sub_notebook = None
        self.first_tab_loaded = False
    
    def create_main_tabs(self, main_notebook):
        try:
            self.main_notebook = main_notebook
            
            monitoring_frame = self.create_monitoring_tab()
            main_notebook.add(monitoring_frame, text='📊 Monitoring')
            
            from tabs.report_tab import ReportTab
            report_tab = ReportTab(self.parent, self)
            report_tab.create_tab(main_notebook)
            
            from tabs.system_settings_tab import SystemSettingsTab
            system_settings_tab = SystemSettingsTab(self.parent, self)
            system_settings_tab.create_tab(main_notebook)
            
            from tabs.debug_tab import DebugTab
            debug_tab = DebugTab(self.parent, self)
            debug_tab.create_tab(main_notebook)

            self.parent.after(300, self.load_first_tab)  # ✅ FASTER: Reduced delay
            
        except Exception as e:
            print(f"❌ Create main tabs error: {e}")

    def load_first_tab(self):
        try:
            if not self.first_tab_loaded and self.sub_notebook:
                self.first_tab_loaded = True
                self.priority_manager.set_active_tab('CCU1')
                self.on_sub_tab_change_direct('CCU1')
        except Exception as e:
            print(f"❌ Load first tab error: {e}")

    def create_monitoring_tab(self):
        try:
            monitoring_frame = tk.Frame(self.main_notebook, bg=UIConstants.LIGHT_GRAY)
            
            self.tab_controller = MonitoringTabController(  # Store as instance variable
                self.main_notebook,
                None,
                self
            )
            self.tab_controller.create_checkbox_header(monitoring_frame)
            
            self.sub_notebook = ttk.Notebook(monitoring_frame)
            self.sub_notebook.pack(fill='both', expand=True, padx=5, pady=5)
            
            self.sub_notebook.bind("<<NotebookTabChanged>>", self._on_tab_change_priority)
            
            for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
                tab_frame = tk.Frame(self.sub_notebook, bg=UIConstants.WHITE)
                self.sub_notebook.add(tab_frame, text=tab_id)
                
                panel = TabPanel(
                    self.parent, 
                    tab_id, 
                    self.on_graph_click,
                    self.gui_updater,
                    self.connection_controller
                )
                
                self.tab_panels[tab_id] = {
                    'frame': tab_frame,
                    'panel': panel,
                    'loaded': False
                }
                
                self.priority_manager.register_tab(tab_id, panel)
            
            return monitoring_frame
            
        except Exception as e:
            print(f"❌ Create monitoring tab error: {e}")
            return tk.Frame(self.main_notebook)
        
    def _on_tab_change_priority(self, event):
        if not self.sub_notebook:
            return
        
        try:
            selected_idx = self.sub_notebook.index(self.sub_notebook.select())
            tab_ids = ['CCU1', 'CCU2', 'CCU3', 'CCU4']
            
            if selected_idx < len(tab_ids):
                tab_id = tab_ids[selected_idx]
                self.priority_manager.set_active_tab(tab_id)
                self.on_sub_tab_change_direct(tab_id)
        
        except Exception as e:
            print(f"❌ Tab change priority error: {e}")

    def on_sub_tab_change_direct(self, tab_id: str):
        try:
            if tab_id not in self.tab_panels:
                return
            
            tab_data = self.tab_panels[tab_id]
            
            if not tab_data['loaded']:
                print(f"🔄 Loading {tab_id}...")
                
                panel = tab_data['panel']
                frame = tab_data['frame']
                
                panel.create_panel(frame)
                
                tab_data['loaded'] = True
                
                if not panel._data_callback_registered:
                    panel.alcon_system.add_data_callback(panel.on_data_update)
                    panel._data_callback_registered = True
                    print(f"✅ Data callback registered for {tab_id}")
                
                print(f"✅ {tab_id} loaded successfully")
            
            panel = tab_data['panel']
            panel.update_button_states()
        
        except Exception as e:
            print(f"❌ Load tab {tab_id} error: {e}")
            traceback.print_exc()

    def on_graph_click(self, tab_id, command, graph_name):
        try:
            messagebox.showinfo("Graph", 
                f"{tab_id} - {command} - {graph_name}\n\nGraph clicked!")
        except Exception as e:
            print(f"❌ Graph click error: {e}")

    def cleanup(self):
        try:
            for tab_data in self.tab_panels.values():
                if tab_data['loaded']:
                    panel = tab_data['panel']
                    
                    SafeExecutor.execute_silent(panel.alcon_system.stop_monitoring)
                    
                    panel._running = False
                    if panel.graph_refresh_timer:
                        try:
                            self.parent.after_cancel(panel.graph_refresh_timer)
                        except:
                            pass
                    
                    SafeExecutor.execute_silent(panel.alcon_system.clear_data)
                
            print("✅ Tab manager cleanup complete")
        except Exception as e:
            print(f"❌ Cleanup error: {e}")