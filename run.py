#!/usr/bin/env python3
"""Run script for Task Tracker CLI.

Usage:
    ./run.py --help
    ./run.py add "Buy groceries" --priority high
    ./run.py list
    ./run.py done 1
    ./run.py stats
"""

from task_tracker.cli import cli

if __name__ == "__main__":
    cli()
