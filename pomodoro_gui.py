"""
GUI interface for Pomodoro timer using tkinter
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import timedelta
import platform
from pomodoro_core import PomodoroTimer, TimerConfig, TimerState, MockScreensaverTimer


class PomodoroGUI:
    """Main GUI application for Pomodoro timer"""
    
    def __init__(self, timer=None, test_mode=False):
        """Initialize GUI with optional custom timer for testing"""
        self.test_mode = test_mode
        
        # Use mock timer in test mode to avoid screensaver
        if timer:
            self.timer = timer
        elif test_mode:
            self.timer = MockScreensaverTimer(TimerConfig(
                work_minutes=0.5,  # 30 seconds for testing
                break_minutes=0.25,  # 15 seconds for testing
                warning_seconds=10.0
            ))
        else:
            self.timer = PomodoroTimer()
        
        self.warning_dialog = None
        self.setup_callbacks()
        self.setup_gui()
        
    def setup_callbacks(self):
        """Register callbacks with timer"""
        self.timer.register_callback("timer_tick", self.on_timer_tick)
        self.timer.register_callback("work_started", self.on_work_started)
        self.timer.register_callback("break_started", self.on_break_started)
        self.timer.register_callback("work_completed", self.on_work_completed)
        self.timer.register_callback("break_completed", self.on_break_completed)
        self.timer.register_callback("warning_started", self.on_warning_started)
        self.timer.register_callback("warning_skipped", self.on_warning_skipped)
        self.timer.register_callback("timer_paused", self.on_timer_paused)
        self.timer.register_callback("timer_resumed", self.on_timer_resumed)
        self.timer.register_callback("timer_stopped", self.on_timer_stopped)
        
    def setup_gui(self):
        """Setup the GUI components"""
        self.root = tk.Tk()
        self.root.title("Pomodoro Timer")
        self.root.geometry("400x300")
        self.root.resizable(False, False)
        
        # Configure style
        style = ttk.Style()
        style.theme_use('clam')
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Status label
        self.status_label = ttk.Label(
            main_frame, 
            text="Ready to start",
            font=('Arial', 14, 'bold')
        )
        self.status_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Timer display
        self.time_label = ttk.Label(
            main_frame,
            text="25:00",
            font=('Arial', 36, 'bold')
        )
        self.time_label.grid(row=1, column=0, columnspan=3, pady=(0, 20))
        
        # Progress bar
        self.progress = ttk.Progressbar(
            main_frame,
            length=350,
            mode='determinate',
            maximum=100
        )
        self.progress.grid(row=2, column=0, columnspan=3, pady=(0, 20))
        
        # Control buttons frame
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=3, column=0, columnspan=3)
        
        # Start Work button
        self.start_work_btn = ttk.Button(
            button_frame,
            text="Start Work",
            command=self.start_work,
            width=12
        )
        self.start_work_btn.grid(row=0, column=0, padx=5)
        
        # Pause/Resume button
        self.pause_btn = ttk.Button(
            button_frame,
            text="Pause",
            command=self.toggle_pause,
            width=12,
            state='disabled'
        )
        self.pause_btn.grid(row=0, column=1, padx=5)
        
        # Stop button
        self.stop_btn = ttk.Button(
            button_frame,
            text="Stop",
            command=self.stop_timer,
            width=12,
            state='disabled'
        )
        self.stop_btn.grid(row=0, column=2, padx=5)
        
        # Settings frame
        settings_frame = ttk.LabelFrame(main_frame, text="Settings", padding="10")
        settings_frame.grid(row=4, column=0, columnspan=3, pady=(20, 0), sticky=(tk.W, tk.E))
        
        # Work duration
        ttk.Label(settings_frame, text="Work (min):").grid(row=0, column=0, sticky=tk.W)
        self.work_spinbox = ttk.Spinbox(
            settings_frame,
            from_=1,
            to=60,
            width=10,
            command=self.update_settings
        )
        self.work_spinbox.set(int(self.timer.config.work_minutes))
        self.work_spinbox.grid(row=0, column=1, padx=(5, 20))
        
        # Break duration
        ttk.Label(settings_frame, text="Break (min):").grid(row=0, column=2, sticky=tk.W)
        self.break_spinbox = ttk.Spinbox(
            settings_frame,
            from_=1,
            to=30,
            width=10,
            command=self.update_settings
        )
        self.break_spinbox.set(int(self.timer.config.break_minutes))
        self.break_spinbox.grid(row=0, column=3, padx=5)
        
    def start_work(self):
        """Start work session"""
        self.timer.start_work()
        
    def toggle_pause(self):
        """Toggle pause/resume"""
        if self.timer.state == TimerState.PAUSED:
            self.timer.resume()
        else:
            self.timer.pause()
            
    def stop_timer(self):
        """Stop the timer"""
        self.timer.stop()
        
    def update_settings(self):
        """Update timer configuration from spinboxes"""
        try:
            work_min = float(self.work_spinbox.get())
            break_min = float(self.break_spinbox.get())
            self.timer.config.work_minutes = work_min
            self.timer.config.break_minutes = break_min
            
            # Update display if idle
            if self.timer.state == TimerState.IDLE:
                self.time_label.config(text=f"{int(work_min):02d}:00")
        except ValueError:
            pass
    
    def format_time(self, seconds):
        """Format seconds to MM:SS string"""
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes:02d}:{secs:02d}"
    
    def on_timer_tick(self, time_remaining, state):
        """Update GUI on timer tick"""
        self.time_label.config(text=self.format_time(time_remaining))
        
        # Update progress bar
        if state == TimerState.WORK:
            total = self.timer.config.work_seconds
        elif state == TimerState.BREAK:
            total = self.timer.config.break_seconds
        else:
            total = 1
            
        progress = ((total - time_remaining) / total) * 100 if total > 0 else 0
        self.progress['value'] = progress
        
    def on_work_started(self, time_remaining):
        """Handle work session start"""
        self.status_label.config(text="Working...", foreground='blue')
        self.start_work_btn.config(state='disabled')
        self.pause_btn.config(state='normal')
        self.stop_btn.config(state='normal')
        self.progress['value'] = 0
        
    def on_break_started(self, time_remaining):
        """Handle break session start"""
        self.status_label.config(text="On Break!", foreground='green')
        self.start_work_btn.config(state='disabled')
        self.pause_btn.config(state='normal')
        self.stop_btn.config(state='normal')
        self.progress['value'] = 0
        
    def on_work_completed(self):
        """Handle work session completion"""
        self.show_notification("Work Complete!", "Time for a break!")
        
    def on_break_completed(self):
        """Handle break completion"""
        self.show_notification("Break Complete!", "Ready for another session?")
        self.on_timer_stopped()
        
    def on_warning_started(self, time_remaining):
        """Show warning dialog before break"""
        self.status_label.config(text="Break coming up!", foreground='orange')
        self.show_warning_dialog()
        
    def on_warning_skipped(self):
        """Handle warning skip"""
        self.status_label.config(text="Working...", foreground='blue')
        if self.warning_dialog:
            self.warning_dialog.destroy()
            self.warning_dialog = None
            
    def on_timer_paused(self, time_remaining):
        """Handle timer pause"""
        self.status_label.config(text="Paused", foreground='gray')
        self.pause_btn.config(text="Resume")
        
    def on_timer_resumed(self, time_remaining):
        """Handle timer resume"""
        if self.timer.state == TimerState.WORK:
            self.status_label.config(text="Working...", foreground='blue')
        elif self.timer.state == TimerState.BREAK:
            self.status_label.config(text="On Break!", foreground='green')
        self.pause_btn.config(text="Pause")
        
    def on_timer_stopped(self):
        """Handle timer stop"""
        self.status_label.config(text="Ready to start", foreground='black')
        self.time_label.config(text=self.format_time(self.timer.config.work_seconds))
        self.progress['value'] = 0
        self.start_work_btn.config(state='normal')
        self.pause_btn.config(state='disabled', text="Pause")
        self.stop_btn.config(state='disabled')
        
    def show_warning_dialog(self):
        """Show warning dialog with skip option"""
        if self.warning_dialog:
            return
            
        self.warning_dialog = tk.Toplevel(self.root)
        self.warning_dialog.title("Break Warning")
        self.warning_dialog.geometry("300x150")
        self.warning_dialog.transient(self.root)
        self.warning_dialog.grab_set()
        
        # Center the dialog
        self.warning_dialog.update_idletasks()
        x = (self.warning_dialog.winfo_screenwidth() // 2) - (150)
        y = (self.warning_dialog.winfo_screenheight() // 2) - (75)
        self.warning_dialog.geometry(f"+{x}+{y}")
        
        frame = ttk.Frame(self.warning_dialog, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(
            frame,
            text="Break starting in 10 seconds!",
            font=('Arial', 12, 'bold')
        ).pack(pady=(0, 10))
        
        ttk.Label(
            frame,
            text="The screensaver will activate."
        ).pack(pady=(0, 20))
        
        ttk.Button(
            frame,
            text="Skip Break",
            command=self.skip_warning,
            width=15
        ).pack()
        
        # Auto-close after 10 seconds
        self.warning_dialog.after(10000, self.close_warning_dialog)
        
    def skip_warning(self):
        """Skip the warning and continue working"""
        self.timer.skip_warning()
        self.close_warning_dialog()
        
    def close_warning_dialog(self):
        """Close warning dialog if it exists"""
        if self.warning_dialog:
            try:
                self.warning_dialog.destroy()
            except:
                pass
            self.warning_dialog = None
            
    def show_notification(self, title, message):
        """Show system notification"""
        if platform.system() == 'Linux':
            try:
                import subprocess
                subprocess.run([
                    'notify-send',
                    title,
                    message,
                    '-t', '5000'
                ], check=False)
            except:
                messagebox.showinfo(title, message)
        else:
            messagebox.showinfo(title, message)
            
    def run(self):
        """Start the GUI main loop"""
        try:
            self.root.mainloop()
        finally:
            self.timer.stop()


def main():
    """Main entry point"""
    import sys
    test_mode = '--test' in sys.argv
    app = PomodoroGUI(test_mode=test_mode)
    app.run()


if __name__ == "__main__":
    main()
