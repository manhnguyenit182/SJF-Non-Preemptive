"""
gui.py - Main Application GUI
Dark-themed tkinter application for CPU Scheduling Algorithm Demo.
Supports FCFS and SJF Non-Preemptive comparison with:
  - Normal mode: instant full results + static Gantt chart
  - Step-by-step mode: animated Gantt + step info panel (Play/Pause/Next/Prev)
"""
import tkinter as tk
from tkinter import ttk, messagebox
import random
import re
from typing import List, Optional
from algorithms import Process, run_fcfs, run_sjf_non_preemptive, ScheduleResult
from gantt_chart import embed_gantt_in_frame, AnimatedGanttCanvas
# ──────────────────────────────────────────────
#  Color Palette & Typography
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
    "step_color": "#FBBF24",   # amber for step mode
}
FONT_TITLE   = ("Segoe UI", 22, "bold")
FONT_HEADING = ("Segoe UI", 12, "bold")
FONT_LABEL   = ("Segoe UI", 10)
FONT_LABEL_B = ("Segoe UI", 10, "bold")
FONT_MONO    = ("Consolas", 10)
FONT_MONO_B  = ("Consolas", 10, "bold")
FONT_SMALL   = ("Segoe UI", 8)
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
    """Create a styled flat button with hover effect."""
    colors = {
        "primary":   (C["accent1"],  "#0A0F1E"),
        "secondary": (C["bg_card"],  C["text_sec"]),
        "danger":    (C["danger"],   "#0A0F1E"),
        "success":   (C["success"],  "#0A0F1E"),
        "purple":    (C["accent3"],  "#0A0F1E"),
        "amber":     (C["warning"],  "#0A0F1E"),
    }
    bg, fg = colors.get(style, colors["primary"])
    btn = tk.Button(
        parent, text=text, command=command,
        bg=bg, fg=fg, activebackground=fg, activeforeground=bg,
        relief=tk.FLAT, cursor="hand2", font=FONT_LABEL_B,
        padx=12, pady=6, bd=0, **kwargs,
    )
    def on_enter(e): btn.config(bg=_lighten(bg) if style != "secondary" else C["border"])
    def on_leave(e): btn.config(bg=bg)
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    return btn
def _lighten(hex_color: str) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return f"#{min(255,int(r*1.2)):02x}{min(255,int(g*1.2)):02x}{min(255,int(b*1.2)):02x}"
def separator(parent, orient="horizontal", color=None, **kwargs):
    color = color or C["border"]
    dim = {"height": 1} if orient == "horizontal" else {"width": 1}
    return tk.Frame(parent, bg=color, **dim, **kwargs)
