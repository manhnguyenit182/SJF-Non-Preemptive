"""
gui.py - Main Application GUI
Dark-themed tkinter application for CPU Scheduling Algorithm Demo.
Supports FCFS and SJF Non-Preemptive comparison with Gantt Chart visualization.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import random
import re

from algorithms import Process, run_fcfs, run_sjf_non_preemptive, ScheduleResult
from gantt_chart import embed_gantt_in_frame
from typing import List, Optional


# ──────────────────────────────────────────────
#  Color Palette & Constants
# ──────────────────────────────────────────────

C = {
    "bg_deep":    "#0A0F1E",
    "bg_panel":   "#111827",
    "bg_card":    "#1E293B",
    "bg_input":   "#0F172A",
    "border":     "#334155",
    "accent1":    "#38BDF8",   # sky blue
    "accent2":    "#F472B6",   # pink
    "accent3":    "#A78BFA",   # purple
    "success":    "#34D399",   # green
    "warning":    "#FBBF24",   # amber
    "danger":     "#F87171",   # red
    "text_pri":   "#F1F5F9",
    "text_sec":   "#94A3B8",
    "text_muted": "#475569",
    "fcfs_color": "#38BDF8",
    "sjf_color":  "#A78BFA",
}

FONT_TITLE   = ("Segoe UI", 22, "bold")
FONT_HEADING = ("Segoe UI", 12, "bold")
FONT_LABEL   = ("Segoe UI", 10)
FONT_LABEL_B = ("Segoe UI", 10, "bold")
FONT_MONO    = ("Consolas", 10)
FONT_MONO_B  = ("Consolas", 10, "bold")
FONT_SMALL   = ("Segoe UI", 8)
FONT_BIG     = ("Segoe UI", 14, "bold")


SAMPLE_PROCESSES = [
    ("P1", 0, 6),
    ("P2", 1, 8),
    ("P3", 2, 7),
    ("P4", 3, 3),
    ("P5", 4, 4),
]


# ──────────────────────────────────────────────
#  Custom Styled Widgets
# ──────────────────────────────────────────────

def styled_button(parent, text, command=None, style="primary", **kwargs):
    """Create a styled flat button."""
    colors = {
        "primary": (C["accent1"], "#0A0F1E"),
        "secondary": (C["bg_card"], C["text_sec"]),
        "danger":  (C["danger"], "#0A0F1E"),
        "success": (C["success"], "#0A0F1E"),
        "purple":  (C["accent3"], "#0A0F1E"),
    }
    bg, fg = colors.get(style, colors["primary"])
    btn = tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=fg,
        activeforeground=bg,
        relief=tk.FLAT,
        cursor="hand2",
        font=FONT_LABEL_B,
        padx=12,
        pady=6,
        bd=0,
        **kwargs,
    )
    # Hover effects
    def on_enter(e):
        btn.config(bg=_lighten(bg) if style != "secondary" else C["border"])
    def on_leave(e):
        btn.config(bg=bg)
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    return btn


def _lighten(hex_color: str) -> str:
    """Lighten a hex color by 20%."""
    hex_color = hex_color.lstrip("#")
    r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    r = min(255, int(r * 1.2))
    g = min(255, int(g * 1.2))
    b = min(255, int(b * 1.2))
    return f"#{r:02x}{g:02x}{b:02x}"


def separator(parent, orient="horizontal", color=None, **kwargs):
    color = color or C["border"]
    if orient == "horizontal":
        return tk.Frame(parent, height=1, bg=color, **kwargs)
    else:
        return tk.Frame(parent, width=1, bg=color, **kwargs)


# ──────────────────────────────────────────────
#  Main Application
# ──────────────────────────────────────────────

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CPU Scheduling Algorithm Demo — SJF vs FCFS")
        self.geometry("1280x860")
        self.minsize(1100, 720)
        self.configure(bg=C["bg_deep"])
        self.resizable(True, True)

        # State
        self.process_list: List[Process] = []
        self.fcfs_result: Optional[ScheduleResult] = None
        self.sjf_result: Optional[ScheduleResult] = None
        self._pid_counter = 1
        self._gantt_canvas = None

        # Configure ttk styles
        self._setup_styles()

        # Build layout
        self._build_header()
        self._build_body()
        self._build_footer()

        # Load sample data
        self._load_sample()

    # ── Style Setup ──────────────────────────────

    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        # Notebook
        style.configure("Dark.TNotebook",
                         background=C["bg_panel"],
                         borderwidth=0,
                         tabmargins=[0, 0, 0, 0])
        style.configure("Dark.TNotebook.Tab",
                         background=C["bg_card"],
                         foreground=C["text_sec"],
                         padding=[18, 8],
                         font=FONT_LABEL_B,
                         borderwidth=0)
        style.map("Dark.TNotebook.Tab",
                  background=[("selected", C["bg_deep"]),
                               ("active", C["border"])],
                  foreground=[("selected", C["accent1"])])

        # Treeview
        style.configure("Dark.Treeview",
                         background=C["bg_input"],
                         foreground=C["text_pri"],
                         fieldbackground=C["bg_input"],
                         rowheight=28,
                         font=FONT_MONO,
                         borderwidth=0,
                         relief=tk.FLAT)
        style.configure("Dark.Treeview.Heading",
                         background=C["bg_card"],
                         foreground=C["accent1"],
                         font=FONT_LABEL_B,
                         borderwidth=0,
                         relief=tk.FLAT)
        style.map("Dark.Treeview",
                  background=[("selected", C["accent1"] + "55")],
                  foreground=[("selected", C["text_pri"])])

        # Scrollbar
        style.configure("Dark.Vertical.TScrollbar",
                         background=C["bg_card"],
                         troughcolor=C["bg_input"],
                         arrowcolor=C["text_sec"],
                         borderwidth=0)

    # ── Header ───────────────────────────────────

    def _build_header(self):
        header = tk.Frame(self, bg=C["bg_panel"], pady=0)
        header.pack(fill=tk.X, side=tk.TOP)

        # Accent line at very top
        tk.Frame(header, height=3, bg=C["accent1"]).pack(fill=tk.X, side=tk.TOP)

        inner = tk.Frame(header, bg=C["bg_panel"])
        inner.pack(fill=tk.X, padx=28, pady=12)

        # Left: title block
        title_block = tk.Frame(inner, bg=C["bg_panel"])
        title_block.pack(side=tk.LEFT)

        tk.Label(
            title_block,
            text="⚙  CPU Scheduling Algorithm Demo",
            font=FONT_TITLE,
            bg=C["bg_panel"],
            fg=C["text_pri"],
        ).pack(anchor="w")

        tk.Label(
            title_block,
            text="  Shortest Job First (SJF) Non-Preemptive   vs   First Come First Served (FCFS)",
            font=FONT_SMALL,
            bg=C["bg_panel"],
            fg=C["text_sec"],
        ).pack(anchor="w")

        # Right: run button
        btn_frame = tk.Frame(inner, bg=C["bg_panel"])
        btn_frame.pack(side=tk.RIGHT)

        self.run_btn = styled_button(
            btn_frame,
            "▶  Run Simulation",
            command=self._run_simulation,
            style="success",
        )
        self.run_btn.config(font=("Segoe UI", 11, "bold"), padx=20, pady=9)
        self.run_btn.pack()

        separator(header, color=C["border"]).pack(fill=tk.X, side=tk.BOTTOM)

    # ── Body ─────────────────────────────────────

    def _build_body(self):
        body = tk.PanedWindow(
            self,
            orient=tk.HORIZONTAL,
            bg=C["border"],
            sashwidth=4,
            sashrelief=tk.FLAT,
        )
        body.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        # Left panel
        left = tk.Frame(body, bg=C["bg_panel"], width=360)
        body.add(left, minsize=300)
        self._build_left_panel(left)

        # Right panel
        right = tk.Frame(body, bg=C["bg_deep"])
        body.add(right, minsize=600)
        self._build_right_panel(right)

    # ── Left Panel: Process Input ─────────────────

    def _build_left_panel(self, parent):
        parent.pack_propagate(False)

        # ── Section Title ──
        header = tk.Frame(parent, bg=C["bg_panel"], padx=16, pady=12)
        header.pack(fill=tk.X)
        tk.Label(header, text="📋  Process List", font=FONT_HEADING,
                 bg=C["bg_panel"], fg=C["text_pri"]).pack(anchor="w")
        tk.Label(header, text="Add processes to simulate CPU scheduling",
                 font=FONT_SMALL, bg=C["bg_panel"], fg=C["text_muted"]).pack(anchor="w")

        separator(parent, color=C["border"]).pack(fill=tk.X)

        # ── Input Form ──
        form = tk.Frame(parent, bg=C["bg_panel"], padx=16, pady=12)
        form.pack(fill=tk.X)

        self._build_input_form(form)

        separator(parent, color=C["border"]).pack(fill=tk.X)

        # ── Action Buttons ──
        btn_bar = tk.Frame(parent, bg=C["bg_panel"], padx=16, pady=10)
        btn_bar.pack(fill=tk.X)

        styled_button(btn_bar, "＋ Add",    command=self._add_process,   style="primary").pack(side=tk.LEFT, padx=(0,6))
        styled_button(btn_bar, "✕ Remove",  command=self._remove_selected, style="danger").pack(side=tk.LEFT, padx=(0,6))
        styled_button(btn_bar, "🗑 Clear",  command=self._clear_all,      style="secondary").pack(side=tk.LEFT, padx=(0,6))
        styled_button(btn_bar, "🎲 Random", command=self._random_fill,    style="purple").pack(side=tk.LEFT)

        separator(parent, color=C["border"]).pack(fill=tk.X)

        # ── Process Table ──
        table_header = tk.Frame(parent, bg=C["bg_panel"], padx=16, pady=8)
        table_header.pack(fill=tk.X)
        tk.Label(table_header, text=f"Processes: ",
                 font=FONT_LABEL, bg=C["bg_panel"], fg=C["text_sec"]).pack(side=tk.LEFT)
        self.count_label = tk.Label(table_header, text="0",
                                    font=FONT_LABEL_B, bg=C["bg_panel"], fg=C["accent1"])
        self.count_label.pack(side=tk.LEFT)

        table_frame = tk.Frame(parent, bg=C["bg_input"])
        table_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=4)

        cols = ("pid", "arrival", "burst")
        col_labels = {"pid": "Process ID", "arrival": "Arrival Time", "burst": "Burst Time"}

        self.proc_tree = ttk.Treeview(
            table_frame,
            columns=cols,
            show="headings",
            style="Dark.Treeview",
            selectmode="browse",
        )
        for col in cols:
            self.proc_tree.heading(col, text=col_labels[col])
            self.proc_tree.column(col, width=100, anchor="center")

        vsb = ttk.Scrollbar(table_frame, orient="vertical",
                            command=self.proc_tree.yview, style="Dark.Vertical.TScrollbar")
        self.proc_tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.proc_tree.pack(fill=tk.BOTH, expand=True)

        # Zebra striping tag
        self.proc_tree.tag_configure("odd",  background="#131C2B")
        self.proc_tree.tag_configure("even", background=C["bg_input"])

    def _build_input_form(self, parent):
        # PID
        row1 = tk.Frame(parent, bg=C["bg_panel"])
        row1.pack(fill=tk.X, pady=4)
        tk.Label(row1, text="Process ID", width=12, anchor="w",
                 font=FONT_LABEL, bg=C["bg_panel"], fg=C["text_sec"]).pack(side=tk.LEFT)
        self.pid_var = tk.StringVar(value="P1")
        tk.Entry(
            row1, textvariable=self.pid_var,
            bg=C["bg_input"], fg=C["text_pri"],
            insertbackground=C["accent1"],
            relief=tk.FLAT,
            font=FONT_MONO,
            highlightthickness=1,
            highlightbackground=C["border"],
            highlightcolor=C["accent1"],
            width=10,
        ).pack(side=tk.LEFT, padx=(8, 0))

        # Arrival Time
        row2 = tk.Frame(parent, bg=C["bg_panel"])
        row2.pack(fill=tk.X, pady=4)
        tk.Label(row2, text="Arrival Time", width=12, anchor="w",
                 font=FONT_LABEL, bg=C["bg_panel"], fg=C["text_sec"]).pack(side=tk.LEFT)
        self.arrival_var = tk.StringVar(value="0")
        tk.Entry(
            row2, textvariable=self.arrival_var,
            bg=C["bg_input"], fg=C["text_pri"],
            insertbackground=C["accent1"],
            relief=tk.FLAT,
            font=FONT_MONO,
            highlightthickness=1,
            highlightbackground=C["border"],
            highlightcolor=C["accent1"],
            width=10,
        ).pack(side=tk.LEFT, padx=(8, 0))

        # Burst Time
        row3 = tk.Frame(parent, bg=C["bg_panel"])
        row3.pack(fill=tk.X, pady=4)
        tk.Label(row3, text="Burst Time", width=12, anchor="w",
                 font=FONT_LABEL, bg=C["bg_panel"], fg=C["text_sec"]).pack(side=tk.LEFT)
        self.burst_var = tk.StringVar(value="5")
        tk.Entry(
            row3, textvariable=self.burst_var,
            bg=C["bg_input"], fg=C["text_pri"],
            insertbackground=C["accent1"],
            relief=tk.FLAT,
            font=FONT_MONO,
            highlightthickness=1,
            highlightbackground=C["border"],
            highlightcolor=C["accent1"],
            width=10,
        ).pack(side=tk.LEFT, padx=(8, 0))

        # Bind Enter key
        self.bind("<Return>", lambda e: self._add_process())

    # ── Right Panel ───────────────────────────────

    def _build_right_panel(self, parent):
        # Notebook tabs
        nb_frame = tk.Frame(parent, bg=C["bg_deep"])
        nb_frame.pack(fill=tk.BOTH, expand=True)

        self.notebook = ttk.Notebook(nb_frame, style="Dark.TNotebook")
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        # Tab 1: Results table
        self.results_tab = tk.Frame(self.notebook, bg=C["bg_deep"])
        self.notebook.add(self.results_tab, text="  📊  Results & Comparison  ")
        self._build_results_tab(self.results_tab)

        # Tab 2: Gantt Chart
        self.gantt_tab = tk.Frame(self.notebook, bg=C["bg_deep"])
        self.notebook.add(self.gantt_tab, text="  📈  Gantt Chart  ")
        self._build_gantt_tab(self.gantt_tab)

    # ── Results Tab ───────────────────────────────

    def _build_results_tab(self, parent):
        # Scrollable area
        canvas = tk.Canvas(parent, bg=C["bg_deep"], highlightthickness=0)
        vsb = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview,
                             style="Dark.Vertical.TScrollbar")
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.results_inner = tk.Frame(canvas, bg=C["bg_deep"])
        self.results_inner_id = canvas.create_window((0, 0), window=self.results_inner, anchor="nw")

        def on_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfig(self.results_inner_id, width=event.width)

        self.results_inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", on_configure)
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(-1*(e.delta//120), "units"))

        self._build_placeholder(self.results_inner)

    def _build_placeholder(self, parent):
        """Show placeholder before simulation runs."""
        for w in parent.winfo_children():
            w.destroy()
        tk.Label(
            parent,
            text="▶  Click 'Run Simulation' to see results",
            font=("Segoe UI", 13),
            bg=C["bg_deep"],
            fg=C["text_muted"],
        ).pack(expand=True, pady=80)

    def _build_results_content(self, parent):
        """Populate results tab after simulation."""
        for w in parent.winfo_children():
            w.destroy()

        # ── Comparison Summary Cards ──────────────
        summary_title = tk.Frame(parent, bg=C["bg_deep"], padx=16, pady=10)
        summary_title.pack(fill=tk.X)
        tk.Label(summary_title, text="Performance Comparison",
                 font=FONT_HEADING, bg=C["bg_deep"], fg=C["text_pri"]).pack(anchor="w")
        tk.Label(summary_title, text="Average metrics across all processes",
                 font=FONT_SMALL, bg=C["bg_deep"], fg=C["text_muted"]).pack(anchor="w")

        cards_row = tk.Frame(parent, bg=C["bg_deep"])
        cards_row.pack(fill=tk.X, padx=16, pady=4)
        self._build_comparison_cards(cards_row)

        separator(parent, color=C["border"]).pack(fill=tk.X, padx=16, pady=6)

        # ── Detailed Result Tables ─────────────────
        for result, accent in [(self.fcfs_result, C["fcfs_color"]),
                                (self.sjf_result,  C["sjf_color"])]:
            section = tk.Frame(parent, bg=C["bg_deep"])
            section.pack(fill=tk.X, padx=16, pady=8)
            self._build_result_table_section(section, result, accent)

    def _build_comparison_cards(self, parent):
        """Render side-by-side metric cards for FCFS vs SJF."""
        metrics = [
            ("Avg Waiting Time",    "avg_waiting_time",    "ms"),
            ("Avg Turnaround Time", "avg_turnaround_time", "ms"),
            ("Avg Response Time",   "avg_response_time",   "ms"),
            ("CPU Utilization",     "cpu_utilization",     "%"),
            ("Throughput",          "throughput",          " proc/unit"),
        ]

        # Header
        hdr = tk.Frame(parent, bg=C["bg_card"])
        hdr.pack(fill=tk.X, pady=2)
        tk.Label(hdr, text="Metric", width=22, anchor="w", padx=8,
                 font=FONT_LABEL_B, bg=C["bg_card"], fg=C["text_sec"]).pack(side=tk.LEFT)
        for label, color in [("FCFS", C["fcfs_color"]), ("SJF Non-Preemptive", C["sjf_color"])]:
            tk.Label(hdr, text=label, width=18, anchor="center",
                     font=FONT_LABEL_B, bg=C["bg_card"], fg=color).pack(side=tk.LEFT, padx=2)
        tk.Label(hdr, text="Winner", width=16, anchor="center",
                 font=FONT_LABEL_B, bg=C["bg_card"], fg=C["success"]).pack(side=tk.LEFT, padx=2)

        # Rows
        for i, (label, attr, unit) in enumerate(metrics):
            fcfs_val = getattr(self.fcfs_result, attr)
            sjf_val  = getattr(self.sjf_result, attr)

            row_bg = C["bg_input"] if i % 2 == 0 else C["bg_card"]
            row = tk.Frame(parent, bg=row_bg)
            row.pack(fill=tk.X, pady=1)

            tk.Label(row, text="  " + label, width=22, anchor="w",
                     font=FONT_LABEL, bg=row_bg, fg=C["text_pri"]).pack(side=tk.LEFT)

            # For Throughput and CPU: higher is better, else lower is better
            higher_better = attr in ("cpu_utilization", "throughput")

            if higher_better:
                fcfs_wins = fcfs_val >= sjf_val
            else:
                fcfs_wins = fcfs_val <= sjf_val

            for val, wins in [(fcfs_val, fcfs_wins), (sjf_val, not fcfs_wins)]:
                fmt = f"{val:.2f}" if attr != "cpu_utilization" else f"{val:.1f}"
                txt = fmt + unit
                fg = C["success"] if wins else C["text_pri"]
                tk.Label(row, text=txt, width=18, anchor="center",
                         font=FONT_MONO_B if wins else FONT_MONO,
                         bg=row_bg, fg=fg).pack(side=tk.LEFT, padx=2)

            winner = "FCFS" if fcfs_wins else "SJF"
            winner_color = C["fcfs_color"] if fcfs_wins else C["sjf_color"]
            tk.Label(row, text=f"✓  {winner}", width=16, anchor="center",
                     font=FONT_LABEL_B, bg=row_bg, fg=winner_color).pack(side=tk.LEFT, padx=2)

    def _build_result_table_section(self, parent, result: ScheduleResult, accent: str):
        # Title
        title_row = tk.Frame(parent, bg=C["bg_deep"])
        title_row.pack(fill=tk.X, pady=4)

        indicator = tk.Frame(title_row, width=4, bg=accent)
        indicator.pack(side=tk.LEFT, fill=tk.Y, padx=4)

        title_text = tk.Frame(title_row, bg=C["bg_deep"])
        title_text.pack(side=tk.LEFT)
        tk.Label(title_text, text=result.algorithm_name,
                 font=FONT_HEADING, bg=C["bg_deep"], fg=accent).pack(anchor="w")
        tk.Label(title_text,
                 text=f"  Total {len(result.processes)} processes  |  "
                      f"CPU util: {result.cpu_utilization:.1f}%  |  "
                      f"Throughput: {result.throughput:.3f}",
                 font=FONT_SMALL, bg=C["bg_deep"], fg=C["text_muted"]).pack(anchor="w")

        # Table
        cols = ("pid", "arrival", "burst", "start", "completion", "tat", "wt", "rt")
        col_map = {
            "pid":        ("Process",          70),
            "arrival":    ("Arrival\nTime",    80),
            "burst":      ("Burst\nTime",      80),
            "start":      ("Start\nTime",      80),
            "completion": ("Completion\nTime", 100),
            "tat":        ("Turnaround\nTime", 100),
            "wt":         ("Waiting\nTime",    80),
            "rt":         ("Response\nTime",   80),
        }

        frame = tk.Frame(parent, bg=C["bg_input"])
        frame.pack(fill=tk.X)

        tree = ttk.Treeview(frame, columns=cols, show="headings",
                            style="Dark.Treeview", height=len(result.processes))
        for col in cols:
            label, width = col_map[col]
            tree.heading(col, text=label)
            tree.column(col, width=width, anchor="center", minwidth=60)

        # Configure highlight colors for min WT/TAT rows
        tree.tag_configure("best_wt",  background="#1a3a2a", foreground=C["success"])
        tree.tag_configure("odd",      background="#131C2B")
        tree.tag_configure("even",     background=C["bg_input"])

        if result.processes:
            min_wt = min(p.waiting_time for p in result.processes)

        for i, p in enumerate(result.processes):
            tag = "best_wt" if p.waiting_time == min_wt else ("odd" if i % 2 else "even")
            tree.insert("", "end", values=(
                p.pid,
                p.arrival_time,
                p.burst_time,
                p.start_time,
                p.completion_time,
                p.turnaround_time,
                p.waiting_time,
                p.response_time,
            ), tags=(tag,))

        # Average row
        tree.insert("", "end", values=(
            "Average", "—", "—", "—", "—",
            f"{result.avg_turnaround_time:.2f}",
            f"{result.avg_waiting_time:.2f}",
            f"{result.avg_response_time:.2f}",
        ), tags=("odd",))

        tree.pack(fill=tk.X, expand=False)

    # ── Gantt Tab ─────────────────────────────────

    def _build_gantt_tab(self, parent):
        self.gantt_placeholder = tk.Label(
            parent,
            text="▶  Run Simulation to see Gantt Chart",
            font=("Segoe UI", 13),
            bg=C["bg_deep"],
            fg=C["text_muted"],
        )
        self.gantt_placeholder.pack(expand=True, pady=80)
        self.gantt_frame = tk.Frame(parent, bg=C["bg_deep"])
        self.gantt_frame.pack(fill=tk.BOTH, expand=True)

    # ── Footer ───────────────────────────────────

    def _build_footer(self):
        footer = tk.Frame(self, bg=C["bg_panel"], pady=6)
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        separator(footer, color=C["border"]).pack(fill=tk.X, side=tk.TOP)

        inner = tk.Frame(footer, bg=C["bg_panel"])
        inner.pack(padx=20, pady=4)

        self.status_var = tk.StringVar(value="Ready — Add processes and click Run Simulation")
        tk.Label(inner, textvariable=self.status_var,
                 font=FONT_SMALL, bg=C["bg_panel"], fg=C["text_muted"]).pack(side=tk.LEFT)

        tk.Label(inner,
                 text="CPU Scheduling Algorithms Demo  |  SJF Non-Preemptive & FCFS",
                 font=FONT_SMALL, bg=C["bg_panel"], fg=C["text_muted"]).pack(side=tk.RIGHT)

    # ── Process Management ────────────────────────

    def _add_process(self):
        pid     = self.pid_var.get().strip()
        arrival = self.arrival_var.get().strip()
        burst   = self.burst_var.get().strip()

        # Validation
        if not pid:
            messagebox.showerror("Input Error", "Process ID cannot be empty.")
            return
        if not re.match(r'^[\w\d\-]+$', pid):
            messagebox.showerror("Input Error", "Process ID must be alphanumeric.")
            return
        if any(p.pid == pid for p in self.process_list):
            messagebox.showerror("Input Error", f"Process ID '{pid}' already exists.")
            return
        if not arrival.lstrip('-').isdigit():
            messagebox.showerror("Input Error", "Arrival Time must be a non-negative integer.")
            return
        if not burst.isdigit() or int(burst) <= 0:
            messagebox.showerror("Input Error", "Burst Time must be a positive integer.")
            return

        proc = Process(pid=pid, arrival_time=int(arrival), burst_time=int(burst))
        self.process_list.append(proc)
        self._refresh_process_table()

        # Advance PID suggestion
        self._pid_counter += 1
        self.pid_var.set(f"P{self._pid_counter}")
        self.arrival_var.set("0")
        self.burst_var.set("5")

        self._set_status(f"Added process {pid} (AT={arrival}, BT={burst})")

    def _remove_selected(self):
        selected = self.proc_tree.selection()
        if not selected:
            messagebox.showinfo("Remove Process", "Please select a process to remove.")
            return
        item = self.proc_tree.item(selected[0])
        pid = item["values"][0]
        self.process_list = [p for p in self.process_list if p.pid != pid]
        self._refresh_process_table()
        self._set_status(f"Removed process {pid}")

    def _clear_all(self):
        if not self.process_list:
            return
        if messagebox.askyesno("Clear All", "Remove all processes?"):
            self.process_list.clear()
            self._pid_counter = 1
            self.pid_var.set("P1")
            self._refresh_process_table()
            self._set_status("All processes cleared")

    def _random_fill(self):
        """Generate 5–8 random processes."""
        self.process_list.clear()
        n = random.randint(5, 8)
        arrival = 0
        for i in range(1, n + 1):
            arrival += random.randint(0, 3)
            burst = random.randint(1, 12)
            self.process_list.append(Process(f"P{i}", arrival, burst))
        self._pid_counter = n + 1
        self._refresh_process_table()
        self._set_status(f"Generated {n} random processes")

    def _load_sample(self):
        """Load predefined sample processes on startup."""
        self.process_list.clear()
        for pid, at, bt in SAMPLE_PROCESSES:
            self.process_list.append(Process(pid, at, bt))
        self._pid_counter = len(SAMPLE_PROCESSES) + 1
        self.pid_var.set(f"P{self._pid_counter}")
        self._refresh_process_table()

    def _refresh_process_table(self):
        """Redraw the process treeview."""
        self.proc_tree.delete(*self.proc_tree.get_children())
        for i, p in enumerate(self.process_list):
            tag = "odd" if i % 2 else "even"
            self.proc_tree.insert("", "end", values=(p.pid, p.arrival_time, p.burst_time), tags=(tag,))
        self.count_label.config(text=str(len(self.process_list)))

    # ── Simulation ───────────────────────────────

    def _run_simulation(self):
        if len(self.process_list) < 2:
            messagebox.showwarning("Not Enough Processes",
                                   "Please add at least 2 processes before running the simulation.")
            return

        self._set_status("Running simulation…")
        self.run_btn.config(state=tk.DISABLED)
        self.update()

        try:
            self.fcfs_result = run_fcfs(self.process_list)
            self.sjf_result  = run_sjf_non_preemptive(self.process_list)
        except Exception as ex:
            messagebox.showerror("Simulation Error", str(ex))
            self.run_btn.config(state=tk.NORMAL)
            return

        # Update Results tab
        self._build_results_content(self.results_inner)

        # Update Gantt tab
        self.gantt_placeholder.pack_forget()
        embed_gantt_in_frame(self.gantt_frame, [self.fcfs_result, self.sjf_result])

        self.run_btn.config(state=tk.NORMAL)
        self.notebook.select(0)

        # Status
        winner = "SJF" if self.sjf_result.avg_waiting_time < self.fcfs_result.avg_waiting_time else "FCFS"
        self._set_status(
            f"✓ Simulation complete — {winner} has lower average waiting time  "
            f"(FCFS: {self.fcfs_result.avg_waiting_time:.2f}  |  "
            f"SJF: {self.sjf_result.avg_waiting_time:.2f})"
        )

    # ── Helpers ───────────────────────────────────

    def _set_status(self, msg: str):
        self.status_var.set(msg)
        self.update_idletasks()
