"""
algorithms.py - CPU Scheduling Algorithms
Implements FCFS and SJF Non-Preemptive scheduling algorithms.
"""

from dataclasses import dataclass, field
from typing import List, Tuple


@dataclass
class Process:
    """Represents a process in the scheduling simulation."""
    pid: str
    arrival_time: int
    burst_time: int
    # Computed fields
    start_time: int = -1
    completion_time: int = -1
    turnaround_time: int = -1
    waiting_time: int = -1
    response_time: int = -1

    def compute_metrics(self):
        """Compute TAT, WT, RT after CT and start_time are set."""
        self.turnaround_time = self.completion_time - self.arrival_time
        self.waiting_time = self.turnaround_time - self.burst_time
        self.response_time = self.start_time - self.arrival_time

    def clone(self) -> "Process":
        return Process(
            pid=self.pid,
            arrival_time=self.arrival_time,
            burst_time=self.burst_time,
        )


@dataclass
class ScheduleResult:
    """Contains full results of a scheduling run."""
    algorithm_name: str
    processes: List[Process]
    gantt_sequence: List[Tuple[str, int, int]]  # (pid_or_IDLE, start, end)

    @property
    def avg_turnaround_time(self) -> float:
        return sum(p.turnaround_time for p in self.processes) / len(self.processes)

    @property
    def avg_waiting_time(self) -> float:
        return sum(p.waiting_time for p in self.processes) / len(self.processes)

    @property
    def avg_response_time(self) -> float:
        return sum(p.response_time for p in self.processes) / len(self.processes)

    @property
    def total_time(self) -> int:
        if not self.gantt_sequence:
            return 0
        return self.gantt_sequence[-1][2]

    @property
    def total_burst(self) -> int:
        return sum(p.burst_time for p in self.processes)

    @property
    def cpu_utilization(self) -> float:
        if self.total_time == 0:
            return 0.0
        return (self.total_burst / self.total_time) * 100

    @property
    def throughput(self) -> float:
        if self.total_time == 0:
            return 0.0
        return len(self.processes) / self.total_time


def run_fcfs(processes: List[Process]) -> ScheduleResult:
    """
    First Come First Served (FCFS) Scheduling Algorithm.

    - Non-preemptive
    - Processes are executed in order of arrival time
    - Ties broken by process insertion order (stable sort)
    """
    # Clone and sort by arrival time
    procs = [p.clone() for p in processes]
    procs.sort(key=lambda p: (p.arrival_time, p.pid))

    current_time = 0
    gantt: List[Tuple[str, int, int]] = []

    for p in procs:
        # CPU idle gap
        if current_time < p.arrival_time:
            gantt.append(("IDLE", current_time, p.arrival_time))
            current_time = p.arrival_time

        p.start_time = current_time
        p.completion_time = current_time + p.burst_time
        p.compute_metrics()
        gantt.append((p.pid, p.start_time, p.completion_time))
        current_time = p.completion_time

    return ScheduleResult(
        algorithm_name="FCFS (First Come First Served)",
        processes=procs,
        gantt_sequence=gantt,
    )


def run_sjf_non_preemptive(processes: List[Process]) -> ScheduleResult:
    """
    Shortest Job First (SJF) Non-Preemptive Scheduling Algorithm.

    - Non-preemptive: once a process starts, it runs to completion
    - At each scheduling decision, pick the ready process with smallest burst_time
    - Ties broken by arrival_time, then pid
    """
    procs = [p.clone() for p in processes]
    remaining = list(procs)  # processes not yet scheduled
    remaining.sort(key=lambda p: (p.arrival_time, p.pid))

    current_time = 0
    gantt: List[Tuple[str, int, int]] = []
    scheduled = []

    while remaining:
        # Find all processes that have arrived by current_time
        ready = [p for p in remaining if p.arrival_time <= current_time]

        if not ready:
            # No process ready — CPU idle until next arrival
            next_arrival = min(p.arrival_time for p in remaining)
            gantt.append(("IDLE", current_time, next_arrival))
            current_time = next_arrival
            continue

        # Among ready processes, pick the one with shortest burst time
        # Tie-break: arrival_time, then pid
        chosen = min(ready, key=lambda p: (p.burst_time, p.arrival_time, p.pid))
        remaining.remove(chosen)

        chosen.start_time = current_time
        chosen.completion_time = current_time + chosen.burst_time
        chosen.compute_metrics()
        gantt.append((chosen.pid, chosen.start_time, chosen.completion_time))
        current_time = chosen.completion_time
        scheduled.append(chosen)

    return ScheduleResult(
        algorithm_name="SJF Non-Preemptive (Shortest Job First)",
        processes=scheduled,
        gantt_sequence=gantt,
    )
