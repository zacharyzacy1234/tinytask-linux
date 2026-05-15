#!/usr/bin/env python3.13
import tkinter as tk
from tkinter import filedialog, messagebox
import threading
import time
import json
from pynput import mouse, keyboard

class TinyTaskLinux:
    def __init__(self, root):
        self.root = root
        self.root.title("TinyTask")
        self.root.geometry("340x260") 
        self.root.attributes("-topmost", True)
        self.root.resizable(False, False)

        self.macro_events = []
        self.is_recording = False
        self.is_playing = False
        self.start_time = 0
        self.loop_count = tk.StringVar(value="1")
        self.speed = tk.StringVar(value="1.0")

        self.mouse_listener = None
        self.keyboard_listener = None
        self.global_hotkey_listener = None

        self.create_widgets()
        self.start_global_hotkeys()

    def create_widgets(self):
        main_frame = tk.Frame(self.root, padx=15, pady=15)
        main_frame.pack(expand=True, fill="both")

        # 1. Action Buttons
        top_btn_frame = tk.Frame(main_frame)
        top_btn_frame.pack(fill="x", pady=(0, 10))
        
        self.record_btn = tk.Button(top_btn_frame, text="⏺ Rec (F8)", bg="#ffcccc", height=2, command=self.toggle_record)
        self.record_btn.pack(side="left", expand=True, fill="x", padx=(0, 5))

        self.play_btn = tk.Button(top_btn_frame, text="▶ Play (F12)", bg="#ccffcc", height=2, command=self.start_playback)
        self.play_btn.pack(side="left", expand=True, fill="x", padx=(5, 0))

        # 2. Macro Tools
        tools_group = tk.LabelFrame(main_frame, text="Macro Tools", padx=10, pady=10)
        tools_group.pack(fill="x", pady=5)
        tools_group.columnconfigure((0, 1, 2), weight=1)
        
        tk.Button(tools_group, text="📂 Open", command=self.load_macro).grid(row=0, column=0, sticky="ew", padx=2)
        tk.Button(tools_group, text="💾 Save", command=self.save_macro).grid(row=0, column=1, sticky="ew", padx=2)
        tk.Button(tools_group, text="🗑 Clear", command=self.clear_macro).grid(row=0, column=2, sticky="ew", padx=2)

        # 3. Settings
        settings_frame = tk.Frame(main_frame, pady=10)
        settings_frame.pack(fill="x")
        settings_frame.columnconfigure(1, weight=1)

        tk.Label(settings_frame, text="⚡ Speed:").grid(row=0, column=0, sticky="w", padx=(0, 5))
        tk.Entry(settings_frame, textvariable=self.speed, width=8).grid(row=0, column=1, sticky="w", pady=2)
        tk.Label(settings_frame, text="(e.g. 2.0)", fg="gray").grid(row=0, column=2, sticky="w", padx=5)

        tk.Label(settings_frame, text="🔁 Loops:").grid(row=1, column=0, sticky="w", padx=(0, 5))
        tk.Entry(settings_frame, textvariable=self.loop_count, width=8).grid(row=1, column=1, sticky="w", pady=2)
        tk.Label(settings_frame, text="(0=∞)", fg="gray").grid(row=1, column=2, sticky="w", padx=5)

        # 4. Stop Button
        self.stop_btn = tk.Button(main_frame, text="■ Stop Execution", state=tk.DISABLED, command=self.stop_all)
        self.stop_btn.pack(fill="x", pady=(10, 0))

    def start_global_hotkeys(self):
        # FIXED: Changed GlobalHotkeys to GlobalHotKeys (Capital K)
        self.global_hotkey_listener = keyboard.GlobalHotKeys({
            '<f8>': lambda: self.root.after(0, self.toggle_record),
            '<f12>': lambda: self.root.after(0, self.start_playback)
        })
        self.global_hotkey_listener.start()

    def toggle_record(self):
        if not self.is_recording:
            if self.is_playing: self.stop_all()
            self.macro_events = []
            self.is_recording = True
            self.start_time = time.time()
            self.record_btn.config(text="Recording...", bg="#ff0000", fg="white")
            self.play_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)
            self.mouse_listener = mouse.Listener(on_move=self.on_move, on_click=self.on_click, on_scroll=self.on_scroll)
            self.keyboard_listener = keyboard.Listener(on_press=self.on_press, on_release=self.on_release)
            self.mouse_listener.start(); self.keyboard_listener.start()
        else:
            self.stop_all()

    def stop_all(self):
        if self.is_recording:
            self.is_recording = False
            if self.mouse_listener: self.mouse_listener.stop()
            if self.keyboard_listener: self.keyboard_listener.stop()
        self.is_playing = False
        self.record_btn.config(text="⏺ Rec (F8)", bg="#ffcccc", fg="black", state=tk.NORMAL)
        self.play_btn.config(text="▶ Play (F12)", bg="#ccffcc", fg="black", state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)

    def add_event(self, event_type, data):
        if self.is_recording:
            if event_type in ["key_press", "key_release"] and data.get("key") == "Key.f8": return
            self.macro_events.append({"time": time.time() - self.start_time, "type": event_type, "data": data})

    def on_move(self, x, y): self.add_event("mouse_move", {"x": x, "y": y})
    def on_click(self, x, y, button, pressed): self.add_event("mouse_click", {"x": x, "y": y, "button": button.name, "pressed": pressed})
    def on_scroll(self, x, y, dx, dy): self.add_event("mouse_scroll", {"x": x, "y": y, "dx": dx, "dy": dy})
    def on_press(self, key): self.add_event("key_press", {"key": str(key)})
    def on_release(self, key): self.add_event("key_release", {"key": str(key)})

    def start_playback(self):
        if self.is_recording or not self.macro_events: return
        self.is_playing = True
        self.play_btn.config(text="Playing...", bg="#00ff00")
        self.record_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        threading.Thread(target=self.playback_worker, daemon=True).start()

    def playback_worker(self):
        m_controller = mouse.Controller(); k_controller = keyboard.Controller()
        try:
            loops = int(self.loop_count.get()); speed = float(self.speed.get())
        except:
            loops = 1; speed = 1.0
        current_loop = 0
        while (loops == 0 or current_loop < loops) and self.is_playing:
            last_time = 0
            for event in self.macro_events:
                if not self.is_playing: break
                time.sleep(max(0, (event["time"] - last_time) / max(0.1, speed)))
                last_time = event["time"]
                self.execute_event(event, m_controller, k_controller)
            current_loop += 1
        self.root.after(0, self.stop_all)

    def execute_event(self, event, m_ctrl, k_ctrl):
        etype, data = event["type"], event["data"]
        if etype == "mouse_move": m_ctrl.position = (data["x"], data["y"])
        elif etype == "mouse_click":
            m_ctrl.position = (data["x"], data["y"])
            btn = getattr(mouse.Button, data["button"])
            if data["pressed"]: m_ctrl.press(btn)
            else: m_ctrl.release(btn)
        elif etype == "mouse_scroll": m_ctrl.scroll(data["dx"], data["dy"])
        elif etype in ["key_press", "key_release"]:
            k = getattr(keyboard.Key, data["key"].split(".")[1]) if data["key"].startswith("Key.") else data["key"].strip("'")
            if etype == "key_press": k_ctrl.press(k)
            else: k_ctrl.release(k)

    def save_macro(self):
        if self.macro_events:
            path = filedialog.asksaveasfilename(defaultextension=".ttl", filetypes=[("TinyTask Linux", "*.ttl")])
            if path:
                with open(path, 'w') as f: json.dump(self.macro_events, f)

    def load_macro(self):
        path = filedialog.askopenfilename(filetypes=[("TinyTask Linux", "*.ttl")])
        if path:
            with open(path, 'r') as f: self.macro_events = json.load(f)
            messagebox.showinfo("Success", "Loaded!")

    def clear_macro(self):
        self.macro_events = []
        messagebox.showinfo("Cleared", "Wiped!")

if __name__ == "__main__":
    root = tk.Tk()
    app = TinyTaskLinux(root)
    root.mainloop()
