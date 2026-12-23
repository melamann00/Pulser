# Pulser - personal health tracker

Pulser is a lightweight personal desktop app for logging your blood pressure and pulse and watching them change over time, with color-coded reference zones and a dark interface by default.

![Pulser screenshot](screenshot.png)

## Features

- Log systolic and diastolic pressure and pulse with a date, time and a **Now** button
- Three charts (systolic, diastolic, pulse) with green, orange and red zones
- Dark mode by default, with a toggle to light
- List of the 15 most recent readings with delete
- All data stays local in a CSV file, with a backup made before format conversion
- Builds into a standalone app for Windows and Linux

## Download

Clone the repository or use Code → Download ZIP. Python 3.9+ is required to build.

### Windows

Open the `Pulser-WindowsDesktop` folder and run `build.bat`. The app will be in `dist`.

### Linux (Fedora)

```bash
cd Pulser-LinuxDesktop
bash build_linux.sh
```

The script installs the app and adds "Health Tracker" to your applications menu. On other distros, replace the `dnf` line with your package manager's equivalent.

## How it works

- Fill in the sidebar form and click **Add reading**.
- Charts update immediately and widen their scale if a reading falls outside the default range.
- Zones (general reference, not medical advice):
  - Systolic: green <120, orange 120–139, red ≥140 mmHg
  - Diastolic: green <70, orange 70–89, red ≥90 mmHg
  - Pulse: green 60–99, orange 50–59 and 100–119, red <50 or ≥120 bpm
- Data is stored in `%APPDATA%\HealthTracker` (Windows) or `~/.local/share/HealthTracker` (Linux). If the file format is converted, a `.bak` copy is kept next to it.

## Built with

- [Python](https://www.python.org/)
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter)
- [Matplotlib](https://matplotlib.org/)
- [PyInstaller](https://pyinstaller.org/)
