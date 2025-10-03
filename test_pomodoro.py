"""
Comprehensive test suite for Pomodoro timer
"""
import unittest
from unittest.mock import Mock, patch, MagicMock, call
import time
import threading
from pomodoro_core import (
    PomodoroTimer, TimerConfig, TimerState, MockScreensaverTimer
)


class TestTimerConfig(unittest.TestCase):
    """Test TimerConfig class"""
    
    def test_default_config(self):
        """Test default configuration values"""
        config = TimerConfig()
        self.assertEqual(config.work_minutes, 25.0)
        self.assertEqual(config.break_minutes, 5.0)
        self.assertEqual(config.warning_seconds, 10.0)
        self.assertEqual(config.work_seconds, 1500.0)
        self.assertEqual(config.break_seconds, 300.0)
    
    def test_custom_config(self):
        """Test custom configuration"""
        config = TimerConfig(work_minutes=30, break_minutes=10, warning_seconds=15)
        self.assertEqual(config.work_minutes, 30)
        self.assertEqual(config.break_minutes, 10)
        self.assertEqual(config.warning_seconds, 15)
        self.assertEqual(config.work_seconds, 1800)
        self.assertEqual(config.break_seconds, 600)


class TestPomodoroTimer(unittest.TestCase):
    """Test PomodoroTimer business logic"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Use very short durations for testing
        self.config = TimerConfig(
            work_minutes=0.05,  # 3 seconds
            break_minutes=0.03,  # 1.8 seconds
            warning_seconds=1.0
        )
        self.timer = MockScreensaverTimer(self.config)
        self.callbacks = {}
        
        # Register mock callbacks for all events
        events = [
            'work_started', 'break_started', 'work_completed',
            'break_completed', 'warning_started', 'warning_skipped',
            'timer_paused', 'timer_resumed', 'timer_stopped',
            'timer_tick', 'screensaver_triggered'
        ]
        for event in events:
            self.callbacks[event] = Mock()
            self.timer.register_callback(event, self.callbacks[event])
    
    def tearDown(self):
        """Clean up after tests"""
        self.timer.stop()
        time.sleep(0.1)  # Give threads time to clean up
    
    def test_initial_state(self):
        """Test initial timer state"""
        self.assertEqual(self.timer.state, TimerState.IDLE)
        self.assertEqual(self.timer.time_remaining, 0.0)
    
    def test_start_work(self):
        """Test starting work session"""
        self.timer.start_work()
        self.assertEqual(self.timer.state, TimerState.WORK)
        self.assertAlmostEqual(self.timer.time_remaining, 3.0, places=1)
        self.callbacks['work_started'].assert_called_once()
        
    def test_start_break(self):
        """Test starting break session"""
        self.timer.start_break()
        self.assertEqual(self.timer.state, TimerState.BREAK)
        self.assertAlmostEqual(self.timer.time_remaining, 1.8, places=1)
        self.callbacks['break_started'].assert_called_once()
    
    def test_pause_resume(self):
        """Test pause and resume functionality"""
        self.timer.start_work()
        time.sleep(0.5)
        
        # Pause
        self.timer.pause()
        self.assertEqual(self.timer.state, TimerState.PAUSED)
        self.callbacks['timer_paused'].assert_called()
        paused_time = self.timer._paused_time
        
        time.sleep(0.5)  # Time should not decrease while paused
        
        # Resume
        self.timer.resume()
        self.assertEqual(self.timer.state, TimerState.WORK)
        self.assertAlmostEqual(self.timer.time_remaining, paused_time, places=1)
        self.callbacks['timer_resumed'].assert_called()
    
    def test_stop(self):
        """Test stopping timer"""
        self.timer.start_work()
        time.sleep(0.2)
        self.timer.stop()
        
        self.assertEqual(self.timer.state, TimerState.IDLE)
        self.assertEqual(self.timer.time_remaining, 0.0)
        self.callbacks['timer_stopped'].assert_called()
    
    def test_timer_tick_events(self):
        """Test that timer tick events are emitted"""
        self.timer.start_work()
        time.sleep(0.5)
        self.timer.stop()
        
        # Should have received multiple tick events
        self.assertGreater(self.callbacks['timer_tick'].call_count, 3)
    
    def test_warning_period(self):
        """Test warning period before break"""
        # Use config with 2 second work, 1 second warning
        config = TimerConfig(
            work_minutes=0.033,  # ~2 seconds
            break_minutes=0.02,
            warning_seconds=1.0
        )
        timer = MockScreensaverTimer(config)
        warning_callback = Mock()
        timer.register_callback('warning_started', warning_callback)
        
        timer.start_work()
        time.sleep(1.5)  # Wait until warning period
        
        # Check that warning was triggered
        warning_callback.assert_called()
        timer.stop()
    
    def test_skip_warning(self):
        """Test skipping warning"""
        # Start work and wait for warning
        config = TimerConfig(
            work_minutes=0.033,  # ~2 seconds
            break_minutes=0.02,
            warning_seconds=1.0
        )
        timer = MockScreensaverTimer(config)
        
        skip_callback = Mock()
        timer.register_callback('warning_skipped', skip_callback)
        
        timer.start_work()
        time.sleep(1.5)  # Wait until warning period
        
        # Skip warning
        timer.skip_warning()
        self.assertEqual(timer.state, TimerState.WORK)
        skip_callback.assert_called()
        timer.stop()
    
    def test_work_completion_triggers_break(self):
        """Test that completing work automatically starts break"""
        # Very short work period
        config = TimerConfig(
            work_minutes=0.017,  # ~1 second
            break_minutes=0.017,
            warning_seconds=0.5
        )
        timer = MockScreensaverTimer(config)
        
        work_complete = Mock()
        break_started = Mock()
        screensaver = Mock()
        
        timer.register_callback('work_completed', work_complete)
        timer.register_callback('break_started', break_started)
        timer.register_callback('screensaver_triggered', screensaver)
        
        timer.start_work()
        time.sleep(2)  # Wait for work to complete
        
        work_complete.assert_called()
        break_started.assert_called()
        screensaver.assert_called()
        self.assertEqual(timer.state, TimerState.BREAK)
        timer.stop()
    
    def test_break_completion(self):
        """Test break completion returns to idle"""
        # Very short break period
        config = TimerConfig(
            work_minutes=0.1,
            break_minutes=0.017,  # ~1 second
            warning_seconds=0.5
        )
        timer = MockScreensaverTimer(config)
        
        break_complete = Mock()
        timer.register_callback('break_completed', break_complete)
        
        timer.start_break()
        time.sleep(2)  # Wait for break to complete
        
        break_complete.assert_called()
        self.assertEqual(timer.state, TimerState.IDLE)
    
    @patch('subprocess.run')
    def test_screensaver_trigger(self, mock_run):
        """Test screensaver triggering with real PomodoroTimer"""
        timer = PomodoroTimer()
        callback = Mock()
        timer.register_callback('screensaver_triggered', callback)
        
        timer.trigger_screensaver()
        
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        self.assertIn('dbus-send', args)
        # Check that org.gnome.ScreenSaver appears in the arguments
        self.assertTrue(any('org.gnome.ScreenSaver' in str(arg) for arg in args))
        callback.assert_called_once()
    
    def test_concurrent_timer_starts(self):
        """Test that starting a new timer stops the previous one"""
        self.timer.start_work()
        time.sleep(0.2)
        
        # Start break while work is running
        self.timer.start_break()
        self.assertEqual(self.timer.state, TimerState.BREAK)
        
        time.sleep(0.2)
        
        # Start work again
        self.timer.start_work()
        self.assertEqual(self.timer.state, TimerState.WORK)
    
    def test_multiple_pause_resume_cycles(self):
        """Test multiple pause/resume cycles"""
        self.timer.start_work()
        
        for _ in range(3):
            time.sleep(0.1)
            self.timer.pause()
            self.assertEqual(self.timer.state, TimerState.PAUSED)
            
            time.sleep(0.1)
            self.timer.resume()
            self.assertIn(self.timer.state, [TimerState.WORK, TimerState.WARNING])
        
        self.timer.stop()


class TestTimerThreadSafety(unittest.TestCase):
    """Test thread safety of timer operations"""
    
    def test_concurrent_operations(self):
        """Test concurrent timer operations don't cause issues"""
        timer = MockScreensaverTimer(TimerConfig(
            work_minutes=0.1,
            break_minutes=0.05,
            warning_seconds=0.5
        ))
        
        def worker():
            for _ in range(5):
                timer.start_work()
                time.sleep(0.01)
                timer.pause()
                time.sleep(0.01)
                timer.resume()
                time.sleep(0.01)
                timer.stop()
        
        threads = [threading.Thread(target=worker) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        # Timer should still be in valid state
        self.assertIn(timer.state, list(TimerState))


class TestTimerEdgeCases(unittest.TestCase):
    """Test edge cases and error conditions"""
    
    def test_pause_when_not_running(self):
        """Test pausing when timer is not running"""
        timer = MockScreensaverTimer()
        timer.pause()  # Should not crash
        self.assertEqual(timer.state, TimerState.IDLE)
    
    def test_resume_when_not_paused(self):
        """Test resuming when timer is not paused"""
        timer = MockScreensaverTimer()
        timer.resume()  # Should not crash
        self.assertEqual(timer.state, TimerState.IDLE)
    
    def test_skip_warning_when_not_warning(self):
        """Test skipping warning when not in warning state"""
        timer = MockScreensaverTimer()
        timer.start_work()
        timer.skip_warning()  # Should not crash
        self.assertEqual(timer.state, TimerState.WORK)
        timer.stop()
    
    def test_zero_duration_config(self):
        """Test timer with zero duration (edge case)"""
        config = TimerConfig(
            work_minutes=0,
            break_minutes=0,
            warning_seconds=0
        )
        timer = MockScreensaverTimer(config)
        
        complete_callback = Mock()
        timer.register_callback('work_completed', complete_callback)
        
        timer.start_work()
        time.sleep(0.5)
        
        # Should complete immediately
        complete_callback.assert_called()
        timer.stop()
    
    def test_callback_exception_handling(self):
        """Test that exceptions in callbacks don't crash timer"""
        timer = MockScreensaverTimer()
        
        def bad_callback(**kwargs):
            raise Exception("Callback error")
        
        timer.register_callback('timer_tick', bad_callback)
        timer.start_work()
        time.sleep(0.2)  # Should not crash despite callback errors
        timer.stop()


class TestIntegration(unittest.TestCase):
    """Integration tests for complete workflows"""
    
    def test_full_pomodoro_cycle(self):
        """Test complete pomodoro cycle: work -> warning -> break -> complete"""
        config = TimerConfig(
            work_minutes=0.05,  # 3 seconds
            break_minutes=0.033,  # 2 seconds
            warning_seconds=1.0
        )
        timer = MockScreensaverTimer(config)
        
        events_received = []
        
        def track_event(event_name):
            def handler(**kwargs):
                events_received.append(event_name)
            return handler
        
        # Track all major events
        for event in ['work_started', 'warning_started', 'work_completed',
                      'screensaver_triggered', 'break_started', 'break_completed']:
            timer.register_callback(event, track_event(event))
        
        # Run full cycle
        timer.start_work()
        time.sleep(6)  # Enough time for work + break
        
        # Verify event sequence
        self.assertIn('work_started', events_received)
        self.assertIn('warning_started', events_received)
        self.assertIn('work_completed', events_received)
        self.assertIn('screensaver_triggered', events_received)
        self.assertIn('break_started', events_received)
        self.assertIn('break_completed', events_received)
        
        # Verify correct order
        work_idx = events_received.index('work_started')
        warning_idx = events_received.index('warning_started')
        complete_idx = events_received.index('work_completed')
        break_idx = events_received.index('break_started')
        
        self.assertLess(work_idx, warning_idx)
        self.assertLess(warning_idx, complete_idx)
        self.assertLess(complete_idx, break_idx)


class TestMockScreensaverTimer(unittest.TestCase):
    """Test the mock timer used for testing"""
    
    def test_mock_doesnt_trigger_real_screensaver(self):
        """Verify mock timer doesn't call subprocess"""
        with patch('subprocess.run') as mock_run:
            timer = MockScreensaverTimer()
            timer.trigger_screensaver()
            mock_run.assert_not_called()
    
    def test_mock_still_emits_event(self):
        """Verify mock timer still emits screensaver event"""
        timer = MockScreensaverTimer()
        callback = Mock()
        timer.register_callback('screensaver_triggered', callback)
        timer.trigger_screensaver()
        callback.assert_called_once()


if __name__ == '__main__':
    # Run with verbose output
    unittest.main(verbosity=2)
