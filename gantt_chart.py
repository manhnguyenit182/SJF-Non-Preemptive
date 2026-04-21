"""
gantt_chart.py - Gantt Chart Visualization using Matplotlib
Renders side-by-side Gantt charts for FCFS and SJF scheduling results.
Supports both static (normal) and animated (step-by-step) rendering modes.
"""
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.ticker as ticker
from typing import List, Optional
import tkinter as tk
from algorithms import ScheduleResult
# ── Color constants ──────────────────────────────────────────
PROCESS_COLORS = [
    "#4CC9F0",  # sky blue
    "#F72585",  # neon pink
    "#7B2FBE",  # purple
    "#06D6A0",  # mint green
    "#FFD166",  # amber
    "#EF476F",  # coral red
    "#118AB2",  # teal blue
    "#FF9F1C",  # orange
    "#2EC4B6",  # turquoise
    "#E71D36",  # bright red
    "#8338EC",  # violet
    "#3A86FF",  # royal blue
]
IDLE_COLOR  = "#374151"
IDLE_EDGE   = "#6B7280"
CHART_BG    = "#0F172A"
AXES_BG     = "#1E293B"
TEXT_COLOR  = "#E2E8F0"
GRID_COLOR  = "#334155"
TITLE_COLOR = "#94A3B8"
# Step-by-step alpha constants
ALPHA_PAST    = 0.88   # completed blocks
ALPHA_CURRENT = 1.0    # currently executing block (highlighted)
ALPHA_FUTURE  = 0.08   # not yet scheduled
# ── Helpers ──────────────────────────────────────────────────
def _build_pid_color_map(results: List[ScheduleResult]) -> dict:
    """Assign a consistent color to each process PID across all charts."""
    all_pids = []
    for r in results:
        for p in r.processes:
            if p.pid not in all_pids:
                all_pids.append(p.pid)
    all_pids.sort()
    return {pid: PROCESS_COLORS[i % len(PROCESS_COLORS)]
            for i, pid in enumerate(all_pids)}
def _add_shared_legend(fig, color_map: dict):
    legend_handles = [mpatches.Patch(color=c, label=f"  {p}") for p, c in color_map.items()]
    legend_handles.append(mpatches.Patch(color=IDLE_COLOR, edgecolor=IDLE_EDGE, label="  IDLE"))
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        ncol=min(len(legend_handles), 8),
        frameon=True, framealpha=0.15,
        facecolor="#1E293B", edgecolor="#475569",
        fontsize=9, labelcolor=TEXT_COLOR,
        bbox_to_anchor=(0.5, -0.02),
    )
# ── Static (normal) Gantt chart ──────────────────────────────
def create_gantt_figure(results: List[ScheduleResult]) -> plt.Figure:
    """Create a static matplotlib Figure with stacked Gantt charts."""
    n = len(results)
    fig, axes = plt.subplots(n, 1, figsize=(14, 2.8 * n + 0.8), facecolor=CHART_BG)
    if n == 1:
        axes = [axes]
    color_map = _build_pid_color_map(results)
    for ax, result in zip(axes, results):
        ax.set_facecolor(AXES_BG)
        _draw_single_gantt(ax, result, color_map)
    _add_shared_legend(fig, color_map)
    fig.tight_layout(rect=[0, 0.06, 1, 1], pad=1.5, h_pad=2.0)
    return fig
def _draw_single_gantt(ax, result: ScheduleResult, color_map: dict):
    """Draw a single fully-colored Gantt chart onto the given axes."""
    gantt = result.gantt_sequence
    if not gantt:
        ax.text(0.5, 0.5, "No data", transform=ax.transAxes,
                color=TEXT_COLOR, ha="center", va="center")
        return
    bar_height = 0.5
    y_center   = 0.5
    for (pid, start, end) in gantt:
        duration  = end - start
        is_idle   = pid == "IDLE"
        color     = IDLE_COLOR if is_idle else color_map.get(pid, "#64748B")
        edge_color = IDLE_EDGE if is_idle else "#FFFFFF22"
        ax.barh(y=y_center, width=duration, left=start, height=bar_height,
                color=color, edgecolor=edge_color, linewidth=0.8, align="center")
        if duration > 0:
            label = "IDLE" if is_idle else pid
            font_size = min(10, max(7, int(duration * 1.2)))
            ax.text(start + duration / 2, y_center, label,
                    ha="center", va="center",
                    color="#FFFFFF" if not is_idle else "#9CA3AF",
                    fontsize=font_size, fontweight="bold", clip_on=True)
    _style_gantt_axes(ax, result, gantt)
def _style_gantt_axes(ax, result: ScheduleResult, gantt: list):
    """Apply common axis styling (ticks, grid, title, metrics)."""
    time_points = sorted(set(t for _, s, e in gantt for t in [s, e]))
    ax.set_xticks(time_points)
    ax.set_xticklabels([str(t) for t in time_points], color=TEXT_COLOR, fontsize=8)
    ax.tick_params(axis="x", colors=TEXT_COLOR, length=4)
    ax.set_yticks([])
    ax.set_xlim(gantt[0][1] - 0.2, gantt[-1][2] + 0.2)
    ax.set_ylim(0, 1)
    for spine in ax.spines.values():
        spine.set_edgecolor("#475569")
        spine.set_linewidth(0.8)
    ax.xaxis.set_minor_locator(ticker.AutoMinorLocator())
    ax.grid(axis="x", color=GRID_COLOR, linestyle="--", linewidth=0.5, alpha=0.5)
    ax.set_title(f"  {result.algorithm_name}", loc="left",
                 color=TEXT_COLOR, fontsize=10, fontweight="bold", pad=6)
    metrics_text = (
        f"Avg WT: {result.avg_waiting_time:.2f}  |  "
        f"Avg TAT: {result.avg_turnaround_time:.2f}  |  "
        f"CPU: {result.cpu_utilization:.1f}%"
    )
    ax.text(0.99, 1.02, metrics_text, transform=ax.transAxes,
            ha="right", va="bottom", color=TITLE_COLOR, fontsize=8, style="italic")
