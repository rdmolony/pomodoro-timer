# Pomodoro Timer with GNOME Screensaver Integration

A simple, well-tested Pomodoro timer application with GUI that automatically triggers the GNOME screensaver during breaks.

## Features

- **Clean Architecture**: Loosely coupled business logic and UI
- **Automatic Break Enforcement**: Triggers GNOME screensaver when work time ends
- **Warning System**: 10-second alert before break with skip option
- **Pause/Resume**: Flexible timer control
- **Customizable Durations**: Configure work, break, and warning times
- **Comprehensive Testing**: 40+ unit tests covering all components

## Installation

### Prerequisites
- Python 3.7+
- tkinter (usually included with Python)
- GNOME desktop environment (for screensaver integration)
- DBus (for screensaver control)

### Install Dependencies
```bash
# On Ubuntu/Debian:
sudo apt-get install python3-tk

# For notifications:
sudo apt-get install libnotify-bin
```

## Usage

### Basic Usage
```bash
# Run with default settings (25 min work, 5 min break)
python3 pomodoro.py

# Run in test mode (30 sec work, 15 sec break, no real screensaver)
python3 pomodoro.py --test

# Custom durations
python3 pomodoro.py --work 45 --break 15 --warning 30
```

### Command Line Options
- `--test`: Test mode with short durations and mock screensaver
- `--work MINUTES`: Set work duration (default: 25)
- `--break MINUTES`: Set break duration (default: 5)
- `--warning SECONDS`: Set warning time before break (default: 10)

## Architecture

### Components

1. **pomodoro_core.py** - Business Logic
   - `PomodoroTimer`: Core timer implementation
   - `TimerConfig`: Configuration dataclass
   - `TimerState`: State enum
   - Event-driven architecture with callbacks
   - Thread-safe timer operations

2. **pomodoro_gui.py** - User Interface
   - `PomodoroGUI`: Tkinter-based GUI
   - Loosely coupled from business logic
   - Responds to timer events via callbacks
   - System notifications and warning dialogs

3. **pomodoro.py** - Main Application
   - Command-line argument parsing
   - Application initialization
   - Configuration management

### Key Design Patterns

- **Observer Pattern**: Timer emits events, GUI subscribes to them
- **Dependency Injection**: Timer instance injected into GUI
- **Strategy Pattern**: MockScreensaverTimer for testing
- **Single Responsibility**: Each class has one clear purpose

## Testing

### Run All Tests
```bash
# Run core logic tests
python3 test_pomodoro.py -v

# Run GUI tests
python3 test_pomodoro_gui.py -v

# Run all tests with coverage (requires coverage.py)
pip install coverage
coverage run -m unittest discover -v
coverage report -m
```

### Test Coverage
- Timer state management
- Event callbacks
- Thread safety
- Edge cases and error conditions
- GUI component updates
- Integration tests

### Test Categories
1. **Unit Tests**: Individual component testing
2. **Integration Tests**: Complete workflow testing
3. **Thread Safety Tests**: Concurrent operation testing
4. **Edge Case Tests**: Boundary conditions and error handling

## How It Works

1. **Start Work Session**
   - Timer begins counting down from work duration
   - GUI updates every 0.1 seconds
   - Progress bar shows completion percentage

2. **Warning Period**
   - 10 seconds before work ends, warning dialog appears
   - User can skip break and continue working
   - Dialog auto-closes if not interacted with

3. **Break Activation**
   - GNOME screensaver activates automatically
   - Break timer starts
   - System notification alerts user

4. **Break Completion**
   - Timer returns to idle state
   - User notified break is complete
   - Ready for next work session

## Screensaver Integration

The app uses DBus to trigger GNOME screensaver:
```bash
dbus-send --type=method_call --dest=org.gnome.ScreenSaver \
  /org/gnome/ScreenSaver org.gnome.ScreenSaver.SetActive \
  boolean:true
```

### Troubleshooting Screensaver

If screensaver doesn't trigger:
1. Ensure GNOME screensaver service is running
2. Check DBus is available: `dbus-send --print-reply --dest=org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus.ListNames`
3. Try manual trigger command above
4. Use test mode to verify app logic without screensaver

## Development

### Project Structure
```
.
├── pomodoro_core.py        # Business logic
├── pomodoro_gui.py         # GUI interface  
├── pomodoro.py             # Main application
├── test_pomodoro.py        # Core logic tests
├── test_pomodoro_gui.py    # GUI tests
└── README.md               # Documentation
```

### Adding Features
1. Extend `PomodoroTimer` for new timer logic
2. Add callbacks for new events
3. Update GUI to handle new events
4. Write tests for new functionality

### Code Style
- Follow PEP 8
- Type hints where beneficial
- Comprehensive docstrings
- Clear variable names
- Defensive programming

## License

MIT License - Feel free to use and modify!

## Contributing

Contributions welcome! Please ensure:
- All tests pass
- New features have tests
- Code follows existing style
- Documentation updated

## Future Enhancements

- [ ] Statistics tracking
- [ ] Multiple break types (short/long)
- [ ] Custom notification sounds
- [ ] Session history
- [ ] Keyboard shortcuts
- [ ] System tray integration
- [ ] Cross-platform support
