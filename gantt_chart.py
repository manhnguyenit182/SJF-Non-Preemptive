"""
gantt_chart.py - Gantt Chart Visualization using Matplotlib
Renders side-by-side Gantt charts for FCFS and SJF scheduling results.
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


# Vibrant color palette for processes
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

IDLE_COLOR = "#374151"
IDLE_EDGE = "#6B7280"
CHART_BG = "#0F172A"
AXES_BG = "#1E293B"
TEXT_COLOR = "#E2E8F0"
GRID_COLOR = "#334155"
TITLE_COLOR = "#94A3B8"


def _build_pid_color_map(results: List[ScheduleResult]) -> dict:
    """Assign a consistent color to each process PID across all charts."""
    all_pids = []
    for r in results:
        for p in r.processes:
            if p.pid not in all_pids:
                all_pids.append(p.pid)
    all_pids.sort()
    color_map = {}
    for i, pid in enumerate(all_pids):
        color_map[pid] = PROCESS_COLORS[i % len(PROCESS_COLORS)]
    return color_map


def create_gantt_figure(results: List[ScheduleResult]) -> plt.Figure:
    """
    Create a matplotlib Figure containing stacked Gantt charts for each algorithm.

    Parameters
    ----------
    results : list of ScheduleResult
        One result per algorithm to display.

    Returns
    -------
    fig : matplotlib.figure.Figure
    """
    n = len(results)
    fig, axes = plt.subplots(
        n, 1,
        figsize=(14, 2.8 * n + 0.8),
        facecolor=CHART_BG,
    )
    if n == 1:
        axes = [axes]

    color_map = _build_pid_color_map(results)

    for ax, result in zip(axes, results):
        ax.set_facecolor(AXES_BG)
        _draw_single_gantt(ax, result, color_map)

    # Shared legend at the bottom
    legend_handles = []
    for pid, color in color_map.items():
        patch = mpatches.Patch(color=color, label=f"  {pid}")
        legend_handles.append(patch)
    idle_patch = mpatches.Patch(color=IDLE_COLOR, edgecolor=IDLE_EDGE, label="  IDLE")
    legend_handles.append(idle_patch)

    fig.legend(
        handles=legend_handles,
        loc="lower center",
        ncol=min(len(legend_handles), 8),
        frameon=True,
        framealpha=0.15,
        facecolor="#1E293B",
        edgecolor="#475569",
        fontsize=9,
        labelcolor=TEXT_COLOR,
        bbox_to_anchor=(0.5, -0.02),
    )

    fig.tight_layout(rect=[0, 0.06, 1, 1], pad=1.5, h_pad=2.0)
    return fig


def _draw_single_gantt(ax, result: ScheduleResult, color_map: dict):
    """Draw a single Gantt chart onto the given axes."""
    gantt = result.gantt_sequence
    if not gantt:
        ax.text(0.5, 0.5, "No data", transform=ax.transAxes,
                color=TEXT_COLOR, ha="center", va="center")
        return

    bar_height = 0.5
    y_center = 0.5
    y_bottom = y_center - bar_height / 2

    for (pid, start, end) in gantt:
        duration = end - start
        is_idle = pid == "IDLE"
        color = IDLE_COLOR if is_idle else color_map.get(pid, "#64748B")
        edge_color = IDLE_EDGE if is_idle else "#FFFFFF22"

        # Draw bar
        ax.barh(
            y=y_center,
            width=duration,
            left=start,
            height=bar_height,
            color=color,
            edgecolor=edge_color,
            linewidth=0.8,
            align="center",
        )

        # Label inside bar (only if wide enough)
        if duration > 0:
            label = "IDLE" if is_idle else pid
            font_size = min(10, max(7, int(duration * 1.2)))
            ax.text(
                start + duration / 2,
                y_center,
                label,
                ha="center",
                va="center",
                color="#FFFFFF" if not is_idle else "#9CA3AF",
                fontsize=font_size,
                fontweight="bold",
                clip_on=True,
            )

    # Time tick marks at segment boundaries
    time_points = sorted(set(t for _, s, e in gantt for t in [s, e]))
    ax.set_xticks(time_points)
    ax.set_xticklabels(
        [str(t) for t in time_points],
        color=TEXT_COLOR,
        fontsize=8,
    )
    ax.tick_params(axis="x", colors=TEXT_COLOR, length=4)

    # Style axes
    ax.set_yticks([])
    ax.set_xlim(gantt[0][1] - 0.2, gantt[-1][2] + 0.2)
    ax.set_ylim(0, 1)

    for spine in ax.spines.values():
        spine.set_edgecolor("#475569")
        spine.set_linewidth(0.8)

    ax.xaxis.set_minor_locator(ticker.AutoMinorLocator())
    ax.grid(axis="x", color=GRID_COLOR, linestyle="--", linewidth=0.5, alpha=0.5)

    # Title
    ax.set_title(
        f"  {result.algorithm_name}",
        loc="left",
        color=TEXT_COLOR,
        fontsize=10,
        fontweight="bold",
        pad=6,
    )

    # Metrics annotation (top right)
    metrics_text = (
        f"Avg WT: {result.avg_waiting_time:.2f}  |  "
        f"Avg TAT: {result.avg_turnaround_time:.2f}  |  "
        f"CPU: {result.cpu_utilization:.1f}%"
    )
    ax.text(
        0.99, 1.02,
        metrics_text,
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        color=TITLE_COLOR,
        fontsize=8,
        style="italic",
    )


def embed_gantt_in_frame(frame: tk.Frame, results: List[ScheduleResult]) -> FigureCanvasTkAgg:
    """
    Embed a Gantt chart figure inside a tkinter frame.

    Returns the FigureCanvasTkAgg so caller can call .get_tk_widget() or .draw().
    """
    # Clear old widgets
    for widget in frame.winfo_children():
        widget.destroy()

    fig = create_gantt_figure(results)
    canvas = FigureCanvasTkAgg(fig, master=frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    return canvas