# ──────────────────────────────────────────────
#  Main Application
# ──────────────────────────────────────────────
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CPU Scheduling Algorithm Demo — SJF vs FCFS")
        self.geometry("1280x900")
        self.minsize(1100, 720)
        self.configure(bg=C["bg_deep"])
        self.resizable(True, True)
        # ── Results state ──
        self.process_list:   List[Process]         = []
        self.fcfs_result:    Optional[ScheduleResult] = None
        self.sjf_result:     Optional[ScheduleResult] = None
        self._pid_counter = 1
        # ── Step-by-step state ──
        self.step_mode_var     = tk.BooleanVar(value=False)
        self._step_index       = 0
        self._step_max         = 0
        self._step_playing     = False
        self._step_after_id    = None
        self._animated_gantt:  Optional[AnimatedGanttCanvas] = None
        self._step_ui_built    = False   # True when step results UI exists in results_inner
        # StringVars used by step info panel (initialised before UI build)
        self._step_label_var   = tk.StringVar(value="")
        self._step_time_var    = tk.StringVar(value="")
        self._fcfs_run_var     = tk.StringVar(value="")
        self._fcfs_q_var       = tk.StringVar(value="")
        self._sjf_run_var      = tk.StringVar(value="")
        self._sjf_q_var        = tk.StringVar(value="")
        self._speed_var        = tk.IntVar(value=5)
        # Treeview references used in step mode
        self._step_fcfs_tree:   Optional[ttk.Treeview] = None
        self._step_sjf_tree:    Optional[ttk.Treeview] = None
        self._progress_canvas:  Optional[tk.Canvas]    = None
        self._progress_bar_rect = None
        self._play_btn:         Optional[tk.Button]    = None
        self._setup_styles()
        self._build_header()
        self._build_body()
        self._build_footer()
        self._load_sample()
    # ════════════════════════════════════════════
    #  Style Setup
    # ════════════════════════════════════════════
    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Dark.TNotebook",
                         background=C["bg_panel"], borderwidth=0, tabmargins=[0,0,0,0])
        style.configure("Dark.TNotebook.Tab",
                         background=C["bg_card"], foreground=C["text_sec"],
                         padding=[18, 8], font=FONT_LABEL_B, borderwidth=0)
        style.map("Dark.TNotebook.Tab",
                  background=[("selected", C["bg_deep"]), ("active", C["border"])],
                  foreground=[("selected", C["accent1"])])
        style.configure("Dark.Treeview",
                         background=C["bg_input"], foreground=C["text_pri"],
                         fieldbackground=C["bg_input"], rowheight=28,
                         font=FONT_MONO, borderwidth=0, relief=tk.FLAT)
        style.configure("Dark.Treeview.Heading",
                         background=C["bg_card"], foreground=C["accent1"],
                         font=FONT_LABEL_B, borderwidth=0, relief=tk.FLAT)
        style.map("Dark.Treeview",
                  background=[("selected", C["accent1"]+"55")],
                  foreground=[("selected", C["text_pri"])])
        style.configure("Dark.Vertical.TScrollbar",
                         background=C["bg_card"], troughcolor=C["bg_input"],
                         arrowcolor=C["text_sec"], borderwidth=0)
    # ════════════════════════════════════════════
    #  Header
    # ════════════════════════════════════════════
    def _build_header(self):
        header = tk.Frame(self, bg=C["bg_panel"])
        header.pack(fill=tk.X, side=tk.TOP)
        tk.Frame(header, height=3, bg=C["accent1"]).pack(fill=tk.X, side=tk.TOP)
        inner = tk.Frame(header, bg=C["bg_panel"])
        inner.pack(fill=tk.X, padx=28, pady=12)
        # Left: title
        title_block = tk.Frame(inner, bg=C["bg_panel"])
        title_block.pack(side=tk.LEFT)
        tk.Label(title_block, text="⚙  CPU Scheduling Algorithm Demo",
                 font=FONT_TITLE, bg=C["bg_panel"], fg=C["text_pri"]).pack(anchor="w")
        tk.Label(title_block,
                 text="  Shortest Job First (SJF) Non-Preemptive   vs   First Come First Served (FCFS)",
                 font=FONT_SMALL, bg=C["bg_panel"], fg=C["text_sec"]).pack(anchor="w")
        # Right: checkbox + run button
        right_ctrl = tk.Frame(inner, bg=C["bg_panel"])
        right_ctrl.pack(side=tk.RIGHT)
        # Step-by-step checkbox
        chk_frame = tk.Frame(right_ctrl, bg=C["bg_panel"])
        chk_frame.pack(anchor="e", pady=4)
        chk = tk.Checkbutton(
            chk_frame,
            text="⏭  Step-by-Step Mode",
            variable=self.step_mode_var,
            bg=C["bg_panel"],
            fg=C["text_sec"],
            selectcolor=C["bg_card"],
            activebackground=C["bg_panel"],
            activeforeground=C["warning"],
            font=FONT_LABEL_B,
            cursor="hand2",
            relief=tk.FLAT,
            bd=0,
        )
        chk.pack(side=tk.LEFT)
        self.run_btn = styled_button(
            right_ctrl, "▶  Run Simulation",
            command=self._run_simulation, style="success",
        )
        self.run_btn.config(font=("Segoe UI", 11, "bold"), padx=20, pady=9)
        self.run_btn.pack(anchor="e")
        separator(header, color=C["border"]).pack(fill=tk.X, side=tk.BOTTOM)
    # ════════════════════════════════════════════
    #  Body
    # ════════════════════════════════════════════
    def _build_body(self):
        body = tk.PanedWindow(self, orient=tk.HORIZONTAL, bg=C["border"],
                               sashwidth=4, sashrelief=tk.FLAT)
        body.pack(fill=tk.BOTH, expand=True)
        left = tk.Frame(body, bg=C["bg_panel"], width=360)
        body.add(left, minsize=300)
        self._build_left_panel(left)
        right = tk.Frame(body, bg=C["bg_deep"])
        body.add(right, minsize=600)
        self._build_right_panel(right)
    # ════════════════════════════════════════════
    #  Left Panel — Process input
    # ════════════════════════════════════════════
    def _build_left_panel(self, parent):
        parent.pack_propagate(False)
        header = tk.Frame(parent, bg=C["bg_panel"], padx=16, pady=12)
        header.pack(fill=tk.X)
        tk.Label(header, text="📋  Process List", font=FONT_HEADING,
                 bg=C["bg_panel"], fg=C["text_pri"]).pack(anchor="w")
        tk.Label(header, text="Add processes to simulate CPU scheduling",
                 font=FONT_SMALL, bg=C["bg_panel"], fg=C["text_muted"]).pack(anchor="w")
        separator(parent, color=C["border"]).pack(fill=tk.X)
        form = tk.Frame(parent, bg=C["bg_panel"], padx=16, pady=12)
        form.pack(fill=tk.X)
        self._build_input_form(form)
        separator(parent, color=C["border"]).pack(fill=tk.X)
        btn_bar = tk.Frame(parent, bg=C["bg_panel"], padx=16, pady=10)
        btn_bar.pack(fill=tk.X)
        styled_button(btn_bar, "＋ Add",    command=self._add_process,    style="primary").pack(side=tk.LEFT, padx=2)
        styled_button(btn_bar, "✕ Remove",  command=self._remove_selected, style="danger").pack(side=tk.LEFT, padx=2)
        styled_button(btn_bar, "🗑 Clear",  command=self._clear_all,       style="secondary").pack(side=tk.LEFT, padx=2)
        styled_button(btn_bar, "🎲 Random", command=self._random_fill,     style="purple").pack(side=tk.LEFT, padx=2)
        separator(parent, color=C["border"]).pack(fill=tk.X)
        table_hdr = tk.Frame(parent, bg=C["bg_panel"], padx=16, pady=8)
        table_hdr.pack(fill=tk.X)
        tk.Label(table_hdr, text="Processes: ", font=FONT_LABEL,
                 bg=C["bg_panel"], fg=C["text_sec"]).pack(side=tk.LEFT)
        self.count_label = tk.Label(table_hdr, text="0", font=FONT_LABEL_B,
                                    bg=C["bg_panel"], fg=C["accent1"])
        self.count_label.pack(side=tk.LEFT)
        table_frame = tk.Frame(parent, bg=C["bg_input"])
        table_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=4)
        cols = ("pid", "arrival", "burst")
        col_labels = {"pid": "Process ID", "arrival": "Arrival Time", "burst": "Burst Time"}
        self.proc_tree = ttk.Treeview(table_frame, columns=cols, show="headings",
                                       style="Dark.Treeview", selectmode="browse")
        for col in cols:
            self.proc_tree.heading(col, text=col_labels[col])
            self.proc_tree.column(col, width=100, anchor="center")
        vsb = ttk.Scrollbar(table_frame, orient="vertical",
                             command=self.proc_tree.yview, style="Dark.Vertical.TScrollbar")
        self.proc_tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.proc_tree.pack(fill=tk.BOTH, expand=True)
        self.proc_tree.tag_configure("odd",  background="#131C2B")
        self.proc_tree.tag_configure("even", background=C["bg_input"])
    def _build_input_form(self, parent):
        fields = [
            ("Process ID",  "pid_var",     "P1"),
            ("Arrival Time","arrival_var",  "0"),
            ("Burst Time",  "burst_var",    "5"),
        ]
        for label, attr, default in fields:
            row = tk.Frame(parent, bg=C["bg_panel"])
            row.pack(fill=tk.X, pady=4)
            tk.Label(row, text=label, width=12, anchor="w",
                     font=FONT_LABEL, bg=C["bg_panel"], fg=C["text_sec"]).pack(side=tk.LEFT)
            var = tk.StringVar(value=default)
            setattr(self, attr, var)
            tk.Entry(row, textvariable=var, bg=C["bg_input"], fg=C["text_pri"],
                     insertbackground=C["accent1"], relief=tk.FLAT, font=FONT_MONO,
                     highlightthickness=1, highlightbackground=C["border"],
                     highlightcolor=C["accent1"], width=10).pack(side=tk.LEFT, padx=8)
        self.bind("<Return>", lambda e: self._add_process())
    # ════════════════════════════════════════════
    #  Right Panel — Results + Gantt
    # ════════════════════════════════════════════
    def _build_right_panel(self, parent):
        # Use grid so step_ctrl_bar can be inserted/removed cleanly above notebook
        parent.rowconfigure(0, weight=0)
        parent.rowconfigure(1, weight=1)
        parent.columnconfigure(0, weight=1)
        # Step controls bar (row=0, hidden until step mode)
        self.step_ctrl_bar = tk.Frame(parent, bg=C["bg_card"])
        self._build_step_controls_bar(self.step_ctrl_bar)
        self.step_ctrl_bar.grid(row=0, column=0, sticky="ew")
        self.step_ctrl_bar.grid_remove()   # hidden initially
        # Notebook (row=1)
        nb_container = tk.Frame(parent, bg=C["bg_deep"])
        nb_container.grid(row=1, column=0, sticky="nsew")
        nb_container.rowconfigure(0, weight=1)
        nb_container.columnconfigure(0, weight=1)
        self.notebook = ttk.Notebook(nb_container, style="Dark.TNotebook")
        self.notebook.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        self.results_tab = tk.Frame(self.notebook, bg=C["bg_deep"])
        self.notebook.add(self.results_tab, text="  📊  Results & Comparison  ")
        self._build_results_tab(self.results_tab)
        self.gantt_tab = tk.Frame(self.notebook, bg=C["bg_deep"])
        self.notebook.add(self.gantt_tab, text="  📈  Gantt Chart  ")
        self._build_gantt_tab(self.gantt_tab)
    # ── Step Controls Bar ─────────────────────────────────────
    def _build_step_controls_bar(self, parent):
        separator(parent, color=C["accent3"]).pack(fill=tk.X, side=tk.TOP)
        inner = tk.Frame(parent, bg=C["bg_card"])
        inner.pack(fill=tk.X, padx=8, pady=6)
        # Mode badge
        tk.Label(inner, text="⏭  STEP MODE", font=("Segoe UI", 9, "bold"),
                 bg=C["bg_card"], fg=C["warning"]).pack(side=tk.LEFT, padx=(4, 12))
        # Nav buttons
        self._prev_btn  = styled_button(inner, "◀ Prev",       command=self._step_prev,         style="secondary")
        self._play_btn  = styled_button(inner, "▶ Play",        command=self._toggle_play_pause,  style="amber")
        self._next_btn  = styled_button(inner, "Next ▶",       command=self._step_next,         style="secondary")
        stop_btn        = styled_button(inner, "⏹ Stop",        command=self._stop_step_mode,    style="danger")
        for btn in (self._prev_btn, self._play_btn, self._next_btn, stop_btn):
            btn.pack(side=tk.LEFT, padx=2)
        # Separator
        tk.Frame(inner, width=1, bg=C["border"]).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        # Step counter label
        tk.Label(inner, text="Step:", font=FONT_LABEL,
                 bg=C["bg_card"], fg=C["text_sec"]).pack(side=tk.LEFT)
        tk.Label(inner, textvariable=self._step_label_var,
                 font=FONT_MONO_B, bg=C["bg_card"], fg=C["accent1"]).pack(side=tk.LEFT, padx=4)
        # Separator
        tk.Frame(inner, width=1, bg=C["border"]).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        # Speed slider
        tk.Label(inner, text="Speed:", font=FONT_LABEL,
                 bg=C["bg_card"], fg=C["text_sec"]).pack(side=tk.LEFT)
        tk.Label(inner, text="Slow", font=FONT_SMALL,
                 bg=C["bg_card"], fg=C["text_muted"]).pack(side=tk.LEFT, padx=2)
        tk.Scale(inner, from_=1, to=10, orient=tk.HORIZONTAL,
                 variable=self._speed_var, bg=C["bg_card"], fg=C["text_pri"],
                 troughcolor=C["bg_input"], highlightthickness=0,
                 length=110, showvalue=False, sliderlength=16,
                 ).pack(side=tk.LEFT)
        tk.Label(inner, text="Fast", font=FONT_SMALL,
                 bg=C["bg_card"], fg=C["text_muted"]).pack(side=tk.LEFT, padx=2)
        separator(parent, color=C["border"]).pack(fill=tk.X, side=tk.BOTTOM)
    # ── Results Tab (scrollable) ──────────────────────────────
    def _build_results_tab(self, parent):
        self._results_canvas = tk.Canvas(parent, bg=C["bg_deep"], highlightthickness=0)
        vsb = ttk.Scrollbar(parent, orient="vertical",
                             command=self._results_canvas.yview,
                             style="Dark.Vertical.TScrollbar")
        self._results_canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self._results_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.results_inner = tk.Frame(self._results_canvas, bg=C["bg_deep"])
        self._results_inner_id = self._results_canvas.create_window(
            (0, 0), window=self.results_inner, anchor="nw")
        def _on_frame_configure(e):
            self._results_canvas.configure(scrollregion=self._results_canvas.bbox("all"))
        def _on_canvas_configure(e):
            self._results_canvas.itemconfig(self._results_inner_id, width=e.width)
        self.results_inner.bind("<Configure>", _on_frame_configure)
        self._results_canvas.bind("<Configure>", _on_canvas_configure)
        self._results_canvas.bind_all(
            "<MouseWheel>",
            lambda e: self._results_canvas.yview_scroll(-1*(e.delta//120), "units"))
        self._build_placeholder(self.results_inner)
    def _build_placeholder(self, parent):
        for w in parent.winfo_children():
            w.destroy()
        self._step_ui_built = False
        tk.Label(parent, text="▶  Click 'Run Simulation' to see results",
                 font=("Segoe UI", 13), bg=C["bg_deep"], fg=C["text_muted"],
                 ).pack(expand=True, pady=80)
    # ── Gantt Tab ─────────────────────────────────────────────
    def _build_gantt_tab(self, parent):
        self.gantt_placeholder = tk.Label(
            parent, text="▶  Run Simulation to see Gantt Chart",
            font=("Segoe UI", 13), bg=C["bg_deep"], fg=C["text_muted"])
        self.gantt_placeholder.pack(expand=True, pady=80)
        self.gantt_frame = tk.Frame(parent, bg=C["bg_deep"])
        self.gantt_frame.pack(fill=tk.BOTH, expand=True)
    # ── Footer ────────────────────────────────────────────────
    def _build_footer(self):
        footer = tk.Frame(self, bg=C["bg_panel"], pady=6)
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        separator(footer, color=C["border"]).pack(fill=tk.X, side=tk.TOP)
        inner = tk.Frame(footer, bg=C["bg_panel"])
        inner.pack(padx=20, pady=4)
        self.status_var = tk.StringVar(value="Ready — Add processes and click Run Simulation")
        tk.Label(inner, textvariable=self.status_var,
                 font=FONT_SMALL, bg=C["bg_panel"], fg=C["text_muted"]).pack(side=tk.LEFT)
        tk.Label(inner, text="CPU Scheduling Algorithms Demo  |  SJF Non-Preemptive & FCFS",
                 font=FONT_SMALL, bg=C["bg_panel"], fg=C["text_muted"]).pack(side=tk.RIGHT)
    # ════════════════════════════════════════════
    #  Process Management
    # ════════════════════════════════════════════
    def _add_process(self):
        pid     = self.pid_var.get().strip()
        arrival = self.arrival_var.get().strip()
        burst   = self.burst_var.get().strip()
        if not pid:
            messagebox.showerror("Input Error", "Process ID cannot be empty."); return
        if not re.match(r'^[\w\d\-]+$', pid):
            messagebox.showerror("Input Error", "Process ID must be alphanumeric."); return
        if any(p.pid == pid for p in self.process_list):
            messagebox.showerror("Input Error", f"Process ID '{pid}' already exists."); return
        if not arrival.lstrip('-').isdigit():
            messagebox.showerror("Input Error", "Arrival Time must be a non-negative integer."); return
        if not burst.isdigit() or int(burst) <= 0:
            messagebox.showerror("Input Error", "Burst Time must be a positive integer."); return
        self.process_list.append(Process(pid=pid, arrival_time=int(arrival), burst_time=int(burst)))
        self._refresh_process_table()
        self._pid_counter += 1
        self.pid_var.set(f"P{self._pid_counter}")
        self.arrival_var.set("0")
        self.burst_var.set("5")
        self._set_status(f"Added {pid}  (AT={arrival}, BT={burst})")
    def _remove_selected(self):
        selected = self.proc_tree.selection()
        if not selected:
            messagebox.showinfo("Remove Process", "Please select a process to remove."); return
        pid = self.proc_tree.item(selected[0])["values"][0]
        self.process_list = [p for p in self.process_list if p.pid != pid]
        self._refresh_process_table()
        self._set_status(f"Removed {pid}")
    def _clear_all(self):
        if not self.process_list: return
        if messagebox.askyesno("Clear All", "Remove all processes?"):
            self.process_list.clear()
            self._pid_counter = 1
            self.pid_var.set("P1")
            self._refresh_process_table()
            self._set_status("All processes cleared")
    def _random_fill(self):
        self.process_list.clear()
        n = random.randint(5, 8)
        arrival = 0
        for i in range(1, n + 1):
            arrival += random.randint(0, 3)
            self.process_list.append(Process(f"P{i}", arrival, random.randint(1, 12)))
        self._pid_counter = n + 1
        self._refresh_process_table()
        self._set_status(f"Generated {n} random processes")
    def _load_sample(self):
        for pid, at, bt in SAMPLE_PROCESSES:
            self.process_list.append(Process(pid, at, bt))
        self._pid_counter = len(SAMPLE_PROCESSES) + 1
        self.pid_var.set(f"P{self._pid_counter}")
        self._refresh_process_table()
    def _refresh_process_table(self):
        self.proc_tree.delete(*self.proc_tree.get_children())
        for i, p in enumerate(self.process_list):
            tag = "odd" if i % 2 else "even"
            self.proc_tree.insert("", "end", values=(p.pid, p.arrival_time, p.burst_time), tags=(tag,))
        self.count_label.config(text=str(len(self.process_list)))
    # ════════════════════════════════════════════
    #  Simulation Entry Point
    # ════════════════════════════════════════════
    def _run_simulation(self):
        if len(self.process_list) < 2:
            messagebox.showwarning("Not Enough Processes",
                                   "Please add at least 2 processes before running."); return
        # Stop any previous step mode cleanly
        self._step_pause()
        self._hide_step_controls()
        if self._animated_gantt:
            self._animated_gantt.destroy()
            self._animated_gantt = None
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
        self.run_btn.config(state=tk.NORMAL)
        if self.step_mode_var.get():
            self._start_step_mode()
        else:
            self._build_results_content(self.results_inner)
            self.gantt_placeholder.pack_forget()
            embed_gantt_in_frame(self.gantt_frame, [self.fcfs_result, self.sjf_result])
            self.notebook.select(0)
            winner = "SJF" if self.sjf_result.avg_waiting_time < self.fcfs_result.avg_waiting_time else "FCFS"
            self._set_status(
                f"✓ Complete — {winner} wins on Avg WT  "
                f"(FCFS: {self.fcfs_result.avg_waiting_time:.2f}  |  "
                f"SJF: {self.sjf_result.avg_waiting_time:.2f})"
            )
    # ════════════════════════════════════════════
    #  Step-by-Step Mode
    # ════════════════════════════════════════════
    def _start_step_mode(self):
        """Initialise step-by-step mode and display step 0."""
        self._step_index    = 0
        self._step_max      = max(
            len(self.fcfs_result.gantt_sequence),
            len(self.sjf_result.gantt_sequence),
        ) - 1
        self._step_playing  = False
        # Build animated Gantt (replaces static one)
        self.gantt_placeholder.pack_forget()
        self._animated_gantt = AnimatedGanttCanvas(
            self.gantt_frame, [self.fcfs_result, self.sjf_result])
        # Build step results UI (once)
        self._build_step_results_ui(self.results_inner)
        # Show step controls
        self._show_step_controls()
        # Render step 0
        self._update_step_display()
        self.notebook.select(1)   # show Gantt tab first
        self._set_status("Step-by-Step mode — use controls to advance or click Play")
    def _stop_step_mode(self):
        """Exit step mode and show full normal results."""
        self._step_pause()
        self._hide_step_controls()
        if self._animated_gantt:
            self._animated_gantt.destroy()
            self._animated_gantt = None
        # Rebuild full static results
        self._build_results_content(self.results_inner)
        embed_gantt_in_frame(self.gantt_frame, [self.fcfs_result, self.sjf_result])
        self.notebook.select(0)
        self._set_status("✓ Step mode ended — showing full results")
    def _show_step_controls(self):
        self.step_ctrl_bar.grid()
    def _hide_step_controls(self):
        self.step_ctrl_bar.grid_remove()
    # ── Navigation ────────────────────────────────────────────
    def _step_next(self):
        if self._step_index < self._step_max:
            self._step_index += 1
            self._update_step_display()
    def _step_prev(self):
        if self._step_index > 0:
            self._step_index -= 1
            self._update_step_display()
    def _toggle_play_pause(self):
        if self._step_playing:
            self._step_pause()
        else:
            self._step_play()
    def _step_play(self):
        self._step_playing = True
        if self._play_btn:
            self._play_btn.config(text="⏸ Pause", bg=C["danger"])
        self._auto_advance()
    def _step_pause(self):
        self._step_playing = False
        if self._play_btn:
            self._play_btn.config(text="▶ Play", bg=C["warning"])
        if self._step_after_id:
            self.after_cancel(self._step_after_id)
            self._step_after_id = None
    def _auto_advance(self):
        if not self._step_playing:
            return
        if self._step_index < self._step_max:
            self._step_index += 1
            self._update_step_display()
            speed_val = self._speed_var.get()   # 1 (slow) .. 10 (fast)
            delay_ms  = max(150, 1650 - speed_val * 150)
            self._step_after_id = self.after(delay_ms, self._auto_advance)
        else:
            # Reached the end
            self._step_pause()
            if self._play_btn:
                self._play_btn.config(text="✓ Done", bg=C["success"])
            self._set_status("✓ Step-by-Step complete — click ⏹ Stop for full results")
    # ── Display Update ────────────────────────────────────────
    def _update_step_display(self):
        step = self._step_index
        # Update animated Gantt
        if self._animated_gantt:
            self._animated_gantt.go_to_step(step)
        # Update step label
        self._step_label_var.set(f" {step + 1}  /  {self._step_max + 1}")
        # Update step results panel vars
        fcfs_state = self._get_step_state(self.fcfs_result, step)
        sjf_state  = self._get_step_state(self.sjf_result,  step)
        self._step_time_var.set(
            f"⏱  Time:  {fcfs_state['t_start']}  →  {fcfs_state['t_end']}"
        )
        def _fmt_running(state):
            if state["is_idle"]:
                return "CPU  IDLE"
            p = state["running"]
            return f"▶  {p.pid}   (Burst={p.burst_time})" if p else f"▶  {state['pid']}"
        def _fmt_queue(state):
            q = state["ready"]
            if not q:
                return "—  (empty)"
            parts = [f"{p.pid}(BT={p.burst_time})" for p in q]
            return "  ⟶  ".join(parts)
        self._fcfs_run_var.set(_fmt_running(fcfs_state))
        self._fcfs_q_var.set(_fmt_queue(fcfs_state))
        self._sjf_run_var.set(_fmt_running(sjf_state))
        self._sjf_q_var.set(_fmt_queue(sjf_state))
        # Update progress bar
        self._update_progress_bar(step)
        # Update completed treeviews
        if self._step_fcfs_tree:
            self._fill_completed_tree(self._step_fcfs_tree, fcfs_state["completed"])
        if self._step_sjf_tree:
            self._fill_completed_tree(self._step_sjf_tree, sjf_state["completed"])
        # Update nav buttons state
        self._prev_btn.config(state=tk.NORMAL if step > 0 else tk.DISABLED)
        self._next_btn.config(state=tk.NORMAL if step < self._step_max else tk.DISABLED)
        self._set_status(
            f"Step {step+1}/{self._step_max+1}  |  "
            f"FCFS running: {fcfs_state['pid']}  |  SJF running: {sjf_state['pid']}"
        )
    def _update_progress_bar(self, step: int):
        if not self._progress_canvas or self._progress_bar_rect is None:
            return
        self._progress_canvas.update_idletasks()
        width   = self._progress_canvas.winfo_width()
        if width <= 1:
            return
        ratio   = (step + 1) / (self._step_max + 1)
        new_w   = max(0, int(width * ratio))
        self._progress_canvas.coords(self._progress_bar_rect, 0, 0, new_w, 8)
    # ── Step state computation ────────────────────────────────
    def _get_step_state(self, result: ScheduleResult, step_idx: int) -> dict:
        """Compute algorithm state (running, ready, completed) at given step."""
        if not result or not result.gantt_sequence:
            return {"t_start": 0, "t_end": 0, "is_idle": True,
                    "pid": "—", "running": None, "ready": [], "completed": []}
        idx   = min(step_idx, len(result.gantt_sequence) - 1)
        pid, t_start, t_end = result.gantt_sequence[idx]
        is_idle     = pid == "IDLE"
        running_p   = None if is_idle else next(
            (p for p in result.processes if p.pid == pid), None)
        completed = [p for p in result.processes if p.completion_time <= t_start]
        ready     = [
            p for p in result.processes
            if p.arrival_time <= t_start
            and p.completion_time > t_start
            and p.pid != pid
        ]
        # Sort ready queue by algorithm type
        if "SJF" in result.algorithm_name:
            ready.sort(key=lambda p: (p.burst_time, p.arrival_time))
        else:
            ready.sort(key=lambda p: p.arrival_time)
        return {
            "block_idx":    idx,
            "total_blocks": len(result.gantt_sequence),
            "t_start":      t_start,
            "t_end":        t_end,
            "is_idle":      is_idle,
            "pid":          pid,
            "running":      running_p,
            "ready":        ready,
            "completed":    sorted(completed, key=lambda p: p.completion_time),
            "is_last":      idx == len(result.gantt_sequence) - 1,
        }
    # ── Step Results UI ───────────────────────────────────────
    def _build_step_results_ui(self, parent):
        """Build the step-mode results panel (called once per simulation)."""
        for w in parent.winfo_children():
            w.destroy()
        self._step_ui_built = True
        # ── Header card ──────────────────────────────────────
        hdr = tk.Frame(parent, bg=C["bg_card"])
        hdr.pack(fill=tk.X, padx=12, pady=8)
        # Step count row
        step_row = tk.Frame(hdr, bg=C["bg_card"])
        step_row.pack(fill=tk.X, padx=12, pady=6)
        tk.Label(step_row, text="STEP", font=("Segoe UI", 9, "bold"),
                 bg=C["bg_card"], fg=C["warning"]).pack(side=tk.LEFT)
        tk.Label(step_row, textvariable=self._step_label_var,
                 font=("Segoe UI", 14, "bold"), bg=C["bg_card"], fg=C["accent1"]
                 ).pack(side=tk.LEFT, padx=4)
        tk.Label(step_row, textvariable=self._step_time_var,
                 font=FONT_MONO_B, bg=C["bg_card"], fg=C["text_sec"]
                 ).pack(side=tk.RIGHT)
        # Progress bar
        prog_frame = tk.Frame(hdr, bg=C["bg_card"])
        prog_frame.pack(fill=tk.X, padx=12, pady=(0, 8))
        # Background track
        track = tk.Canvas(prog_frame, height=8, bg=C["bg_input"], highlightthickness=0)
        track.pack(fill=tk.X)
        self._progress_canvas = track
        self._progress_bar_rect = track.create_rectangle(0, 0, 0, 8,
                                                          fill=C["accent1"], outline="")
        separator(parent, color=C["border"]).pack(fill=tk.X, padx=12)
        # ── Algorithm state cards ─────────────────────────────
        states_frame = tk.Frame(parent, bg=C["bg_deep"])
        states_frame.pack(fill=tk.X, padx=12, pady=8)
        states_frame.columnconfigure(0, weight=1)
        states_frame.columnconfigure(1, weight=1)
        for col, (title, accent, run_var, q_var) in enumerate([
            ("FCFS — First Come First Served",   C["fcfs_color"], self._fcfs_run_var, self._fcfs_q_var),
            ("SJF  — Shortest Job First",        C["sjf_color"],  self._sjf_run_var,  self._sjf_q_var),
        ]):
            card = tk.Frame(states_frame, bg=C["bg_card"])
            card.grid(row=0, column=col, sticky="nsew", padx=(0 if col else 0, 4 if col == 0 else 0))
            tk.Frame(card, height=3, bg=accent).pack(fill=tk.X)
            inner = tk.Frame(card, bg=C["bg_card"])
            inner.pack(fill=tk.X, padx=10, pady=8)
            tk.Label(inner, text=title, font=FONT_LABEL_B,
                     bg=C["bg_card"], fg=accent).pack(anchor="w")
            run_row = tk.Frame(inner, bg=C["bg_card"])
            run_row.pack(fill=tk.X, pady=2)
            tk.Label(run_row, text="Running:", width=9, anchor="w",
                     font=FONT_LABEL, bg=C["bg_card"], fg=C["text_sec"]).pack(side=tk.LEFT)
            tk.Label(run_row, textvariable=run_var, font=FONT_MONO_B,
                     bg=C["bg_card"], fg=C["success"]).pack(side=tk.LEFT)
            q_row = tk.Frame(inner, bg=C["bg_card"])
            q_row.pack(fill=tk.X, pady=2)
            tk.Label(q_row, text="Queue:", width=9, anchor="w",
                     font=FONT_LABEL, bg=C["bg_card"], fg=C["text_sec"]).pack(side=tk.LEFT)
            tk.Label(q_row, textvariable=q_var, font=FONT_MONO,
                     bg=C["bg_card"], fg=C["warning"], wraplength=260, justify="left"
                     ).pack(side=tk.LEFT)
        separator(parent, color=C["border"]).pack(fill=tk.X, padx=12, pady=4)
        # ── Completed processes tables ────────────────────────
        tk.Label(parent, text="  Completed Processes", font=FONT_HEADING,
                 bg=C["bg_deep"], fg=C["text_pri"]).pack(anchor="w", padx=16, pady=4)
        completed_frame = tk.Frame(parent, bg=C["bg_deep"])
        completed_frame.pack(fill=tk.X, padx=12, pady=4)
        completed_frame.columnconfigure(0, weight=1)
        completed_frame.columnconfigure(1, weight=1)
        for col, (label, accent) in enumerate([
            ("FCFS", C["fcfs_color"]),
            ("SJF",  C["sjf_color"]),
        ]):
            section = tk.Frame(completed_frame, bg=C["bg_deep"])
            section.grid(row=0, column=col, sticky="nsew", padx=2)
            tk.Label(section, text=f"  {label}", font=FONT_LABEL_B,
                     bg=C["bg_deep"], fg=accent).pack(anchor="w", pady=2)
            tree_frame = tk.Frame(section, bg=C["bg_input"])
            tree_frame.pack(fill=tk.X)
            tree_cols = ("pid", "wt", "tat", "ct")
            tree = ttk.Treeview(tree_frame, columns=tree_cols, show="headings",
                                 style="Dark.Treeview", height=6)
            for c, head, w in [("pid","Process",65), ("wt","WT",55), ("tat","TAT",55), ("ct","CT",55)]:
                tree.heading(c, text=head)
                tree.column(c, width=w, anchor="center", minwidth=40)
            tree.tag_configure("done", background="#1a3a2a", foreground=C["success"])
            tree.tag_configure("odd",  background="#131C2B")
            tree.pack(fill=tk.X)
            if col == 0:
                self._step_fcfs_tree = tree
            else:
                self._step_sjf_tree  = tree
    def _fill_completed_tree(self, tree: ttk.Treeview, completed: list):
        tree.delete(*tree.get_children())
        for i, p in enumerate(completed):
            tag = "done" if i == len(completed) - 1 else ("odd" if i % 2 else "")
            tree.insert("", "end", values=(p.pid, p.waiting_time, p.turnaround_time, p.completion_time),
                        tags=(tag,))
    # ════════════════════════════════════════════
    #  Normal Results Display
    # ════════════════════════════════════════════
    def _build_results_content(self, parent):
        for w in parent.winfo_children():
            w.destroy()
        self._step_ui_built = False
        # Summary title
        title_f = tk.Frame(parent, bg=C["bg_deep"], padx=16, pady=10)
        title_f.pack(fill=tk.X)
        tk.Label(title_f, text="Performance Comparison", font=FONT_HEADING,
                 bg=C["bg_deep"], fg=C["text_pri"]).pack(anchor="w")
        tk.Label(title_f, text="Average metrics across all processes",
                 font=FONT_SMALL, bg=C["bg_deep"], fg=C["text_muted"]).pack(anchor="w")
        cards_row = tk.Frame(parent, bg=C["bg_deep"])
        cards_row.pack(fill=tk.X, padx=16, pady=4)
        self._build_comparison_cards(cards_row)
        separator(parent, color=C["border"]).pack(fill=tk.X, padx=16, pady=6)
        for result, accent in [(self.fcfs_result, C["fcfs_color"]),
                                (self.sjf_result,  C["sjf_color"])]:
            section = tk.Frame(parent, bg=C["bg_deep"])
            section.pack(fill=tk.X, padx=16, pady=8)
            self._build_result_table_section(section, result, accent)
    def _build_comparison_cards(self, parent):
        metrics = [
            ("Avg Waiting Time",    "avg_waiting_time",    " ms"),
            ("Avg Turnaround Time", "avg_turnaround_time", " ms"),
            ("Avg Response Time",   "avg_response_time",   " ms"),
            ("CPU Utilization",     "cpu_utilization",     "%"),
            ("Throughput",          "throughput",          " proc/unit"),
        ]
        hdr = tk.Frame(parent, bg=C["bg_card"])
        hdr.pack(fill=tk.X, pady=2)
        tk.Label(hdr, text="Metric", width=22, anchor="w", padx=8,
                 font=FONT_LABEL_B, bg=C["bg_card"], fg=C["text_sec"]).pack(side=tk.LEFT)
        for label, color in [("FCFS", C["fcfs_color"]), ("SJF Non-Preemptive", C["sjf_color"])]:
            tk.Label(hdr, text=label, width=18, anchor="center",
                     font=FONT_LABEL_B, bg=C["bg_card"], fg=color).pack(side=tk.LEFT, padx=2)
        tk.Label(hdr, text="Winner", width=16, anchor="center",
                 font=FONT_LABEL_B, bg=C["bg_card"], fg=C["success"]).pack(side=tk.LEFT, padx=2)
        for i, (label, attr, unit) in enumerate(metrics):
            fcfs_val = getattr(self.fcfs_result, attr)
            sjf_val  = getattr(self.sjf_result,  attr)
            row_bg   = C["bg_input"] if i % 2 == 0 else C["bg_card"]
            row      = tk.Frame(parent, bg=row_bg)
            row.pack(fill=tk.X, pady=1)
            tk.Label(row, text="  " + label, width=22, anchor="w",
                     font=FONT_LABEL, bg=row_bg, fg=C["text_pri"]).pack(side=tk.LEFT)
            higher_better = attr in ("cpu_utilization", "throughput")
            fcfs_wins     = (fcfs_val >= sjf_val) if higher_better else (fcfs_val <= sjf_val)
            for val, wins in [(fcfs_val, fcfs_wins), (sjf_val, not fcfs_wins)]:
                fmt = f"{val:.1f}" if attr == "cpu_utilization" else f"{val:.2f}"
                fg  = C["success"] if wins else C["text_pri"]
                tk.Label(row, text=fmt + unit, width=18, anchor="center",
                         font=FONT_MONO_B if wins else FONT_MONO,
                         bg=row_bg, fg=fg).pack(side=tk.LEFT, padx=2)
            winner_color = C["fcfs_color"] if fcfs_wins else C["sjf_color"]
            tk.Label(row, text=f"✓  {'FCFS' if fcfs_wins else 'SJF'}", width=16, anchor="center",
                     font=FONT_LABEL_B, bg=row_bg, fg=winner_color).pack(side=tk.LEFT, padx=2)
    def _build_result_table_section(self, parent, result: ScheduleResult, accent: str):
        title_row = tk.Frame(parent, bg=C["bg_deep"])
        title_row.pack(fill=tk.X, pady=4)
        tk.Frame(title_row, width=4, bg=accent).pack(side=tk.LEFT, fill=tk.Y, padx=4)
        title_text = tk.Frame(title_row, bg=C["bg_deep"])
        title_text.pack(side=tk.LEFT)
        tk.Label(title_text, text=result.algorithm_name,
                 font=FONT_HEADING, bg=C["bg_deep"], fg=accent).pack(anchor="w")
        tk.Label(title_text,
                 text=f"  {len(result.processes)} processes  |  "
                      f"CPU: {result.cpu_utilization:.1f}%  |  "
                      f"Throughput: {result.throughput:.3f}",
                 font=FONT_SMALL, bg=C["bg_deep"], fg=C["text_muted"]).pack(anchor="w")
        cols    = ("pid", "arrival", "burst", "start", "completion", "tat", "wt", "rt")
        col_map = {
            "pid":        ("Process",         70),
            "arrival":    ("Arrival\nTime",   80),
            "burst":      ("Burst\nTime",     80),
            "start":      ("Start\nTime",     80),
            "completion": ("Completion\nTime",100),
            "tat":        ("Turnaround\nTime",100),
            "wt":         ("Waiting\nTime",   80),
            "rt":         ("Response\nTime",  80),
        }
        frame = tk.Frame(parent, bg=C["bg_input"])
        frame.pack(fill=tk.X)
        tree  = ttk.Treeview(frame, columns=cols, show="headings",
                              style="Dark.Treeview", height=len(result.processes))
        for col in cols:
            label, width = col_map[col]
            tree.heading(col, text=label)
            tree.column(col, width=width, anchor="center", minwidth=60)
        tree.tag_configure("best_wt", background="#1a3a2a", foreground=C["success"])
        tree.tag_configure("odd",     background="#131C2B")
        tree.tag_configure("even",    background=C["bg_input"])
        min_wt = min(p.waiting_time for p in result.processes) if result.processes else 0
        for i, p in enumerate(result.processes):
            tag = "best_wt" if p.waiting_time == min_wt else ("odd" if i % 2 else "even")
            tree.insert("", "end", values=(
                p.pid, p.arrival_time, p.burst_time,
                p.start_time, p.completion_time,
                p.turnaround_time, p.waiting_time, p.response_time,
            ), tags=(tag,))
        tree.insert("", "end", values=(
            "Average", "—", "—", "—", "—",
            f"{result.avg_turnaround_time:.2f}",
            f"{result.avg_waiting_time:.2f}",
            f"{result.avg_response_time:.2f}",
        ), tags=("odd",))
        tree.pack(fill=tk.X, expand=False)
    # ════════════════════════════════════════════
    #  Helpers
    # ════════════════════════════════════════════
    def _set_status(self, msg: str):
        self.status_var.set(msg)
        self.update_idletasks()
