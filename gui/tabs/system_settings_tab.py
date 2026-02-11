
"""
SystemSettingsTab.py - Updated with User Management
"""

import tkinter as tk
from tkinter import ttk, messagebox
import socket
from logic import AppConfig
from login.config_manager import config_manager
from login.auth_manager import auth_manager
from Database.core.queries import db_queries

# =====================
# CONSTANTS AND CONFIG
# =====================
class UIConstants:
    """UI Constants for consistent styling"""
    # Colors
    PRIMARY_BLUE = '#1565C0'
    SECONDARY_BLUE = '#1976D2'
    LIGHT_BLUE = '#E3F2FD'
    SUCCESS_GREEN = '#4CAF50'
    WARNING_ORANGE = '#FF9800'
    ERROR_RED = '#F44336'
    PURPLE = '#9C27B0'
    DARK_GRAY = '#333333'
    LIGHT_GRAY = '#FAFAFA'
    WHITE = '#FFFFFF'
    
    # Fonts
    TITLE_FONT = ('Segoe UI', 14, 'bold')
    HEADER_FONT = ('Segoe UI', 10, 'bold')
    NORMAL_FONT = ('Segoe UI', 9)
    MONOSPACE_FONT = ('Consolas', 9)


class SystemSettingsTab:
    """System Settings Tab with User Management"""
    
    def __init__(self, parent, tab_manager):
        self.parent = parent
        self.tab_manager = tab_manager
       
        self.app_config = AppConfig()
        self.lc_cal_var = tk.StringVar(value=str(config_manager))
        self.delay_var = tk.StringVar(value=str(config_manager))
        
        self.tab_threshold_vars = {}
        self.threshold_widgets = {}
        self.ip_vars = {}
        
        # User management variables
        self.user_listbox = None
        self.users = []
        self.selected_user_id = None

    def create_tab(self, notebook):
        """Create system settings tab"""
        settings_frame = ttk.Frame(notebook)
        notebook.add(settings_frame, text='⚙️ System Settings')
        
        settings_notebook = ttk.Notebook(settings_frame)
        settings_notebook.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Global Settings
        global_frame = ttk.Frame(settings_notebook)
        settings_notebook.add(global_frame, text='🌍 Global Settings')
        self._create_global_settings(global_frame)
        
        # User Management
        user_frame = ttk.Frame(settings_notebook)
        settings_notebook.add(user_frame, text='👥 User Management')
        self._create_user_management(user_frame)
        
        # Device Settings
        device_frame = ttk.Frame(settings_notebook)
        settings_notebook.add(device_frame, text='📱 Device Settings')
        self._create_device_settings(device_frame)
        
        # Tab Thresholds
        tab_frame = ttk.Frame(settings_notebook)
        settings_notebook.add(tab_frame, text='📊 Tab Thresholds')
        self._create_tab_settings(tab_frame)

    def _create_user_management(self, parent):
        """Create user management section"""
        try:
            content_frame = tk.Frame(parent, bg='white')
            content_frame.pack(fill='both', expand=True, padx=20, pady=20)
            
            # Header
            header = tk.Frame(content_frame, bg='#1976D2', height=40)
            header.pack(fill='x', pady=(0, 20))
            header.pack_propagate(False)
            
            tk.Label(
                header,
                text="User Management",
                font=('Segoe UI', 12, 'bold'),
                bg='#1976D2',
                fg='white'
            ).pack(expand=True)
            
            # Main container
            container = tk.Frame(content_frame, bg='white')
            container.pack(fill='both', expand=True)
            
            # Left side - User List
            list_frame = tk.Frame(container, bg='white', width=300)
            list_frame.pack(side='left', fill='y', padx=(0, 20))
            list_frame.pack_propagate(False)
            
            tk.Label(
                list_frame,
                text="Users:",
                font=('Segoe UI', 10, 'bold'),
                bg='white',
                anchor='w'
            ).pack(fill='x', pady=(0, 10))
            
            # User listbox with scrollbar
            list_container = tk.Frame(list_frame, bg='white')
            list_container.pack(fill='both', expand=True)
            
            scrollbar = tk.Scrollbar(list_container)
            scrollbar.pack(side='right', fill='y')
            
            self.user_listbox = tk.Listbox(
                list_container,
                yscrollcommand=scrollbar.set,
                font=('Segoe UI', 10),
                bg='#F5F5F5',
                selectbackground='#1976D2',
                selectforeground='white',
                height=15
            )
            self.user_listbox.pack(side='left', fill='both', expand=True)
            self.user_listbox.bind('<<ListboxSelect>>', self._on_user_select)
            
            scrollbar.config(command=self.user_listbox.yview)
            
            # Right side - User Form
            form_frame = tk.Frame(container, bg='white')
            form_frame.pack(side='right', fill='both', expand=True)
            
            tk.Label(
                form_frame,
                text="User Details:",
                font=('Segoe UI', 10, 'bold'),
                bg='white',
                anchor='w'
            ).pack(fill='x', pady=(0, 10))
            
            # Username
            tk.Label(
                form_frame,
                text="Username:",
                font=('Segoe UI', 9),
                bg='white',
                anchor='w'
            ).pack(fill='x', pady=(5, 2))
            
            self.username_var = tk.StringVar()
            username_entry = tk.Entry(
                form_frame,
                textvariable=self.username_var,
                font=('Segoe UI', 10),
                bg='#F5F5F5',
                relief='solid',
                bd=1
            )
            username_entry.pack(fill='x', pady=(0, 10))
            
            # Password
            tk.Label(
                form_frame,
                text="Password:",
                font=('Segoe UI', 9),
                bg='white',
                anchor='w'
            ).pack(fill='x', pady=(5, 2))
            
            self.password_var = tk.StringVar()
            password_entry = tk.Entry(
                form_frame,
                textvariable=self.password_var,
                show='●',
                font=('Segoe UI', 10),
                bg='#F5F5F5',
                relief='solid',
                bd=1
            )
            password_entry.pack(fill='x', pady=(0, 10))
            
            # Confirm Password
            tk.Label(
                form_frame,
                text="Confirm Password:",
                font=('Segoe UI', 9),
                bg='white',
                anchor='w'
            ).pack(fill='x', pady=(5, 2))
            
            self.confirm_password_var = tk.StringVar()
            confirm_entry = tk.Entry(
                form_frame,
                textvariable=self.confirm_password_var,
                show='●',
                font=('Segoe UI', 10),
                bg='#F5F5F5',
                relief='solid',
                bd=1
            )
            confirm_entry.pack(fill='x', pady=(0, 10))
            
            # Role
            tk.Label(
                form_frame,
                text="Role:",
                font=('Segoe UI', 9),
                bg='white',
                anchor='w'
            ).pack(fill='x', pady=(5, 2))
            
            self.role_var = tk.StringVar(value='viewer')
            role_frame = tk.Frame(form_frame, bg='white')
            role_frame.pack(fill='x', pady=(0, 20))
            
            roles = ['admin', 'operator', 'viewer']
            for role in roles:
                tk.Radiobutton(
                    role_frame,
                    text=role.capitalize(),
                    variable=self.role_var,
                    value=role,
                    bg='white',
                    font=('Segoe UI', 9)
                ).pack(side='left', padx=(0, 15))
            
            # Status label
            self.user_status_label = tk.Label(
                form_frame,
                text="",
                font=('Segoe UI', 9),
                bg='white',
                fg='#666',
                height=2
            )
            self.user_status_label.pack(fill='x', pady=(0, 10))
            
            # Buttons
            button_frame = tk.Frame(form_frame, bg='white')
            button_frame.pack(fill='x')
            
            tk.Button(
                button_frame,
                text="Add User",
                command=self._add_user,
                bg='#4CAF50',
                fg='white',
                font=('Segoe UI', 10, 'bold'),
                padx=15,
                pady=5,
                cursor='hand2'
            ).pack(side='left', padx=(0, 10))
            
            tk.Button(
                button_frame,
                text="Update User",
                command=self._update_user,
                bg='#2196F3',
                fg='white',
                font=('Segoe UI', 10, 'bold'),
                padx=15,
                pady=5,
                cursor='hand2'
            ).pack(side='left', padx=(0, 10))
            
            tk.Button(
                button_frame,
                text="Delete User",
                command=self._delete_user,
                bg='#F44336',
                fg='white',
                font=('Segoe UI', 10, 'bold'),
                padx=15,
                pady=5,
                cursor='hand2'
            ).pack(side='left')
            
            # Load users
            self._load_users()
            
        except Exception as e:
            print(f"❌ Create user management error: {e}")

    def _load_users(self):
        """Load users from database"""
        try:
            self.users = db_queries.get_all_users()
            self.user_listbox.delete(0, tk.END)
            
            for user in self.users:
                display_text = f"{user['username']} ({user['role']})"
                self.user_listbox.insert(tk.END, display_text)
                
        except Exception as e:
            print(f"❌ Load users error: {e}")

    def _on_user_select(self, event):
        """Handle user selection from list"""
        try:
            selection = self.user_listbox.curselection()
            if not selection:
                return
            
            index = selection[0]
            if index < len(self.users):
                user = self.users[index]
                self.selected_user_id = user['id']
                
                self.username_var.set(user['username'])
                self.role_var.set(user['role'])
                self.password_var.set('')
                self.confirm_password_var.set('')
                
                self.user_status_label.config(text=f"Selected: {user['username']}", fg='#2196F3')
                
        except Exception as e:
            print(f"❌ User select error: {e}")

    def _add_user(self):
        """Add new user"""
        try:
            username = self.username_var.get().strip()
            password = self.password_var.get()
            confirm_password = self.confirm_password_var.get()
            role = self.role_var.get()
            
            if not username:
                self.user_status_label.config(text="❌ Username required", fg='#F44336')
                return
            
            if not password:
                self.user_status_label.config(text="❌ Password required", fg='#F44336')
                return
            
            if password != confirm_password:
                self.user_status_label.config(text="❌ Passwords do not match", fg='#F44336')
                return
            
            if len(password) < 6:
                self.user_status_label.config(text="❌ Password must be at least 6 characters", fg='#F44336')
                return
            
            # Check if user exists
            if db_queries.user_exists(username):
                self.user_status_label.config(text="❌ Username already exists", fg='#F44336')
                return
            
            # Create user - Note: empty strings for full_name and email as per requirement
            success, message = db_queries.create_user(username, password, '', '', role)
            
            if success:
                self.user_status_label.config(text=f"✅ {message}", fg='#4CAF50')
                self._clear_user_form()
                self._load_users()
            else:
                self.user_status_label.config(text=f"❌ {message}", fg='#F44336')
                
        except Exception as e:
            self.user_status_label.config(text=f"❌ Error: {str(e)}", fg='#F44336')
            print(f"❌ Add user error: {e}")

    def _update_user(self):
        """Update selected user"""
        try:
            if not self.selected_user_id:
                self.user_status_label.config(text="❌ Select a user first", fg='#F44336')
                return
            
            username = self.username_var.get().strip()
            password = self.password_var.get()
            role = self.role_var.get()
            
            if not username:
                self.user_status_label.config(text="❌ Username required", fg='#F44336')
                return
            
            # Prepare updates
            updates = {'role': role}
            
            # Update user
            success, message = db_queries.update_user(self.selected_user_id, **updates)
            
            if success:
                # Change password if provided
                if password:
                    password_success, password_msg = db_queries.change_password(self.selected_user_id, password)
                    if password_success:
                        message += " Password updated."
                    else:
                        message += f" Password error: {password_msg}"
                
                self.user_status_label.config(text=f"✅ {message}", fg='#4CAF50')
                self._load_users()
            else:
                self.user_status_label.config(text=f"❌ {message}", fg='#F44336')
                
        except Exception as e:
            self.user_status_label.config(text=f"❌ Error: {str(e)}", fg='#F44336')
            
            print(f"❌ Update user error: {e}")
    def _delete_user(self):
            """Delete selected user"""
            try:
                if not self.selected_user_id:
                    self.user_status_label.config(text="❌ Select a user first", fg='#F44336')
                    return
                
                # Get current logged in user
                current_user = auth_manager.get_current_user()
                if current_user and current_user['id'] == self.selected_user_id:
                    self.user_status_label.config(text="❌ Cannot delete yourself", fg='#F44336')
                    return
                
                if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this user?"):
                    # Find user in list
                    user_index = next((i for i, u in enumerate(self.users) 
                                    if u['id'] == self.selected_user_id), None)
                    
                    if user_index is not None:
                        user = self.users[user_index]
                        
                        # Delete user (this would require a delete_user method in db_queries)
                        # For now, we'll just deactivate
                        success, message = db_queries.update_user(
                            self.selected_user_id, is_active=False
                        )
                        
                        if success:
                            self.user_status_label.config(
                                text=f"✅ User '{user['username']}' deactivated",
                                fg='#4CAF50'
                            )
                            self._clear_user_form()
                            self._load_users()
                        else:
                            self.user_status_label.config(text=f"❌ {message}", fg='#F44336')
                            
            except Exception as e:
                self.user_status_label.config(text=f"❌ Error: {str(e)}", fg='#F44336')
                print(f"❌ Delete user error: {e}")

    def _clear_user_form(self):
        """Clear user form"""
        self.selected_user_id = None
        self.username_var.set('')
        self.password_var.set('')
        self.confirm_password_var.set('')
        self.role_var.set('viewer')
        self.user_status_label.config(text='', fg='#666')

    def _create_global_settings(self, parent):
        """Create global settings section"""
        try:
            content_frame = tk.Frame(parent, bg=UIConstants.WHITE)
            content_frame.pack(fill='both', expand=True, padx=20, pady=20)
            
            settings_container = tk.Frame(content_frame, bg='#F5F5F5', relief='solid', bd=1)
            settings_container.pack(fill='both', expand=True, padx=10, pady=10)
            
            tk.Label(
                settings_container,
                text="Global Parameters",
                font=('Segoe UI', 12, 'bold'),
                bg='#F5F5F5',
                fg=UIConstants.SECONDARY_BLUE
            ).pack(pady=(10, 20))
            
            form_frame = tk.Frame(settings_container, bg='#F5F5F5')
            form_frame.pack(fill='x', padx=30, pady=10)
            
            # LC Calibration Frame
            lc_frame = tk.Frame(form_frame, bg='#F5F5F5')
            lc_frame.pack(fill='x', pady=10)
            
            tk.Label(
                lc_frame,
                text="LC Calibration Value:",
                font=('Segoe UI', 10, 'bold'),
                bg='#F5F5F5',
                width=25,
                anchor='w'
            ).pack(side='left')
            
            current_frame = tk.Frame(lc_frame, bg='#F5F5F5')
            current_frame.pack(side='left', padx=5)
            
            tk.Label(
                current_frame,
                text="Current:",
                font=('Segoe UI', 9),
                bg='#F5F5F5'
            ).pack(side='left')
            
            current_val = tk.Label(
                current_frame,
                text=f"{self.app_config.system_settings.lc_cal_value:.4f}",
                font=('Consolas', 10, 'bold'),
                bg='#F5F5F5',
                fg=UIConstants.SECONDARY_BLUE
            )
            current_val.pack(side='left', padx=5)
            
            input_frame = tk.Frame(lc_frame, bg='#F5F5F5')
            input_frame.pack(side='left', padx=10)
            
            def validate_lc_value(P):
                if P == "":
                    return True
                try:
                    value = float(P)
                    return 0.1 <= value <= 10.0
                except ValueError:
                    return False
            
            vcmd = (self.parent.register(validate_lc_value), '%P')
            
            lc_entry = tk.Entry(
                input_frame,
                textvariable=self.lc_cal_var,
                width=10,
                font=('Consolas', 10),
                validate='key',
                validatecommand=vcmd
            )
            lc_entry.pack(side='left')
            lc_entry.insert(0, f"{self.app_config.system_settings.lc_cal_value:.4f}")
            
            update_btn = tk.Button(
                input_frame,
                text="Update",
                command=lambda: self._update_lc_value(current_val),
                bg=UIConstants.SUCCESS_GREEN,
                fg=UIConstants.WHITE,
                font=('Segoe UI', 9, 'bold'),
                padx=15,
                pady=3,
                cursor='hand2'
            )
            update_btn.pack(side='left', padx=10)
    
            # Delay Frame
            delay_frame = tk.Frame(form_frame, bg='#F5F5F5')
            delay_frame.pack(fill='x', pady=10)
            
            tk.Label(
                delay_frame,
                text="Default Iteration Delay (s):",
                font=('Segoe UI', 10, 'bold'),
                bg='#F5F5F5',
                width=25,
                anchor='w'
            ).pack(side='left')
            
            def validate_delay(P):
                if P == "":
                    return True
                try:
                    value = float(P)
                    return 0.1 <= value <= 5.0
                except ValueError:
                    return False
            
            delay_vcmd = (self.parent.register(validate_delay), '%P')
            
            delay_entry = tk.Entry(
                delay_frame,
                textvariable=self.delay_var,
                width=10,
                font=('Consolas', 10),
                validate='key',
                validatecommand=delay_vcmd
            )
            delay_entry.pack(side='left', padx=5)
            delay_entry.insert(0, f"{self.app_config.system_settings.default_iteration_delay:.1f}")
            
            # Save Button Frame
            save_frame = tk.Frame(form_frame, bg='#F5F5F5')
            save_frame.pack(fill='x', pady=30)
            
            save_btn = tk.Button(
                save_frame,
                text="💾 Save Global Settings",
                command=self._save_global_settings,
                bg=UIConstants.SECONDARY_BLUE,
                fg=UIConstants.WHITE,
                font=('Segoe UI', 11, 'bold'),
                padx=30,
                pady=10,
                cursor='hand2',
                relief='raised',
                bd=2
            )
            save_btn.pack()
            
            self.global_status_label = tk.Label(
                save_frame,
                text="",
                font=('Segoe UI', 9),
                bg='#F5F5F5',
                fg='#666'
            )
            self.global_status_label.pack(pady=5)
            
        except Exception as e:
            print(f"❌ Create global settings error: {e}")
    
    def _create_device_settings(self, parent):
        """Create device IP settings section"""
        try:
            content_frame = tk.Frame(parent, bg=UIConstants.WHITE)
            content_frame.pack(fill='both', expand=True, padx=20, pady=20)
            
            settings_container = tk.Frame(content_frame, bg='#F5F5F5', relief='solid', bd=1)
            settings_container.pack(fill='both', expand=True, padx=10, pady=10)
            
            tk.Label(
                settings_container,
                text="Device IP Addresses",
                font=('Segoe UI', 12, 'bold'),
                bg='#F5F5F5',
                fg=UIConstants.SECONDARY_BLUE
            ).pack(pady=(10, 20))
            
            form_frame = tk.Frame(settings_container, bg='#F5F5F5')
            form_frame.pack(fill='x', padx=30, pady=10)
            
            self.ip_vars = {}
            
            for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
                if tab_id in self.app_config.tabs_config:
                    config = self.app_config.tabs_config[tab_id]
                    
                    tab_frame = tk.Frame(form_frame, bg='#F5F5F5')
                    tab_frame.pack(fill='x', pady=8)
                    
                    tk.Label(
                        tab_frame,
                        text=f"{tab_id}:",
                        font=('Segoe UI', 10, 'bold'),
                        bg='#F5F5F5',
                        width=8,
                        anchor='w'
                    ).pack(side='left')
                    
                    current_frame = tk.Frame(tab_frame, bg='#F5F5F5')
                    current_frame.pack(side='left', padx=5)
                    
                    tk.Label(
                        current_frame,
                        text="Current IP:",
                        font=('Segoe UI', 9),
                        bg='#F5F5F5'
                    ).pack(side='left')
                    
                    current_ip = tk.Label(
                        current_frame,
                        text=config.device_ip,
                        font=('Consolas', 10, 'bold'),
                        bg='#F5F5F5',
                        fg=UIConstants.SECONDARY_BLUE
                    )
                    current_ip.pack(side='left', padx=5)
                    
                    input_frame = tk.Frame(tab_frame, bg='#F5F5F5')
                    input_frame.pack(side='left', padx=10)
                    
                    ip_var = tk.StringVar(value=config.device_ip)
                    self.ip_vars[tab_id] = {
                        'var': ip_var,
                        'current_label': current_ip
                    }
                    
                    ip_entry = tk.Entry(
                        input_frame,
                        textvariable=ip_var,
                        width=15,
                        font=('Consolas', 10)
                    )
                    ip_entry.pack(side='left')
                    
                    update_btn = tk.Button(
                        input_frame,
                        text="Update",
                        command=lambda tid=tab_id, lbl=current_ip: self._update_device_ip(tid, lbl),
                        bg=UIConstants.SUCCESS_GREEN,
                        fg=UIConstants.WHITE,
                        font=('Segoe UI', 9, 'bold'),
                        padx=15,
                        pady=3,
                        cursor='hand2'
                    )
                    update_btn.pack(side='left', padx=10)
            
            # Save All Button
            save_all_frame = tk.Frame(form_frame, bg='#F5F5F5')
            save_all_frame.pack(fill='x', pady=30)
            
            save_all_btn = tk.Button(
                save_all_frame,
                text="💾 Save All Device Settings",
                command=self._save_all_device_settings,
                bg=UIConstants.PURPLE,
                fg=UIConstants.WHITE,
                font=('Segoe UI', 11, 'bold'),
                padx=30,
                pady=10,
                cursor='hand2',
                relief='raised',
                bd=2
            )
            save_all_btn.pack()
            
            self.device_status_label = tk.Label(
                save_all_frame,
                text="",
                font=('Segoe UI', 9),
                bg='#F5F5F5',
                fg='#666'
            )
            self.device_status_label.pack(pady=5)
            
        except Exception as e:
            print(f"❌ Create device settings error: {e}")
    
    def _create_tab_settings(self, parent):
        """Create per-tab threshold settings"""
        try:
            tab_settings_notebook = ttk.Notebook(parent)
            tab_settings_notebook.pack(fill='both', expand=True, padx=20, pady=20)
            
            for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
                if tab_id in self.app_config.tabs_config:
                    tab_frame = ttk.Frame(tab_settings_notebook)
                    tab_settings_notebook.add(tab_frame, text=tab_id)
                    self._create_tab_threshold_settings(tab_frame, tab_id)
            
            # Apply All Button
            apply_all_frame = tk.Frame(parent, bg=UIConstants.WHITE)
            apply_all_frame.pack(fill='x', padx=20, pady=(0, 20))
            
            apply_all_btn = tk.Button(
                apply_all_frame,
                text="💾 Apply All Tab Settings",
                command=self._apply_all_tab_settings,
                bg=UIConstants.PURPLE,
                fg=UIConstants.WHITE,
                font=('Segoe UI', 11, 'bold'),
                padx=30,
                pady=10,
                cursor='hand2',
                relief='raised',
                bd=2
            )
            apply_all_btn.pack()
            
            self.tab_status_label = tk.Label(
                apply_all_frame,
                text="",
                font=('Segoe UI', 9),
                bg=UIConstants.WHITE,
                fg='#666'
            )
            self.tab_status_label.pack(pady=5)
            
        except Exception as e:
            print(f"❌ Create tab settings error: {e}")
    
    def _create_tab_threshold_settings(self, parent, tab_id):
        """Create threshold settings for a specific tab"""
        try:
            config = self.app_config.tabs_config[tab_id]
            
            container = tk.Frame(parent, bg=UIConstants.WHITE)
            container.pack(fill='both', expand=True, padx=20, pady=20)
            
            tk.Label(
                container,
                text=f"{tab_id} - {config.device_ip}:{config.device_port}",
                font=('Segoe UI', 12, 'bold'),
                bg=UIConstants.WHITE,
                fg=UIConstants.SECONDARY_BLUE
            ).pack(anchor='w', pady=(0, 20))
            
            self.tab_threshold_vars[tab_id] = {}
            self.threshold_widgets[tab_id] = {}
            
            grid_frame = tk.Frame(container, bg=UIConstants.WHITE)
            grid_frame.pack(fill='both', expand=True)
            
            for i in range(4):
                grid_frame.grid_columnconfigure(i, weight=1)
            
            thresholds_config = [
                ("LC Max Limit:", 'lc_max_limit', config.lc_max_limit, 0, 0),
                ("Spark High (+):", 'spark_threshold_positive', config.spark_threshold_positive, 0, 1),
                ("Spark Low (-):", 'spark_threshold_negative', config.spark_threshold_negative, 0, 2),
                ("Voltage High:", 'voltage_high_warning', config.voltage_high_warning, 1, 0),
                ("Voltage Low:", 'voltage_low_warning', config.voltage_low_warning, 1, 1),
                ("Temp High:", 'temp_high_warning', config.temp_high_warning, 1, 2),
                ("Temp Low:", 'temp_low_warning', config.temp_low_warning, 1, 3),
                ("Iteration Delay:", 'iteration_delay', config.iteration_delay, 2, 0),
            ]
            
            for label, key, default_value, row, col in thresholds_config:
                frame = tk.Frame(grid_frame, bg=UIConstants.WHITE, relief='solid', bd=1, padx=10, pady=10)
                frame.grid(row=row, column=col, padx=5, pady=5, sticky='nsew')
                
                tk.Label(
                    frame,
                    text=label,
                    font=('Segoe UI', 9, 'bold'),
                    bg=UIConstants.WHITE,
                    anchor='w'
                ).pack(fill='x')
                
                value_frame = tk.Frame(frame, bg=UIConstants.WHITE)
                value_frame.pack(fill='x', pady=(5, 0))
                
                tk.Label(
                    value_frame,
                    text="Current:",
                    font=('Segoe UI', 8),
                    bg=UIConstants.WHITE
                ).pack(side='left')
                
                current_label = tk.Label(
                    value_frame,
                    text=f"{default_value:.3f}",
                    font=('Consolas', 9, 'bold'),
                    bg=UIConstants.WHITE,
                    fg=UIConstants.SUCCESS_GREEN
                )
                current_label.pack(side='left', padx=5)
                
                var = tk.DoubleVar(value=default_value)
                self.tab_threshold_vars[tab_id][key] = var
                
                entry = tk.Entry(
                    frame,
                    textvariable=var,
                    width=12,
                    font=('Consolas', 10),
                    justify='center'
                )
                entry.pack(pady=(5, 0))
                
                self.threshold_widgets[tab_id][key] = {
                    'current_label': current_label,
                    'entry': entry
                }
            
            # Apply Button
            apply_frame = tk.Frame(container, bg=UIConstants.WHITE)
            apply_frame.pack(fill='x', pady=(20, 0))
            
            apply_btn = tk.Button(
                apply_frame,
                text=f"Apply to {tab_id}",
                command=lambda tid=tab_id: self._apply_tab_settings(tid),
                bg=UIConstants.SECONDARY_BLUE,
                fg=UIConstants.WHITE,
                font=('Segoe UI', 10, 'bold'),
                padx=20,
                pady=5,
                cursor='hand2'
            )
            apply_btn.pack()
            
            status_label = tk.Label(
                apply_frame,
                text="",
                font=('Segoe UI', 8),
                bg=UIConstants.WHITE,
                fg='#666'
            )
            status_label.pack(pady=5)
            self.threshold_widgets[tab_id]['status_label'] = status_label
            
        except Exception as e:
            print(f"❌ Create tab threshold settings error for {tab_id}: {e}")
    
    def _create_lc_info(self, parent):
        """Create LC calculation info section with gain factor"""
        try:
            content_frame = tk.Frame(parent, bg=UIConstants.WHITE)
            content_frame.pack(fill='both', expand=True, padx=20, pady=20)
            
            info_text = """
LC CALCULATION FORMULA WITH GAIN FACTOR:

LC Value = decimal_value * 2.44 / gain_factor * LC_Calibration_Value

Where:
• decimal_value = Hexadecimal value converted to decimal
• 2.44 = Fixed scaling factor
• gain_factor = Current gain setting (1, 10, or 100)
• LC_Calibration_Value = User-configurable calibration factor

EXAMPLE:
If decimal_value = 1234
LC_Calibration_Value = 1.37
Gain_factor = 10
Then: LC = 1234 * 2.44 / 10 * 1.37 = 412.5

GAIN COMMANDS:
• SET GaiN:1   -> gain_factor = 1
• SET GaiN:10  -> gain_factor = 10
• SET GaiN:100 -> gain_factor = 100

USAGE:
1. LC Calibration Value affects ALL tabs and graphs
2. Gain factor affects ALL LC calculations
3. Changes apply immediately to new calculations
4. Existing data is NOT recalculated
5. Gain factor is updated when SET GaiN command is sent
6. Use SET GaiN:? to query current gain setting

VALID RANGES:
• LC Calibration: 0.1000 to 10.0000
• Default: 1.37
• Gain Factor: 1, 10, or 100
• Default Gain: 100

EFFECTS:
• Higher LC Calibration = Higher LC readings
• Lower LC Calibration = Lower LC readings
• Lower Gain Factor = Higher LC readings
• Higher Gain Factor = Lower LC readings
            """
            
            tk.Label(
                content_frame,
                text=info_text,
                font=('Consolas', 9),
                bg=UIConstants.WHITE,
                justify='left',
                anchor='w'
            ).pack(padx=10, pady=10, fill='both')
            
            # Current Settings Frame
            current_frame = tk.Frame(content_frame, bg='#E1BEE7', relief='solid', bd=1)
            current_frame.pack(fill='x', padx=10, pady=20)
            
            tk.Label(
                current_frame,
                text="Current Settings:",
                font=('Segoe UI', 10, 'bold'),
                bg='#E1BEE7'
            ).pack(pady=(10, 5))
            
            settings_text = f"""
LC Calibration Value: {self.app_config.system_settings.lc_cal_value:.4f}
Default Port: {self.app_config.system_settings.default_port}
Default Delay: {self.app_config.system_settings.default_iteration_delay:.1f}s
Note: Gain factor is displayed in each graph
            """
            
            tk.Label(
                current_frame,
                text=settings_text,
                font=('Consolas', 9),
                bg='#E1BEE7',
                justify='left'
            ).pack(padx=10, pady=(0, 10))
            
        except Exception as e:
            print(f"❌ Create LC info error: {e}")
    
    def _update_lc_value(self, current_val_label):
        """Update LC calibration value using config manager"""
        try:
            new_value = self.lc_cal_var.get().strip()
            if not new_value:
                self.global_status_label.config(text="❌ Please enter a value", fg=UIConstants.ERROR_RED)
                return
            
            value = float(new_value)
            
            if value < 0.1 or value > 10.0:
                self.global_status_label.config(
                    text="❌ Value must be between 0.1000 and 10.0000",
                    fg=UIConstants.ERROR_RED
                )
                return
            
            formatted_value = float(f"{value:.4f}")
            
            # Update using config manager
            success = config_manager.update_lc_cal_value(formatted_value)
            
            if success:
                # Update in-memory config
                self.app_config.system_settings.lc_cal_value = formatted_value
                current_val_label.config(text=f"{formatted_value:.4f}")
                
                self._update_all_tab_systems()
                
                self.global_status_label.config(
                    text=f"✅ LC calibration updated to {formatted_value:.4f}",
                    fg=UIConstants.SUCCESS_GREEN
                )
                
                print(f"✅ LC calibration value updated to {formatted_value:.4f}")
            else:
                self.global_status_label.config(
                    text="❌ Failed to save to config file",
                    fg=UIConstants.ERROR_RED
                )
            
        except ValueError:
            self.global_status_label.config(text="❌ Invalid number format", fg=UIConstants.ERROR_RED)
        except Exception as e:
            self.global_status_label.config(text=f"❌ Error: {str(e)}", fg=UIConstants.ERROR_RED)
            print(f"❌ Update LC value error: {e}")
    
    def _update_device_ip(self, tab_id: str, current_label):
        """Update device IP using config manager"""
        try:
            if tab_id not in self.ip_vars:
                return
            
            ip_var = self.ip_vars[tab_id]['var']
            new_ip = ip_var.get().strip()
            
            if not new_ip:
                self.device_status_label.config(
                    text=f"❌ {tab_id}: Please enter an IP address",
                    fg=UIConstants.ERROR_RED
                )
                return
            
            # Validate IP format
            try:
                socket.inet_aton(new_ip)
            except socket.error:
                self.device_status_label.config(
                    text=f"❌ {tab_id}: Invalid IP address format",
                    fg=UIConstants.ERROR_RED
                )
                return
            
            # Update using config manager
            success = config_manager.update_device_ip(tab_id, new_ip)
            
            if success:
                # Update in-memory config
                if tab_id in self.app_config.tabs_config:
                    self.app_config.tabs_config[tab_id].device_ip = new_ip
                    current_label.config(text=new_ip)
                
                self.device_status_label.config(
                    text=f"✅ {tab_id}: IP updated to {new_ip}",
                    fg=UIConstants.SUCCESS_GREEN
                )
                
                print(f"✅ {tab_id}: IP updated to {new_ip}")
            else:
                self.device_status_label.config(
                    text=f"❌ {tab_id}: Failed to save IP to config file",
                    fg=UIConstants.ERROR_RED
                )
            
        except Exception as e:
            self.device_status_label.config(
                text=f"❌ {tab_id}: Error: {str(e)}",
                fg=UIConstants.ERROR_RED
            )
            print(f"❌ Update device IP error for {tab_id}: {e}")
    
    def _save_all_device_settings(self):
        """Save all device IPs"""
        try:
            success_count = 0
            for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
                if tab_id in self.ip_vars:
                    ip_var = self.ip_vars[tab_id]['var']
                    new_ip = ip_var.get().strip()
                    
                    if new_ip:
                        try:
                            socket.inet_aton(new_ip)  # Validate IP
                            success = config_manager.update_device_ip(tab_id, new_ip)
                            if success:
                                success_count += 1
                                if tab_id in self.app_config.tabs_config:
                                    self.app_config.tabs_config[tab_id].device_ip = new_ip
                                    self.ip_vars[tab_id]['current_label'].config(text=new_ip)
                        except:
                            pass
            
            if success_count > 0:
                self.device_status_label.config(
                    text=f"✅ {success_count} device IP(s) saved successfully",
                    fg=UIConstants.SUCCESS_GREEN
                )
                print(f"✅ {success_count} device IP(s) saved")
            else:
                self.device_status_label.config(
                    text="⚠️ No valid IPs to save",
                    fg=UIConstants.WARNING_ORANGE
                )
            
        except Exception as e:
            self.device_status_label.config(
                text=f"❌ Error: {str(e)}",
                fg=UIConstants.ERROR_RED
            )
            print(f"❌ Save all device settings error: {e}")
    
    def _update_all_tab_systems(self):
        """Update all tab systems with new settings"""
        try:
            for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
                if tab_id in self.tab_manager.tab_panels:
                    panel = self.tab_manager.tab_panels[tab_id].get('panel')
                    if panel and hasattr(panel, 'alcon_system'):
                        panel.alcon_system.update_system_settings(self.app_config.system_settings)
                        print(f"✅ Updated system settings for {tab_id}")
        except Exception as e:
            print(f"❌ Update tab systems error: {e}")
    
    def _save_global_settings(self):
        """Save all global settings using config manager"""
        try:
            lc_value = self.lc_cal_var.get().strip()
            if lc_value:
                value = float(lc_value)
                if 0.1 <= value <= 10.0:
                    config_manager.update_lc_cal_value(float(f"{value:.4f}"))
                    self.app_config.system_settings.lc_cal_value = float(f"{value:.4f}")
            
            delay_value = self.delay_var.get().strip()
            if delay_value:
                delay = float(delay_value)
                if 0.1 <= delay <= 5.0:
                    self.app_config.system_settings.default_iteration_delay = delay
            
            errors = self.app_config.system_settings.validate()
            if errors:
                error_text = "\n".join(f"• {error}" for error in errors)
                self.global_status_label.config(
                    text=f"❌ Validation errors:\n{error_text}",
                    fg=UIConstants.ERROR_RED
                )
                return
            
            self._update_all_tab_systems()
            
            self.global_status_label.config(
                text="✅ All global settings saved successfully!",
                fg=UIConstants.SUCCESS_GREEN
            )
            
            print(f"✅ Global settings saved:")
            print(f"   • LC Calibration: {self.app_config.system_settings.lc_cal_value:.4f}")
            print(f"   • Iteration Delay: {self.app_config.system_settings.default_iteration_delay:.1f}s")
            
        except Exception as e:
            self.global_status_label.config(text=f"❌ Save error: {str(e)}", fg=UIConstants.ERROR_RED)
            print(f"❌ Save settings error: {e}")
    
    def _apply_tab_settings(self, tab_id):
        """Apply settings for a specific tab"""
        try:
            if tab_id not in self.tab_threshold_vars:
                return
            
            config = self.app_config.tabs_config[tab_id]
            vars_dict = self.tab_threshold_vars[tab_id]
            
            for key, var in vars_dict.items():
                try:
                    new_value = var.get()
                    
                    if key == 'lc_max_limit':
                        if 0.1 <= new_value <= 20.0:
                            setattr(config, key, new_value)
                    elif key == 'spark_threshold_positive' or key == 'spark_threshold_negative':
                        if -20.0 <= new_value <= 20.0:
                            setattr(config, key, new_value)
                    elif key == 'voltage_high_warning' or key == 'voltage_low_warning':
                        if 0.0 <= new_value <= 10.0:
                            setattr(config, key, new_value)
                    elif key == 'temp_high_warning' or key == 'temp_low_warning':
                        if -50.0 <= new_value <= 150.0:
                            setattr(config, key, new_value)
                    elif key == 'iteration_delay':
                        if 0.1 <= new_value <= 5.0:
                            setattr(config, key, new_value)
                    
                    if key in self.threshold_widgets[tab_id]:
                        widgets = self.threshold_widgets[tab_id][key]
                        if 'current_label' in widgets:
                            widgets['current_label'].config(text=f"{new_value:.3f}")
                
                except Exception as e:
                    print(f"❌ Error updating {key} for {tab_id}: {e}")
            
            if tab_id in self.tab_manager.tab_panels:
                panel = self.tab_manager.tab_panels[tab_id].get('panel')
                if panel and hasattr(panel, 'alcon_system'):
                    panel.alcon_system.set_thresholds(
                        config.lc_max_limit,
                        config.spark_threshold_positive,
                        config.spark_threshold_negative
                    )
            
            status_label = self.threshold_widgets[tab_id].get('status_label')
            if status_label:
                status_label.config(
                    text=f"✅ Settings applied to {tab_id}",
                    fg=UIConstants.SUCCESS_GREEN
                )
            
            print(f"✅ Applied settings to {tab_id}")
            
        except Exception as e:
            print(f"❌ Apply tab settings error for {tab_id}: {e}")
            status_label = self.threshold_widgets[tab_id].get('status_label')
            if status_label:
                status_label.config(
                    text=f"❌ Error: {str(e)}",
                    fg=UIConstants.ERROR_RED
                )
    
    def _apply_all_tab_settings(self):
        """Apply settings to all tabs"""
        try:
            for tab_id in ['CCU1', 'CCU2', 'CCU3', 'CCU4']:
                self._apply_tab_settings(tab_id)
            
            self.tab_status_label.config(
                text="✅ Settings applied to all tabs!",
                fg=UIConstants.SUCCESS_GREEN
            )
            
            print("✅ Applied settings to all tabs")
            
        except Exception as e:
            self.tab_status_label.config(
                text=f"❌ Error applying settings: {str(e)}",
                fg=UIConstants.ERROR_RED
            )
            print(f"❌ Apply all tab settings error: {e}")
