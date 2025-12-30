# 🎩 Jeeves - Audio Assistant Client

<div align="center">

![Jeeves Banner](https://img.shields.io/badge/Jeeves-Audio%20Assistant-blue?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.8+-green?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)
![Contributions Welcome](https://img.shields.io/badge/Contributions-Welcome-brightgreen?style=for-the-badge)

*A sophisticated audio streaming client with real-time transcription, wake word detection, and an elegant system tray interface.*

</div>

---

## ✨ Features

- 🎙️ **Real-time Audio Streaming** - Streams microphone audio to server over WebSocket
- 🔔 **Wake Word Detection** - Plays a pleasant "ding" sound when wake word is detected
- 📝 **Live Transcription** - Displays real-time transcription in the UI
- 🖥️ **System Tray Integration** - Runs quietly in the background with status indicators
- 🎨 **Elegant GUI** - Built with tkinter for a clean, modern interface
- 🌙 **Dark Mode UI** - Easy on the eyes with a carefully designed dark theme
- 📊 **Multiple Status Indicators** - Visual feedback for connection, microphone, wake word, and transcription states

---

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- Microphone access
- Required dependencies:

```bash
pip install pyaudio websockets numpy pystray Pillow
```

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/jeeves-client.git
cd jeeves-client

# Install dependencies
pip install -r requirements.txt

# Run Jeeves
python jeeves_client.py
```

### Usage

```bash
# Connect to default server (ws://localhost:8765)
python jeeves_client.py

# Connect to a specific server
python jeeves_client.py -s ws://your-server:8765

# List available audio devices
python jeeves_client.py -l

# Use a specific audio device
python jeeves_client.py -d 0

# Disable system tray
python jeeves_client.py --no-tray

# Disable GUI window
python jeeves_client.py --no-ui
```

---

## 🏗️ Architecture

```
jeeves_client.py
├── AudioStreamer       # Core audio streaming logic
├── JeevesUI           # Main GUI window (tkinter)
├── TrayIconManager    # System tray icon (pystray)
├── StatusManager      # Centralized status management
└── ClientStatus       # Status enum (DISCONNECTED, CONNECTING, CONNECTED, STREAMING, LISTENING, TRANSCRIBING)
```

### Status States

| State | Description | Color |
|-------|-------------|-------|
| `DISCONNECTED` | Not connected to server | 🔴 Red |
| `CONNECTING` | Establishing connection | 🟡 Yellow |
| `CONNECTED` | Connected, ready to stream | 🔵 Blue |
| `STREAMING` | Actively streaming audio | 🟢 Green |
| `LISTENING` | Wake word detected | 🟠 Orange |
| `TRANSCRIBING` | Processing/transcribing | 🟣 Purple |

---

## 🤝 Contributing

We welcome contributions! Here's how you can help:

### Getting Started

1. **Fork** the repository
2. **Clone** your fork locally:
   ```bash
   git clone https://github.com/YOUR-USERNAME/jeeves-client.git
   ```
3. **Create** a feature branch:
   ```bash
   git checkout -b feature/amazing-new-feature
   ```
4. **Make** your changes
5. **Commit** your changes:
   ```bash
   git commit -m "Add amazing new feature"
   ```
6. **Push** to your branch:
   ```bash
   git push origin feature/amazing-new-feature
  7. **Open** a Pull Request

### Areas for Contribution

- 🎨 **UI Improvements** - Enhance the GUI or tray icon
- 🔧 **Platform Support** - Improve cross-platform compatibility
- 📊 **New Features** - Add new functionality
- 🐛 **Bug Fixes** - Fix issues and improve stability
- 📝 **Documentation** - Improve README, add examples
- 🧪 **Tests** - Add unit tests and integration tests

### Development Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
.\venv\Scripts\activate   # Windows

# Install development dependencies
pip install -r requirements.txt

# Install pre-commit hooks (if available)
pre-commit install
```

---

## 🛠️ Built With

- [Python](https://www.python.org/) - Core language
- [PyAudio](https://people.csail.mit.edu/hubert/pyaudio/) - Audio input/output
- [websockets](https://websockets.readthedocs.io/) - WebSocket communication
- [tkinter](https://docs.python.org/3/library/tkinter.html) - GUI framework
- [pystray](https://pystray.readthedocs.io/) - System tray icon
- [NumPy](https://numpy.org/) - Audio processing
- [Pillow](https://python-pillow.org/) - Image handling

---

## 📖 Documentation

For detailed documentation, check out:

- [Usage Guide](docs/usage.md) - Detailed usage instructions
- [API Reference](docs/api.md) - API documentation
- [Architecture Overview](docs/architecture.md) - System design
- [Contributing Guide](docs/contributing.md) - Contribution guidelines

---

## 🐛 Reporting Issues

Found a bug? Have a feature request? Please report it:

1. Search [existing issues](https://github.com/yourusername/jeeves-client/issues) to avoid duplicates
2. Create a new issue with a clear title and description
3. Include steps to reproduce the bug
4. Add any relevant error messages or screenshots

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- Inspired by the classic "Jeeves" virtual assistant concept
- Audio streaming optimized for speech-to-text applications
- Icon design inspired by traditional butler symbolism

---

<div align="center">

**Made with ❤️ and ☕**

*Built using [KiloCode](https://kilocode.io) - Your AI coding companion*

</div>
