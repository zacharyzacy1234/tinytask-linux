#!/usr/bin/env python3
"""
TinyTask for Linux — PyQt6 edition
Record & replay mouse/keyboard macros with loop, speed, save/load.
"""

import sys, time, json, os, threading
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QSlider, QSpinBox, QFileDialog,
    QMessageBox, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt6.QtGui import QFont

try:
    from pynput import mouse, keyboard
    from pynput.mouse import Button, Controller as MouseController
    from pynput.keyboard import Key, Controller as KeyboardController
except ImportError:
    os.system(f"{sys.executable} -m pip install pynput --break-system-packages")
    from pynput import mouse, keyboard
    from pynput.mouse import Button, Controller as MouseController
    from pynput.keyboard import Key, Controller as KeyboardController


# ── Recorder ─────────────────────────────────────────────────────────────────

class MacroRecorder:
    def __init__(self):
        self.events = []
        self._recording = False
        self._last_time = None
        self._ml = self._kl = None

    def start(self):
        self.events = []
        self._recording = True
        self._last_time = time.time()
        self._ml = mouse.Listener(
            on_move=self._move, on_click=self._click, on_scroll=self._scroll)
        self._kl = keyboard.Listener(
            on_press=self._kpress, on_release=self._krelease)
        self._ml.start(); self._kl.start()

    def stop(self):
        self._recording = False
        if self._ml: self._ml.stop()
        if self._kl: self._kl.stop()

    def _dt(self):
        now = time.time(); d = now - self._last_time
        self._last_time = now; return d

    def _move(self, x, y):
        if self._recording:
            self.events.append({"type":"move","x":x,"y":y,"delay":self._dt()})

    def _click(self, x, y, button, pressed):
        if self._recording:
            self.events.append({"type":"click","x":x,"y":y,
                "button":button.name,"pressed":pressed,"delay":self._dt()})

    def _scroll(self, x, y, dx, dy):
        if self._recording:
            self.events.append({"type":"scroll","x":x,"y":y,
                "dx":dx,"dy":dy,"delay":self._dt()})

    def _kpress(self, key):
        if self._recording:
            self.events.append({"type":"key_press","key":self._ks(key),"delay":self._dt()})

    def _krelease(self, key):
        if self._recording:
            self.events.append({"type":"key_release","key":self._ks(key),"delay":self._dt()})

    def _ks(self, key):
        try: return key.char
        except: return str(key)

    def save(self, path):
        with open(path, "w") as f: json.dump(self.events, f, indent=2)

    def load(self, path):
        with open(path, "r") as f: self.events = json.load(f)


# ── Player ────────────────────────────────────────────────────────────────────

class MacroPlayer:
    def __init__(self):
        self._m = MouseController()
        self._k = KeyboardController()
        self._playing = False

    def play(self, events, speed=1.0, loops=1, on_done=None):
        self._playing = True
        threading.Thread(target=self._run,
            args=(events, speed, loops, on_done), daemon=True).start()

    def stop(self): self._playing = False

    def _run(self, events, speed, loops, on_done):
        done = 0
        while self._playing:
            for e in events:
                if not self._playing: break
                time.sleep(max(e.get("delay", 0) / max(speed, 0.1), 0))
                self._dispatch(e)
            done += 1
            if loops != 0 and done >= loops: break
        self._playing = False
        if on_done: on_done()

    def _dispatch(self, e):
        t = e["type"]
        try:
            if t == "move":
                self._m.position = (e["x"], e["y"])
            elif t == "click":
                btn = Button.left if e["button"]=="left" else (
                    Button.right if e["button"]=="right" else Button.middle)
                self._m.position = (e["x"], e["y"])
                (self._m.press if e["pressed"] else self._m.release)(btn)
            elif t == "scroll":
                self._m.scroll(e["dx"], e["dy"])
            elif t == "key_press":
                k = self._pk(e["key"])
                if k: self._k.press(k)
            elif t == "key_release":
                k = self._pk(e["key"])
                if k: self._k.release(k)
        except: pass

    def _pk(self, s):
        if len(s) == 1: return s
        s = s.replace("Key.", "")
        return getattr(Key, s, None)


# ── Signals ───────────────────────────────────────────────────────────────────

class Signals(QObject):
    play_done = pyqtSignal()
    event_count = pyqtSignal(int)


# ── Main Window ───────────────────────────────────────────────────────────────

