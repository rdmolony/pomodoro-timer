#!/usr/bin/env python3
"""
Demo script showing the Pomodoro timer functionality without GUI
"""
import time
from pomodoro_core import MockScreensaverTimer, TimerConfig, TimerState


def demo_pomodoro():
    """Demonstrate Pomodoro timer functionality"""
    
    print("=== Pomodoro Timer Demo (No GUI) ===\n")
    
    # Create timer with very short durations for demo
    config = TimerConfig(
        work_minutes=0.05,  # 3 seconds
        break_minutes=0.03,  # 1.8 seconds
        warning_seconds=1.0
    )
    timer = MockScreensaverTimer(config)
    
    # Track events
    events = []
    
    def log_event(event_name):
        def handler(**kwargs):
            events.append(event_name)
            print(f"📍 Event: {event_name}")
            if 'time_remaining' in kwargs:
                print(f"   Time remaining: {kwargs['time_remaining']:.1f}s")
        return handler
    
    # Register callbacks
    timer.register_callback('work_started', log_event('work_started'))
    timer.register_callback('warning_started', log_event('warning_started'))
    timer.register_callback('work_completed', log_event('work_completed'))
    timer.register_callback('screensaver_triggered', log_event('screensaver_triggered'))
    timer.register_callback('break_started', log_event('break_started'))
    timer.register_callback('break_completed', log_event('break_completed'))
    
    # Add a tick counter
    tick_count = [0]
    def on_tick(time_remaining, state):
        tick_count[0] += 1
        if tick_count[0] % 10 == 0:  # Print every 10 ticks (1 second)
            print(f"⏱️  {state.value}: {time_remaining:.1f}s remaining")
    
    timer.register_callback('timer_tick', on_tick)
    
    print("Starting work session (3 seconds)...")
    timer.start_work()
    
    # Let it run for a full cycle
    time.sleep(6)  # Enough for work + break
    
    print("\n✅ Demo completed!")
    print(f"Events triggered: {', '.join(events)}")
    
    # Demo pause/resume
    print("\n--- Testing Pause/Resume ---")
    timer.start_work()
    print("Started work...")
    time.sleep(1)
    
    timer.pause()
    print("⏸️  Paused!")
    time.sleep(1)
    
    timer.resume()
    print("▶️  Resumed!")
    time.sleep(1)
    
    timer.stop()
    print("⏹️  Stopped!")
    
    print("\n=== Demo Complete ===")


if __name__ == "__main__":
    demo_pomodoro()