def embed_gantt_in_frame(frame: tk.Frame, results: List[ScheduleResult]) -> FigureCanvasTkAgg:
    """Embed a static Gantt chart figure inside a tkinter frame."""
    for widget in frame.winfo_children():
        widget.destroy()
    fig = create_gantt_figure(results)
    canvas = FigureCanvasTkAgg(fig, master=frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    return canvas
# ── Animated (step-by-step) Gantt canvas ─────────────────────
class AnimatedGanttCanvas:
    """
    Gantt chart that reveals bars one at a time for step-by-step simulation.
    All bars are pre-drawn (dimmed / invisible), then revealed as steps advance.
    The current block is highlighted with a bright border.
    Usage
    -----
    canvas = AnimatedGanttCanvas(frame, results)
    canvas.go_to_step(3)   # reveal up to step 3 in both algorithms
    canvas.show_all()      # reveal everything
    canvas.destroy()       # clean up
    """
    def __init__(self, frame: tk.Frame, results: List[ScheduleResult]):
        self.frame    = frame
        self.results  = results
        self.color_map = _build_pid_color_map(results)
        # Clear existing widgets
        for widget in frame.winfo_children():
            widget.destroy()
        n = len(results)
        self.fig, axes = plt.subplots(
            n, 1, figsize=(14, 2.8 * n + 1.0), facecolor=CHART_BG
        )
        if n == 1:
            axes = [axes]
        self.axes = list(axes)
        # bars[algo_idx][step_idx]  = Rectangle patch
        # texts[algo_idx][step_idx] = Text artist
        self.bars:  List[List] = []
        self.texts: List[List] = []
        for ax, result in zip(self.axes, self.results):
            ax.set_facecolor(AXES_BG)
            algo_bars, algo_texts = self._init_algo(ax, result)
            self.bars.append(algo_bars)
            self.texts.append(algo_texts)
        _add_shared_legend(self.fig, self.color_map)
        self.fig.tight_layout(rect=[0, 0.06, 1, 1], pad=1.5, h_pad=2.0)
        self.canvas = FigureCanvasTkAgg(self.fig, master=frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    # ── Internal setup ────────────────────────────────────────
    def _init_algo(self, ax, result: ScheduleResult):
        """Draw all bars for one algorithm (dimmed initially)."""
        gantt      = result.gantt_sequence
        bar_height = 0.5
        y_center   = 0.5
        bars, texts = [], []
        for pid, start, end in gantt:
            duration = end - start
            is_idle  = pid == "IDLE"
            color    = IDLE_COLOR if is_idle else self.color_map.get(pid, "#64748B")
            container = ax.barh(
                y=y_center, width=duration, left=start, height=bar_height,
                color=color, edgecolor="#FFFFFF11", linewidth=0.5,
                align="center", alpha=ALPHA_FUTURE,
            )
            bars.append(container[0])   # BarContainer → Rectangle
            label     = "IDLE" if is_idle else pid
            font_size = min(10, max(7, int(duration * 1.2)))
            txt = ax.text(
                start + duration / 2, y_center, label,
                ha="center", va="center", color="#FFFFFF",
                fontsize=font_size, fontweight="bold",
                alpha=0.0, clip_on=True,
            )
            texts.append(txt)
        _style_gantt_axes(ax, result, gantt)
        return bars, texts
    # ── Public API ────────────────────────────────────────────
    def go_to_step(self, step_index: int):
        """Reveal bars up to step_index for all algorithms, highlight current."""
        for algo_idx, result in enumerate(self.results):
            n_total   = len(result.gantt_sequence)
            n_visible = min(step_index + 1, n_total)
            bars      = self.bars[algo_idx]
            texts     = self.texts[algo_idx]
            for i, (bar, txt) in enumerate(zip(bars, texts)):
                if i < n_visible - 1:
                    # Past — fully colored, normal border
                    bar.set_alpha(ALPHA_PAST)
                    bar.set_edgecolor("#FFFFFF33")
                    bar.set_linewidth(0.8)
                    txt.set_alpha(0.85)
                elif i == n_visible - 1:
                    # Current — highlighted bright border
                    bar.set_alpha(ALPHA_CURRENT)
                    bar.set_edgecolor("#FFFFFF")
                    bar.set_linewidth(2.5)
                    txt.set_alpha(1.0)
                else:
                    # Future — dimmed
                    bar.set_alpha(ALPHA_FUTURE)
                    bar.set_edgecolor("#FFFFFF11")
                    bar.set_linewidth(0.5)
                    txt.set_alpha(0.0)
        self.canvas.draw_idle()
    def show_all(self):
        """Fully reveal all bars (no future dimming)."""
        max_steps = max(len(r.gantt_sequence) for r in self.results)
        self.go_to_step(max_steps - 1)
        # Remove highlights
        for algo_idx in range(len(self.results)):
            for bar in self.bars[algo_idx]:
                bar.set_edgecolor("#FFFFFF22")
                bar.set_linewidth(0.8)
        self.canvas.draw_idle()
    def destroy(self):
        """Clean up the matplotlib figure and tkinter widgets."""
        try:
            plt.close(self.fig)
        except Exception:
            pass
        for widget in self.frame.winfo_children():
            widget.destroy()
