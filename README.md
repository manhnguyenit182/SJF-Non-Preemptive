# 🚀 CPU Scheduling Simulator

[![Python Version](https://img.shields.io/badge/python-3.7%2B-blue.svg)](https://www.python.org/)
[![UI Framework](https://img.shields.io/badge/UI-Tkinter-orange.svg)](https://docs.python.org/3/library/tkinter.html)
[![Graphics](https://img.shields.io/badge/Graphics-Matplotlib-green.svg)](https://matplotlib.org/)

A professional Python application designed to simulate, visualize, and compare CPU scheduling algorithms. This tool provides a side-by-side comparison between **SJF (Shortest Job First) Non-Preemptive** and **FCFS (First Come First Served)**, complete with real-time Gantt charts and performance metrics.

---

## ✨ Features

- **Interactive Data Entry**: Add, modify, or remove processes with custom Arrival and Burst times.
- **Smart Data Generation**: Instantly generate 5-8 random processes for rapid testing.
- **Comprehensive Metrics**: Automatic calculation of:
  - ⏱️ **Start Time (ST)** & **Completion Time (CT)**
  - 🔄 **Turnaround Time (TAT)**
  - ⏳ **Waiting Time (WT)** & **Response Time (RT)**
  - ⚡ **CPU Utilization** & **Throughput**
- **Side-by-Side Comparison**: Highlights the superior algorithm for each metric (e.g., lower average waiting time).
- **Dynamic Gantt Charts**: High-quality visualizations powered by `matplotlib`, including IDLE time tracking.
- **Modern Dark UI**: A sleek, professional dark theme for enhanced focus and readability.

---

## 🏗️ Architecture

The codebase follows a modular design for maintainability and clarity:

### 1. `algorithms.py` (Core Logic)
Pure logic implementation of scheduling algorithms.
- **FCFS**: Simple queue-based scheduling.
- **SJF (Non-Preemptive)**: Optimal waiting time scheduling by selecting the shortest burst time in the ready queue.

### 2. `gui.py` (User Interface)
A responsive Tkinter interface divided into two main sections:
- **Control Panel**: Data entry, process management, and simulation controls.
- **Display Panel**: Tabbed interface switching between data tables and visual charts.

### 3. `gantt_chart.py` (Visualization)
Bridges `matplotlib` and `Tkinter` to provide embedded, interactive scheduling charts.

### 4. `main.py` (Entry Point)
Handles environment validation, dependency checks, and window initialization.

---

## 🚀 Getting Started

### Prerequisites

- Python 3.7 or higher installed on your system.

### Installation

1. **Clone the repository**:
   ```bash
   git clone <repo-url>
   cd "sjf non preemptive"
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

### Running the App

```bash
python main.py
```

---

## 🧠 Algorithm Insights

| Algorithm | Strategy | Best Used For... | Pros | Cons |
| :--- | :--- | :--- | :--- | :--- |
| **FCFS** | First-Come, First-Served | Simple systems | Easy to understand | Convoy effect (long waits) |
| **SJF** | Shortest-Job-First | Minimizing wait time | Most efficient | Potential starvation |

---

<p align="center">
  <i>Developed for educational purposes in CPU scheduling visualization.</i><br>
  <b>Engineered with precision for clarity and performance.</b>
</p>
