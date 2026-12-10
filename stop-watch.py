#!/usr/bin/env python3
"""
Terminal stopwatch.

Keys:
    c  continue (start / resume)
    p  pause
    q  quit

Each time a full minute of running (unpaused) time elapses, a row is
appended to the CSV:  timestamp, session_minutes, total_minutes
The last column is a running total that carries over between runs by
reading the last row already in the CSV.

Usage:
    python3 stopwatch.py [path/to/log.csv]     (default: stopwatch.csv)
"""

import csv
import os
import select
import sys
import termios
import time
import tty
from datetime import datetime

CSV_PATH = sys.argv[1] if len(sys.argv) > 1 else 'stopwatch.csv'
HEADER = ['timestamp', 'session_minutes', 'total_minutes']


def read_previous_total(path):
    if not os.path.exists(path):
        return 0
    last = None
    with open(path, newline='') as f:
        for row in csv.reader(f):
            if row:
                last = row
    try:
        return int(last[-1])
    except (TypeError, ValueError, IndexError):
        return 0


def append_row(path, row):
    is_new = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, 'a', newline='') as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(HEADER)
        writer.writerow(row)


def format_seconds(seconds):
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f'{h:02d}:{m:02d}:{s:02d}'


def read_key(timeout):
    ready, _, _ = select.select([sys.stdin], [], [], timeout)
    if ready:
        return sys.stdin.read(1).lower()
    return None


def main():
    previous_total = read_previous_total(CSV_PATH)
    running = False
    accumulated = 0.0       # running seconds before the current run segment
    segment_start = None    # monotonic time when the current segment started
    minutes_logged = 0      # minutes written to the CSV this session

    old_settings = termios.tcgetattr(sys.stdin)
    try:
        tty.setcbreak(sys.stdin.fileno())
        print(f'Logging to {os.path.abspath(CSV_PATH)} '
              f'(previous total: {previous_total} min)')
        print('c = continue, p = pause, q = quit\n')

        while True:
            key = read_key(0.2)
            now = time.monotonic()

            if key == 'c' and not running:
                running = True
                segment_start = now
            elif key == 'p' and running:
                accumulated += now - segment_start
                running = False
            elif key == 'q':
                break

            elapsed = accumulated + (now - segment_start if running else 0)

            while int(elapsed // 60) > minutes_logged:
                minutes_logged += 1
                append_row(CSV_PATH, [
                    datetime.now().isoformat(timespec='seconds'),
                    minutes_logged,
                    previous_total + minutes_logged,
                ])

            state = 'RUNNING' if running else 'PAUSED '
            sys.stdout.write(
                f'\r{state}  {format_seconds(elapsed)}  '
                f'total: {previous_total + minutes_logged} min ')
            sys.stdout.flush()
    except KeyboardInterrupt:
        pass
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
        print()


if __name__ == '__main__':
    main()
