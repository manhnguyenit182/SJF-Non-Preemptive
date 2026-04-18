"""
main.py - Entry point for CPU Scheduling Algorithm Demo
Launches the SJF Non-Preemptive vs FCFS comparison application.
"""

import tkinter as tk
import sys
import os


def check_dependencies():
    """Check that required packages are installed."""
    missing = []
    try:
        import matplotlib
    except ImportError:
        missing.append("matplotlib")

    if missing:
        print("=" * 60)
        print("Missing required packages:")
        for pkg in missing:
            print(f"  - {pkg}")
        print("\nInstall them with:")
        print(f"  pip install {' '.join(missing)}")
        print("=" * 60)
        sys.exit(1)


def main():
    check_dependencies()

    # Import GUI after dependency check
    from gui import App

    app = App()

    # Center window on screen
    app.update_idletasks()
    w = app.winfo_width()
    h = app.winfo_height()
    x = (app.winfo_screenwidth()  // 2) - (w // 2)
    y = (app.winfo_screenheight() // 2) - (h // 2)
    app.geometry(f"{w}x{h}+{x}+{y}")

    app.mainloop()


if __name__ == "__main__":
    main()
