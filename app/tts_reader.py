from __future__ import annotations

import json
import os
import re
import threading
import time
import tkinter as tk
import types
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import List, Optional

try:
    import customtkinter as ctk
except Exception:
    # Minimal fallback shim so the app can run without customtkinter installed.
    class _NoOpFont:
        def __init__(self, size=12, weight="normal"):
            self.size = size
            self.weight = weight

    def _noop(*args, **kwargs):
        return None

    class _CTkBase:
        def __init__(self, *args, **kwargs):
            pass

    class CTk(tk.Tk):
        def __init__(self, *args, fg_color=None, **kwargs):
            super().__init__(*args, **kwargs)
            if fg_color:
                try:
                    super().configure(bg=fg_color)
                except Exception:
                    pass

        def configure(self, cnf=None, **kw):
            # Accept fg_color for compatibility with customtkinter
            fg = None
            if isinstance(cnf, dict) and "fg_color" in cnf:
                fg = cnf.pop("fg_color")
            if "fg_color" in kw:
                fg = kw.pop("fg_color")
            if fg is not None:
                try:
                    super().configure(bg=fg)
                except Exception:
                    pass
            return super().configure(cnf or {}, **kw)

    class CTkFrame(tk.Frame):
        def __init__(self, master=None, **kwargs):
            # Remove customtkinter-only options before creating tk.Frame
            bg = kwargs.pop("fg_color", "#09111d")
            if bg == "transparent":
                try:
                    bg = master.cget("bg") if master else "#09111d"
                except Exception:
                    bg = "#09111d"
            kwargs.pop("corner_radius", None)
            kwargs.pop("border_width", None)
            # height/width are acceptable by tk.Frame, but keep them if present
            super().__init__(master, bg=bg, **kwargs)

    class CTkLabel(tk.Label):
        def __init__(self, master=None, **kwargs):
            fg = kwargs.pop("text_color", None)
            font = kwargs.pop("font", None)
            super().__init__(master, bg=master.cget("bg") if master else "#09111d", fg=fg or "#ffffff", font=(None, getattr(font, 'size', 12) if font else 12), **kwargs)

    class CTkButton(tk.Button):
        def __init__(self, master=None, **kwargs):
            fg = kwargs.pop("fg_color", None)
            hover = kwargs.pop("hover_color", None)
            width = kwargs.pop("width", None)
            height = kwargs.pop("height", None)
            super().__init__(master, **kwargs)

    class CTkOptionMenu(tk.OptionMenu):
        def __init__(self, master=None, variable=None, values=None, **kwargs):
            self._command = kwargs.pop("command", None)
            if not values:
                values = [""]
            if variable is None:
                variable = tk.StringVar(value=values[0])
            self.variable = variable
            self.values = values
            super().__init__(master, variable, values[0], *values[1:])
            self._set_values(values)
            try:
                self.configure(width=20)
            except Exception:
                pass

        def _set_values(self, values):
            if not values:
                values = [""]
            self.values = values
            try:
                menu = self['menu']
                menu.delete(0, 'end')
                for value in values:
                    menu.add_command(label=value, command=lambda val=value: self._invoke(val))
                if values:
                    self.variable.set(values[0])
            except Exception:
                pass

        def _invoke(self, value):
            self.variable.set(value)
            if self._command is not None:
                try:
                    self._command(value)
                except Exception:
                    pass

        def configure(self, cnf=None, **kwargs):
            vals = kwargs.pop('values', None)
            if vals is not None:
                self._set_values(vals)
            cmd = kwargs.pop('command', None)
            if cmd is not None:
                self._command = cmd
            return super().configure(cnf or {}, **kwargs)

    class CTkSlider(ttk.Scale):
        def __init__(self, master=None, **kwargs):
            from_ = kwargs.pop("from_", 0)
            to = kwargs.pop("to", 1)
            variable = kwargs.pop("variable", None)
            # remove customtkinter-specific options
            kwargs.pop("number_of_steps", None)
            kwargs.pop("button_color", None)
            kwargs.pop("orientation", None)
            super().__init__(master, from_=from_, to=to, variable=variable, **kwargs)

    class CTkTextbox(tk.Text):
        def __init__(self, master=None, **kwargs):
            bg = kwargs.pop("fg_color", None) or (master.cget("bg") if master else "#0d1728")
            # remove customtkinter-only options
            kwargs.pop("border_width", None)
            kwargs.pop("corner_radius", None)
            height_px = kwargs.pop("height", None)
            wrap = kwargs.pop("wrap", "word")
            text_height = None
            if height_px is not None:
                try:
                    text_height = max(2, int(int(height_px) / 20))
                except Exception:
                    text_height = None
            init_kwargs = {}
            if text_height:
                init_kwargs["height"] = text_height
            try:
                super().__init__(master, bg=bg, wrap=wrap, **init_kwargs)
            except TypeError:
                super().__init__(master, bg=bg)

    class CTkProgressBar(ttk.Progressbar):
        def __init__(self, master=None, **kwargs):
            length = kwargs.pop("width", None)
            params = {"orient": "horizontal", "mode": "determinate"}
            if length is not None:
                params["length"] = length
            params.update(kwargs)
            super().__init__(master, **params)

        def set(self, value: float):
            try:
                pct = float(value) * 100.0
                if pct < 0:
                    pct = 0
                if pct > 100:
                    pct = 100
                self['value'] = pct
            except Exception:
                pass

    class CTkFont(_NoOpFont):
        pass

    def set_appearance_mode(mode: str):
        return None

    def set_default_color_theme(theme: str):
        return None

    # expose names under ctk
    import types

    ctk = types.SimpleNamespace(
        CTk=CTk,
        CTkFrame=CTkFrame,
        CTkLabel=CTkLabel,
        CTkButton=CTkButton,
        CTkOptionMenu=CTkOptionMenu,
        CTkSlider=CTkSlider,
        CTkTextbox=CTkTextbox,
        CTkProgressBar=CTkProgressBar,
        CTkFont=CTkFont,
        set_appearance_mode=set_appearance_mode,
        set_default_color_theme=set_default_color_theme,
    )
