"""
login_gui.py - Login + Device Connection Check with Background Connect
"""

import tkinter as tk
from tkinter import ttk
from .auth_manager import auth_manager
import threading


class LoginWindow:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Ageing Voltage Monitor - Login")
        self.root.geometry("460x540")
        self.root.resizable(False, False)
        self.root.configure(bg="#F2F4F7")

        self.login_success = False
        self._connection_result = None       
        self._connection_done = False

        self.center_window()
        self.setup_style()
        self.create_ui()

        self.root.bind("<Return>", lambda e: self.attempt_login())
        self._start_background_connect()

    # ─────────────────────────────────────────────
    # LAYOUT HELPERS
    # ─────────────────────────────────────────────
    def center_window(self):
        self.root.update_idletasks()
        w, h = 460, 540
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Custom.TEntry",
            font=("Segoe UI", 11),
            padding=10,
            relief="flat"
        )
        style.configure(
            "Login.TButton",
            font=("Segoe UI", 12, "bold"),
            background="#1565C0",
            foreground="white",
            padding=12,
            borderwidth=0
        )
        style.map(
            "Login.TButton",
            background=[("active", "#0D47A1")]
        )
        style.configure(
            "Retry.TButton",
            font=("Segoe UI", 11, "bold"),
            background="#1565C0",
            foreground="white",
            padding=10,
            borderwidth=0
        )
        style.map(
            "Retry.TButton",
            background=[("active", "#0D47A1")]
        )

    # ─────────────────────────────────────────────
    # LOGIN SCREEN
    # ─────────────────────────────────────────────
    def create_ui(self):
        self.card = tk.Frame(self.root, bg="white")
        self.card.place(relx=0.5, rely=0.5, anchor="center", width=380, height=460)

        tk.Label(
            self.card, text="⚡",
            font=("Segoe UI", 42), bg="white", fg="#1565C0"
        ).pack(pady=(25, 5))

        tk.Label(
            self.card, text="Ageing Voltage Monitor",
            font=("Segoe UI", 16, "bold"), bg="white", fg="#1F2937"
        ).pack()

        tk.Label(
            self.card, text="Alcon Electronics Pvt Ltd",
            font=("Segoe UI", 9), bg="white", fg="#6B7280"
        ).pack(pady=(0, 30))

        # Username
        tk.Label(
            self.card, text="Username",
            font=("Segoe UI", 9, "bold"), bg="white", fg="#374151"
        ).pack(anchor="w", padx=40)

        self.username_var = tk.StringVar()
        ttk.Entry(
            self.card, textvariable=self.username_var, style="Custom.TEntry"
        ).pack(fill="x", padx=40, pady=(5, 15))

        # Password
        tk.Label(
            self.card, text="Password",
            font=("Segoe UI", 9, "bold"), bg="white", fg="#374151"
        ).pack(anchor="w", padx=40)

        self.password_var = tk.StringVar()
        self.password_entry = ttk.Entry(
            self.card, textvariable=self.password_var,
            show="●", style="Custom.TEntry"
        )
        self.password_entry.pack(fill="x", padx=40, pady=(5, 5))

        # Show password
        self.show_password = tk.BooleanVar()
        ttk.Checkbutton(
            self.card, text="Show password",
            variable=self.show_password, command=self.toggle_password
        ).pack(anchor="w", padx=40, pady=(0, 15))

        # Status
        self.status_label = tk.Label(
            self.card, text="",
            font=("Segoe UI", 9), bg="white", fg="#DC2626"
        )
        self.status_label.pack(pady=(0, 10))

        # Login Button
        self.login_btn = ttk.Button(
            self.card, text="Sign In",
            style="Login.TButton", command=self.attempt_login
        )
        self.login_btn.pack(fill="x", padx=40)

        # Footer
        tk.Label(
            self.card, text="Default credentials: admin / admin123",
            font=("Segoe UI", 8), bg="white", fg="#9CA3AF"
        ).pack(side="bottom", pady=15)

    def toggle_password(self):
        self.password_entry.config(
            show="" if self.show_password.get() else "●"
        )

    # ─────────────────────────────────────────────
    # LOGIN LOGIC
    # ─────────────────────────────────────────────
    def attempt_login(self):
        username = self.username_var.get().strip()
        password = self.password_var.get()

        if not username or not password:
            self.status_label.config(text="Username and password required")
            return

        self.login_btn.config(state="disabled")
        self.status_label.config(text="Authenticating...", fg="#F59E0B")
        self.root.update_idletasks()

        def do_login():
            success, msg = auth_manager.login(username, password)
            self.root.after(0, lambda: self.handle_login_result(success, msg))

        threading.Thread(target=do_login, daemon=True).start()

    def handle_login_result(self, success, message):
        if success:
            self.status_label.config(text="Login successful ✔", fg="#16A34A")
            self.root.after(600, self.show_connection_screen)
        else:
            self.login_btn.config(state="normal")
            self.status_label.config(text=message, fg="#DC2626")
            self.password_var.set("")

    # ─────────────────────────────────────────────
    # BACKGROUND CONNECT (login  parallel)
    # ─────────────────────────────────────────────
    def _start_background_connect(self):
        """Window open and quik  connect_all() backgroundin the start"""
        def _do_connect():
            try:
                from logic import AppConfig
                from connection.connection_controller import ConnectionController

                app_config = AppConfig()
                controller = ConnectionController(app_config)
                controller.connect_all(callback=self._on_background_connect_done)

            except Exception as e:
                print(f"❌ Background connect error: {e}")
                self._connection_result = {}
                self._connection_done = True

        threading.Thread(target=_do_connect, daemon=True, name="BgConnect").start()

    def _on_background_connect_done(self, results: dict):
        """connect_all() finish — result save """
        self._connection_result = results
        self._connection_done = True
        print(f"✅ Background connect done: {len(results)} devices checked")
    
    # ─────────────────────────────────────────────
    # CONNECTION SCREEN
    # ─────────────────────────────────────────────
    def show_connection_screen(self):
        """Login card लपवा, connection screen """
        self.card.place_forget()

        self.conn_card = tk.Frame(self.root, bg="white")
        self.conn_card.place(relx=0.5, rely=0.5, anchor="center", width=380, height=320)

        self.conn_icon_label = tk.Label(
            self.conn_card, text="🔌",
            font=("Segoe UI", 38), bg="white"
        )
        self.conn_icon_label.pack(pady=(40, 8))

        self.conn_title = tk.Label(
            self.conn_card, text="Connecting to Devices",
            font=("Segoe UI", 15, "bold"), bg="white", fg="#1F2937"
        )
        self.conn_title.pack()

        self.conn_status = tk.Label(
            self.conn_card, text="Please wait...",
            font=("Segoe UI", 10), bg="white", fg="#6B7280"
        )
        self.conn_status.pack(pady=(4, 20))

        self.device_list_frame = tk.Frame(self.conn_card, bg="white")
        self.device_list_frame.pack(pady=(0, 20))

        # Retry button 
        self.retry_btn = ttk.Button(
            self.conn_card, text="Retry Connection",
            style="Retry.TButton", command=self._retry_connection
        )
        

        self._anim_running = True
        self._animate_dots()

        
        if self._connection_done:
            self._anim_running = False
            self._handle_connection_results(self._connection_result)
        else:
            self._poll_connection_result()

    def _animate_dots(self):
        if not self._anim_running:
            return
        current = self.conn_status.cget("text")
        cycle = ["Please wait...", "Please wait. ..", "Please wait.. ."]
        if current in cycle:
            idx = cycle.index(current)
            self.conn_status.config(text=cycle[(idx + 1) % len(cycle)])
            self.root.after(500, self._animate_dots)

    def _poll_connection_result(self):
        """दर 200ms मध्ये check करा — background connect finish झालंय का?"""
        if self._connection_done:
            self._anim_running = False
            self._handle_connection_results(self._connection_result)
        else:
            self.root.after(200, self._poll_connection_result)

    def _retry_connection(self):
        """Retry दाबलंय — पुनंत background connect सुरू करा"""
        # UI reset करा
        self.retry_btn.place_forget()
        
        for widget in self.device_list_frame.winfo_children():
            widget.destroy()
        
        self.conn_icon_label.config(text="🔌")
        self.conn_title.config(text="Connecting to Devices", fg="#1F2937")
        self.conn_status.config(text="Please wait...", fg="#6B7280")

        # Connection status reset करा
        self._connection_done = False
        self._connection_result = None

        self._anim_running = True
        self._animate_dots()

        # पुन्हा background connect सुरू करा
        self._start_background_connect()
        self._poll_connection_result()

    # ─────────────────────────────────────────────
    # RESULTS HANDLING
    # ─────────────────────────────────────────────
    def _handle_connection_results(self, results: dict):
        self._anim_running = False

        connected = []
        failed = []

        for tab_id, (success, msg) in results.items():
            if success:
                connected.append((tab_id, msg))
            else:
                failed.append((tab_id, msg))

        # प्रत्येक device चा status दाखवा
        for tab_id, msg in connected:
            self._add_device_row(tab_id, msg, success=True)
        for tab_id, msg in failed:
            self._add_device_row(tab_id, msg, success=False)

        # ── सगळ्या cases मध्ये GUI उघडा ──
        if len(connected) == len(results) and len(connected) > 0:
            # सगळे connected
            self.conn_icon_label.config(text="✅")
            self.conn_title.config(text="All Devices Connected", fg="#16A34A")
            self.conn_status.config(
                text="Launching...",
                fg="#16A34A"
            )
        elif len(connected) > 0:
            # काही connected, काही नाही
            self.conn_icon_label.config(text="⚠️")
            self.conn_title.config(text="Partially Connected", fg="#F59E0B")
            self.conn_status.config(
                text=f"{len(connected)} connected, {len(failed)} failed — Launching...",
                fg="#F59E0B"
            )
        else:
            # कोणतेही connected नाही — तरी GUI उघडा
            self.conn_icon_label.config(text="⚠️")
            self.conn_title.config(text="No Devices Connected", fg="#F59E0B")
            self.conn_status.config(
                text="No devices reached — Opening app anyway...",
                fg="#F59E0B"
            )
            # Retry button दाखवा
            self.retry_btn.place(relx=0.5, rely=0.85, anchor="center", width=220)

        # सगळ्या cases मध्ये GUI उघडा
        self.login_success = True
        self.root.after(1200, self.root.destroy)

    def _add_device_row(self, tab_id: str, message: str, success: bool):
        row = tk.Frame(self.device_list_frame, bg="white")
        row.pack(fill="x", pady=2)

        icon  = "✅" if success else "❌"
        color = "#16A34A" if success else "#DC2626"

        tk.Label(
            row, text=icon,
            font=("Segoe UI", 11), bg="white", fg=color
        ).pack(side="left", padx=(0, 6))

        tk.Label(
            row, text=tab_id,
            font=("Segoe UI", 10, "bold"), bg="white", fg="#1F2937"
        ).pack(side="left")

        tk.Label(
            row, text=f"— {message}",
            font=("Segoe UI", 9), bg="white", fg="#6B7280"
        ).pack(side="left", padx=(4, 0))

    # ─────────────────────────────────────────────
    # ENTRY POINT
    # ─────────────────────────────────────────────
    def run(self):
        self.root.mainloop()
        return self.login_success