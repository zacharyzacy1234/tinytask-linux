# ⬛ TinyTask for Linux

A lightweight macro recorder and player for Linux, inspired by TinyTask on Windows. Built with Python and PyQt6.

![Python](https://img.shields.io/badge/Python-3.13+-blue?style=flat-square&logo=python)
![PyQt6](https://img.shields.io/badge/PyQt6-6.10+-green?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-purple?style=flat-square)
![Platform](https://img.shields.io/badge/Platform-Linux-orange?style=flat-square&logo=linux)

---

## Features

- ⏺ **Record** — captures all mouse movements, clicks, scrolls, and keystrokes with precise timing
- ▶ **Play** — replays your macro exactly as recorded
- 🔁 **Loop** — set how many times to repeat (0 = infinite)
- ⚡ **Speed control** — from 0.1× slow motion to 5× turbo
- 💾 **Save / Load** — save macros as `.ttl` files and load them later
- 🗑 **Clear** — wipe the current macro and start fresh
- 🪟 **Always on top** — window stays above everything, just like the original TinyTask

---

## Requirements

- Python 3.13+
- PyQt6
- pynput

---

## Installation

### Gentoo Linux
```bash
# Install dependencies
sudo emerge --ask dev-python/pyqt6 dev-python/pynput

# Clone the repo
git clone https://github.com/zacharyzacy1234/tinytask-linux.git
cd tinytask-linux

# Run
python tinytask_linux.py
```

### Other distros (Arch, Ubuntu, Fedora etc.)
```bash
# Install dependencies
pip install pyqt6 pynput

# Clone the repo
git clone https://github.com/zacharyzacy1234/tinytask-linux.git
cd tinytask-linux

# Run
python tinytask_linux.py
```

---

## Usage

1. Click **⏺ Record** to start recording
2. Do whatever you want to automate (mouse movements, clicks, typing)
3. Click **⏹ Stop Rec** when done
4. Set **Loops** (how many times to repeat, 0 = forever)
5. Adjust **Speed** with the slider
6. Click **▶ Play** to replay
7. Optionally **💾 Save** your macro to reuse later

---

## Notes

- Works on **X11** sessions (KDE Plasma, XFCE, i3, etc.)
- On **Wayland** (Hyprland, GNOME Wayland), `pynput` has limited support — use an X11 session for best results
- Macros are saved as plain JSON (`.ttl` extension) so you can edit them manually if needed

---

## License

MIT — do whatever you want with it.

---

*Built on Gentoo Linux with an AMD Ryzen 5 7600 + RX 7800 XT*
