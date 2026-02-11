"""
main.py - Main application entry point
"""

import tkinter as tk
from tkinter import messagebox
import sys
import traceback
import time
import gc
from tkinter import ttk  # Add this import
# Import from our gui components
from components.constants import UIConstants
from components.theme_manager import ThemeManager
from components.screen_manager import ScreenManager
from components.batched_updater import BatchedGUIUpdater
from components.status_monitor import TabStatusMonitor

from managers.tab_manager import TabManager
from managers.priority_manager import TabPriorityManager

# Import from logic.py
from logic import (
    PerformanceConfig,
    AppConfig, 
    SystemSettings, 
    SafeExecutor, 
    OptimizedALconSystem,
    global_db_writer,
)
from connection import (
    ConnectionController,
    global_reconnect_monitor
)
from login.config_manager import config_manager
from Database.core.connection import connection_pool

class ModernVoltageMonitor(tk.Tk):
    """Main application with proper connection management"""
    def __init__(self):
        super().__init__()
        try:
            self.setup_window()                
            self.after(100, self.initialize_interface)
            
        except Exception as e:
            print(f"❌ Application initialization error: {e}")
            traceback.print_exc()
            sys.exit(1)

    def setup_window(self):
        try:
            self.title("Ageing Voltage Monitor V0.0.1")
            
            self.screen_manager = ScreenManager(self)
            geometry = self.screen_manager.get_window_geometry()
            
            self.geometry(geometry)
            self.minsize(800, 600)
            
            print(f"✅ Screen: {self.screen_manager.resolution_type} "
                f"({self.screen_manager.screen_width}×{self.screen_manager.screen_height})")
            print(f"✅ Window: {geometry}")
            print(f"✅ Scale: {self.screen_manager.scale_factor}x")
            
        except Exception as e:
            print(f"❌ Window setup error: {e}")

    def initialize_interface(self):
        try:
            self.theme_manager = ThemeManager(self)
            self.gui_updater = BatchedGUIUpdater(self)
            
            global_db_writer.start()
            global_reconnect_monitor.start()
            
            app_config = AppConfig()
            self.connection_controller = ConnectionController(app_config)
            
            self.tab_manager = TabManager(
                self, 
                self.gui_updater,
                self.connection_controller
            )
            
            self.gui_updater.start()
            self.create_header()
            self.create_main_content()
            self.setup_event_handlers()
            
            for tab_id, panel_data in self.tab_manager.tab_panels.items():
                panel = panel_data['panel']
                global_db_writer.register_device(tab_id, panel.alcon_system.db_manager)
                global_reconnect_monitor.register_device(tab_id, panel.alcon_system.device_connector)
            
            self.after(1000, self._auto_connect_devices)
                      
            
        except Exception as e:
            print(f"❌ Interface initialization error: {e}")
            traceback.print_exc()
    
    def _auto_connect_devices(self):
        try:
            def callback(results):
                connected = sum(1 for r in results.values() if r[0])
                print(f"✅ Auto-connected {connected}/{len(results)} devices")
                
                for tab_id, (success, device_id) in results.items():
                    if hasattr(self, 'tab_status_monitor'):
                        self.tab_status_monitor.update_tab_status(
                            tab_id, connected=success
                        )
            
            self.connection_controller.connect_all(callback)
            
        except Exception as e:
            print(f"❌ Auto-connect error: {e}")
    def _auto_connect_with_progress(self):
        try:
            total_devices = len(self.tab_manager.tab_panels)
            connected_count = 0
            
            def update_progress(results):
                nonlocal connected_count
                connected_count = sum(1 for r in results.values() if r[0])
                
                progress = 70 + int((connected_count / total_devices) * 20)
                self.loading_screen.update_status(
                    f"Connected {connected_count}/{total_devices} devices...", 
                    progress
                )
                
                for tab_id, (success, device_id) in results.items():
                    if hasattr(self, 'tab_status_monitor'):
                        self.tab_status_monitor.update_tab_status(
                            tab_id, connected=success
                        )
                
                self.after(300, self._finalize_loading)  # ✅ FASTER: Reduced delay
            
            self.connection_controller.connect_all(update_progress)
            
        except Exception as e:
            print(f"❌ Auto-connect error: {e}")
            self.after(800, self._finalize_loading)  # ✅ FASTER: Reduced delay
    
    def _finalize_loading(self):
        try:
            self.loading_screen.update_status("Loading graphs...", 95)
            
            if hasattr(self.tab_manager, 'load_first_tab'):
                self.tab_manager.load_first_tab()
            
            self.loading_screen.update_status("Ready!", 100)
            
            self.after(500, lambda: self.loading_screen.hide())  # ✅ FASTER: Reduced delay
            
            print("✅ Application fully initialized")
            print("="*60)
            print(f"🧵 Total Threads: ~10 (Optimized)")
            print("="*60)
            
        except Exception as e:
            print(f"❌ Finalize loading error: {e}")
            self.loading_screen.hide()

    def setup_window(self):
        try:
            self.title("Ageing Voltage Monitor V0.0.1")
            
            self.screen_manager = ScreenManager(self)
            geometry = self.screen_manager.get_window_geometry()
            
            self.geometry(geometry)
            self.minsize(800, 600)
            
            print(f"✅ Screen: {self.screen_manager.resolution_type} "
                f"({self.screen_manager.screen_width}×{self.screen_manager.screen_height})")
            print(f"✅ Window: {geometry}")
            print(f"✅ Scale: {self.screen_manager.scale_factor}x")
            
        except Exception as e:
            print(f"❌ Window setup error: {e}")

    def create_header(self):
        try:
            header = tk.Frame(self, bg=UIConstants.PRIMARY_BLUE, height=UIConstants.HEADER_HEIGHT)
            header.pack(fill='x', side='top')
            header.pack_propagate(False)
            
            header_content = tk.Frame(header, bg=UIConstants.PRIMARY_BLUE)
            header_content.pack(fill='both', expand=True, padx=10, pady=8)
            
            left_frame = tk.Frame(header_content, bg=UIConstants.PRIMARY_BLUE)
            left_frame.pack(side='left', padx=10)
            
            title_label = tk.Label(
                left_frame,
                text="⚡ Ageing Voltage Monitor V0.0.1",
                font=UIConstants.TITLE_FONT,
                bg=UIConstants.PRIMARY_BLUE,
                fg=UIConstants.WHITE
            )
            title_label.pack(anchor='w')
            
            company_label = tk.Label(
                left_frame,
                text="Alcon Electronics Pvt Ltd",
                font=('Segoe UI', 9),
                bg=UIConstants.PRIMARY_BLUE,
                fg='#BBDEFB'
            )
            company_label.pack(anchor='w')
            
            center_frame = tk.Frame(header_content, bg=UIConstants.PRIMARY_BLUE)
            center_frame.pack(side='left', expand=True, padx=20)
            
            self.tab_status_monitor = TabStatusMonitor(
                self, self.connection_controller, self.tab_manager
            )
            self.tab_status_monitor.create_status_display(center_frame)
            
            right_frame = tk.Frame(header_content, bg=UIConstants.PRIMARY_BLUE)
            right_frame.pack(side='right', padx=10)
            
            user_row = tk.Frame(right_frame, bg=UIConstants.PRIMARY_BLUE)
            user_row.pack(fill='x', pady=(0, 5))
            
            from login.auth_manager import auth_manager
            user = auth_manager.get_current_user()
            
            if user:
                user_container = tk.Frame(
                    user_row,
                    bg='#0D47A1',
                    relief='flat',
                    bd=0,
                    highlightbackground='#1976D2',
                    highlightthickness=1
                )
                user_container.pack(side='left', fill='x', expand=True)
                
                username_label = tk.Label(
                    user_container,
                    text=f"👤 {user['username']}",
                    font=('Segoe UI', 10, 'bold'),
                    bg='#0D47A1',
                    fg=UIConstants.WHITE,
                    padx=10,
                    pady=3
                )
                username_label.pack(side='left')
                
                role_label = tk.Label(
                    user_container,
                    text=f"[{user['role'].upper()}]",
                    font=('Segoe UI', 8),
                    bg='#0D47A1',
                    fg='#90CAF9',
                    padx=5,
                    pady=3
                )
                role_label.pack(side='left')
                
                logout_btn = tk.Button(
                    user_container,
                    text="🚪",
                    command=self.logout,
                    bg='#F44336',
                    fg=UIConstants.WHITE,
                    font=('Segoe UI', 10, 'bold'),
                    padx=8,
                    pady=2,
                    cursor='hand2',
                    relief='flat',
                    bd=0,
                    activebackground='#D32F2F',
                    activeforeground=UIConstants.WHITE
                )
                logout_btn.pack(side='left', padx=(5, 0))
                
                logout_btn.bind('<Enter>', lambda e: logout_btn.config(bg='#D32F2F'))
                logout_btn.bind('<Leave>', lambda e: logout_btn.config(bg='#F44336'))
            
            button_row = tk.Frame(right_frame, bg=UIConstants.PRIMARY_BLUE)
            button_row.pack(fill='x')
            
            self.connect_all_btn = tk.Button(
                button_row,
                text="🔗 Connect All",
                command=self._connect_all_from_header,
                bg=UIConstants.SUCCESS_GREEN,
                fg=UIConstants.WHITE,
                font=('Segoe UI', 9, 'bold'),
                padx=15,
                pady=5,
                relief='raised',
                bd=2,
                cursor='hand2',
                activebackground='#388E3C',
                activeforeground=UIConstants.WHITE
            )
            self.connect_all_btn.pack(side='left', padx=(0, 3))
            
            self.disconnect_all_btn = tk.Button(
                button_row,
                text="🔌 Disconnect All",
                command=self._disconnect_all_from_header,
                bg=UIConstants.ERROR_RED,
                fg=UIConstants.WHITE,
                font=('Segoe UI', 9, 'bold'),
                padx=15,
                pady=5,
                relief='raised',
                bd=2,
                cursor='hand2',
                activebackground='#C62828',
                activeforeground=UIConstants.WHITE
            )
            self.disconnect_all_btn.pack(side='left', padx=(3, 0))
            
            self._setup_button_hover_effects()
            
            separator = tk.Frame(self, bg='#1976D2', height=2)
            separator.pack(fill='x', side='top')
            
        except Exception as e:
            print(f"❌ Header creation error: {e}")
            import traceback
            traceback.print_exc()

    def logout(self):
        from tkinter import messagebox
        from login.auth_manager import auth_manager
        if messagebox.askyesno("Logout", "Are you sure you want to logout?"):
                auth_manager.logout()
                self.on_closing()

    def _setup_button_hover_effects(self):
        try:
            self.connect_all_btn.bind('<Enter>', lambda e: self.connect_all_btn.config(
                bg='#45a049',
                relief='sunken'
            ))
            self.connect_all_btn.bind('<Leave>', lambda e: self.connect_all_btn.config(
                bg=UIConstants.SUCCESS_GREEN,
                relief='raised'
            ))
            
            self.disconnect_all_btn.bind('<Enter>', lambda e: self.disconnect_all_btn.config(
                bg='#d32f2f',
                relief='sunken'
            ))
            self.disconnect_all_btn.bind('<Leave>', lambda e: self.disconnect_all_btn.config(
                bg=UIConstants.ERROR_RED,
                relief='raised'
            ))
            
        except Exception as e:
            print(f"❌ Button hover setup error: {e}")
            
    def _connect_all_from_header(self):
        try:
            def callback(results):
                for tab_id, (success, device_id) in results.items():
                    if success:
                        print(f"✅ {tab_id} connected")
                        self.tab_status_monitor.update_tab_status(
                            tab_id, connected=True, alert=False
                        )
                    else:
                        print(f"❌ {tab_id} connection failed")
            
            self.connection_controller.connect_all(callback)
            
        except Exception as e:
            print(f"❌ Connect all error: {e}")
    
    def _disconnect_all_from_header(self):
        try:
            def callback(success):
                if success:
                    print("✅ All devices disconnected")
                    for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
                        self.tab_status_monitor.update_tab_status(
                            tab_id, connected=False, alert=False
                        )
                else:
                    print("❌ Disconnect failed")
            
            self.connection_controller.disconnect_all(callback)
            
        except Exception as e:
            print(f"❌ Disconnect all error: {e}")

    def create_main_content(self):
        try:
            content_frame = tk.Frame(self, bg=UIConstants.LIGHT_GRAY)
            content_frame.pack(fill='both', expand=True, padx=5, pady=5)
            
            # Create a style for the notebook
            style = ttk.Style()
            
            # Configure the notebook style
            style.configure('Modern.TNotebook', 
                        background=UIConstants.LIGHT_GRAY,
                        borderwidth=0)
            style.configure('Modern.TNotebook.Tab',
                        padding=[15, 5],
                        font=('Segoe UI', 10, 'bold'))
            
            # Use ttk.Notebook with the modern style
            self.main_notebook = ttk.Notebook(content_frame, style='Modern.TNotebook')
            self.main_notebook.pack(fill='both', expand=True)
            
            self.tab_manager.create_main_tabs(self.main_notebook)
            
        except Exception as e:
            print(f"❌ Main content creation error: {e}")

    def setup_event_handlers(self):
        try:
            self.protocol("WM_DELETE_WINDOW", self.on_closing)
            
            self.bind('<F11>', lambda e: self.toggle_fullscreen())
            self.bind('<Escape>', lambda e: self.attributes('-fullscreen', False))
            self.bind('<Control-q>', lambda e: self.on_closing())
            
        except Exception as e:
            print(f"❌ Event handler setup error: {e}")

    def on_closing(self):
        try:
            if messagebox.askokcancel("Exit", "Exit Ageing Voltage Monitor?"):
                print("🛑 Shutting down...")
                
                if hasattr(self, 'tab_status_monitor'):
                    self.tab_status_monitor.stop()
                
                if hasattr(self, 'tab_manager'):
                    self.tab_manager.cleanup()
                
                global_db_writer.stop()
                global_reconnect_monitor.stop()
                
                if hasattr(self, 'gui_updater'):
                    self.gui_updater.stop()
                # Cleanup tab controller
                if hasattr(self, 'tab_manager') and hasattr(self.tab_manager, 'tab_controller'):
                    if self.tab_manager.tab_controller:
                        self.tab_manager.tab_controller.cleanup()

                if hasattr(self, 'connection_controller'):
                    for connector in self.connection_controller.connectors.values():
                        try:
                            connector.close()
                        except:
                            pass
                
                gc.collect()
                
                print("✅ Shutdown complete")
                self.destroy()
                
        except Exception as e:
            print(f"❌ Shutdown error: {e}")
            self.destroy()
            

    def toggle_fullscreen(self):
        try:
            current = self.attributes('-fullscreen')
            self.attributes('-fullscreen', not current)
        except Exception as e:
            print(f"❌ Toggle fullscreen error: {e}")

def main():
    try:
        print("="*60)
        print(" Ageing Voltage Monitor - Alcon Electronics Pvt Ltd")
        print(" Configuration loaded from config.json")
        print("="*60)
    
        app = ModernVoltageMonitor()
        print("✅ Application started")
        print("="*60)      
        app.mainloop()
        
    except KeyboardInterrupt:
        print("\n⚠️ Application interrupted")
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    main()