class TinyTask(QWidget):
    def __init__(self):
        super().__init__()
        self.recorder = MacroRecorder()
        self.player   = MacroPlayer()
        self.signals  = Signals()
        self._recording = False
        self._playing   = False
        self._file      = None

        self.signals.play_done.connect(self._on_play_done)
        self.signals.event_count.connect(self._update_count)

        self._pulse_timer = QTimer()
        self._pulse_timer.timeout.connect(self._pulse)

        self._build()
        self.setWindowTitle("TinyTask for Linux")
        self.setFixedSize(420, 230)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        self._apply_theme()

    def _apply_theme(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #1e1e2e;
                color: #cdd6f4;
                font-family: 'Courier New', monospace;
            }
            QPushButton {
                background-color: #313244;
                color: #cdd6f4;
                border: none;
                border-radius: 6px;
                padding: 7px 14px;
                font-size: 12px;
                font-weight: bold;
                font-family: 'Courier New', monospace;
            }
            QPushButton:hover { background-color: #45475a; }
            QPushButton:pressed { background-color: #585b70; }
            QPushButton#record { color: #f38ba8; }
            QPushButton#play   { color: #a6e3a1; }
            QPushButton#stop   { color: #f9e2af; }
            QPushButton#save   { color: #89b4fa; }
            QPushButton#load   { color: #89b4fa; }
            QPushButton#clear  { color: #fab387; }
            QSlider::groove:horizontal {
                background: #313244; height: 4px; border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: #89b4fa; width: 14px; height: 14px;
                margin: -5px 0; border-radius: 7px;
            }
            QSlider::sub-page:horizontal { background: #89b4fa; border-radius: 2px; }
            QSpinBox {
                background-color: #313244;
                color: #cdd6f4;
                border: 1px solid #45475a;
                border-radius: 4px;
                padding: 3px 6px;
                font-family: 'Courier New', monospace;
                font-size: 12px;
            }
            QFrame#divider { background-color: #313244; }
            QLabel#title {
                color: #89b4fa;
                font-size: 16px;
                font-weight: bold;
            }
            QLabel#subtitle { color: #6c7086; font-size: 10px; }
            QLabel#status   { font-size: 11px; }
            QLabel#muted    { color: #6c7086; font-size: 11px; }
        """)

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(10)

        title_row = QHBoxLayout()
        t = QLabel("⬛ TinyTask"); t.setObjectName("title")
        s = QLabel("for Linux");  s.setObjectName("subtitle")
        s.setAlignment(Qt.AlignmentFlag.AlignBottom)
        title_row.addWidget(t); title_row.addWidget(s); title_row.addStretch()
        root.addLayout(title_row)

        btn_row = QHBoxLayout(); btn_row.setSpacing(8)
        self.btn_record = self._btn("⏺  Record", "record", self.toggle_record)
        self.btn_play   = self._btn("▶  Play",   "play",   self.toggle_play)
        self.btn_stop   = self._btn("■  Stop",   "stop",   self.stop_all)
        for b in (self.btn_record, self.btn_play, self.btn_stop):
            btn_row.addWidget(b)
        root.addLayout(btn_row)

        div = QFrame(); div.setObjectName("divider")
        div.setFrameShape(QFrame.Shape.HLine); div.setFixedHeight(1)
        root.addWidget(div)

        settings_row = QHBoxLayout(); settings_row.setSpacing(10)
        settings_row.addWidget(self._lbl("Speed:"))
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(1, 50); self.speed_slider.setValue(10)
        self.speed_slider.setFixedWidth(110)
        self.speed_slider.valueChanged.connect(self._on_speed)
        settings_row.addWidget(self.speed_slider)
        self.speed_label = self._lbl("1.0×"); self.speed_label.setFixedWidth(36)
        settings_row.addWidget(self.speed_label)
        settings_row.addSpacing(10)
        settings_row.addWidget(self._lbl("Loops:"))
        self.loop_spin = QSpinBox()
        self.loop_spin.setRange(0, 9999); self.loop_spin.setValue(1)
        self.loop_spin.setFixedWidth(64); self.loop_spin.setToolTip("0 = infinite")
        settings_row.addWidget(self.loop_spin)
        settings_row.addWidget(self._lbl("(0=∞)"))
        settings_row.addStretch()
        root.addLayout(settings_row)

        file_row = QHBoxLayout(); file_row.setSpacing(6)
        for txt, name, fn in [
            ("💾 Save","save",self.save_macro),
            ("📂 Load","load",self.load_macro),
            ("🗑  Clear","clear",self.clear_macro),
        ]:
            b = QPushButton(txt); b.setObjectName(name)
            b.clicked.connect(fn); file_row.addWidget(b)
        self.file_label = QLabel("No file"); self.file_label.setObjectName("muted")
        self.file_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.file_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        file_row.addWidget(self.file_label)
        root.addLayout(file_row)

        status_row = QHBoxLayout()
        self.count_label  = QLabel("Events: 0"); self.count_label.setObjectName("muted")
        self.status_dot   = QLabel("●");         self.status_dot.setObjectName("muted")
        self.status_label = QLabel("Ready");     self.status_label.setObjectName("status")
        status_row.addWidget(self.count_label); status_row.addStretch()
        status_row.addWidget(self.status_label); status_row.addWidget(self.status_dot)
        root.addLayout(status_row)

    def _btn(self, text, name, slot):
        b = QPushButton(text); b.setObjectName(name); b.clicked.connect(slot); return b

    def _lbl(self, text):
        l = QLabel(text); l.setObjectName("muted"); return l

    def toggle_record(self):
        if self._playing:
            QMessageBox.warning(self, "Busy", "Stop playback first."); return
        if not self._recording:
            self._recording = True
            self.btn_record.setText("⏹  Stop Rec")
            self._set_status("Recording…", "#f38ba8")
            self.recorder.start()
            self._pulse_timer.start(200)
        else:
            self._stop_recording()

    def _stop_recording(self):
        self._recording = False
        self._pulse_timer.stop()
        self.recorder.stop()
        self.btn_record.setText("⏺  Record")
        n = len(self.recorder.events)
        self._update_count(n)
        self._set_status(f"Recorded {n} events", "#a6e3a1")

    def toggle_play(self):
        if self._recording:
            QMessageBox.warning(self, "Busy", "Stop recording first."); return
        if not self.recorder.events:
            QMessageBox.information(self, "Empty", "Record or load a macro first."); return
        if self._playing:
            self.player.stop(); return
        self._playing = True
        self.btn_play.setText("⏸  Stop")
        speed = self.speed_slider.value() / 10.0
        loops = self.loop_spin.value()
        self._set_status("Playing…", "#a6e3a1")
        self.player.play(self.recorder.events, speed=speed, loops=loops,
                         on_done=lambda: self.signals.play_done.emit())

    def stop_all(self):
        if self._recording: self._stop_recording()
        if self._playing:   self.player.stop()

    def _on_play_done(self):
        self._playing = False
        self.btn_play.setText("▶  Play")
        self._set_status("Done", "#89b4fa")

    def save_macro(self):
        if not self.recorder.events:
            QMessageBox.information(self, "Empty", "Nothing to save."); return
        path, _ = QFileDialog.getSaveFileName(self, "Save Macro", "",
            "TinyTask Linux (*.ttl);;JSON (*.json);;All (*)")
        if path:
            self.recorder.save(path)
            self._file = path
            self.file_label.setText(os.path.basename(path))
            self._set_status("Saved", "#a6e3a1")

    def load_macro(self):
        path, _ = QFileDialog.getOpenFileName(self, "Load Macro", "",
            "TinyTask Linux (*.ttl);;JSON (*.json);;All (*)")
        if path:
            try:
                self.recorder.load(path)
                self._file = path
                self.file_label.setText(os.path.basename(path))
                n = len(self.recorder.events)
                self._update_count(n)
                self._set_status(f"Loaded {n} events", "#89b4fa")
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def clear_macro(self):
        if QMessageBox.question(self, "Clear", "Clear current macro?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        ) == QMessageBox.StandardButton.Yes:
            self.recorder.events = []
            self._file = None
            self.file_label.setText("No file")
            self._update_count(0)
            self._set_status("Cleared", "#f9e2af")

    def _set_status(self, text, color="#6c7086"):
        self.status_label.setText(text)
        self.status_label.setStyleSheet(f"color: {color}; font-size: 11px;")
        self.status_dot.setStyleSheet(f"color: {color};")

    def _update_count(self, n):
        self.count_label.setText(f"Events: {n}")

    def _on_speed(self, val):
        self.speed_label.setText(f"{val/10:.1f}×")

    def _pulse(self):
        self._update_count(len(self.recorder.events))


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("TinyTask for Linux")
    win = TinyTask()
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
