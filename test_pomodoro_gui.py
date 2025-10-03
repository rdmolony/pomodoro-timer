"""
Tests for GUI components
"""
import unittest
from unittest.mock import Mock, MagicMock, patch, PropertyMock
import tkinter as tk
from pomodoro_gui import PomodoroGUI
from pomodoro_core import TimerConfig, TimerState, MockScreensaverTimer


class TestPomodoroGUI(unittest.TestCase):
    """Test GUI components and interactions"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Create mock timer
        self.mock_timer = Mock(spec=MockScreensaverTimer)
        self.mock_timer.state = TimerState.IDLE
        self.mock_timer.time_remaining = 0
        self.mock_timer.config = TimerConfig(
            work_minutes=25,
            break_minutes=5,
            warning_seconds=10
        )
        
        # Store callbacks when register_callback is called
        self.callbacks = {}
        def register_callback(event, callback):
            self.callbacks[event] = callback
        self.mock_timer.register_callback = Mock(side_effect=register_callback)
        
        # Create GUI with mock timer
        self.gui = PomodoroGUI(timer=self.mock_timer, test_mode=True)
    
    def tearDown(self):
        """Clean up after tests"""
        try:
            self.gui.root.quit()
            self.gui.root.destroy()
        except:
            pass
    
    def test_gui_initialization(self):
        """Test GUI components are created properly"""
        self.assertIsNotNone(self.gui.root)
        self.assertIsNotNone(self.gui.status_label)
        self.assertIsNotNone(self.gui.time_label)
        self.assertIsNotNone(self.gui.progress)
        self.assertIsNotNone(self.gui.start_work_btn)
        self.assertIsNotNone(self.gui.pause_btn)
        self.assertIsNotNone(self.gui.stop_btn)
        self.assertIsNotNone(self.gui.work_spinbox)
        self.assertIsNotNone(self.gui.break_spinbox)
    
    def test_callbacks_registered(self):
        """Test all callbacks are registered with timer"""
        expected_callbacks = [
            'timer_tick', 'work_started', 'break_started',
            'work_completed', 'break_completed', 'warning_started',
            'warning_skipped', 'timer_paused', 'timer_resumed',
            'timer_stopped'
        ]
        
        for callback in expected_callbacks:
            self.assertIn(callback, self.callbacks)
    
    def test_start_work_button(self):
        """Test start work button calls timer.start_work"""
        self.gui.start_work()
        self.mock_timer.start_work.assert_called_once()
    
    def test_pause_button_when_running(self):
        """Test pause button when timer is running"""
        self.mock_timer.state = TimerState.WORK
        self.gui.toggle_pause()
        self.mock_timer.pause.assert_called_once()
    
    def test_resume_button_when_paused(self):
        """Test resume button when timer is paused"""
        self.mock_timer.state = TimerState.PAUSED
        self.gui.toggle_pause()
        self.mock_timer.resume.assert_called_once()
    
    def test_stop_button(self):
        """Test stop button calls timer.stop"""
        self.gui.stop_timer()
        self.mock_timer.stop.assert_called_once()
    
    def test_time_formatting(self):
        """Test time formatting function"""
        self.assertEqual(self.gui.format_time(0), "00:00")
        self.assertEqual(self.gui.format_time(59), "00:59")
        self.assertEqual(self.gui.format_time(60), "01:00")
        self.assertEqual(self.gui.format_time(1500), "25:00")
        self.assertEqual(self.gui.format_time(3661), "61:01")
    
    def test_on_timer_tick_updates_display(self):
        """Test timer tick updates time display and progress"""
        # Simulate timer tick during work
        self.mock_timer.state = TimerState.WORK
        self.gui.on_timer_tick(1200, TimerState.WORK)  # 20 minutes remaining
        
        # Check time label updated
        self.assertEqual(self.gui.time_label.cget('text'), "20:00")
        
        # Check progress bar updated (5 minutes elapsed out of 25)
        expected_progress = ((1500 - 1200) / 1500) * 100
        self.assertAlmostEqual(self.gui.progress['value'], expected_progress, places=1)
    
    def test_on_work_started_updates_ui(self):
        """Test UI updates when work starts"""
        self.gui.on_work_started(1500)
        
        # Check status
        self.assertIn("Working", self.gui.status_label.cget('text'))
        
        # Check button states
        self.assertEqual(self.gui.start_work_btn['state'], str(tk.DISABLED))
        self.assertEqual(self.gui.pause_btn['state'], str(tk.NORMAL))
        self.assertEqual(self.gui.stop_btn['state'], str(tk.NORMAL))
    
    def test_on_break_started_updates_ui(self):
        """Test UI updates when break starts"""
        self.gui.on_break_started(300)
        
        # Check status
        self.assertIn("Break", self.gui.status_label.cget('text'))
        
        # Check button states
        self.assertEqual(self.gui.start_work_btn['state'], str(tk.DISABLED))
    
    def test_on_timer_stopped_resets_ui(self):
        """Test UI resets when timer stops"""
        self.gui.on_timer_stopped()
        
        # Check status
        self.assertIn("Ready", self.gui.status_label.cget('text'))
        
        # Check button states
        self.assertEqual(self.gui.start_work_btn['state'], str(tk.NORMAL))
        self.assertEqual(self.gui.pause_btn['state'], str(tk.DISABLED))
        self.assertEqual(self.gui.stop_btn['state'], str(tk.DISABLED))
        
        # Check progress reset
        self.assertEqual(self.gui.progress['value'], 0)
    
    def test_update_settings_from_spinboxes(self):
        """Test updating timer config from spinboxes"""
        self.gui.work_spinbox.set("30")
        self.gui.break_spinbox.set("10")
        self.gui.update_settings()
        
        self.assertEqual(self.mock_timer.config.work_minutes, 30)
        self.assertEqual(self.mock_timer.config.break_minutes, 10)
    
    def test_warning_dialog_creation(self):
        """Test warning dialog is created properly"""
        self.gui.show_warning_dialog()
        
        self.assertIsNotNone(self.gui.warning_dialog)
        self.assertIsInstance(self.gui.warning_dialog, tk.Toplevel)
        
        # Clean up
        self.gui.close_warning_dialog()
    
    def test_skip_warning_calls_timer_method(self):
        """Test skip warning button calls timer.skip_warning"""
        self.gui.show_warning_dialog()
        self.gui.skip_warning()
        
        self.mock_timer.skip_warning.assert_called_once()
        self.assertIsNone(self.gui.warning_dialog)
    
    @patch('tkinter.messagebox.showinfo')
    @patch('platform.system')
    def test_notification_fallback(self, mock_platform, mock_msgbox):
        """Test notification falls back to messagebox on non-Linux"""
        mock_platform.return_value = 'Windows'
        
        self.gui.show_notification("Test Title", "Test Message")
        mock_msgbox.assert_called_once_with("Test Title", "Test Message")
    
    @patch('subprocess.run')
    @patch('platform.system')
    def test_notification_linux(self, mock_platform, mock_subprocess):
        """Test notification uses notify-send on Linux"""
        mock_platform.return_value = 'Linux'
        
        self.gui.show_notification("Test Title", "Test Message")
        mock_subprocess.assert_called_once()
        
        args = mock_subprocess.call_args[0][0]
        self.assertIn('notify-send', args)
        self.assertIn('Test Title', args)
        self.assertIn('Test Message', args)


class TestGUICallbacks(unittest.TestCase):
    """Test GUI callback handlers"""
    
    def setUp(self):
        """Set up for callback tests"""
        self.mock_timer = Mock(spec=MockScreensaverTimer)
        self.mock_timer.state = TimerState.IDLE
        self.mock_timer.config = TimerConfig()
        self.mock_timer.register_callback = Mock()
        
        self.gui = PomodoroGUI(timer=self.mock_timer, test_mode=True)
    
    def tearDown(self):
        """Clean up"""
        try:
            self.gui.root.quit()
            self.gui.root.destroy()
        except:
            pass
    
    def test_pause_button_text_changes(self):
        """Test pause button text changes between Pause and Resume"""
        # Initially should be "Pause"
        self.assertEqual(self.gui.pause_btn.cget('text'), "Pause")
        
        # After pausing
        self.gui.on_timer_paused(100)
        self.assertEqual(self.gui.pause_btn.cget('text'), "Resume")
        
        # After resuming
        self.gui.on_timer_resumed(100)
        self.assertEqual(self.gui.pause_btn.cget('text'), "Pause")
    
    @patch('tkinter.messagebox.showinfo')
    def test_work_completed_notification(self, mock_msgbox):
        """Test notification shown when work completes"""
        self.gui.on_work_completed()
        mock_msgbox.assert_called()
        
        args = mock_msgbox.call_args[0]
        self.assertIn("Complete", args[0])
        self.assertIn("break", args[1].lower())
    
    @patch('tkinter.messagebox.showinfo')
    def test_break_completed_notification(self, mock_msgbox):
        """Test notification shown when break completes"""
        self.gui.on_break_completed()
        mock_msgbox.assert_called()
        
        args = mock_msgbox.call_args[0]
        self.assertIn("Complete", args[0])


class TestGUIIntegration(unittest.TestCase):
    """Integration tests with real timer"""
    
    @patch('subprocess.run')  # Mock screensaver trigger
    def test_gui_with_real_timer(self, mock_subprocess):
        """Test GUI with real timer (very short durations)"""
        config = TimerConfig(
            work_minutes=0.05,  # 3 seconds
            break_minutes=0.03,  # 1.8 seconds
            warning_seconds=1.0
        )
        timer = MockScreensaverTimer(config)
        gui = PomodoroGUI(timer=timer, test_mode=True)
        
        # Start work
        gui.start_work()
        self.assertEqual(timer.state, TimerState.WORK)
        
        # Stop after brief period
        import time
        time.sleep(0.5)
        gui.stop_timer()
        self.assertEqual(timer.state, TimerState.IDLE)
        
        # Clean up
        try:
            gui.root.quit()
            gui.root.destroy()
        except:
            pass


if __name__ == '__main__':
    unittest.main(verbosity=2)