try:
    import pyttsx3
except Exception:
    import subprocess
    import types

    class _FallbackVoice:
        def __init__(self, name: str, vid: str = "default"):
            self.name = name
            self.id = vid

    class _FallbackEngine:
        def __init__(self):
            self._rate = 200
            self._volume = 1.0
            self._pitch = 1.0
            self._voice = None
            self._queue: list[str] = []

        def getProperty(self, name: str):
            if name == "voices":
                return [_FallbackVoice("Default")]
            if name == "rate":
                return self._rate
            if name == "volume":
                return self._volume
            return None

        def setProperty(self, name: str, value):
            if name == "rate":
                self._rate = int(value)
            elif name == "volume":
                self._volume = float(value)
            elif name == "pitch":
                self._pitch = float(value)
            elif name == "voice":
                self._voice = value

        def say(self, text: str):
            self._queue.append(text)

        def runAndWait(self):
            # Use PowerShell System.Speech to speak queued text (Windows only)
            while self._queue:
                txt = self._queue.pop(0)
                safe = txt.replace("'", "''")
                try:
                    rate = max(-10, min(10, int((self._rate - 200) / 20)))
                except Exception:
                    rate = 0
                vol = int(max(0, min(1, self._volume)) * 100)
                ps = (
                    "Add-Type -AssemblyName System.Speech;"
                    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                    f"$s.Rate = {rate}; $s.Volume = {vol};"
                    f"$s.Speak('{safe}');"
                )
                try:
                    subprocess.run(["powershell", "-Command", ps], check=True, capture_output=True)
                except Exception:
                    pass
                time.sleep(max(0.35, len(txt) / 16.0))

        def save_to_file(self, text: str, path: str):
            safe = text.replace("'", "''")
            out = str(path).replace('\\', '\\\\')
            ps = (
                "Add-Type -AssemblyName System.Speech;"
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                f"$s.SetOutputToWaveFile('{out}'); $s.Speak('{safe}'); $s.SetOutputToDefaultAudioDevice();"
            )
            try:
                subprocess.run(["powershell", "-Command", ps], check=True, capture_output=True)
            except Exception:
                pass

        def stop(self):
            self._queue.clear()

    def _fallback_init():
        return _FallbackEngine()

    # Expose as module-like namespace
    pyttsx3 = types.SimpleNamespace(init=_fallback_init)
