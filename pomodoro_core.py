"""
Core Pomodoro timer business logic - loosely coupled from UI
"""
import time
import subprocess
from enum import Enum
from typing import Optional, Callable, Dict, Any
from dataclasses import dataclass
from threading import Thread, Event


class TimerState(Enum):
    IDLE = "idle"
    WORK = "work"
    BREAK = "break"
    WARNING = "warning"
    PAUSED = "paused"


@dataclass
class TimerConfig:
    """Configuration for the Pomodoro timer"""
    work_minutes: float = 25.0
    break_minutes: float = 5.0
    warning_seconds: float = 10.0
    
    @property
    def work_seconds(self) -> float:
        return self.work_minutes * 60
    
    @property
    def break_seconds(self) -> float:
        return self.break_minutes * 60


class PomodoroTimer:
    """Core Pomodoro timer logic with event callbacks"""
    
    def __init__(self, config: Optional[TimerConfig] = None):
        self.config = config or TimerConfig()
        self.state = TimerState.IDLE
        self.time_remaining = 0.0
        self.callbacks: Dict[str, Callable] = {}
        self._stop_event = Event()
        self._timer_thread: Optional[Thread] = None
        self._paused_time = 0.0
        
    def register_callback(self, event: str, callback: Callable):
        """Register a callback for an event"""
        self.callbacks[event] = callback
        
    def _emit(self, event: str, **kwargs):
        """Emit an event to registered callbacks"""
        if event in self.callbacks:
            self.callbacks[event](**kwargs)
    
    def start_work(self):
        """Start a work session"""
        self._stop_current_timer()
        self.state = TimerState.WORK
        self.time_remaining = self.config.work_seconds
        self._start_timer()
        self._emit("work_started", time_remaining=self.time_remaining)
    
    def start_break(self):
        """Start a break session"""
        self._stop_current_timer()
        self.state = TimerState.BREAK
        self.time_remaining = self.config.break_seconds
        self._start_timer()
        self._emit("break_started", time_remaining=self.time_remaining)
        
    def pause(self):
        """Pause the current timer"""
        if self.state in [TimerState.WORK, TimerState.BREAK]:
            self._paused_time = self.time_remaining
            self._stop_current_timer()
            self.state = TimerState.PAUSED
            self._emit("timer_paused", time_remaining=self._paused_time)
    
    def resume(self):
        """Resume a paused timer"""
        if self.state == TimerState.PAUSED and self._paused_time > 0:
            # Determine what state to resume to based on remaining time
            if self._paused_time > self.config.break_seconds:
                self.state = TimerState.WORK
            else:
                self.state = TimerState.BREAK
            self.time_remaining = self._paused_time
            self._start_timer()
            self._emit("timer_resumed", time_remaining=self.time_remaining)
    
    def stop(self):
        """Stop the current timer"""
        self._stop_current_timer()
        self.state = TimerState.IDLE
        self.time_remaining = 0.0
        self._paused_time = 0.0
        self._emit("timer_stopped")
    
    def skip_warning(self):
        """Skip the warning and continue working"""
        if self.state == TimerState.WARNING:
            # Add warning time back and continue work
            self.state = TimerState.WORK
            self.time_remaining = self.config.warning_seconds
            self._emit("warning_skipped")
    
    def _start_timer(self):
        """Start the timer thread"""
        self._stop_event.clear()
        self._timer_thread = Thread(target=self._timer_loop, daemon=True)
        self._timer_thread.start()
    
    def _stop_current_timer(self):
        """Stop the current timer thread"""
        if self._timer_thread and self._timer_thread.is_alive():
            self._stop_event.set()
            self._timer_thread.join(timeout=1.0)
    
    def _timer_loop(self):
        """Main timer loop running in separate thread"""
        while not self._stop_event.is_set() and self.time_remaining > 0:
            # Check for warning period during work
            if (self.state == TimerState.WORK and 
                self.time_remaining <= self.config.warning_seconds and
                self.time_remaining > 0):
                self.state = TimerState.WARNING
                self._emit("warning_started", time_remaining=self.time_remaining)
            
            # Emit tick event
            self._emit("timer_tick", 
                      time_remaining=self.time_remaining,
                      state=self.state)
            
            # Sleep for a short interval
            self._stop_event.wait(0.1)
            if not self._stop_event.is_set():
                self.time_remaining = max(0, self.time_remaining - 0.1)
        
        # Handle timer completion
        if self.time_remaining <= 0 and not self._stop_event.is_set():
            self._handle_timer_complete()
    
    def _handle_timer_complete(self):
        """Handle timer completion based on current state"""
        if self.state in [TimerState.WORK, TimerState.WARNING]:
            self._emit("work_completed")
            self.trigger_screensaver()
            # Don't call start_break directly as we're in the timer thread
            # Instead, schedule it to run after this thread completes
            self.state = TimerState.IDLE
            from threading import Timer
            Timer(0.1, self.start_break).start()
        elif self.state == TimerState.BREAK:
            self._emit("break_completed")
            self.state = TimerState.IDLE
    
    def trigger_screensaver(self):
        """Trigger GNOME screensaver"""
        try:
            subprocess.run([
                "dbus-send",
                "--type=method_call",
                "--dest=org.gnome.ScreenSaver",
                "/org/gnome/ScreenSaver",
                "org.gnome.ScreenSaver.SetActive",
                "boolean:true"
            ], check=False, capture_output=True)
            self._emit("screensaver_triggered")
        except Exception as e:
            self._emit("screensaver_error", error=str(e))


class MockScreensaverTimer(PomodoroTimer):
    """Mock timer that doesn't actually trigger screensaver (for testing)"""
    
    def trigger_screensaver(self):
        """Mock screensaver trigger"""
        self._emit("screensaver_triggered")
