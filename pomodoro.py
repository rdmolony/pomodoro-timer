#!/usr/bin/env python3
"""
Pomodoro Timer Application
A simple GUI-based Pomodoro timer with screensaver integration for GNOME.
"""

import sys
import argparse
from pomodoro_gui import PomodoroGUI
from pomodoro_core import TimerConfig, PomodoroTimer, MockScreensaverTimer


def main():
    """Main application entry point"""
    parser = argparse.ArgumentParser(description="Pomodoro Timer with GNOME Screensaver")
    parser.add_argument(
        '--test',
        action='store_true',
        help='Run in test mode (shorter durations, no real screensaver)'
    )
    parser.add_argument(
        '--work',
        type=float,
        default=25.0,
        help='Work duration in minutes (default: 25)'
    )
    parser.add_argument(
        '--break',
        type=float,
        default=5.0,
        help='Break duration in minutes (default: 5)'
    )
    parser.add_argument(
        '--warning',
        type=float,
        default=10.0,
        help='Warning time in seconds before break (default: 10)'
    )
    
    args = parser.parse_args()
    
    # Create timer configuration
    if args.test:
        # Test mode with very short durations
        config = TimerConfig(
            work_minutes=0.5,   # 30 seconds
            break_minutes=0.25,  # 15 seconds
            warning_seconds=5.0
        )
        timer = MockScreensaverTimer(config)
        print("Running in TEST MODE - Short durations, no real screensaver")
    else:
        config = TimerConfig(
            work_minutes=args.work,
            break_minutes=args.break,
            warning_seconds=args.warning
        )
        timer = PomodoroTimer(config)
    
    # Create and run GUI
    try:
        app = PomodoroGUI(timer=timer, test_mode=args.test)
        print(f"Starting Pomodoro Timer:")
        print(f"  Work: {config.work_minutes} minutes")
        print(f"  Break: {config.break_minutes} minutes")
        print(f"  Warning: {config.warning_seconds} seconds")
        app.run()
    except KeyboardInterrupt:
        print("\nShutting down...")
        sys.exit(0)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