# document and pdf reading handled by app.utils (python-docx / pypdf optional)

from app.utils import estimate_reading_time, load_text_from_file


class TextToSpeechReaderApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Modern Reader")
        self.geometry("1180x760")
        self.minsize(1000, 680)
        self.configure(fg_color="#07111f")
        self.resizable(True, True)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.preferences_path = Path.home() / ".tts_reader_preferences.json"
        self.settings = self._load_settings()
        self.theme_mode = self.settings.get("theme", "dark")
        self.current_text = self.settings.get("last_text", "")
        self.default_voice = self.settings.get("voice", "")
        self.default_speed = float(self.settings.get("speed", 1.0))
        self.default_volume = float(self.settings.get("volume", 0.8))
        self.default_pitch = float(self.settings.get("pitch", 1.0))
        self.is_speaking = False
        self.paused = False
        self.pause_requested = False
        self.stop_requested = False
        self.word_spans: list[tuple[int, int]] = []
        self.current_segment_index = 0
        self.current_word_index = 0
        self.total_words = 0
        self.segment_duration = 0.0
        self._wave_tick = 0

        ctk.set_appearance_mode("dark" if self.theme_mode == "dark" else "light")
        ctk.set_default_color_theme("blue")

        self._build_ui()
        self._apply_settings()
        self._load_last_text()
        self._build_voice_menu()
        self._apply_theme_colors()

        self.after(200, self._refresh_counters)

    def _load_settings(self) -> dict:
        if self.preferences_path.exists():
            try:
                return json.loads(self.preferences_path.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_settings(self) -> None:
        self.settings.update(
            {
                "theme": self.theme_mode,
                "speed": self.speed_var.get(),
                "volume": self.volume_var.get(),
                "pitch": self.pitch_var.get(),
                "voice": self.voice_var.get(),
                "last_text": self.textbox.get("1.0", "end-1c"),
            }
        )
        self.preferences_path.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")

    def _build_ui(self) -> None:
        self.titlebar = ctk.CTkFrame(self, height=46, corner_radius=20, fg_color="#0f1d2e")
        self.titlebar.pack(fill="x", padx=14, pady=(14, 8))
        self.titlebar.pack_propagate(False)

        self.title_label = ctk.CTkLabel(self.titlebar, text="Text to Speech Reader", font=ctk.CTkFont(size=20, weight="bold"))
        self.title_label.pack(side="left", padx=16, pady=10)

        self.window_controls = ctk.CTkFrame(self.titlebar, fg_color="transparent")
        self.window_controls.pack(side="right", padx=12, pady=8)

        self.minimize_btn = ctk.CTkButton(self.window_controls, text="—", width=34, height=30, command=self.iconify)
        self.minimize_btn.pack(side="left", padx=4)
        self.maximize_btn = ctk.CTkButton(self.window_controls, text="□", width=34, height=30, command=self._toggle_maximize)
        self.maximize_btn.pack(side="left", padx=4)
        self.close_btn = ctk.CTkButton(self.window_controls, text="✕", width=34, height=30, fg_color="#ff4d4f", hover_color="#d9363e", command=self.on_close)
        self.close_btn.pack(side="left", padx=4)

        self.main_container = ctk.CTkFrame(self, fg_color="#09111d", corner_radius=24)
        self.main_container.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        self.left_panel = ctk.CTkFrame(self.main_container, width=320, corner_radius=24, fg_color="#101b2d")
        self.left_panel.pack(side="left", fill="y", padx=16, pady=16)
        self.left_panel.pack_propagate(False)

        self.right_panel = ctk.CTkFrame(self.main_container, corner_radius=24, fg_color="#101b2d")
        self.right_panel.pack(side="left", fill="both", expand=True, padx=(0, 16), pady=16)

        self._build_left_panel()
        self._build_right_panel()

    def _build_left_panel(self) -> None:
        ctk.CTkLabel(self.left_panel, text="Controls", font=ctk.CTkFont(size=18, weight="bold")).pack(anchor="w", padx=16, pady=(16, 8))

        self.play_button = ctk.CTkButton(self.left_panel, text="▶ Play", height=42, command=self.toggle_play)
        self.play_button.pack(fill="x", padx=16, pady=(6, 8))

        button_row = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        button_row.pack(fill="x", padx=16, pady=4)
        self.pause_button = ctk.CTkButton(button_row, text="⏸ Pause", width=120, height=38, command=self.pause_speech)
        self.pause_button.pack(side="left", padx=(0, 6))
        self.stop_button = ctk.CTkButton(button_row, text="⏹ Stop", width=120, height=38, command=self.stop_speech)
        self.stop_button.pack(side="left")

        self.mode_var = tk.StringVar(value="Continuous")
        ctk.CTkLabel(self.left_panel, text="Reading mode").pack(anchor="w", padx=16, pady=(14, 4))
        self.mode_menu = ctk.CTkOptionMenu(self.left_panel, values=["Continuous", "Sentence by sentence", "Word by word"], variable=self.mode_var)
        self.mode_menu.pack(fill="x", padx=16, pady=4)

        ctk.CTkLabel(self.left_panel, text="Voice").pack(anchor="w", padx=16, pady=(12, 4))
        self.voice_var = tk.StringVar(value=self.default_voice)
        self.voice_combo = ctk.CTkOptionMenu(self.left_panel, variable=self.voice_var, values=[])
        self.voice_combo.pack(fill="x", padx=16, pady=4)

        ctk.CTkLabel(self.left_panel, text="Speed").pack(anchor="w", padx=16, pady=(10, 4))
        self.speed_var = tk.DoubleVar(value=self.default_speed)
        self.speed_slider = ctk.CTkSlider(self.left_panel, from_=0.5, to=2.0, variable=self.speed_var, number_of_steps=15)
        self.speed_slider.pack(fill="x", padx=16, pady=4)
        ctk.CTkLabel(self.left_panel, textvariable=tk.StringVar(value="1.00x"), anchor="e").pack(anchor="e", padx=16)

        ctk.CTkLabel(self.left_panel, text="Volume").pack(anchor="w", padx=16, pady=(10, 4))
        self.volume_var = tk.DoubleVar(value=self.default_volume)
        self.volume_slider = ctk.CTkSlider(self.left_panel, from_=0.0, to=1.0, variable=self.volume_var, number_of_steps=10)
        self.volume_slider.pack(fill="x", padx=16, pady=4)

        ctk.CTkLabel(self.left_panel, text="Pitch").pack(anchor="w", padx=16, pady=(10, 4))
        self.pitch_var = tk.DoubleVar(value=self.default_pitch)
        self.pitch_slider = ctk.CTkSlider(self.left_panel, from_=0.5, to=2.0, variable=self.pitch_var, number_of_steps=15)
        self.pitch_slider.pack(fill="x", padx=16, pady=4)

        self.status_label = ctk.CTkLabel(self.left_panel, text="Ready", text_color="#53d6ff")
        self.status_label.pack(anchor="w", padx=16, pady=(16, 4))

        ctk.CTkLabel(self.left_panel, text="Theme").pack(anchor="w", padx=16, pady=(10, 4))
        self.theme_var = tk.StringVar(value=self.theme_mode)
        self.theme_menu = ctk.CTkOptionMenu(self.left_panel, values=["dark", "light", "auto"], variable=self.theme_var, command=self._change_theme)
        self.theme_menu.pack(fill="x", padx=16)

    def _build_right_panel(self) -> None:
        toolbar = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        toolbar.pack(fill="x", padx=16, pady=(16, 8))

        self.load_file_btn = ctk.CTkButton(toolbar, text="Load file", command=self.load_file)
        self.load_file_btn.pack(side="left", padx=(0, 8))
        self.paste_btn = ctk.CTkButton(toolbar, text="Paste", command=self.paste_from_clipboard)
        self.paste_btn.pack(side="left", padx=8)
        self.save_btn = ctk.CTkButton(toolbar, text="Save text", command=self.save_text)
        self.save_btn.pack(side="left", padx=8)
        self.export_btn = ctk.CTkButton(toolbar, text="Export audio", command=self.export_audio)
        self.export_btn.pack(side="left", padx=8)

        self.drop_hint = ctk.CTkLabel(self.right_panel, text="Drop .txt, .docx, or .pdf files here", text_color="#7e8ea8")
        self.drop_hint.pack(anchor="w", padx=16, pady=(0, 6))

        self.textbox = ctk.CTkTextbox(self.right_panel, height=320, wrap="word", fg_color="#0d1728", border_width=1, corner_radius=18)
        self.textbox.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.textbox.insert("1.0", self.current_text)
        self.textbox.tag_configure("highlight", background="#255a78", foreground="#ffffff")

        self.wave_frame = ctk.CTkFrame(self.right_panel, height=100, fg_color="#0d1728", corner_radius=16)
        self.wave_frame.pack(fill="x", padx=16, pady=(0, 10))
        self.wave_frame.pack_propagate(False)
        self.wave_canvas = tk.Canvas(self.wave_frame, bg="#0d1728", highlightthickness=0)
        self.wave_canvas.pack(fill="both", expand=True)

        progress_row = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        progress_row.pack(fill="x", padx=16, pady=(0, 8))
        self.progress_bar = ctk.CTkProgressBar(progress_row, width=260)
        self.progress_bar.pack(side="left", fill="x", expand=True)
        self.progress_bar.set(0)
        self.progress_label = ctk.CTkLabel(progress_row, text="0%")
        self.progress_label.pack(side="left", padx=(10, 0))

        info_row = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        info_row.pack(fill="x", padx=16, pady=4)
        self.char_count_var = tk.StringVar(value="Characters: 0")
        self.word_count_var = tk.StringVar(value="Words: 0")
        self.time_var = tk.StringVar(value="Estimated reading time: 0 min")
        ctk.CTkLabel(info_row, textvariable=self.char_count_var).pack(side="left", padx=(0, 12))
        ctk.CTkLabel(info_row, textvariable=self.word_count_var).pack(side="left", padx=(0, 12))
        ctk.CTkLabel(info_row, textvariable=self.time_var).pack(side="left")

        history_frame = ctk.CTkFrame(self.right_panel, fg_color="#0d1728", corner_radius=16)
        history_frame.pack(fill="x", padx=16, pady=(6, 0))
        ctk.CTkLabel(history_frame, text="Recent activity", font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", padx=12, pady=(10, 4))
        self.history_text = ctk.CTkTextbox(history_frame, height=90, fg_color="#0d1728", border_width=0)
        self.history_text.pack(fill="both", padx=12, pady=(0, 10))
        self.history_text.insert("1.0", "• Ready to read\n")

        self._bind_drop_support()
        self.bind("<Control-s>", lambda event: self.save_text())
        self.bind("<Control-p>", lambda event: self.toggle_play())
        self.bind("<Control-space>", lambda event: self.toggle_play())

    def _apply_settings(self) -> None:
        self.speed_var.set(self.default_speed)
        self.volume_var.set(self.default_volume)
        self.pitch_var.set(self.default_pitch)

    def _load_last_text(self) -> None:
        if self.current_text:
            self.textbox.delete("1.0", "end")
            self.textbox.insert("1.0", self.current_text)
            self._refresh_counters()

    def _build_voice_menu(self) -> None:
        self.voice_names = []
        try:
            engine = pyttsx3.init()
            voices = engine.getProperty("voices")
            self.voice_names = [voice.name for voice in voices]
            engine.stop()
        except Exception:
            self.voice_names = ["Default"]
        self.voice_combo.configure(values=self.voice_names)
        if self.default_voice in self.voice_names:
            self.voice_var.set(self.default_voice)
        elif self.voice_names:
            self.voice_var.set(self.voice_names[0])

    def _bind_drop_support(self) -> None:
        try:
            from tkinterdnd2 import DND_FILES

            self.drop_target_register(DND_FILES)
            self.dnd_bind("<<Drop>>", self._on_drop)
        except Exception:
            pass

    def _change_theme(self, choice: str) -> None:
        self.theme_mode = choice
        if choice == "auto":
            ctk.set_appearance_mode("system")
        else:
            ctk.set_appearance_mode(choice)
        self._apply_theme_colors()
        self._save_settings()

    def _apply_theme_colors(self) -> None:
        if self.theme_mode == "light":
            bg = "#f4f7fb"
            panel = "#ffffff"
            widget_fg = "#17202a"
            muted = "#576579"
        else:
            bg = "#07111f"
            panel = "#101b2d"
            widget_fg = "#f4f7fb"
            muted = "#7e8ea8"

        for widget in [self, self.main_container, self.left_panel, self.right_panel, self.titlebar]:
            if widget is not None:
                try:
                    widget.configure(bg=bg)
                except Exception:
                    pass
        for widget in [self.title_label, self.status_label, self.drop_hint, self.progress_label]:
            if widget is not None:
                try:
                    widget.configure(fg=widget_fg)
                except Exception:
                    pass
        for widget in [self.textbox, self.history_text, self.wave_frame]:
            if widget is not None:
                try:
                    widget.configure(bg=panel)
                except Exception:
                    pass
        try:
            self.wave_canvas.configure(bg=panel)
        except Exception:
            pass

    def _toggle_maximize(self) -> None:
        if self.state() == "zoomed":
            self.state("normal")
        else:
            self.state("zoomed")

    def _refresh_counters(self) -> None:
        text = self.textbox.get("1.0", "end-1c")
        char_count = len(text)
        words = len(re.findall(r"\w+", text))
        minutes = estimate_reading_time(text)
        self.char_count_var.set(f"Characters: {char_count}")
        self.word_count_var.set(f"Words: {words}")
        self.time_var.set(f"Estimated reading time: {minutes} min")

    def _on_drop(self, event) -> None:
        files = self.tk.splitlist(event.data)
        if files:
            self.load_file(Path(files[0]))

    def load_file(self, path: Optional[Path | str] = None) -> None:
        if path is None:
            file_path = filedialog.askopenfilename(filetypes=[("Text files", "*.txt"), ("Word files", "*.docx"), ("PDF files", "*.pdf")])
            if not file_path:
                return
            path = Path(file_path)
        path = Path(path)
        if not path.exists():
            messagebox.showerror("File not found", "The selected file does not exist.")
            return
        try:
            content = load_text_from_file(path)
            self.textbox.delete("1.0", "end")
            self.textbox.insert("1.0", content)
            self._refresh_counters()
            self._append_history(f"Loaded {path.name}")
            self._save_settings()
        except Exception as exc:
            messagebox.showerror("Unable to read file", str(exc))

    def paste_from_clipboard(self) -> None:
        try:
            text = self.clipboard_get()
            self.textbox.delete("1.0", "end")
            self.textbox.insert("1.0", text)
            self._refresh_counters()
            self._append_history("Pasted text from clipboard")
        except Exception:
            messagebox.showwarning("Clipboard unavailable", "Clipboard content could not be read.")

    def save_text(self) -> None:
        text = self.textbox.get("1.0", "end-1c")
        if not text.strip():
            return
        output_path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if output_path:
            Path(output_path).write_text(text, encoding="utf-8")
            self._append_history(f"Saved text to {Path(output_path).name}")

    def export_audio(self) -> None:
        text = self.textbox.get("1.0", "end-1c")
        if not text.strip():
            return
        output_path = filedialog.asksaveasfilename(defaultextension=".wav", filetypes=[("Wave files", "*.wav"), ("MP3 files", "*.mp3")])
        if not output_path:
            return
        self.status_label.configure(text="Exporting audio…")
        threading.Thread(target=self._export_audio_worker, args=(text, Path(output_path)), daemon=True).start()

    def _export_audio_worker(self, text: str, output_path: Path) -> None:
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", int(200 * self.speed_var.get()))
            engine.setProperty("volume", self.volume_var.get())
            engine.setProperty("pitch", self.pitch_var.get())
            voices = engine.getProperty("voices")
            voice_name = self.voice_var.get()
            if voice_name and voices:
                for voice in voices:
                    if voice.name == voice_name:
                        engine.setProperty("voice", voice.id)
                        break
            engine.save_to_file(text, str(output_path))
            engine.runAndWait()
            self.after(0, lambda: self._append_history(f"Exported audio to {output_path.name}"))
            self.after(0, lambda: self.status_label.configure(text="Audio exported"))
        except Exception as exc:
            self.after(0, lambda: self.status_label.configure(text="Export failed"))
            self.after(0, lambda: messagebox.showerror("Audio export failed", str(exc)))

    def toggle_play(self) -> None:
        if self.is_speaking:
            if self.paused:
                self.resume_speech()
            return
        self.start_speaking()

    def start_speaking(self) -> None:
        text = self.textbox.get("1.0", "end-1c")
        if not text.strip():
            messagebox.showwarning("No text", "Enter or load some text before starting playback.")
            return
        self.is_speaking = True
        self.paused = False
        self.stop_requested = False
        self.pause_requested = False
        self._set_word_spans(text)
        self.current_segment_index = 0
        self.current_word_index = 0
        self.total_words = len(self.word_spans)
        self.segment_start_time = time.monotonic()
        self.segment_duration = 0.0
        self._clear_highlight()
        self._reset_waveform()
        self._append_history("Speaking text")
        self.status_label.configure(text="Speaking")
        self.progress_bar.set(0)
        self.progress_label.configure(text="0%")
        self.thread = threading.Thread(target=self._speak_worker, args=(text,), daemon=True)
        self.thread.start()
        self._animate_waveform()
        self._update_read_progress()

    def pause_speech(self) -> None:
        if self.is_speaking and not self.paused:
            self.paused = True
            self.pause_requested = True
            self.status_label.configure(text="Paused")

    def resume_speech(self) -> None:
        if self.is_speaking and self.paused:
            self.paused = False
            self.pause_requested = False
            self.status_label.configure(text="Speaking")
            self._append_history("Resumed speech")

    def stop_speech(self) -> None:
        if self.is_speaking:
            self.stop_requested = True
            self.pause_requested = False
            self.paused = False
            self.status_label.configure(text="Stopped")

    def _speak_worker(self, text: str) -> None:
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", int(200 * self.speed_var.get()))
            engine.setProperty("volume", self.volume_var.get())
            engine.setProperty("pitch", self.pitch_var.get())
            voices = engine.getProperty("voices")
            voice_name = self.voice_var.get()
            if voice_name and voices:
                for voice in voices:
                    if voice.name == voice_name:
                        engine.setProperty("voice", voice.id)
                        break
            segments = self._split_text(text)
            self._set_word_spans(text)
            self.current_segment_index = 0
            self.current_word_index = 0
            self.total_words = len(self.word_spans)
            self.segment_start_time = time.monotonic()
            self.segment_duration = 0.0

            for index, segment in enumerate(segments):
                if self.stop_requested:
                    break
                while self.pause_requested and not self.stop_requested:
                    time.sleep(0.1)
                if self.stop_requested:
                    break
                self.current_segment_index = index
                self.segment_start_time = time.monotonic()
                self.segment_duration = max(0.3, len(re.findall(r"\w+", segment)) / max(1, self.speed_var.get() * 140 / 60.0))
                engine.say(segment)
                engine.runAndWait()
                time.sleep(max(0.35, len(segment) / 16.0))
                self.current_word_index = min(self.total_words - 1, self.current_word_index + len(re.findall(r"\w+", segment)))

            self.after(0, self._finish_speech)
        except Exception as exc:
            self.after(0, lambda: messagebox.showerror("Speech error", str(exc)))
            self.after(0, self._finish_speech)

    def _split_text(self, text: str) -> List[str]:
        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        if not sentences or not sentences[0].strip():
            return [text]
        return [part.strip() for part in sentences if part.strip()]

    def _set_word_spans(self, text: str) -> None:
        self.word_spans = [(m.start(), m.end()) for m in re.finditer(r"\w+", text)]

    def _clear_highlight(self) -> None:
        self.textbox.tag_remove("highlight", "1.0", "end")

    def _update_read_progress(self) -> None:
        if not self.is_speaking:
            return
        if not self.word_spans:
            self._finish_speech()
            return
        elapsed = time.monotonic() - self.segment_start_time
        if self.current_segment_index < len(self._split_text(self.textbox.get("1.0", "end-1c"))):
            words_in_segment = len(re.findall(r"\w+", self._split_text(self.textbox.get("1.0", "end-1c"))[self.current_segment_index]))
            if self.segment_duration > 0:
                ratio = min(1.0, elapsed / self.segment_duration)
                target_index = min(self.total_words - 1, self.current_word_index + int(ratio * words_in_segment))
            else:
                target_index = self.current_word_index
            self.current_word_index = min(self.total_words - 1, target_index)
            self._highlight_word(self.current_word_index)
            progress = self.current_word_index / max(1, self.total_words)
            self.progress_bar.set(progress)
            self.progress_label.configure(text=f"{int(progress * 100)}%")
        self.after(120, self._update_read_progress)

    def _highlight_word(self, index: int) -> None:
        self._clear_highlight()
        if index < 0 or index >= len(self.word_spans):
            return
        start, end = self.word_spans[index]
        self.textbox.tag_add("highlight", f"1.0+{start}c", f"1.0+{end}c")

    def _animate_waveform(self) -> None:
        if not self.is_speaking:
            return
        self.wave_canvas.delete("all")
        width = self.wave_canvas.winfo_width() or 300
        height = self.wave_canvas.winfo_height() or 80
        bars = 24
        spacing = width / bars
        for idx in range(bars):
            amplitude = 12 + ((idx + self._wave_tick) % 8) * 6
            x1 = idx * spacing + 4
            x2 = x1 + max(6, spacing - 6)
            y1 = height / 2 - amplitude
            y2 = height / 2 + amplitude
            self.wave_canvas.create_rectangle(x1, y1, x2, y2, fill="#53d6ff", outline="")
        self._wave_tick = (self._wave_tick + 1) % 16
        self.after(80, self._animate_waveform)

    def _reset_waveform(self) -> None:
        self._wave_tick = 0
        self.wave_canvas.delete("all")

    def _finish_speech(self) -> None:
        self.is_speaking = False
        self.paused = False
        self.pause_requested = False
        self.status_label.configure(text="Ready")
        self.progress_bar.set(1)
        self.progress_label.configure(text="100%")
        self._clear_highlight()
        self._reset_waveform()

    def _append_history(self, message: str) -> None:
        current = self.history_text.get("1.0", "end-1c")
        stamp = time.strftime("%H:%M")
        self.history_text.delete("1.0", "end")
        self.history_text.insert("1.0", f"• [{stamp}] {message}\n{current}")

    def on_close(self) -> None:
        self._save_settings()
        self.destroy()


if __name__ == "__main__":
    app = TextToSpeechReaderApp()
    app.mainloop()
