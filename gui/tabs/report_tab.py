"""
Fixed Report Tab with:

Threshold-based filtering from config

Red cube markers for spark AND LC threshold violations

Proper date range filtering

Loading animations

Config-based threshold lines on graphs (LC ONLY - Spark lines removed)

DB ID in data table

Fixed selection highlight issue - clears on popup close

Removed emoji warnings
"""
""" Fixed Report Tab with: Threshold-based filtering from config Red cube markers for spark AND LC threshold violations Proper date range filtering Loading animations Config-based threshold lines on graphs (LC ONLY - Spark lines removed) DB ID in data table Fixed selection highlight issue - clears on popup close Removed emoji warnings LIVE POPUP: Orange highlight follows cursor, popup graph re-plots in real-time """ 

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
from datetime import datetime, timedelta
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import numpy as np
import matplotlib.dates as mdates
from login.config_manager import config_manager
from logic import HexDataParser, AppConfig
from Database.core.queries import db_queries
from components.constants import UISettings

class LoadingAnimation:
    """Modern loading animation for data tables"""

    def __init__(self, tree, message="Loading data"):
        self.tree = tree
        self.message = message
        self.is_loading = False
        self.frame_index = 0
        self.loader_item = None

    def start(self):
        self.is_loading = True
        self.frame_index = 0
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.loader_item = self.tree.insert('', 'end', values=[''] * len(self.tree['columns']))
        self._animate()

    def _animate(self):
        if not self.is_loading:
            return
        symbol_index = self.frame_index % len(UISettings.LOADER_SYMBOLS)
        symbol = UISettings.LOADER_SYMBOLS[symbol_index]
        dots = '.' * ((self.frame_index // 4) % 4)
        loading_text = f" {symbol} {self.message}{dots} {symbol} "
        values = [''] * len(self.tree['columns'])
        values[0] = loading_text
        if self.loader_item and self.tree.exists(self.loader_item):
            try:
                self.tree.item(self.loader_item, values=values)
                self.tree.item(self.loader_item, tags=('loading',))
                self.tree.tag_configure('loading', background='#dbeafe',
                                       foreground='#1e40af', font=('Segoe UI', 10, 'bold'))
            except:
                pass
        self.frame_index += 1
        if self.is_loading:
            self.tree.after(UISettings.LOADER_SPEED, self._animate)

    def stop(self):
        self.is_loading = False
        if self.loader_item and self.tree.exists(self.loader_item):
            try:
                self.tree.delete(self.loader_item)
            except:
                pass
        self.loader_item = None


class AdvancedGraphNavigator:
    """
    FIXED: Popup graph FULLY RE-PLOTS as cursor moves.
    Orange selection span follows cursor live even when popup is open.
    """

    def __init__(self, fig, ax, canvas, data_callback, parent):
        self.fig = fig
        self.ax = ax
        self.canvas = canvas
        self.data_callback = data_callback
        self.parent = parent

        # Navigation
        self.original_xlim = None
        self.original_ylim = None
        self.selection_range = 50

        # Selection visuals
        self.selection_span = None
        self.selection_lines = []

        # Popup
        self.popup = None
        self.popup_fig = None
        self.popup_ax = None
        self.popup_canvas = None
        self.popup_info_label = None

        # Cursor tracking
        self.cursor_line_main = None
        self.current_cursor_point = None
        self.is_popup_open = False

        # Data cache
        self.cached_data = None

        # Connect events
        self._connect_events()
        self.canvas.get_tk_widget().after(100, self._store_original_limits)

    def _store_original_limits(self):
        self.original_xlim = self.ax.get_xlim()
        self.original_ylim = self.ax.get_ylim()

    def _connect_events(self):
        self.canvas.mpl_connect("button_press_event", self.on_press)
        self.canvas.mpl_connect("scroll_event", self.on_scroll)
        self.canvas.mpl_connect("motion_notify_event", self._on_mouse_move)
        self.canvas.mpl_connect("figure_leave_event", self.on_mouse_leave)

    # ------------------------------------------------------------------
    # MAIN MOUSE MOVE — single entry point for all cursor logic
    # ------------------------------------------------------------------
    def _on_mouse_move(self, event):
        if event.inaxes is None:
            return

        # Refresh data cache
        self.cached_data = self.data_callback()
        if not self.cached_data:
            return

        times = self.cached_data.get("times", [])
        if not times:
            return

        # Find closest index to mouse
        idx = self._find_closest_index(times, event.xdata)
        if idx is None:
            return

        # 1) Update red cursor line on main graph
        self._update_main_cursor(idx)

        # 2) Update orange selection span on main graph  ← ALWAYS follows cursor
        self._update_selection_span(idx)

        # 3) If popup is open → FULL re-plot of popup graph
        if self.is_popup_open and self.popup and self.popup.winfo_exists():
            self._replot_popup(idx)

    # ------------------------------------------------------------------
    # MAIN GRAPH: red cursor line
    # ------------------------------------------------------------------
    def _update_main_cursor(self, idx):
        times = self.cached_data.get("times", [])
        if idx >= len(times):
            return

        if self.cursor_line_main:
            try:
                self.cursor_line_main.remove()
            except:
                pass

        self.cursor_line_main = self.ax.axvline(
            times[idx], color='#FF0000', linestyle='-',
            linewidth=2.0, alpha=0.9, zorder=15
        )
        self.current_cursor_point = idx
        self.canvas.draw_idle()

    # ------------------------------------------------------------------
    # MAIN GRAPH: orange selection span (±selection_range)
    # ------------------------------------------------------------------
    def _update_selection_span(self, idx):
        times = self.cached_data.get("times", [])
        if not times or idx >= len(times):
            return

        start = max(0, idx - self.selection_range)
        end = min(len(times) - 1, idx + self.selection_range)

        # Remove old span
        if self.selection_span:
            try:
                self.selection_span.remove()
            except:
                pass

        self.selection_span = self.ax.axvspan(
            times[start], times[end],
            color="orange", alpha=0.2, zorder=5
        )

        # Remove old boundary lines
        for line in self.selection_lines:
            try:
                line.remove()
            except:
                pass
        self.selection_lines.clear()

        # New boundary lines
        left_line = self.ax.axvline(
            times[start], color="darkorange",
            linestyle="--", linewidth=1.5, alpha=0.6, zorder=6
        )
        right_line = self.ax.axvline(
            times[end], color="darkorange",
            linestyle="--", linewidth=1.5, alpha=0.6, zorder=6
        )
        self.selection_lines.extend([left_line, right_line])
        self.canvas.draw_idle()

    # ------------------------------------------------------------------
    # POPUP: full re-plot every time cursor moves (while popup is open)
    # ------------------------------------------------------------------
    def _replot_popup(self, center_idx):
        """Clear popup axes and re-draw everything for the new center."""
        times = self.cached_data.get("times", [])
        values = self.cached_data.get("values", {})
        if not times:
            return

        start = max(0, center_idx - self.selection_range)
        end = min(len(times) - 1, center_idx + self.selection_range)

        # ── clear ──
        self.popup_ax.clear()

        # ── plot all visible series inside [start, end] ──
        sel_times = times[start:end + 1]
        colors = UISettings.GRAPH_COLORS

        for i, (name, data_values) in enumerate(values.items()):
            if len(data_values) > end:
                self.popup_ax.plot(
                    sel_times,
                    data_values[start:end + 1],
                    linewidth=2.5,
                    label=name,
                    color=colors[i % len(colors)]
                )

        # ── boundary dashes ──
        self.popup_ax.axvline(sel_times[0],  color='darkorange', linestyle='--', linewidth=1.5, alpha=0.6)
        self.popup_ax.axvline(sel_times[-1], color='darkorange', linestyle='--', linewidth=1.5, alpha=0.6)

        # ── red cursor at center ──
        popup_local_idx = center_idx - start          # index relative to sel_times
        if 0 <= popup_local_idx < len(sel_times):
            self.popup_ax.axvline(
                sel_times[popup_local_idx],
                color='#FF0000', linestyle='-',
                linewidth=3, alpha=0.9, zorder=20
            )

        # ── style ──
        self.popup_ax.grid(True, alpha=0.3, linestyle='--')
        self.popup_ax.legend(fontsize=9, loc='best')

        self.popup_fig.tight_layout()
        self.popup_canvas.draw_idle()

        # ── info label ──
        self._update_info_label(center_idx)

    # ------------------------------------------------------------------
    # INFO LABEL (bottom of popup)
    # ------------------------------------------------------------------
    def _update_info_label(self, idx):
        if not self.cached_data:
            return
        times = self.cached_data.get("times", [])
        values = self.cached_data.get("values", {})
        if idx >= len(times):
            return

        t = times[idx]
        time_str = t.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3] if hasattr(t, "strftime") else str(t)

        info_text = f"Time: {time_str}\n"
        info_text += f"Index: {idx}    Range: +/- {self.selection_range} points\n\n"

        for name, data_values in values.items():
            if idx < len(data_values):
                info_text += f"  {name}: {data_values[idx]:.4f}\n"

        if self.popup_info_label:
            self.popup_info_label.config(text=info_text.strip())

    # ------------------------------------------------------------------
    # RIGHT-CLICK → open popup (first time) or just bring to front
    # ------------------------------------------------------------------
    def on_press(self, event):
        if event.inaxes is None:
            return
        if event.button == 3:  # right-click
            self.cached_data = self.data_callback()
            if not self.cached_data:
                return
            times = self.cached_data.get("times", [])
            if not times:
                return

            idx = self._find_closest_index(times, event.xdata)
            if idx is None:
                return

            # Update main visuals first
            self._update_main_cursor(idx)
            self._update_selection_span(idx)

            # Create popup if needed, then do initial plot
            if self.popup is None or not self.popup.winfo_exists():
                self._create_popup()

            # Initial plot
            self._replot_popup(idx)
            self.is_popup_open = True
            self.current_cursor_point = idx

            self.popup.lift()
            self.popup.focus_force()

    # ------------------------------------------------------------------
    # CREATE POPUP WINDOW (once)
    # ------------------------------------------------------------------
    def _create_popup(self):
        self.popup = tk.Toplevel(self.parent)
        self.popup.title("Data Zoom")
        self.popup.attributes('-topmost', True)

        # Position relative to main window
        main_x = self.parent.winfo_x()
        main_y = self.parent.winfo_y()
        self.popup.geometry(f"800x550+{main_x + 30}+{main_y + 30}")

        # Header
        header = tk.Frame(self.popup, bg=UISettings.SECONDARY_BLUE, height=45)
        header.pack(fill='x')

        tk.Label(
            header, text="Zoomed View  (follows cursor)",
            font=('Segoe UI', 10, 'bold'),
            bg=UISettings.SECONDARY_BLUE, fg=UISettings.WHITE
        ).pack(side='left', padx=10, pady=8)

        tk.Button(
            header, text="Close",
            command=self._safe_hide_popup,
            bg=UISettings.ERROR_RED, fg=UISettings.WHITE,
            font=('Segoe UI', 9), padx=10, pady=3
        ).pack(side='right', padx=10, pady=5)

        # Graph area
        graph_frame = tk.Frame(self.popup, bg=UISettings.WHITE)
        graph_frame.pack(fill='both', expand=True, padx=5, pady=5)

        self.popup_fig = Figure(figsize=(9, 5), dpi=100, facecolor='white')
        self.popup_ax = self.popup_fig.add_subplot(111)
        self.popup_canvas = FigureCanvasTkAgg(self.popup_fig, graph_frame)
        self.popup_canvas.get_tk_widget().pack(fill='both', expand=True)

        # Info panel
        info_frame = tk.Frame(self.popup, bg=UISettings.LIGHT_BLUE)
        info_frame.pack(fill='x', padx=5, pady=5)

        self.popup_info_label = tk.Label(
            info_frame, text="Move cursor over main graph...",
            font=('Segoe UI', 9),
            bg=UISettings.LIGHT_BLUE, fg=UISettings.PRIMARY_BLUE,
            justify='left', padx=10, pady=8
        )
        self.popup_info_label.pack(anchor='w')

        self.popup.protocol("WM_DELETE_WINDOW", self._safe_hide_popup)

    # ------------------------------------------------------------------
    # CLOSE POPUP
    # ------------------------------------------------------------------
    def _safe_hide_popup(self):
        self.is_popup_open = False
        if self.popup:
            try:
                self.popup.destroy()
            except:
                pass
            self.popup = None
            self.popup_fig = None
            self.popup_ax = None
            self.popup_canvas = None
            self.popup_info_label = None

        # Clear selection span on main graph
        if self.selection_span:
            try:
                self.selection_span.remove()
                self.selection_span = None
            except:
                pass
        for line in self.selection_lines:
            try:
                line.remove()
            except:
                pass
        self.selection_lines.clear()
        self.canvas.draw_idle()

    # ------------------------------------------------------------------
    # MOUSE LEAVES main graph area
    # ------------------------------------------------------------------
    def on_mouse_leave(self, event):
        # Remove red cursor line
        if self.cursor_line_main:
            try:
                self.cursor_line_main.remove()
                self.cursor_line_main = None
            except:
                pass

        # Only clear orange span if popup is closed
        if not self.is_popup_open:
            if self.selection_span:
                try:
                    self.selection_span.remove()
                    self.selection_span = None
                except:
                    pass
            for line in self.selection_lines:
                try:
                    line.remove()
                except:
                    pass
            self.selection_lines.clear()

        self.canvas.draw_idle()

    # ------------------------------------------------------------------
    # SCROLL ZOOM
    # ------------------------------------------------------------------
    def on_scroll(self, event):
        if event.inaxes is None or self.original_xlim is None:
            return
        scale = 0.95 if event.step > 0 else 1.05
        xlim = self.ax.get_xlim()
        ylim = self.ax.get_ylim()
        cx, cy = event.xdata, event.ydata
        w = (xlim[1] - xlim[0]) * scale
        h = (ylim[1] - ylim[0]) * scale
        self.ax.set_xlim(cx - w / 2, cx + w / 2)
        self.ax.set_ylim(cy - h / 2, cy + h / 2)
        self.canvas.draw_idle()

    def reset_zoom(self):
        if self.original_xlim and self.original_ylim:
            self.ax.set_xlim(self.original_xlim)
            self.ax.set_ylim(self.original_ylim)
            self.canvas.draw_idle()

    # ------------------------------------------------------------------
    # UTILITY
    # ------------------------------------------------------------------
    def _find_closest_index(self, times, x_pos):
        if not times:
            return None
        if hasattr(times[0], "timestamp"):
            times_num = mdates.date2num(times)
            x_pos_num = mdates.date2num(x_pos) if hasattr(x_pos, "timestamp") else x_pos
        else:
            times_num = [float(t) for t in times]
            x_pos_num = float(x_pos)
        return min(range(len(times_num)), key=lambda i: abs(times_num[i] - x_pos_num))


class ReportTab:
    """
    FIXED REPORT TAB with threshold-based filtering and visualization
    """

    def __init__(self, parent, tab_manager):
        self.parent = parent
        self.tab_manager = tab_manager
        self.capacitor_mapping = self._create_capacitor_mapping()

        # Single Capacitor Variables
        self.single_tab_var = tk.StringVar(value="CCU1")
        self.single_capacitor_var = tk.StringVar(value="1")
        self.single_from_date_var = tk.StringVar()
        self.single_to_date_var = tk.StringVar()
        self.single_data = []
        self.single_loader = None
        self.single_graph_params = {
            'LC': tk.BooleanVar(value=True),
            'Spark': tk.BooleanVar(value=False),
            'Voltage': tk.BooleanVar(value=False),
            'Temperature': tk.BooleanVar(value=False)
        }
        self.single_navigator = None

        # Multi-Channel Variables
        self.multi_ccu_var = tk.StringVar(value="CCU1")
        self.multi_channel_var = tk.StringVar(value="1")
        self.multi_from_date_var = tk.StringVar()
        self.multi_to_date_var = tk.StringVar()
        self.multi_data = []
        self.multi_loader = None
        self.multi_show_capacitors = {}
        for i in range(1, 9):
            self.multi_show_capacitors[i] = tk.BooleanVar(value=True)
        self.multi_show_voltage = tk.BooleanVar(value=True)
        self.multi_show_temperature = tk.BooleanVar(value=True)
        self.multi_navigator = None

        self._set_default_dates()

    def _get_device_thresholds(self, device_id):
        try:
            device_config = config_manager.get_device_config(device_id)
            return {
                'lc_min': device_config.get('lc_min_limit', 0.5),
                'lc_max': device_config.get('lc_max_limit', 10.0),
                'spark_positive': device_config.get('spark_threshold_positive', 7.5),
                'spark_negative': device_config.get('spark_threshold_negative', -7.5)
            }
        except Exception as e:
            print(f"Get thresholds error: {e}")
            return {
                'lc_min': 0.5, 'lc_max': 10.0,
                'spark_positive': 7.5, 'spark_negative': -7.5
            }

    def _set_default_dates(self):
        today = datetime.now()
        yesterday = today - timedelta(hours=24)
        date_str = yesterday.strftime("%Y-%m-%d %H:%M")
        self.single_from_date_var.set(date_str)
        self.single_to_date_var.set(today.strftime("%Y-%m-%d %H:%M"))
        self.multi_from_date_var.set(date_str)
        self.multi_to_date_var.set(today.strftime("%Y-%m-%d %H:%M"))

    def _create_capacitor_mapping(self):
        mapping = {}
        cap_number = 1
        for ccu in range(1, 5):
            for channel in range(1, 13):
                for cap_index in range(8):
                    mapping[cap_number] = {
                        'ccu': ccu, 'channel': channel, 'cap_index': cap_index,
                        'label': f"CCU{ccu} CH{channel} Cap{cap_index + 1}"
                    }
                    cap_number += 1
        return mapping

    def create_tab(self, notebook):
        try:
            main_report_frame = ttk.Frame(notebook)
            notebook.add(main_report_frame, text='Reports')
            self.sub_notebook = ttk.Notebook(main_report_frame)
            self.sub_notebook.pack(fill='both', expand=True, padx=5, pady=5)
            self._create_single_capacitor_tab()
            self._create_multi_channel_tab()
            return main_report_frame
        except Exception as e:
            print(f"Error creating report tab: {e}")
            return None

    # ========================================
    # SINGLE CAPACITOR TAB
    # ========================================
    def _create_single_capacitor_tab(self):
        frame = ttk.Frame(self.sub_notebook)
        self.sub_notebook.add(frame, text='Single Capacitor')
        self._create_single_filter_panel(frame)
        self.single_inner_notebook = ttk.Notebook(frame)
        self.single_inner_notebook.pack(fill='both', expand=True, padx=5, pady=5)

        data_frame = ttk.Frame(self.single_inner_notebook)
        self.single_inner_notebook.add(data_frame, text='Data Table')
        self._create_single_data_table(data_frame)

        graph_frame = ttk.Frame(self.single_inner_notebook)
        self.single_inner_notebook.add(graph_frame, text='Graph View')
        self._create_single_graph(graph_frame)

    def _create_single_filter_panel(self, parent):
        filter_container = tk.Frame(parent, bg=UISettings.WHITE, relief='ridge', bd=1)
        filter_container.pack(fill='x', padx=10, pady=(10, 5))

        control_frame = tk.Frame(filter_container, bg=UISettings.SECONDARY_BLUE, height=UISettings.CONTROL_HEIGHT)
        control_frame.pack(fill='x')
        control_frame.pack_propagate(False)

        row = tk.Frame(control_frame, bg=UISettings.SECONDARY_BLUE)
        row.pack(side='left', padx=20, pady=5)

        tk.Label(row, text="Device:", bg=UISettings.SECONDARY_BLUE, fg=UISettings.WHITE,
                 font=UISettings.BUTTON_FONT).pack(side='left', padx=(0, 5))
        ttk.Combobox(row, textvariable=self.single_tab_var,
                     values=["CCU1", "CCU2", "CCU3", "CCU4"],
                     state="readonly", width=8, font=UISettings.NORMAL_FONT).pack(side='left', padx=(0, 15))
        tk.Label(row, text="Capacitor:", bg=UISettings.SECONDARY_BLUE, fg=UISettings.WHITE,
                    font=UISettings.BUTTON_FONT).pack(side='left', padx=(0, 5))
        cap_combo = ttk.Combobox(row, textvariable=self.single_capacitor_var,
                                    values=[str(i) for i in range(1, 97)],
                                    state="readonly", width=8, font=UISettings.NORMAL_FONT)
        cap_combo.pack(side='left', padx=(0, 15))
            
            # FIX: Use double angle brackets for virtual events
        cap_combo.bind('<<ComboboxSelected>>', lambda e: self._update_single_cap_info()) 
        self.single_cap_info = tk.Label(row, text="", font=UISettings.BUTTON_FONT,
                                                bg=UISettings.WHITE, fg=UISettings.PRIMARY_BLUE,
                                                padx=10, pady=2, relief='solid', bd=1)
        self.single_cap_info.pack(side='left', padx=(0, 15))

        tk.Label(row, text="From:", bg=UISettings.SECONDARY_BLUE, fg=UISettings.WHITE,
                 font=UISettings.BUTTON_FONT).pack(side='left', padx=(0, 5))
        ttk.Entry(row, textvariable=self.single_from_date_var, width=16,
                  font=UISettings.NORMAL_FONT).pack(side='left', padx=(0, 10))

        tk.Label(row, text="To:", bg=UISettings.SECONDARY_BLUE, fg=UISettings.WHITE,
                 font=UISettings.BUTTON_FONT).pack(side='left', padx=(0, 5))
        ttk.Entry(row, textvariable=self.single_to_date_var, width=16,
                  font=UISettings.NORMAL_FONT).pack(side='left', padx=(0, 10))

        tk.Label(row, text="Quick:", bg=UISettings.SECONDARY_BLUE, fg=UISettings.WHITE,
                 font=UISettings.BUTTON_FONT).pack(side='left', padx=(0, 5))
        for text, hours in [("1H", 1), ("6H", 6), ("12H", 12), ("24H", 24)]:
            tk.Button(row, text=text, command=lambda h=hours: self._set_single_preset(h),
                      bg=UISettings.WHITE, fg=UISettings.PRIMARY_BLUE,
                      font=UISettings.SMALL_FONT, padx=8, pady=1, relief='raised').pack(side='left', padx=2)

        btn_frame = tk.Frame(control_frame, bg=UISettings.SECONDARY_BLUE)
        btn_frame.pack(side='right', padx=15, pady=5)
        tk.Button(btn_frame, text="Load", command=self._load_single_data,
                  bg=UISettings.WHITE, fg=UISettings.PRIMARY_BLUE,
                  font=UISettings.BUTTON_FONT, padx=15, pady=6, relief='raised').pack(side='left', padx=3)
        tk.Button(btn_frame, text="Export", command=self._export_single_data,
                  bg=UISettings.WHITE, fg=UISettings.SUCCESS_GREEN,
                  font=UISettings.BUTTON_FONT, padx=12, pady=6, relief='raised').pack(side='left', padx=3)
        tk.Button(btn_frame, text="Clear", command=self._clear_single_data,
                  bg=UISettings.WHITE, fg=UISettings.ERROR_RED,
                  font=UISettings.BUTTON_FONT, padx=12, pady=6, relief='raised').pack(side='left', padx=3)

        self._update_single_cap_info()

    def _create_single_graph(self, parent):
        header = tk.Frame(parent, bg=UISettings.LIGHT_BLUE, height=UISettings.HEADER_HEIGHT)
        header.pack(fill='x')
        header.pack_propagate(False)

        tk.Label(header, text="Capacitor Analysis Graph", font=UISettings.SUBHEADER_FONT,
                 bg=UISettings.LIGHT_BLUE, fg=UISettings.PRIMARY_BLUE).pack(side='left', padx=15, pady=10)

        param_frame = tk.Frame(header, bg=UISettings.LIGHT_BLUE)
        param_frame.pack(side='left', padx=20)
        tk.Label(param_frame, text="Show:", bg=UISettings.LIGHT_BLUE,
                 font=UISettings.BUTTON_FONT).pack(side='left', padx=(0, 8))
        for param, var in self.single_graph_params.items():
            tk.Checkbutton(param_frame, text=param, variable=var,
                           command=self._update_single_graph,
                           bg=UISettings.LIGHT_BLUE, font=UISettings.NORMAL_FONT).pack(side='left', padx=5)

        btn_frame = tk.Frame(header, bg=UISettings.LIGHT_BLUE)
        btn_frame.pack(side='right', padx=15)
        for text, command, color in [("Refresh", self._update_single_graph, UISettings.PRIMARY_BLUE),
                                     ("Reset Zoom", self._reset_single_zoom, UISettings.WARNING_ORANGE),
                                     ("Save Graph", self._save_single_graph, UISettings.SUCCESS_GREEN)]:
            tk.Button(btn_frame, text=text, command=command,
                      bg=UISettings.WHITE, fg=color,
                      font=UISettings.NORMAL_FONT, padx=8, pady=4, relief='raised').pack(side='left', padx=2)

        graph_container = tk.Frame(parent, bg=UISettings.WHITE)
        graph_container.pack(fill='both', expand=True, padx=5, pady=5)

        self.single_fig = Figure(figsize=(15, 10), dpi=100, facecolor=UISettings.WHITE)
        self.single_ax = self.single_fig.add_subplot(111)
        self.single_ax2 = self.single_ax.twinx()
        self.single_canvas = FigureCanvasTkAgg(self.single_fig, master=graph_container)
        self.single_canvas.get_tk_widget().pack(fill='both', expand=True)

        toolbar_frame = tk.Frame(graph_container)
        toolbar_frame.pack(side='bottom', fill='x')
        NavigationToolbar2Tk(self.single_canvas, toolbar_frame)
        self._show_single_placeholder()

    def _show_single_placeholder(self):
        self.single_fig.clear()
        self.single_ax = self.single_fig.add_subplot(111)
        self.single_ax.text(0.5, 0.5,
                            'No Data Loaded\n\n'
                            'Select Device, Capacitor & Date Range\n'
                            'Then Click "Load"\n\n'
                            'Graph Controls:\n'
                            '  Right-click to open zoomed popup\n'
                            '  Move cursor  popup follows live\n'
                            '  Scroll to zoom in/out',
                            ha='center', va='center', fontsize=12,
                            color=UISettings.GRAY_MEDIUM,
                            bbox=dict(boxstyle='round', facecolor=UISettings.LIGHT_BLUE, alpha=0.5))
        self.single_ax.axis('off')
        self.single_canvas.draw()

    def _create_single_data_table(self, parent):
        header = tk.Frame(parent, bg=UISettings.LIGHT_BLUE, height=40)
        header.pack(fill='x')
        tk.Label(header, text="Data Records", font=UISettings.SUBHEADER_FONT,
                 bg=UISettings.LIGHT_BLUE, fg=UISettings.PRIMARY_BLUE).pack(side='left', padx=15, pady=8)
        self.single_data_info = tk.Label(header, text="No data loaded", font=UISettings.BUTTON_FONT,
                                         bg=UISettings.LIGHT_BLUE, fg=UISettings.GRAY_DARK)
        self.single_data_info.pack(side='right', padx=15)

        tree_frame = tk.Frame(parent)
        tree_frame.pack(fill='both', expand=True, padx=5, pady=5)

        columns = ['#', 'DB ID', 'Timestamp', 'LC Value', 'Spark Value', 'Voltage (V)', 'Temperature (°C)']
        self.single_tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=35)
        column_widths = {'#': 60, 'DB ID': 80, 'Timestamp': 180, 'LC Value': 100,
                         'Spark Value': 100, 'Voltage (V)': 100, 'Temperature (°C)': 120}
        for col in columns:
            self.single_tree.heading(col, text=col)
            self.single_tree.column(col, width=column_widths.get(col, 120), anchor='center')

        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.single_tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.single_tree.xview)
        self.single_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.single_tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        self.single_loader = LoadingAnimation(self.single_tree, "Loading capacitor data")

    def _update_single_cap_info(self, event=None):
        try:
            cap_no = int(self.single_capacitor_var.get())
            if cap_no in self.capacitor_mapping:
                self.single_cap_info.config(text=self.capacitor_mapping[cap_no]['label'])
        except:
            self.single_cap_info.config(text="Select capacitor")

    def _set_single_preset(self, hours):
        now = datetime.now()
        past = now - timedelta(hours=hours)
        self.single_from_date_var.set(past.strftime("%Y-%m-%d %H:%M"))
        self.single_to_date_var.set(now.strftime("%Y-%m-%d %H:%M"))

    def _get_single_graph_data(self):
        if not self.single_data:
            return None
        times = [d['timestamp'] for d in self.single_data]
        values = {}
        if self.single_graph_params['LC'].get():
            values['LC (mA)'] = [d['lc_value'] or 0 for d in self.single_data]
        if self.single_graph_params['Voltage'].get():
            values['Voltage (V)'] = [d['voltage'] or 0 for d in self.single_data]
        if self.single_graph_params['Temperature'].get():
            values['Temp (°C)'] = [d['temperature'] or 0 for d in self.single_data]
        return {'times': times, 'values': values}

    def _load_single_data(self):
        try:
            tab_id = self.single_tab_var.get()
            cap_no = int(self.single_capacitor_var.get())
            thresholds = self._get_device_thresholds(tab_id)

            from_date = datetime.strptime(self.single_from_date_var.get(), "%Y-%m-%d %H:%M")
            to_date = datetime.strptime(self.single_to_date_var.get(), "%Y-%m-%d %H:%M")
            if from_date >= to_date:
                messagebox.showerror("Error", "From date must be before To date")
                return

            self.single_cap_info.config(text="Loading...", fg=UISettings.WARNING_ORANGE)
            self.single_loader.start()
            self.single_inner_notebook.select(0)

            def fetch_data():
                try:
                    records = db_queries.get_device_readings(
                        device_id=tab_id, start_time=from_date, end_time=to_date
                    )
                    print(f"DB Query Result: {len(records)} records fetched for {tab_id}")

                    if not records:
                        self.parent.after(0, lambda: self.single_loader.stop())
                        self.parent.after(0, lambda: messagebox.showinfo("No Data", "No records found for the selected date range"))
                        self.parent.after(0, lambda: self._update_single_cap_info())
                        return

                    capacitor_data = []
                    app_config = AppConfig()
                    parser = HexDataParser(app_config.system_settings)

                    for db_record in records:
                        try:
                            record_time = db_record['timestamp']
                            if record_time < from_date or record_time > to_date:
                                continue

                            parsed = parser.parse_hex_response(db_record['raw_hex_response'])
                            graph1 = parsed.get("graph1", {})
                            graph_index = cap_no + 1
                            graph_data = parsed.get(f"graph{graph_index}", {})

                            lc_val = graph_data.get('lc_value')
                            spark_val = graph_data.get('spark_value')

                            lc_alert = False
                            spark_alert = False
                            if lc_val is not None:
                                lc_alert = (lc_val > thresholds['lc_max'] or lc_val < thresholds['lc_min'])
                            if spark_val is not None:
                                spark_alert = (spark_val > thresholds['spark_positive'] or spark_val < thresholds['spark_negative'])

                            capacitor_data.append({
                                'db_id': db_record.get('id', 'N/A'),
                                'timestamp': record_time,
                                'lc_value': lc_val,
                                'spark_value': spark_val,
                                'voltage': graph1.get('voltage_v'),
                                'temperature': graph1.get('temperature_c'),
                                'lc_alert': lc_alert,
                                'spark_alert': spark_alert
                            })
                        except Exception as parse_error:
                            print(f"Error parsing record: {parse_error}")
                            continue

                    capacitor_data.sort(key=lambda x: x['timestamp'])
                    print(f"Parsed Data: {len(capacitor_data)} records")

                    self.parent.after(0, lambda: self.single_loader.stop())
                    self.parent.after(0, lambda: self._update_single_views(capacitor_data, thresholds))

                except Exception as e:
                    print(f"Fetch error: {e}")
                    import traceback
                    traceback.print_exc()
                    self.parent.after(0, lambda: self.single_loader.stop())
                    self.parent.after(0, lambda: messagebox.showerror("Error", f"Failed to load data:\n{str(e)}"))
                    self.parent.after(0, lambda: self._update_single_cap_info())

            threading.Thread(target=fetch_data, daemon=True).start()

        except ValueError as ve:
            messagebox.showerror("Error", f"Invalid date format. Use: YYYY-MM-DD HH:MM\n{str(ve)}")
            self._update_single_cap_info()
        except Exception as e:
            messagebox.showerror("Error", f"Invalid parameters:\n{str(e)}")
            self._update_single_cap_info()

    def _update_single_views(self, data, thresholds):
        try:
            if not data:
                messagebox.showwarning("No Data", "No data found in the selected range")
                self._update_single_cap_info()
                return

            self.single_data = data
            self.current_thresholds = thresholds

            for item in self.single_tree.get_children():
                self.single_tree.delete(item)

            for idx, d in enumerate(data, 1):
                ts = d['timestamp']
                self.single_tree.insert('', 'end', values=(
                    idx,
                    d['db_id'],
                    ts.strftime("%Y-%m-%d %H:%M:%S"),
                    f"{d['lc_value']:.4f}" if d['lc_value'] is not None else "N/A",
                    f"{d['spark_value']:.2f}" if d['spark_value'] is not None else "N/A",
                    f"{d['voltage']:.3f}" if d['voltage'] is not None else "N/A",
                    f"{d['temperature']:.1f}" if d['temperature'] is not None else "N/A"
                ))

            cap_no = int(self.single_capacitor_var.get())
            cap_info = self.capacitor_mapping[cap_no]
            self.single_data_info.config(
                text=f"{len(data):,} records | {cap_info['label']} | {self.single_from_date_var.get()} to {self.single_to_date_var.get()}")
            self.single_cap_info.config(text=f"{len(data):,} records", fg=UISettings.SUCCESS_GREEN)

            self._update_single_graph()
            self.single_inner_notebook.select(1)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to update views:\n{str(e)}")
            self._update_single_cap_info()

    def _update_single_graph(self):
        if not self.single_data:
            self._show_single_placeholder()
            return
        try:
            self.single_fig.clear()
            self.single_ax = self.single_fig.add_subplot(111)
            self.single_ax2 = self.single_ax.twinx()

            times = [d['timestamp'] for d in self.single_data]

            # LC line
            if self.single_graph_params['LC'].get():
                lc_values = [d['lc_value'] or 0 for d in self.single_data]
                self.single_ax.plot(times, lc_values, label='LC Current (mA)',
                                    color='#2196F3', linewidth=2)

                # Spark alert cubes on LC line
                if hasattr(self, 'current_thresholds') and self.single_graph_params['Spark'].get():
                    spark_alert_times = []
                    spark_alert_values = []
                    for d in self.single_data:
                        if d.get('spark_alert', False) and d['lc_value'] is not None:
                            spark_alert_times.append(d['timestamp'])
                            spark_alert_values.append(d['lc_value'])

                    if spark_alert_times:
                        self.single_ax.scatter(
                            spark_alert_times, spark_alert_values,
                            marker='s', s=100,
                            color=UISettings.LC_ALERT_COLOR,
                            label='Spark Alert', zorder=11,
                            edgecolors='darkred', linewidths=2
                        )

            # Voltage / Temperature on secondary axis
            if self.single_graph_params['Voltage'].get():
                self.single_ax2.plot(times, [d['voltage'] or 0 for d in self.single_data],
                                     label='Voltage (V)', color='#4CAF50', linewidth=2, linestyle='--')
            if self.single_graph_params['Temperature'].get():
                self.single_ax2.plot(times, [d['temperature'] or 0 for d in self.single_data],
                                     label='Temperature (°C)', color='#FF9800', linewidth=2, linestyle=':')

            # LC threshold lines
            if hasattr(self, 'current_thresholds'):
                th = self.current_thresholds
                self.single_ax.axhline(y=th['lc_min'], color='blue', linestyle=':',
                                       alpha=0.5, linewidth=1.5, label=f"LC Min ({th['lc_min']:.1f})")
                self.single_ax.axhline(y=th['lc_max'], color='red', linestyle='--',
                                       alpha=0.5, linewidth=1.5, label=f"LC Max ({th['lc_max']:.1f})")

            # Title
            cap_no = int(self.single_capacitor_var.get())
            cap_info = self.capacitor_mapping[cap_no]
            device = self.single_tab_var.get()
            self.single_ax.set_title(
                f"{device} - {cap_info['label']} | {self.single_from_date_var.get()} to {self.single_to_date_var.get()} | {len(self.single_data)} records",
                fontsize=13, fontweight='bold', pad=15)

            self.single_ax.set_xlabel('Time', fontsize=11, fontweight='bold')
            self.single_ax.set_ylabel('Current (mA)', fontsize=11, color='#2196F3', fontweight='bold')
            self.single_ax2.set_ylabel('Voltage / Temperature', fontsize=11, color='#4CAF50', fontweight='bold')
            self.single_ax.grid(True, alpha=0.3, linestyle='--')

            # Combined legend (deduplicated)
            lines1, labels1 = self.single_ax.get_legend_handles_labels()
            lines2, labels2 = self.single_ax2.get_legend_handles_labels()
            seen = set()
            unique_lines, unique_labels = [], []
            for line, label in zip(lines1 + lines2, labels1 + labels2):
                if label not in seen:
                    seen.add(label)
                    unique_lines.append(line)
                    unique_labels.append(label)
            if unique_lines:
                self.single_ax.legend(unique_lines, unique_labels, loc='best', fontsize=9, framealpha=0.9)

            self.single_fig.tight_layout()
            self.single_canvas.draw()

            # Attach navigator (handles popup + cursor)
            self.single_navigator = AdvancedGraphNavigator(
                self.single_fig, self.single_ax, self.single_canvas,
                self._get_single_graph_data, self.parent
            )

        except Exception as e:
            print(f"Error updating graph: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("Graph Error", f"Failed to update graph:\n{str(e)}")

    def _reset_single_zoom(self):
        if self.single_navigator:
            self.single_navigator.reset_zoom()
        else:
            self._update_single_graph()

    def _save_single_graph(self):
        if not self.single_data:
            messagebox.showwarning("No Data", "No graph to save")
            return
        cap_no = int(self.single_capacitor_var.get())
        filename = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png"), ("JPEG Image", "*.jpg"), ("PDF", "*.pdf")],
            initialfile=f"Capacitor{cap_no}_Graph.png"
        )
        if filename:
            try:
                self.single_fig.savefig(filename, dpi=300, bbox_inches='tight')
                messagebox.showinfo("Success", f"Graph saved successfully!\n\n{filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save graph:\n{str(e)}")

    def _export_single_data(self):
        if not self.single_data:
            messagebox.showwarning("No Data", "No data to export")
            return
        try:
            import pandas as pd
            cap_no = int(self.single_capacitor_var.get())
            filename = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel Workbook", "*.xlsx"), ("CSV File", "*.csv")],
                initialfile=f"Capacitor_{cap_no}_Data.xlsx"
            )
            if not filename:
                return

            export_data = []
            for idx, d in enumerate(self.single_data, 1):
                export_data.append({
                    'Sr_No': idx,
                    'Timestamp': d['timestamp'].strftime("%Y-%m-%d %H:%M:%S"),
                    'LC_Value_mA': d['lc_value'],
                    'Spark_Value': d['spark_value'],
                    'Voltage_V': d['voltage'],
                    'Temperature_C': d['temperature'],
                    'LC_Alert': 'YES' if d.get('lc_alert', False) else 'NO',
                    'Spark_Alert': 'YES' if d.get('spark_alert', False) else 'NO'
                })

            df = pd.DataFrame(export_data)
            if filename.endswith('.csv'):
                df.to_csv(filename, index=False)
            else:
                df.to_excel(filename, index=False, engine='openpyxl')
            messagebox.showinfo("Success", f"Data exported successfully!\n\n{len(self.single_data):,} records saved to:\n{filename}")
        except ImportError:
            messagebox.showerror("Error", "pandas library required. Install with: pip install pandas openpyxl")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export data:\n{str(e)}")

    def _clear_single_data(self):
        if not self.single_data:
            return
        if messagebox.askyesno("Confirm Clear", f"Clear all loaded data ({len(self.single_data):,} records)?"):
            for item in self.single_tree.get_children():
                self.single_tree.delete(item)
            self.single_data = []
            self.single_data_info.config(text="No data loaded")
            self._update_single_cap_info()
            self._show_single_placeholder()
            messagebox.showinfo("Cleared", "All data cleared successfully")

    # ========================================
    # MULTI-CHANNEL TAB
    # ========================================
    def _create_multi_channel_tab(self):
        frame = ttk.Frame(self.sub_notebook)
        self.sub_notebook.add(frame, text='Multi-Channel')
        self._create_multi_filter_panel(frame)
        self.multi_inner_notebook = ttk.Notebook(frame)
        self.multi_inner_notebook.pack(fill='both', expand=True, padx=5, pady=5)

        data_frame = ttk.Frame(self.multi_inner_notebook)
        self.multi_inner_notebook.add(data_frame, text='Data Table')
        self._create_multi_data_table(data_frame)

        graph_frame = ttk.Frame(self.multi_inner_notebook)
        self.multi_inner_notebook.add(graph_frame, text='Graph View')
        self._create_multi_graph(graph_frame)

    def _create_multi_filter_panel(self, parent):
        filter_container = tk.Frame(parent, bg=UISettings.WHITE, relief='ridge', bd=1)
        filter_container.pack(fill='x', padx=10, pady=(10, 5))

        control_frame = tk.Frame(filter_container, bg=UISettings.PRIMARY_BLUE, height=UISettings.CONTROL_HEIGHT)
        control_frame.pack(fill='x')
        control_frame.pack_propagate(False)

        row = tk.Frame(control_frame, bg=UISettings.PRIMARY_BLUE)
        row.pack(side='left', padx=20, pady=5)

        tk.Label(row, text="CCU:", bg=UISettings.PRIMARY_BLUE, fg=UISettings.WHITE,
                 font=UISettings.BUTTON_FONT).pack(side='left', padx=(0, 5))
        ttk.Combobox(row, textvariable=self.multi_ccu_var,
                     values=["CCU1", "CCU2", "CCU3", "CCU4"],
                     state="readonly", width=8, font=UISettings.NORMAL_FONT).pack(side='left', padx=(0, 15))

        tk.Label(row, text="Channel:", bg=UISettings.PRIMARY_BLUE, fg=UISettings.WHITE,
                 font=UISettings.BUTTON_FONT).pack(side='left', padx=(0, 5))
        ttk.Combobox(row, textvariable=self.multi_channel_var,
                     values=[str(i) for i in range(1, 13)],
                     state="readonly", width=8, font=UISettings.NORMAL_FONT).pack(side='left', padx=(0, 15))

        self.multi_channel_info = tk.Label(row, text="", font=UISettings.BUTTON_FONT,
                                           bg=UISettings.WHITE, fg=UISettings.PRIMARY_BLUE,
                                           padx=10, pady=2, relief='solid', bd=1)
        self.multi_channel_info.pack(side='left', padx=(0, 15))

        tk.Label(row, text="From:", bg=UISettings.PRIMARY_BLUE, fg=UISettings.WHITE,
                 font=UISettings.BUTTON_FONT).pack(side='left', padx=(0, 5))
        ttk.Entry(row, textvariable=self.multi_from_date_var, width=16,
                  font=UISettings.NORMAL_FONT).pack(side='left', padx=(0, 10))

        tk.Label(row, text="To:", bg=UISettings.PRIMARY_BLUE, fg=UISettings.WHITE,
                 font=UISettings.BUTTON_FONT).pack(side='left', padx=(0, 5))
        ttk.Entry(row, textvariable=self.multi_to_date_var, width=16,
                  font=UISettings.NORMAL_FONT).pack(side='left', padx=(0, 10))

        tk.Label(row, text="Quick:", bg=UISettings.PRIMARY_BLUE, fg=UISettings.WHITE,
                 font=UISettings.BUTTON_FONT).pack(side='left', padx=(0, 5))
        for text, hours in [("1H", 1), ("6H", 6), ("12H", 12), ("24H", 24)]:
            tk.Button(row, text=text, command=lambda h=hours: self._set_multi_preset(h),
                      bg=UISettings.WHITE, fg=UISettings.PRIMARY_BLUE,
                      font=UISettings.SMALL_FONT, padx=8, pady=1, relief='raised').pack(side='left', padx=2)

        btn_frame = tk.Frame(control_frame, bg=UISettings.PRIMARY_BLUE)
        btn_frame.pack(side='right', padx=15, pady=5)
        tk.Button(btn_frame, text="Load", command=self._load_multi_data,
                  bg=UISettings.WHITE, fg=UISettings.PRIMARY_BLUE,
                  font=UISettings.BUTTON_FONT, padx=15, pady=6, relief='raised').pack(side='left', padx=3)
        tk.Button(btn_frame, text="Export", command=self._export_multi_data,
                  bg=UISettings.WHITE, fg=UISettings.SUCCESS_GREEN,
                  font=UISettings.BUTTON_FONT, padx=12, pady=6, relief='raised').pack(side='left', padx=3)
        tk.Button(btn_frame, text="Clear", command=self._clear_multi_data,
                  bg=UISettings.WHITE, fg=UISettings.ERROR_RED,
                  font=UISettings.BUTTON_FONT, padx=12, pady=6, relief='raised').pack(side='left', padx=3)

    def _create_multi_graph(self, parent):
        # Header
        header = tk.Frame(parent, bg=UISettings.LIGHT_BLUE, height=60)
        header.pack(fill='x')
        header.pack_propagate(False)

        tk.Label(header, text="Channel Analysis (8 Capacitors)", font=UISettings.SUBHEADER_FONT,
                 bg=UISettings.LIGHT_BLUE, fg=UISettings.PRIMARY_BLUE).pack(side='left', padx=15, pady=10)

        btn_frame = tk.Frame(header, bg=UISettings.LIGHT_BLUE)
        btn_frame.pack(side='right', padx=15)
        for text, command, color in [("All", self._multi_select_all, UISettings.PRIMARY_BLUE),
                                     ("None", self._multi_deselect_all, UISettings.PRIMARY_BLUE),
                                     ("Refresh", self._update_multi_graph, UISettings.PRIMARY_BLUE),
                                     ("Reset", self._reset_multi_zoom, UISettings.WARNING_ORANGE),
                                     ("Save", self._save_multi_graph, UISettings.SUCCESS_GREEN)]:
            tk.Button(btn_frame, text=text, command=command,
                      bg=UISettings.WHITE, fg=color,
                      font=UISettings.NORMAL_FONT, padx=8, pady=4, relief='raised').pack(side='left', padx=2)

        # Checkbox row
        checkbox_frame = tk.Frame(parent, bg=UISettings.LIGHT_BLUE, height=40)
        checkbox_frame.pack(fill='x', pady=(0, 5))
        checkbox_frame.pack_propagate(False)

        tk.Label(checkbox_frame, text="Show:", bg=UISettings.LIGHT_BLUE,
                 font=UISettings.BUTTON_FONT).pack(side='left', padx=(20, 10), pady=10)

        for i in range(1, 9):
            cb_frame = tk.Frame(checkbox_frame, bg=UISettings.LIGHT_BLUE)
            cb_frame.pack(side='left', padx=6)
            tk.Label(cb_frame, bg=UISettings.GRAPH_COLORS[i - 1],
                     width=2, height=1, relief='solid', bd=1).pack(side='left', padx=(0, 4))
            tk.Checkbutton(cb_frame, text=f"C{i}", variable=self.multi_show_capacitors[i],
                           command=self._update_multi_graph,
                           bg=UISettings.LIGHT_BLUE, font=UISettings.NORMAL_FONT).pack(side='left')

        extra_frame = tk.Frame(checkbox_frame, bg=UISettings.LIGHT_BLUE)
        extra_frame.pack(side='left', padx=(30, 0), pady=10)
        self.multi_show_voltage = tk.BooleanVar(value=False)
        tk.Checkbutton(extra_frame, text="Voltage", variable=self.multi_show_voltage,
                       command=self._update_multi_graph,
                       bg=UISettings.LIGHT_BLUE, font=UISettings.NORMAL_FONT).pack(side='left', padx=(0, 15))
        self.multi_show_temperature = tk.BooleanVar(value=False)
        tk.Checkbutton(extra_frame, text="Temperature", variable=self.multi_show_temperature,
                       command=self._update_multi_graph,
                       bg=UISettings.LIGHT_BLUE, font=UISettings.NORMAL_FONT).pack(side='left')

        # Graph
        graph_container = tk.Frame(parent, bg=UISettings.WHITE)
        graph_container.pack(fill='both', expand=True, padx=5, pady=5)

        self.multi_fig = Figure(figsize=(16, 10), dpi=100, facecolor=UISettings.WHITE)
        self.multi_ax = self.multi_fig.add_subplot(111)
        self.multi_ax2 = self.multi_ax.twinx()
        self.multi_canvas = FigureCanvasTkAgg(self.multi_fig, master=graph_container)
        self.multi_canvas.get_tk_widget().pack(fill='both', expand=True)

        toolbar_frame = tk.Frame(graph_container)
        toolbar_frame.pack(side='bottom', fill='x')
        NavigationToolbar2Tk(self.multi_canvas, toolbar_frame)
        self._show_multi_placeholder()

    def _show_multi_placeholder(self):
        self.multi_fig.clear()
        self.multi_ax = self.multi_fig.add_subplot(111)
        self.multi_ax.text(0.5, 0.5,
                           'No Data Loaded\n\n'
                           'Select CCU, Channel & Date Range\n'
                           'Then Click "Load"',
                           ha='center', va='center', fontsize=12,
                           color=UISettings.GRAY_MEDIUM,
                           bbox=dict(boxstyle='round', facecolor=UISettings.LIGHT_BLUE, alpha=0.5))
        self.multi_ax.axis('off')
        self.multi_canvas.draw()

    def _create_multi_data_table(self, parent):
        header = tk.Frame(parent, bg=UISettings.LIGHT_BLUE, height=40)
        header.pack(fill='x')
        tk.Label(header, text="Data Records", font=UISettings.SUBHEADER_FONT,
                 bg=UISettings.LIGHT_BLUE, fg=UISettings.PRIMARY_BLUE).pack(side='left', padx=15, pady=8)
        self.multi_data_info = tk.Label(header, text="No data loaded", font=UISettings.BUTTON_FONT,
                                        bg=UISettings.LIGHT_BLUE, fg=UISettings.GRAY_DARK)
        self.multi_data_info.pack(side='right', padx=15)

        tree_frame = tk.Frame(parent)
        tree_frame.pack(fill='both', expand=True, padx=5, pady=5)

        columns = ['#', 'DB ID', 'Timestamp'] + [f'Cap{i}' for i in range(1, 9)] + ['Voltage', 'Temp']
        self.multi_tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=35)
        for col in columns:
            self.multi_tree.heading(col, text=col)
            width = 60 if col in ['#', 'DB ID'] else (180 if col == 'Timestamp' else 80)
            self.multi_tree.column(col, width=width, anchor='center')

        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.multi_tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.multi_tree.xview)
        self.multi_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.multi_tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        self.multi_loader = LoadingAnimation(self.multi_tree, "Loading channel data")

    def _set_multi_preset(self, hours):
        now = datetime.now()
        past = now - timedelta(hours=hours)
        self.multi_from_date_var.set(past.strftime("%Y-%m-%d %H:%M"))
        self.multi_to_date_var.set(now.strftime("%Y-%m-%d %H:%M"))

    def _multi_select_all(self):
        for var in self.multi_show_capacitors.values():
            var.set(True)
        self.multi_show_voltage.set(True)
        self.multi_show_temperature.set(True)
        self._update_multi_graph()

    def _multi_deselect_all(self):
        for var in self.multi_show_capacitors.values():
            var.set(False)
        self.multi_show_voltage.set(False)
        self.multi_show_temperature.set(False)
        self._update_multi_graph()

    def _get_multi_graph_data(self):
        if not self.multi_data:
            return None
        times = [d['timestamp'] for d in self.multi_data]
        values = {}
        for i in range(1, 9):
            if self.multi_show_capacitors[i].get():
                values[f'C{i}'] = [d['capacitors'][i - 1]['lc_value'] or 0 for d in self.multi_data]
        if self.multi_show_voltage.get():
            values['Voltage'] = [d['voltage'] or 0 for d in self.multi_data]
        if self.multi_show_temperature.get():
            values['Temp'] = [d['temperature'] or 0 for d in self.multi_data]
        return {'times': times, 'values': values}

    def _load_multi_data(self):
        try:
            ccu = self.multi_ccu_var.get()
            channel_num = int(self.multi_channel_var.get())
            thresholds = self._get_device_thresholds(ccu)

            from_date = datetime.strptime(self.multi_from_date_var.get(), "%Y-%m-%d %H:%M")
            to_date = datetime.strptime(self.multi_to_date_var.get(), "%Y-%m-%d %H:%M")
            if from_date >= to_date:
                messagebox.showerror("Error", "From date must be before To date")
                return

            self.multi_channel_info.config(text="Loading...", fg=UISettings.WARNING_ORANGE)
            self.multi_loader.start()
            self.multi_inner_notebook.select(0)

            def fetch_data():
                try:
                    records = db_queries.get_device_readings(
                        device_id=ccu, start_time=from_date, end_time=to_date
                    )
                    print(f"DB Query Result: {len(records)} records fetched")

                    if not records:
                        self.parent.after(0, lambda: self.multi_loader.stop())
                        self.parent.after(0, lambda: messagebox.showinfo("No Data", f"No records found for:\n{ccu} Channel {channel_num}"))
                        return

                    channel_data = []
                    app_config = AppConfig()
                    parser = HexDataParser(app_config.system_settings)
                    base_graph = (channel_num - 1) * 8 + 2

                    for db_record in records:
                        try:
                            record_time = db_record['timestamp']
                            if record_time < from_date or record_time > to_date:
                                continue

                            parsed = parser.parse_hex_response(db_record['raw_hex_response'])
                            graph1 = parsed.get("graph1", {})
                            capacitors = []

                            for i in range(8):
                                graph_idx = base_graph + i
                                graph_data = parsed.get(f"graph{graph_idx}", {})
                                lc_val = graph_data.get('lc_value')
                                spark_val = graph_data.get('spark_value')

                                lc_alert = (lc_val is not None and (lc_val > thresholds['lc_max'] or lc_val < thresholds['lc_min']))
                                spark_alert = (spark_val is not None and (spark_val > thresholds['spark_positive'] or spark_val < thresholds['spark_negative']))

                                capacitors.append({
                                    'lc_value': lc_val, 'spark_value': spark_val,
                                    'lc_alert': lc_alert, 'spark_alert': spark_alert
                                })

                            channel_data.append({
                                'db_id': db_record.get('id', 'N/A'),
                                'timestamp': record_time,
                                'capacitors': capacitors,
                                'voltage': graph1.get('voltage_v'),
                                'temperature': graph1.get('temperature_c')
                            })
                        except Exception as parse_error:
                            print(f"Parse error: {parse_error}")
                            continue

                    channel_data.sort(key=lambda x: x['timestamp'])
                    print(f"Parsed Channel Data: {len(channel_data)} records")

                    self.parent.after(0, lambda: self.multi_loader.stop())
                    self.parent.after(0, lambda: self._update_multi_views(channel_data, thresholds))

                except Exception as e:
                    print(f"Multi fetch error: {e}")
                    import traceback
                    traceback.print_exc()
                    self.parent.after(0, lambda: self.multi_loader.stop())
                    self.parent.after(0, lambda: messagebox.showerror("Error", f"Failed to load data:\n{str(e)}"))

            threading.Thread(target=fetch_data, daemon=True).start()

        except ValueError as ve:
            messagebox.showerror("Error", f"Invalid date format. Use: YYYY-MM-DD HH:MM\n{str(ve)}")
        except Exception as e:
            messagebox.showerror("Error", f"Invalid parameters:\n{str(e)}")

    def _update_multi_views(self, data, thresholds):
        try:
            if not data:
                messagebox.showwarning("No Data", "No data found in the selected range")
                return

            self.multi_data = data
            self.current_multi_thresholds = thresholds

            for item in self.multi_tree.get_children():
                self.multi_tree.delete(item)

            for idx, d in enumerate(data, 1):
                ts = d['timestamp']
                values = [idx, d['db_id'], ts.strftime("%Y-%m-%d %H:%M:%S")]
                for cap in d['capacitors']:
                    values.append(f"{cap['lc_value']:.3f}" if cap['lc_value'] else "N/A")
                values.append(f"{d['voltage']:.2f}" if d['voltage'] else "N/A")
                values.append(f"{d['temperature']:.1f}" if d['temperature'] else "N/A")
                self.multi_tree.insert('', 'end', values=values)

            ccu = self.multi_ccu_var.get()
            channel = self.multi_channel_var.get()
            self.multi_data_info.config(
                text=f"{len(data):,} records | {ccu} CH{channel} | {self.multi_from_date_var.get()} to {self.multi_to_date_var.get()}")
            self.multi_channel_info.config(text=f"{len(data):,} records", fg=UISettings.SUCCESS_GREEN)

            self._update_multi_graph()
            self.multi_inner_notebook.select(1)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to update views:\n{str(e)}")

    def _update_multi_graph(self):
        if not self.multi_data:
            self._show_multi_placeholder()
            return
        try:
            self.multi_fig.clear()
            self.multi_ax = self.multi_fig.add_subplot(111)
            self.multi_ax2 = self.multi_ax.twinx()

            times = [d['timestamp'] for d in self.multi_data]

            for i in range(1, 9):
                if self.multi_show_capacitors[i].get():
                    lc_values = [d['capacitors'][i - 1]['lc_value'] or 0 for d in self.multi_data]
                    self.multi_ax.plot(times, lc_values, label=f'C{i}',
                                       color=UISettings.GRAPH_COLORS[i - 1], linewidth=1.8, alpha=0.8)

            if self.multi_show_voltage.get():
                self.multi_ax2.plot(times, [d['voltage'] or 0 for d in self.multi_data],
                                    label='Voltage', color='#1976D2', linewidth=2.5, linestyle='--', alpha=0.9)
            if self.multi_show_temperature.get():
                self.multi_ax2.plot(times, [d['temperature'] or 0 for d in self.multi_data],
                                    label='Temperature', color='#F44336', linewidth=2.5, linestyle=':', alpha=0.9)

            # LC threshold lines
            if hasattr(self, 'current_multi_thresholds'):
                th = self.current_multi_thresholds
                self.multi_ax.axhline(y=th['lc_min'], color='blue', linestyle=':',
                                      alpha=0.5, linewidth=1.5, label=f"LC Min ({th['lc_min']:.1f})")
                self.multi_ax.axhline(y=th['lc_max'], color='red', linestyle='--',
                                      alpha=0.5, linewidth=1.5, label=f"LC Max ({th['lc_max']:.1f})")

            self.multi_ax.set_xlabel('Time', fontsize=11, fontweight='bold')
            self.multi_ax.set_ylabel('Current (mA)', fontsize=11, color='#2196F3', fontweight='bold')
            self.multi_ax2.set_ylabel('Voltage / Temperature', fontsize=11, color='#4CAF50', fontweight='bold')
            self.multi_ax.grid(True, alpha=0.3, linestyle='--')

            lines1, labels1 = self.multi_ax.get_legend_handles_labels()
            lines2, labels2 = self.multi_ax2.get_legend_handles_labels()
            if lines1 or lines2:
                self.multi_ax.legend(lines1 + lines2, labels1 + labels2,
                                     loc='best', ncol=4, fontsize=9, framealpha=0.9)

            self.multi_fig.tight_layout()
            self.multi_canvas.draw()

            self.multi_navigator = AdvancedGraphNavigator(
                self.multi_fig, self.multi_ax, self.multi_canvas,
                self._get_multi_graph_data, self.parent
            )

        except Exception as e:
            print(f"Error updating multi graph: {e}")
            messagebox.showerror("Graph Error", f"Failed to update graph:\n{str(e)}")

    def _reset_multi_zoom(self):
        if self.multi_navigator:
            self.multi_navigator.reset_zoom()
        else:
            self._update_multi_graph()

    def _save_multi_graph(self):
        if not self.multi_data:
            messagebox.showwarning("No Data", "No graph to save")
            return
        ccu = self.multi_ccu_var.get()
        channel = self.multi_channel_var.get()
        filename = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png"), ("JPEG Image", "*.jpg"), ("PDF", "*.pdf")],
            initialfile=f"{ccu}_CH{channel}_Graph.png"
        )
        if filename:
            try:
                self.multi_fig.savefig(filename, dpi=300, bbox_inches='tight')
                messagebox.showinfo("Success", f"Graph saved successfully!\n\n{filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save graph:\n{str(e)}")

    def _export_multi_data(self):
        if not self.multi_data:
            messagebox.showwarning("No Data", "No data to export")
            return
        try:
            import pandas as pd
            ccu = self.multi_ccu_var.get()
            channel = self.multi_channel_var.get()
            filename = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel Workbook", "*.xlsx"), ("CSV File", "*.csv")],
                initialfile=f"{ccu}_CH{channel}_Data.xlsx"
            )
            if not filename:
                return

            export_data = []
            for idx, d in enumerate(self.multi_data, 1):
                row = {'Sr_No': idx, 'Timestamp': d['timestamp'].strftime("%Y-%m-%d %H:%M:%S")}
                for i in range(8):
                    cap = d['capacitors'][i]
                    row[f'Cap{i + 1}_LC_mA'] = cap['lc_value']
                    row[f'Cap{i + 1}_Spark'] = cap['spark_value']
                    row[f'Cap{i + 1}_LC_Alert'] = 'YES' if cap.get('lc_alert', False) else 'NO'
                    row[f'Cap{i + 1}_Spark_Alert'] = 'YES' if cap.get('spark_alert', False) else 'NO'
                row['Voltage_V'] = d['voltage']
                row['Temperature_C'] = d['temperature']
                export_data.append(row)

            df = pd.DataFrame(export_data)
            if filename.endswith('.csv'):
                df.to_csv(filename, index=False)
            else:
                df.to_excel(filename, index=False, engine='openpyxl')
            messagebox.showinfo("Success", f"Data exported successfully!\n\n{len(self.multi_data):,} records saved to:\n{filename}")
        except ImportError:
            messagebox.showerror("Error", "pandas library required. Install with: pip install pandas openpyxl")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export data:\n{str(e)}")

    def _clear_multi_data(self):
        if not self.multi_data:
            return
        if messagebox.askyesno("Confirm Clear", f"Clear all loaded data ({len(self.multi_data):,} records)?"):
            for item in self.multi_tree.get_children():
                self.multi_tree.delete(item)
            self.multi_data = []
            self.multi_data_info.config(text="No data loaded")
            self._show_multi_placeholder()
            messagebox.showinfo("Cleared", "All data cleared successfully")

