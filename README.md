# NetPulse

Network info at a glance. Numpad 7 to toggle.

![Status](https://img.shields.io/badge/status-untested-lightgrey)
![Platform](https://img.shields.io/badge/platform-Windows-blue)
![License](https://img.shields.io/badge/license-MIT-green)

## What It Does

Press **Numpad 7** to pop up a dashboard with your network info.

**Should show:**
- Local IP address
- Public IP address
- Network interfaces
- Connection status
- Maybe bandwidth usage?

## Installation

```bash
pip install keyboard psutil requests
python netpulse.pyw
```

Or use the silent launcher:
```
run-netpulse.vbs
```

## Usage

1. Run the app (runs in background)
2. Press **Numpad 7** to toggle the info panel
3. Press again or click away to hide

## Status

**Completely Untested**

Built it, forgot about it, never ran it. The concept is solid - quick network info without opening settings or command prompt. No idea if it actually works.

## Not To Be Confused With

**Pulse** is the living wallpaper with mushrooms and Star Trek LCARS themes. That's a different project.

## Requirements

- Windows
- Python 3.8+
- `keyboard`
- `psutil`
- `requests`

## License

MIT
