# WhoIsBehindYou? 🕵️‍♂️

> A privacy-focused desktop application that monitors your environment and alerts you when someone approaches or looks at your screen from behind.

![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)
![License](https://img.shields.io/badge/license-MIT-green)

WhoIsBehindYou uses your webcam and microphone to track the environment around you. It identifies people, tracks their gaze and proximity, and triggers alerts when suspicious activity is detected (e.g., someone staring at your screen). It also saves short video clips and snapshots as evidence, all while keeping everything running **strictly locally** without internet dependency (after the initial model download).

## ✨ Features
* **AI-Powered Detection**: Uses YOLOv8 for accurate person detection and OpenCV for tracking.
* **Gaze Tracking**: Detects when someone is actively looking at your screen.
* **Audio Monitoring**: Supplements visual detection with microphone input to detect presence out of frame.
* **Alert System**: Configurable desktop notifications, audible beeps, and an SQLite event log.
* **Evidence Collection**: Records snapshots and pre/post-roll MP4 video clips when an event triggers. Auto-cleans evidence older than your set retention period.
* **Owner Exclusion**: Smartly ignores the owner sitting centered in front of the camera.
* **GUI & CLI**: Run seamlessly in the background as a system tray app or monitor visually with a CLI preview.

## 🚀 Quick Start (Windows)

1. Install Python 3.10 - 3.12 from [python.org](https://python.org) (Ensure you tick **"Add Python to PATH"**).
2. Double-click `setup.bat` (This creates a virtual environment and installs required packages).
3. Double-click `check_setup.bat` (Confirms packages, camera, and microphone functionality).
4. Run `run_cli.bat` for the visual preview window, or `run_gui.bat` for the background tray app.

### Manual Installation (All Platforms)

```bash
# Create and activate a virtual environment
python -m venv venv

# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run CLI with preview
python main.py          

# Run GUI tray app
python gui/dashboard.py 

# Run unit tests
python -m pytest -v     
```
*Note: The first run will download the YOLO model (`yolov8n.pt`, ~6 MB), requiring an internet connection once.*

## 🎮 CLI Controls
When running the visual preview (`main.py`):
- `q`: Quit the application
- `z`: Drag a custom "behind-you" monitoring zone (saves to `zone.json`)
- `c`: Clear the custom zone

## ⚠️ Risk Levels

| Level | Meaning |
|---|---|
| 🟢 **NORMAL** | Nobody else detected in the frame. |
| 🟡 **AWARENESS** | Loud sound detected, but no visual confirmation (No alert). |
| 🟠 **WARNING** | Another person is confirmed in view -> **Triggers Alert**. |
| 🔴 **HIGH** | Person is facing your screen + sound, OR staring for a configured time -> **Triggers Alert**. |

**Alert Actions:** Desktop notification, audible beep, snapshot (`evidence/*.jpg`), 10-second clip (`evidence/*.mp4`), and a database entry in `events.db`. Repeats are throttled by `cooldown_seconds`.

## ⚙️ Configuration (`config.json`)

Customize the behavior of the application by modifying `config.json`:

| Key | Meaning |
|---|---|
| `camera_index` | `0` = default webcam; try `1` if it fails to open. |
| `idle_fps` / `active_fps` | Polling speed when the room is quiet vs. when motion/people are present. |
| `motion_sensitivity` | Pixel-change count to wake YOLO (Higher = less sensitive). |
| `person_confidence` | YOLO accuracy threshold (Raise to reduce false alerts). |
| `persistence_frames` | Frames a person must be visible before triggering detection logic. |
| `mic_threshold_db` | Loudness trigger in dBFS (Quiet room ~ -60, speech ~ -30). |
| `watching_seconds` | Stare duration before escalating to HIGH risk. |
| `recheck_seconds` | Frequency to run detection even without motion (catches stationary people). |
| `exclude_owner` | Ignore the person sitting centered and facing the camera. |
| `audio_enabled` | Set to `false` to disable mic and run camera-only mode. |

## 🏗️ Project Layout
```text
├── main.py                 # CLI entry point
├── gui/
│   └── dashboard.py        # System tray GUI application
├── core/                   # Camera, audio, tracker, gaze, fusion, monitor, config logic
├── alert/                  # Alert notification handlers
├── capture/                # Video/snapshot recorder
├── storage/                # SQLite logging
├── tests/                  # Pytest unit tests suite
└── evidence/               # Output directory for evidence clips (auto-cleaned)
```

## 🛑 Limitations & Disclaimers
* **Owner Exclusion**: The owner heuristic assumes you are the centered face when the app starts. Always start the app while sitting in front of your screen.
* **Gaze Detection**: Uses a Haar cascade frontal-face detector. It may miss angled or heavily masked faces.
* **Audio Tracking**: Microphone detection strictly measures loudness, not speech recognition.
* **Environment Tuning**: You will likely need to adjust `motion_sensitivity`, `person_confidence`, and `mic_threshold_db` to suit your specific room.
* **Legal/Privacy**: Only record people where it is legal and appropriate to do so. Video clips may contain recordings of other individuals.
