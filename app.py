"""
VoiceLock v1.3.1 - Local AI Voice Filter for Discord & Streaming (EN / SK / DE / PL)
Features:
  - Native 48kHz Zero-Stutter Audio Engine + 120ms Adaptive Clock-Drift Cushion
  - Auto-Start Voice Filter on Windows Boot + Sleep/Wake & 3.5mm Jack Watchdog
  - Silent Eco-Mode (0% Neural CPU when hardware mic is muted)
  - Toggleable Anti-Cheat-Safe In-Game Hotkeys (Ctrl+Shift+B Bypass | Ctrl+Shift+M Mute)
  - Custom VoiceLock Crosshair-Mic App Icon, 1-Click VB-Cable Auto-Installer & 4 Languages
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import json
import queue
import sys
import threading
import time
import webbrowser
import winreg
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk
import numpy as np
import pystray
import sounddevice as sd
from PIL import Image, ImageDraw

from audio_processor import (
    AudioDeviceInfo,
    RealTimeVoiceFilter,
    is_vbcable_installed,
    list_audio_devices,
    record_calibration_audio,
)
from speaker_engine import (
    DENOISER_INFO,
    MODEL_TIERS,
    SpeakerEngine,
    StreamingDeepFilterDenoiser,
    ensure_denoiser_downloaded,
    ensure_model_downloaded,
)
from translations import SUPPORTED_LANGUAGES, TRANSLATIONS
from vbcable_installer import install_vbcable


SUPPORT_URL = "https://paypal.me/voicelock/0.99EUR"
GITHUB_URL = "https://github.com/firefoxxx-cyber/VoiceLock"
APP_VERSION = "1.3.1"
APP_USER_MODEL_ID = "VoiceLock.Desktop.App.1.3.1"
RUN_REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_REG_NAME = "VoiceLock"
SINGLE_INSTANCE_MUTEX = "Local\\VoiceLock_SingleInstance_Mutex"
SHOW_WINDOW_EVENT = "Local\\VoiceLock_ShowWindow_Event"
_ERROR_ALREADY_EXISTS = 183
_WAIT_OBJECT_0 = 0
_EVENT_MODIFY_STATE = 0x0002
_MOD_CONTROL = 0x0002
_MOD_SHIFT = 0x0004
_MOD_NOREPEAT = 0x4000
_WM_HOTKEY = 0x0312
_WM_QUIT = 0x0012
_HK_BYPASS_ID = 1
_HK_MUTE_ID = 2


class GlobalHotkeyManager:
    """Anti-cheat-safe Win32 RegisterHotKey listener (0% CPU, no low-level keyboard hooks)."""

    def __init__(self, cmd_queue: queue.SimpleQueue[str]):
        self._queue = cmd_queue
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._tid: int = 0
        self._ready = threading.Event()

    def set_enabled(self, enabled: bool) -> None:
        with self._lock:
            self._stop_locked()
            if enabled:
                self._ready.clear()
                self._thread = threading.Thread(target=self._loop, daemon=True)
                self._thread.start()
                self._ready.wait(timeout=1.0)

    def stop(self) -> None:
        with self._lock:
            self._stop_locked()

    def _stop_locked(self) -> None:
        if self._tid:
            try:
                ctypes.windll.user32.PostThreadMessageW(self._tid, _WM_QUIT, 0, 0)
            except Exception:
                pass
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=0.8)
        self._thread = None
        self._tid = 0

    def _loop(self) -> None:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        msg = wintypes.MSG()
        user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
        self._tid = int(kernel32.GetCurrentThreadId())
        mods = _MOD_CONTROL | _MOD_SHIFT | _MOD_NOREPEAT
        ok_b = bool(user32.RegisterHotKey(None, _HK_BYPASS_ID, mods, 0x42))  # Ctrl+Shift+B
        ok_m = bool(user32.RegisterHotKey(None, _HK_MUTE_ID, mods, 0x4D))  # Ctrl+Shift+M
        self._ready.set()
        try:
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == _WM_HOTKEY:
                    hk_id = int(msg.wParam)
                    if hk_id == _HK_BYPASS_ID:
                        self._queue.put_nowait("HOTKEY_BYPASS")
                    elif hk_id == _HK_MUTE_ID:
                        self._queue.put_nowait("HOTKEY_MUTE")
        finally:
            if ok_b:
                user32.UnregisterHotKey(None, _HK_BYPASS_ID)
            if ok_m:
                user32.UnregisterHotKey(None, _HK_MUTE_ID)


def set_windows_app_id() -> None:
    """Ensure Windows Taskbar displays VoiceLock's custom icon instead of generic pythonw icon."""
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except Exception:
        pass


def acquire_single_instance_lock() -> tuple[object | None, object | None]:
    """Ensure max 1 VoiceLock window runs at a time; second launch brings existing window to front."""
    kernel32 = ctypes.windll.kernel32
    mutex = kernel32.CreateMutexW(None, False, SINGLE_INSTANCE_MUTEX)
    last_err = kernel32.GetLastError()
    if not mutex or last_err == _ERROR_ALREADY_EXISTS:
        if mutex:
            kernel32.CloseHandle(mutex)
        existing_evt = kernel32.OpenEventW(_EVENT_MODIFY_STATE, False, SHOW_WINDOW_EVENT)
        if existing_evt:
            kernel32.SetEvent(existing_evt)
            kernel32.CloseHandle(existing_evt)
        return None, None
    show_evt = kernel32.CreateEventW(None, False, False, SHOW_WINDOW_EVENT)
    return mutex, show_evt


def get_app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _resolve_bundled_or_local(rel_folder: str, filename: str) -> Path:
    app_dir = get_app_dir()
    local = app_dir / rel_folder / filename
    if local.exists():
        return local
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bundled = Path(meipass) / rel_folder / filename
        if bundled.exists():
            return bundled
    return local


def get_model_path(tier: str = "plus") -> Path:
    return _resolve_bundled_or_local("models", MODEL_TIERS[tier]["filename"])


def get_denoiser_path() -> Path:
    return _resolve_bundled_or_local("models", DENOISER_INFO["filename"])


def get_asset_path(filename: str) -> Path:
    return _resolve_bundled_or_local("assets", filename)


def get_profile_path(tier: str = "plus") -> Path:
    return get_app_dir() / MODEL_TIERS[tier]["profile_name"]


def get_startup_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{Path(sys.executable).resolve()}" --minimized'
    pyw = Path(sys.executable).resolve().with_name("pythonw.exe")
    exe = pyw if pyw.exists() else Path(sys.executable).resolve()
    script = Path(__file__).resolve()
    return f'"{exe}" "{script}" --minimized'


def is_autostart_enabled() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_KEY, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, RUN_REG_NAME)
            return bool(val)
    except OSError:
        return False


def set_autostart_enabled(enabled: bool) -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_KEY, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                winreg.SetValueEx(key, RUN_REG_NAME, 0, winreg.REG_SZ, get_startup_command())
            else:
                try:
                    winreg.DeleteValue(key, RUN_REG_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


def create_tray_icon_image(active: bool = False) -> Image.Image:
    """Load custom VoiceLock crosshair-microphone logo (with green live indicator dot when active)."""
    png_path = get_asset_path("voicelock.png")
    if png_path.exists():
        try:
            base = Image.open(png_path).convert("RGBA").resize((64, 64), Image.Resampling.LANCZOS)
            if active:
                d = ImageDraw.Draw(base)
                d.ellipse((44, 44, 62, 62), fill=(22, 163, 74, 255), outline=(24, 24, 27, 255), width=2)
            return base
        except Exception:
            pass

    # Fallback programmatic icon if asset file missing
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bg = (22, 163, 74, 255) if active else (39, 39, 42, 255)
    d.ellipse((4, 4, 60, 60), fill=bg, outline=(212, 212, 216, 255), width=3)
    d.rounded_rectangle((25, 16, 39, 38), radius=7, fill=(228, 228, 231, 255))
    return img


APP_DIR = get_app_dir()
CONFIG_PATH = APP_DIR / "config.json"


class VoiceLockApp(ctk.CTk):
    def __init__(self, start_minimized: bool = False, show_event=None):
        set_windows_app_id()
        super().__init__()
        self._show_event = show_event

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.config_data = self._load_config()
        self.lang: str = self.config_data.get("language", "en")
        if self.lang not in SUPPORTED_LANGUAGES:
            self.lang = "en"

        self.model_tier: str = self.config_data.get("model_tier", "plus")
        if self.model_tier not in MODEL_TIERS:
            self.model_tier = "plus"

        self.close_to_tray: bool = bool(self.config_data.get("close_to_tray", True))
        self.hotkeys_enabled: bool = bool(self.config_data.get("hotkeys_enabled", True))

        self.geometry("860x900")
        self.minsize(770, 770)
        self._apply_window_icon()
        # CustomTkinter schedules its own default blue icon 200ms after init — override it cleanly!
        self.after(260, self._apply_window_icon)

        self.speaker_engine = SpeakerEngine(
            get_model_path(self.model_tier),
            get_profile_path(self.model_tier),
            tier=self.model_tier,
            num_threads=2,
        )
        self.denoiser = StreamingDeepFilterDenoiser(get_denoiser_path(), num_threads=2)
        self.audio_filter = RealTimeVoiceFilter(self.speaker_engine, self.denoiser)
        self.inputs: list[AudioDeviceInfo] = []
        self.outputs: list[AudioDeviceInfo] = []

        self._calibrating = False
        self._calib_cancel = threading.Event()
        self._cal_progress_frac: float = 0.0
        self._cal_rem_sec: float = 0.0
        self._cal_db: float = -80.0
        self._cal_phase: str = ""
        self._cal_result: tuple[int, float, bool, str] | None = None

        self._downloading_model = False
        self._download_label = ""
        self._download_size = ""
        self._download_frac: float = 0.0
        self._download_error: str = ""
        self._download_done: bool = False

        self._installing_vbcable = False
        self._vbcable_frac: float = 0.0
        self._vbcable_error: str = ""
        self._vbcable_done: bool = False

        self._tray_cmds: queue.SimpleQueue[str] = queue.SimpleQueue()
        self._tray_icon: pystray.Icon | None = None
        self._tray_last_running_state: bool | None = None
        self._last_recovery_t: float = 0.0
        self._hotkeys = GlobalHotkeyManager(self._tray_cmds)

        self._build_ui()
        self._populate_devices()
        self._apply_saved_config()
        self._apply_language()
        self._update_vbcable_banner()
        self._start_tray_icon()
        self._hotkeys.set_enabled(self.hotkeys_enabled)

        if not self.speaker_engine.is_ready:
            self._start_model_download(need_speaker=True, need_denoiser=False)
        elif self.denoise_switch.get() and not self.denoiser.is_ready:
            self._start_model_download(need_speaker=False, need_denoiser=True)

        self.protocol("WM_DELETE_WINDOW", self._on_window_close_btn)
        self.after(35, self._poll_telemetry)

        if start_minimized:
            self.withdraw()
            self.after(150, lambda: self._auto_start_on_launch(minimize_to_tray=True, attempt=0))
        else:
            self.after(250, lambda: self._auto_start_on_launch(minimize_to_tray=False, attempt=0))

    def _apply_window_icon(self) -> None:
        ico = get_asset_path("voicelock.ico")
        if ico.exists():
            try:
                self.iconbitmap(default=str(ico))
                self.iconbitmap(str(ico))
            except Exception:
                pass

    def tr(self, key: str, **kwargs) -> str:
        text = TRANSLATIONS[self.lang].get(key, TRANSLATIONS["en"].get(key, key))
        return text.format(**kwargs) if kwargs else text

    def _load_config(self) -> dict:
        if CONFIG_PATH.exists():
            try:
                return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {}

    def _save_config(self) -> None:
        data = {
            "language": self.lang,
            "model_tier": self.model_tier,
            "denoise_enabled": bool(self.denoise_switch.get()),
            "quiet_boost_enabled": bool(self.quiet_boost_switch.get()),
            "close_to_tray": bool(self.close_tray_switch.get()),
            "hotkeys_enabled": bool(self.hotkeys_switch.get()),
            "input_device_name": self.in_var.get(),
            "output_device_name": self.out_var.get(),
            "monitor_device_name": self.mon_var.get(),
            "db_threshold": round(self.db_slider.get(), 1),
            "match_threshold": round(self.match_slider.get(), 2),
            "hold_ms": int(self.hold_slider.get()),
            "lookahead_ms": int(self.lookahead_slider.get()),
            "output_gain_db": round(self.gain_slider.get(), 1),
        }
        try:
            CONFIG_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        container.grid(row=0, column=0, sticky="nsew", padx=16, pady=12)
        container.grid_columnconfigure(0, weight=1)

        # Header row: Logo + Title | EN/SK/DE/PL | Tray | Support €0.99 | Profile badge
        header = ctk.CTkFrame(container, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        header.grid_columnconfigure(0, weight=1)

        left_hdr = ctk.CTkFrame(header, fg_color="transparent")
        left_hdr.grid(row=0, column=0, sticky="w")

        png_path = get_asset_path("voicelock.png")
        if png_path.exists():
            try:
                pil_logo = Image.open(png_path).convert("RGBA")
                self._hdr_logo_img = ctk.CTkImage(light_image=pil_logo, dark_image=pil_logo, size=(30, 30))
                ctk.CTkLabel(left_hdr, text="", image=self._hdr_logo_img).pack(side="left", padx=(0, 8))
            except Exception:
                pass

        self.title_lbl = ctk.CTkLabel(
            left_hdr,
            text="",
            font=ctk.CTkFont(size=19, weight="bold"),
            anchor="w",
        )
        self.title_lbl.pack(side="left")

        right_hdr = ctk.CTkFrame(header, fg_color="transparent")
        right_hdr.grid(row=0, column=1, sticky="e")

        self.lang_switch = ctk.CTkSegmentedButton(
            right_hdr,
            values=["EN", "SK", "DE", "PL"],
            width=140,
            height=30,
            command=self._on_language_change,
        )
        self.lang_switch.set(self.lang.upper())
        self.lang_switch.grid(row=0, column=0, padx=(0, 6))

        self.tray_btn = ctk.CTkButton(
            right_hdr,
            text="",
            width=76,
            height=30,
            fg_color="#374151",
            hover_color="#4b5563",
            command=self.hide_to_tray,
        )
        self.tray_btn.grid(row=0, column=1, padx=(0, 6))

        self.support_btn = ctk.CTkButton(
            right_hdr,
            text="",
            width=128,
            height=30,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#be185d",
            hover_color="#9d174d",
            command=self._open_support_dialog,
        )
        self.support_btn.grid(row=0, column=2, padx=(0, 6))

        self.profile_badge = ctk.CTkLabel(
            right_hdr,
            text="",
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=8,
            padx=10,
            pady=4,
        )
        self.profile_badge.grid(row=0, column=3)

        # Live Status Card
        status_card = ctk.CTkFrame(container, corner_radius=12)
        status_card.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        status_card.grid_columnconfigure(0, weight=1)

        self.status_banner = ctk.CTkLabel(
            status_card,
            text="",
            font=ctk.CTkFont(size=18, weight="bold"),
            fg_color="#2b2d31",
            text_color="#d0d3d8",
            corner_radius=10,
            height=46,
        )
        self.status_banner.grid(row=0, column=0, columnspan=2, sticky="ew", padx=14, pady=(12, 8))

        self.mic_level_lbl = ctk.CTkLabel(status_card, text="", anchor="w")
        self.mic_level_lbl.grid(row=1, column=0, sticky="w", padx=14)
        self.db_readout = ctk.CTkLabel(status_card, text="-80.0 dB", font=ctk.CTkFont(weight="bold"))
        self.db_readout.grid(row=1, column=1, sticky="e", padx=14)

        self.db_bar = ctk.CTkProgressBar(status_card, height=13, corner_radius=7)
        self.db_bar.set(0.0)
        self.db_bar.grid(row=2, column=0, columnspan=2, sticky="ew", padx=14, pady=(2, 8))

        self.ai_match_lbl = ctk.CTkLabel(status_card, text="", anchor="w")
        self.ai_match_lbl.grid(row=3, column=0, sticky="w", padx=14)
        self.match_readout = ctk.CTkLabel(status_card, text="0 %", font=ctk.CTkFont(weight="bold"))
        self.match_readout.grid(row=3, column=1, sticky="e", padx=14)

        self.match_bar = ctk.CTkProgressBar(status_card, height=13, corner_radius=7, progress_color="#22c55e")
        self.match_bar.set(0.0)
        self.match_bar.grid(row=4, column=0, columnspan=2, sticky="ew", padx=14, pady=(2, 6))

        self.latency_label = ctk.CTkLabel(
            status_card,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="#9ca3af",
            anchor="e",
        )
        self.latency_label.grid(row=5, column=0, columnspan=2, sticky="e", padx=14, pady=(0, 8))

        # Main Controls Card
        ctrl_card = ctk.CTkFrame(container, corner_radius=12)
        ctrl_card.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        ctrl_card.grid_columnconfigure((0, 1, 2), weight=1)

        self.start_btn = ctk.CTkButton(
            ctrl_card,
            text="",
            height=42,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color="#16a34a",
            hover_color="#15803d",
            command=self._toggle_running,
        )
        self.start_btn.grid(row=0, column=0, sticky="ew", padx=(12, 8), pady=(12, 8))

        self.monitor_switch = ctk.CTkSwitch(
            ctrl_card,
            text="",
            progress_color="#f59e0b",
            font=ctk.CTkFont(weight="bold"),
            command=self._on_monitor_change,
        )
        self.monitor_switch.grid(row=0, column=1, sticky="w", padx=8, pady=(12, 8))

        self.denoise_switch = ctk.CTkSwitch(
            ctrl_card,
            text="",
            progress_color="#8b5cf6",
            font=ctk.CTkFont(weight="bold"),
            command=self._on_denoise_change,
        )
        self.denoise_switch.select()
        self.denoise_switch.grid(row=0, column=2, sticky="w", padx=(8, 12), pady=(12, 8))

        sub_ctrl = ctk.CTkFrame(ctrl_card, fg_color="transparent")
        sub_ctrl.grid(row=1, column=0, columnspan=3, sticky="ew", padx=12, pady=(0, 10))

        self.quiet_boost_switch = ctk.CTkSwitch(
            sub_ctrl,
            text="",
            progress_color="#10b981",
            command=self._on_quiet_boost_change,
        )
        self.quiet_boost_switch.select()
        self.quiet_boost_switch.pack(side="left", padx=(4, 24))

        self.bypass_switch = ctk.CTkSwitch(sub_ctrl, text="", command=self._on_bypass_change)
        self.bypass_switch.pack(side="left", padx=(0, 24))

        self.mute_switch = ctk.CTkSwitch(
            sub_ctrl,
            text="",
            progress_color="#dc2626",
            command=self._on_mute_change,
        )
        self.mute_switch.pack(side="left")

        # Prominent Warning Banner when "Hear Yourself (Test)" is ON!
        self.monitor_warn_frame = ctk.CTkFrame(ctrl_card, fg_color="#78350f", corner_radius=8)
        self.monitor_warn_frame.grid_columnconfigure(0, weight=1)
        self.monitor_warn_lbl = ctk.CTkLabel(
            self.monitor_warn_frame,
            text="",
            text_color="#fde68a",
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
        )
        self.monitor_warn_lbl.grid(row=0, column=0, sticky="ew", padx=12, pady=6)
        self.monitor_off_btn = ctk.CTkButton(
            self.monitor_warn_frame,
            text="",
            width=90,
            height=26,
            fg_color="#d97706",
            hover_color="#b45309",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._turn_off_monitor,
        )
        self.monitor_off_btn.grid(row=0, column=1, padx=(6, 10), pady=6)

        # AI Model Tier Selector (Plus = ResNet34 | Pro = ResNet293)
        tier_card = ctk.CTkFrame(container, corner_radius=12)
        tier_card.grid(row=3, column=0, sticky="ew", pady=(0, 10))
        tier_card.grid_columnconfigure(1, weight=1)

        self.tier_lbl = ctk.CTkLabel(tier_card, text="", font=ctk.CTkFont(size=13, weight="bold"), anchor="w")
        self.tier_lbl.grid(row=0, column=0, sticky="w", padx=(14, 10), pady=(10, 4))

        self.tier_switch = ctk.CTkSegmentedButton(
            tier_card,
            values=["Plus (ResNet34)", "Pro (ResNet293)"],
            height=32,
            command=self._on_tier_change,
        )
        self.tier_switch.set(MODEL_TIERS[self.model_tier]["label"])
        self.tier_switch.grid(row=0, column=1, sticky="ew", padx=(0, 14), pady=(10, 4))

        self.tier_hint_lbl = ctk.CTkLabel(
            tier_card,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="#9ca3af",
            anchor="w",
        )
        self.tier_hint_lbl.grid(row=1, column=0, columnspan=2, sticky="w", padx=14, pady=(0, 10))

        # 1. Calibration Card
        cal_card = ctk.CTkFrame(container, corner_radius=12)
        cal_card.grid(row=4, column=0, sticky="ew", pady=(0, 10))
        cal_card.grid_columnconfigure(0, weight=1)

        self.sec_cal_lbl = ctk.CTkLabel(
            cal_card, text="", font=ctk.CTkFont(size=15, weight="bold"), anchor="w"
        )
        self.sec_cal_lbl.grid(row=0, column=0, sticky="w", padx=14, pady=(10, 4))

        self.cal_hint = ctk.CTkLabel(
            cal_card, text="", justify="left", anchor="w", text_color="#d1d5db", wraplength=760
        )
        self.cal_hint.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))

        self.cal_progress = ctk.CTkProgressBar(cal_card, height=10)
        self.cal_progress.set(0.0)
        self.cal_progress.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 8))

        cal_btns = ctk.CTkFrame(cal_card, fg_color="transparent")
        cal_btns.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 12))
        cal_btns.grid_columnconfigure((0, 1, 2), weight=1)

        self.cal_new_btn = ctk.CTkButton(
            cal_btns, text="", height=36, command=lambda: self._start_calibration(duration=10.0, append=False)
        )
        self.cal_new_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.cal_add_btn = ctk.CTkButton(
            cal_btns,
            text="",
            height=36,
            fg_color="#374151",
            hover_color="#4b5563",
            command=lambda: self._start_calibration(duration=6.0, append=True),
        )
        self.cal_add_btn.grid(row=0, column=1, sticky="ew", padx=6)

        self.cal_clear_btn = ctk.CTkButton(
            cal_btns,
            text="",
            height=36,
            fg_color="#7f1d1d",
            hover_color="#991b1b",
            command=self._clear_profile,
        )
        self.cal_clear_btn.grid(row=0, column=2, sticky="ew", padx=(6, 0))

        # 2. Audio Devices Card (+ 1-Click VB-Cable Auto-Installer Banner)
        self.dev_card = ctk.CTkFrame(container, corner_radius=12)
        self.dev_card.grid(row=5, column=0, sticky="ew", pady=(0, 10))
        self.dev_card.grid_columnconfigure(1, weight=1)

        self.sec_dev_lbl = ctk.CTkLabel(
            self.dev_card, text="", font=ctk.CTkFont(size=15, weight="bold"), anchor="w"
        )
        self.sec_dev_lbl.grid(row=0, column=0, columnspan=2, sticky="w", padx=14, pady=(10, 6))

        # 1-Click VB-Cable Install Banner (only shown when CABLE Input is missing!)
        self.vbcable_frame = ctk.CTkFrame(self.dev_card, fg_color="#1e3a8a", corner_radius=8)
        self.vbcable_frame.grid_columnconfigure(0, weight=1)
        self.vbcable_lbl = ctk.CTkLabel(
            self.vbcable_frame,
            text="",
            text_color="#bfdbfe",
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
        )
        self.vbcable_lbl.grid(row=0, column=0, sticky="ew", padx=12, pady=8)
        self.vbcable_btn = ctk.CTkButton(
            self.vbcable_frame,
            text="",
            height=30,
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._start_vbcable_install,
        )
        self.vbcable_btn.grid(row=0, column=1, padx=(6, 10), pady=8)

        self.lbl_in_widget = ctk.CTkLabel(self.dev_card, text="", anchor="w")
        self.lbl_in_widget.grid(row=2, column=0, sticky="w", padx=(14, 8), pady=3)
        self.in_var = ctk.StringVar(value="")
        self.in_menu = ctk.CTkOptionMenu(
            self.dev_card, variable=self.in_var, values=[""], command=lambda _: self._save_config()
        )
        self.in_menu.grid(row=2, column=1, sticky="ew", padx=(0, 14), pady=3)

        self.lbl_out_widget = ctk.CTkLabel(self.dev_card, text="", anchor="w")
        self.lbl_out_widget.grid(row=3, column=0, sticky="w", padx=(14, 8), pady=3)
        self.out_var = ctk.StringVar(value="")
        self.out_menu = ctk.CTkOptionMenu(
            self.dev_card, variable=self.out_var, values=[""], command=lambda _: self._save_config()
        )
        self.out_menu.grid(row=3, column=1, sticky="ew", padx=(0, 14), pady=3)

        self.lbl_mon_widget = ctk.CTkLabel(self.dev_card, text="", anchor="w")
        self.lbl_mon_widget.grid(row=4, column=0, sticky="w", padx=(14, 8), pady=3)
        self.mon_var = ctk.StringVar(value="")
        self.mon_menu = ctk.CTkOptionMenu(
            self.dev_card, variable=self.mon_var, values=[""], command=lambda _: self._on_monitor_device_change()
        )
        self.mon_menu.grid(row=4, column=1, sticky="ew", padx=(0, 14), pady=3)

        self.dev_hint_lbl = ctk.CTkLabel(
            self.dev_card,
            text="",
            justify="left",
            anchor="w",
            font=ctk.CTkFont(size=11),
            text_color="#9ca3af",
            wraplength=760,
        )
        self.dev_hint_lbl.grid(row=5, column=0, columnspan=2, sticky="ew", padx=14, pady=(6, 10))

        # 3. Fine-Tuning Card
        tune_card = ctk.CTkFrame(container, corner_radius=12)
        tune_card.grid(row=6, column=0, sticky="ew", pady=(0, 10))
        tune_card.grid_columnconfigure(1, weight=1)

        self.sec_tune_lbl = ctk.CTkLabel(
            tune_card, text="", font=ctk.CTkFont(size=15, weight="bold"), anchor="w"
        )
        self.sec_tune_lbl.grid(row=0, column=0, columnspan=3, sticky="w", padx=14, pady=(10, 6))

        self.db_lbl, self.db_slider, self.db_val_lbl = self._add_slider(
            tune_card, 1, -60.0, -10.0, -44.0, lambda v: f"{v:.0f} dB", self._on_slider_change
        )
        self.match_lbl, self.match_slider, self.match_val_lbl = self._add_slider(
            tune_card, 2, 0.15, 0.80, 0.36, lambda v: f"{int(round(v * 100))} %", self._on_slider_change
        )
        self.hold_lbl, self.hold_slider, self.hold_val_lbl = self._add_slider(
            tune_card, 3, 150.0, 1000.0, 650.0, lambda v: f"{int(round(v))} ms", self._on_slider_change
        )
        self.look_lbl, self.lookahead_slider, self.lookahead_val_lbl = self._add_slider(
            tune_card, 4, 0.0, 320.0, 180.0, lambda v: f"{int(round(v))} ms", self._on_slider_change
        )
        self.gain_lbl, self.gain_slider, self.gain_val_lbl = self._add_slider(
            tune_card, 5, -6.0, 12.0, 4.0, lambda v: f"{v:+.1f} dB", self._on_slider_change, bottom_pad=10
        )

        # 4. System Tray & Auto-Start Card
        sys_card = ctk.CTkFrame(container, corner_radius=12)
        sys_card.grid(row=7, column=0, sticky="ew", pady=(0, 8))
        sys_card.grid_columnconfigure(0, weight=1)

        self.sec_sys_lbl = ctk.CTkLabel(
            sys_card, text="", font=ctk.CTkFont(size=15, weight="bold"), anchor="w"
        )
        self.sec_sys_lbl.grid(row=0, column=0, columnspan=2, sticky="w", padx=14, pady=(10, 6))

        self.autostart_switch = ctk.CTkSwitch(
            sys_card,
            text="",
            command=self._on_autostart_change,
        )
        if is_autostart_enabled():
            self.autostart_switch.select()
        self.autostart_switch.grid(row=1, column=0, sticky="w", padx=14, pady=4)

        self.close_tray_switch = ctk.CTkSwitch(
            sys_card,
            text="",
            command=self._on_close_tray_change,
        )
        if self.close_to_tray:
            self.close_tray_switch.select()
        self.close_tray_switch.grid(row=2, column=0, sticky="w", padx=14, pady=4)

        self.hotkeys_switch = ctk.CTkSwitch(
            sys_card,
            text="",
            progress_color="#10b981",
            command=self._on_hotkeys_change,
        )
        if self.hotkeys_enabled:
            self.hotkeys_switch.select()
        self.hotkeys_switch.grid(row=3, column=0, sticky="w", padx=14, pady=(4, 12))

        self.quit_btn = ctk.CTkButton(
            sys_card,
            text="",
            width=155,
            height=32,
            fg_color="#7f1d1d",
            hover_color="#991b1b",
            command=self.quit_completely,
        )
        self.quit_btn.grid(row=1, column=1, rowspan=3, sticky="e", padx=14, pady=(4, 12))

    def _add_slider(self, parent, row: int, from_: float, to: float, initial: float, fmt, on_change, bottom_pad: int = 4):
        lbl = ctk.CTkLabel(parent, text="", anchor="w")
        lbl.grid(row=row, column=0, sticky="w", padx=(14, 10), pady=(3, bottom_pad))
        val_lbl = ctk.CTkLabel(parent, text=fmt(initial), width=64, anchor="e", font=ctk.CTkFont(weight="bold"))
        val_lbl.grid(row=row, column=2, sticky="e", padx=(8, 14), pady=(3, bottom_pad))

        def _cb(val):
            val_lbl.configure(text=fmt(float(val)))
            on_change()

        slider = ctk.CTkSlider(parent, from_=from_, to=to, command=_cb)
        slider.set(initial)
        slider.grid(row=row, column=1, sticky="ew", pady=(3, bottom_pad))
        return lbl, slider, val_lbl

    def _on_language_change(self, choice: str) -> None:
        self.lang = choice.lower()
        self._apply_language()
        self._save_config()
        self._refresh_tray_menu()

    def _apply_language(self) -> None:
        self.title(self.tr("window_title", ver=APP_VERSION))
        self.title_lbl.configure(text=self.tr("header_title"))
        self.tray_btn.configure(text=self.tr("tray_btn"))
        self.support_btn.configure(text=self.tr("support_btn"))
        self.mic_level_lbl.configure(text=self.tr("mic_level"))
        self.ai_match_lbl.configure(text=self.tr("ai_match"))
        running = self.audio_filter.get_telemetry().running
        self.start_btn.configure(text=self.tr("btn_stop") if running else self.tr("btn_start"))
        self.monitor_switch.configure(text=self.tr("sw_monitor"))
        self.denoise_switch.configure(text=self.tr("sw_denoise"))
        self.quiet_boost_switch.configure(text=self.tr("sw_quiet_boost"))
        self.bypass_switch.configure(text=self.tr("sw_bypass"))
        self.mute_switch.configure(text=self.tr("sw_mute"))
        self.monitor_warn_lbl.configure(text=self.tr("monitor_warn"))
        self.monitor_off_btn.configure(text=self.tr("monitor_off_btn"))
        self.tier_lbl.configure(text=self.tr("lbl_model_tier"))
        self.tier_hint_lbl.configure(text=self.tr("tier_hint"))
        self.sec_cal_lbl.configure(text=self.tr("sec_cal"))
        self.cal_hint.configure(text=self.tr("cal_text"))
        self.cal_new_btn.configure(text=self.tr("btn_cal_new"))
        self.cal_add_btn.configure(text=self.tr("btn_cal_add"))
        self.cal_clear_btn.configure(text=self.tr("btn_cal_clear"))
        self.sec_dev_lbl.configure(text=self.tr("sec_dev"))
        self.vbcable_lbl.configure(text=self.tr("vbcable_missing"))
        self.vbcable_btn.configure(text=self.tr("btn_install_vbcable"))
        self.lbl_in_widget.configure(text=self.tr("lbl_in"))
        self.lbl_out_widget.configure(text=self.tr("lbl_out"))
        self.lbl_mon_widget.configure(text=self.tr("lbl_mon_dev"))
        self.dev_hint_lbl.configure(text=self.tr("dev_hint"))
        self.sec_tune_lbl.configure(text=self.tr("sec_tune"))
        self.db_lbl.configure(text=self.tr("lbl_db"))
        self.match_lbl.configure(text=self.tr("lbl_match"))
        self.hold_lbl.configure(text=self.tr("lbl_hold"))
        self.look_lbl.configure(text=self.tr("lbl_look"))
        self.gain_lbl.configure(text=self.tr("lbl_gain"))
        self.sec_sys_lbl.configure(text=self.tr("sec_sys"))
        self.autostart_switch.configure(text=self.tr("sw_autostart"))
        self.close_tray_switch.configure(text=self.tr("sw_close_tray"))
        self.hotkeys_switch.configure(text=self.tr("sw_hotkeys"))
        self.quit_btn.configure(text=self.tr("btn_quit"))
        self._update_profile_label()

    # ---------------- 1-Click VB-Cable Auto-Setup ----------------

    def _update_vbcable_banner(self) -> None:
        if is_vbcable_installed(self.outputs):
            self.vbcable_frame.grid_forget()
        else:
            self.vbcable_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 6))

    def _start_vbcable_install(self) -> None:
        if self._installing_vbcable or self._calibrating:
            return
        if self.audio_filter.get_telemetry().running:
            self._toggle_running()

        pref_spk = self.mon_var.get()
        pref_mic = self.in_var.get()
        self._installing_vbcable = True
        self._vbcable_frac = 0.0
        self._vbcable_error = ""
        self._vbcable_done = False
        self.vbcable_btn.configure(state="disabled")
        self.start_btn.configure(state="disabled")

        def _worker():
            try:
                install_vbcable(
                    preferred_speaker=pref_spk,
                    preferred_mic=pref_mic,
                    on_progress=lambda f: setattr(self, "_vbcable_frac", f),
                )
            except Exception as exc:
                self._vbcable_error = str(exc)
            finally:
                self._vbcable_done = True

        threading.Thread(target=_worker, daemon=True).start()

    # ---------------- System Tray & Auto-Start ----------------

    def _build_tray_menu(self) -> pystray.Menu:
        return pystray.Menu(
            pystray.MenuItem(self.tr("tray_open"), lambda icon, item: self._tray_cmds.put_nowait("SHOW"), default=True),
            pystray.MenuItem(self.tr("tray_toggle"), lambda icon, item: self._tray_cmds.put_nowait("TOGGLE_RUN")),
            pystray.MenuItem(
                self.tr("tray_monitor"),
                lambda icon, item: self._tray_cmds.put_nowait("TOGGLE_MON"),
                checked=lambda item: bool(self.audio_filter.get_telemetry().monitor_active),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(self.tr("tray_quit"), lambda icon, item: self._tray_cmds.put_nowait("QUIT")),
        )

    def _start_tray_icon(self) -> None:
        try:
            self._tray_icon = pystray.Icon(
                "VoiceLock",
                create_tray_icon_image(active=False),
                f"VoiceLock v{APP_VERSION}",
                menu=self._build_tray_menu(),
            )
            self._tray_icon.run_detached()
        except Exception:
            self._tray_icon = None

    def _refresh_tray_menu(self) -> None:
        if self._tray_icon is not None:
            try:
                self._tray_icon.menu = self._build_tray_menu()
                self._tray_icon.update_menu()
            except Exception:
                pass

    def hide_to_tray(self) -> None:
        if self._tray_icon is not None:
            self.withdraw()
        else:
            self.iconify()

    def show_from_tray(self) -> None:
        self.deiconify()
        self.lift()
        self.focus_force()
        self.after(60, self._apply_window_icon)

    def _auto_start_on_launch(self, minimize_to_tray: bool = False, attempt: int = 0) -> None:
        """
        Automatically start the live voice filter on Windows boot (and normal launch when calibrated).
        Retries up to 15 times (30s) at boot in case Windows Audio / VB-Cable drivers are still warming up.
        """
        if minimize_to_tray:
            self.hide_to_tray()

        if self._calibrating or self._installing_vbcable or self.audio_filter.get_telemetry().running:
            return

        if not self.speaker_engine.is_ready:
            if attempt < 15:
                self.after(2000, lambda: self._auto_start_on_launch(minimize_to_tray=minimize_to_tray, attempt=attempt + 1))
            return

        if not self.speaker_engine.has_profile:
            return

        # Re-scan audio endpoints if saved input/output device hasn't finished registering at Windows boot
        saved_in = self.config_data.get("input_device_name", "")
        saved_out = self.config_data.get("output_device_name", "")
        in_names = [d.name for d in self.inputs]
        out_names = [d.name for d in self.outputs]
        if (saved_in and saved_in not in in_names) or (saved_out and saved_out not in out_names):
            try:
                import sounddevice as sd
                sd._terminate()
                sd._initialize()
            except Exception:
                pass
            self._populate_devices()
            self._apply_saved_config()
            self._update_vbcable_banner()
            in_names = [d.name for d in self.inputs]
            out_names = [d.name for d in self.outputs]
            if attempt < 10 and ((saved_in and saved_in not in in_names) or (saved_out and saved_out not in out_names)):
                self.after(2000, lambda: self._auto_start_on_launch(minimize_to_tray=minimize_to_tray, attempt=attempt + 1))
                return

        in_idx, out_idx, mon_idx = self._get_selected_device_indices()
        if in_idx < 0 or out_idx < 0:
            if attempt < 15:
                self.after(2000, lambda: self._auto_start_on_launch(minimize_to_tray=minimize_to_tray, attempt=attempt + 1))
            return

        self._on_slider_change(save=False)
        try:
            self.audio_filter.set_monitor(False, mon_idx)
            self.monitor_switch.deselect()
            self._update_monitor_warning_banner()
            self.audio_filter.start(in_idx, out_idx, mon_idx)
            self.start_btn.configure(text=self.tr("btn_stop"), fg_color="#dc2626", hover_color="#b91c1c")
            self.in_menu.configure(state="disabled")
            self.out_menu.configure(state="disabled")
        except Exception:
            if attempt < 15:
                self.after(2000, lambda: self._auto_start_on_launch(minimize_to_tray=minimize_to_tray, attempt=attempt + 1))

    def _on_autostart_change(self) -> None:
        want = bool(self.autostart_switch.get())
        if not set_autostart_enabled(want):
            if want:
                self.autostart_switch.deselect()
            else:
                self.autostart_switch.select()

    def _on_close_tray_change(self) -> None:
        self.close_to_tray = bool(self.close_tray_switch.get())
        self._save_config()

    def _on_hotkeys_change(self) -> None:
        self.hotkeys_enabled = bool(self.hotkeys_switch.get())
        self._hotkeys.set_enabled(self.hotkeys_enabled)
        self._save_config()

    def _play_headphone_cue(self, rising: bool) -> None:
        """Play a private, ultra-soft 60 ms confirmation chime in physical headphones ONLY (never Discord cable)."""
        mon_name = self.mon_var.get()
        if not mon_name or "cable" in mon_name.lower() or "voicemeeter" in mon_name.lower():
            return
        _, _, mon_idx = self._get_selected_device_indices()
        if mon_idx < 0:
            return

        def _beep_worker():
            try:
                sr = 48000
                n1 = int(sr * 0.032)
                f1, f2 = (520.0, 780.0) if rising else (700.0, 440.0)
                t = np.arange(n1, dtype=np.float32) / sr
                env = np.sin(np.pi * np.arange(n1, dtype=np.float32) / n1)
                tone = np.concatenate((0.055 * env * np.sin(2 * np.pi * f1 * t), 0.055 * env * np.sin(2 * np.pi * f2 * t)))
                stereo = np.column_stack((tone, tone)).astype(np.float32)
                with sd.OutputStream(device=mon_idx, channels=2, samplerate=sr, dtype="float32") as st:
                    st.write(stereo)
            except Exception:
                pass

        threading.Thread(target=_beep_worker, daemon=True).start()

    def _recover_stalled_stream(self) -> None:
        """Automatically recover audio pipeline after Windows Sleep/Wake or 3.5 mm jack unplug/replug."""
        was_mon = bool(self.monitor_switch.get())
        self.audio_filter.stop()
        self.start_btn.configure(text=self.tr("btn_start"), fg_color="#16a34a", hover_color="#15803d")
        self.in_menu.configure(state="normal")
        self.out_menu.configure(state="normal")
        self.status_banner.configure(text=self.tr("status_reconnecting"), fg_color="#1e3a8a", text_color="#bfdbfe")
        try:
            sd._terminate()
            sd._initialize()
        except Exception:
            pass
        self._populate_devices()
        self._apply_saved_config()
        self._update_vbcable_banner()
        if was_mon:
            self.monitor_switch.select()
        self.after(400, lambda: self._auto_start_on_launch(minimize_to_tray=False, attempt=0))

    def _on_window_close_btn(self) -> None:
        if self.close_to_tray and self._tray_icon is not None:
            self._save_config()
            self.hide_to_tray()
        else:
            self.quit_completely()

    def quit_completely(self) -> None:
        self._calib_cancel.set()
        self._hotkeys.stop()
        self.audio_filter.stop()
        self._save_config()
        if self._tray_icon is not None:
            try:
                self._tray_icon.stop()
            except Exception:
                pass
            self._tray_icon = None
        self.destroy()

    # ---------------- Support Dialog ----------------

    def _open_support_dialog(self) -> None:
        dlg = ctk.CTkToplevel(self)
        dlg.title(self.tr("support_title"))
        dlg.geometry("440x225")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()

        ctk.CTkLabel(
            dlg,
            text=f"❤️ {self.tr('support_title')}",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(pady=(18, 8))

        ctk.CTkLabel(
            dlg,
            text=self.tr("support_body"),
            wraplength=390,
            justify="center",
            text_color="#d1d5db",
        ).pack(padx=20, pady=(0, 18))

        btn_row = ctk.CTkFrame(dlg, fg_color="transparent")
        btn_row.pack(fill="x", padx=20)
        btn_row.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_row,
            text=self.tr("support_open_btn"),
            fg_color="#be185d",
            hover_color="#9d174d",
            height=38,
            font=ctk.CTkFont(weight="bold"),
            command=lambda: (webbrowser.open(SUPPORT_URL), dlg.destroy()),
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text=self.tr("support_close_btn"),
            fg_color="#374151",
            hover_color="#4b5563",
            height=38,
            command=dlg.destroy,
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

    # ---------------- Model Tiers & Downloads ----------------

    def _on_tier_change(self, label: str) -> None:
        if self._calibrating or self._downloading_model:
            self.tier_switch.set(MODEL_TIERS[self.model_tier]["label"])
            return
        new_tier = "pro" if "Pro" in label else "plus"
        if new_tier == self.model_tier:
            return
        if self.audio_filter.get_telemetry().running:
            self._toggle_running()

        self.model_tier = new_tier
        self._save_config()
        ready = self.speaker_engine.switch_tier(
            new_tier,
            get_model_path(new_tier),
            get_profile_path(new_tier),
        )
        self._update_profile_label()
        if not ready:
            self._start_model_download(need_speaker=True, need_denoiser=False)

    def _on_denoise_change(self) -> None:
        enabled = bool(self.denoise_switch.get())
        self.audio_filter.denoise_enabled = enabled
        self._save_config()
        if enabled and not self.denoiser.is_ready and not self._downloading_model:
            self._start_model_download(need_speaker=False, need_denoiser=True)

    def _on_quiet_boost_change(self) -> None:
        self.audio_filter.quiet_boost_enabled = bool(self.quiet_boost_switch.get())
        self._save_config()

    def _start_model_download(self, need_speaker: bool = True, need_denoiser: bool = False) -> None:
        self._downloading_model = True
        self._download_frac = 0.0
        self._download_error = ""
        self._download_done = False
        tier = self.model_tier
        spk_path = get_model_path(tier)
        dn_path = get_denoiser_path()

        if need_speaker:
            self._download_label = MODEL_TIERS[tier]["label"]
            self._download_size = MODEL_TIERS[tier]["size_label"]
        else:
            self._download_label = DENOISER_INFO["label"]
            self._download_size = DENOISER_INFO["size_label"]

        self.cal_new_btn.configure(state="disabled")
        self.cal_add_btn.configure(state="disabled")
        self.start_btn.configure(state="disabled")
        self.tier_switch.configure(state="disabled")

        def _dl():
            try:
                if need_speaker and not self.speaker_engine.is_ready:
                    self._download_label = MODEL_TIERS[tier]["label"]
                    self._download_size = MODEL_TIERS[tier]["size_label"]
                    ensure_model_downloaded(tier, spk_path, on_progress=lambda f: setattr(self, "_download_frac", f))
                    self.speaker_engine.initialize_model()
                if (need_denoiser or self.denoise_switch.get()) and not self.denoiser.is_ready:
                    self._download_label = DENOISER_INFO["label"]
                    self._download_size = DENOISER_INFO["size_label"]
                    self._download_frac = 0.0
                    ensure_denoiser_downloaded(dn_path, on_progress=lambda f: setattr(self, "_download_frac", f))
                    self.denoiser.initialize()
            except Exception as exc:
                self._download_error = str(exc)
            finally:
                self._download_done = True

        threading.Thread(target=_dl, daemon=True).start()

    # ---------------- Devices & Live Monitor ----------------

    def _populate_devices(self) -> None:
        self.inputs, self.outputs = list_audio_devices()
        in_names = [d.name for d in self.inputs]
        out_names = [d.name for d in self.outputs]

        if in_names:
            self.in_menu.configure(values=in_names)
            default_in = next(
                (n for n in in_names if "Realtek" in n and "Microphone" in n),
                next((n for n in in_names if "NVIDIA Broadcast" in n), in_names[0]),
            )
            if self.in_var.get() not in in_names:
                self.in_var.set(default_in)

        if out_names:
            self.out_menu.configure(values=out_names)
            default_out = next(
                (n for n in out_names if "CABLE Input" in n),
                next((n for n in out_names if "Voicemeeter Input" in n), out_names[0]),
            )
            self.out_var.set(default_out)

            # Monitor dropdown strictly excludes virtual cables so it never loops into Discord!
            real_hp = [
                n for n in out_names
                if ("cable" not in n.lower() and "voicemeeter" not in n.lower() and "steam" not in n.lower() and "broadcast" not in n.lower())
            ]
            mon_choices = real_hp if real_hp else out_names
            self.mon_menu.configure(values=mon_choices)
            default_mon = next(
                (n for n in mon_choices if "Realtek" in n or "Headphones" in n or "Speakers" in n),
                mon_choices[0],
            )
            if self.mon_var.get() not in mon_choices:
                self.mon_var.set(default_mon)

    def _apply_saved_config(self) -> None:
        cfg = self.config_data
        in_names = [d.name for d in self.inputs]
        out_names = [d.name for d in self.outputs]
        if cfg.get("input_device_name") in in_names:
            self.in_var.set(cfg["input_device_name"])
        if cfg.get("output_device_name") in out_names:
            self.out_var.set(cfg["output_device_name"])
        if cfg.get("monitor_device_name") in out_names and "cable" not in cfg.get("monitor_device_name", "").lower():
            self.mon_var.set(cfg["monitor_device_name"])

        if "denoise_enabled" in cfg:
            if cfg["denoise_enabled"]:
                self.denoise_switch.select()
            else:
                self.denoise_switch.deselect()
        self.audio_filter.denoise_enabled = bool(self.denoise_switch.get())

        if "quiet_boost_enabled" in cfg:
            if cfg["quiet_boost_enabled"]:
                self.quiet_boost_switch.select()
            else:
                self.quiet_boost_switch.deselect()
        self.audio_filter.quiet_boost_enabled = bool(self.quiet_boost_switch.get())

        if "db_threshold" in cfg:
            v = float(cfg["db_threshold"])
            self.db_slider.set(v)
            self.db_val_lbl.configure(text=f"{v:.0f} dB")
        if "match_threshold" in cfg:
            v = float(cfg["match_threshold"])
            self.match_slider.set(v)
            self.match_val_lbl.configure(text=f"{int(round(v * 100))} %")
        if "hold_ms" in cfg:
            v = float(cfg["hold_ms"])
            self.hold_slider.set(v)
            self.hold_val_lbl.configure(text=f"{int(round(v))} ms")
        if "lookahead_ms" in cfg:
            v = float(cfg["lookahead_ms"])
            self.lookahead_slider.set(v)
            self.lookahead_val_lbl.configure(text=f"{int(round(v))} ms")
        if "output_gain_db" in cfg:
            v = float(cfg["output_gain_db"])
            self.gain_slider.set(v)
            self.gain_val_lbl.configure(text=f"{v:+.1f} dB")

        self._on_slider_change(save=False)

    def _on_slider_change(self, save: bool = True) -> None:
        self.audio_filter.db_threshold = float(self.db_slider.get())
        self.audio_filter.match_threshold = float(self.match_slider.get())
        self.audio_filter.hold_ms = float(self.hold_slider.get())
        self.audio_filter.lookahead_ms = float(self.lookahead_slider.get())
        self.audio_filter.output_gain_db = float(self.gain_slider.get())
        if save:
            self._save_config()

    def _on_bypass_change(self) -> None:
        self.audio_filter.bypass = bool(self.bypass_switch.get())

    def _on_mute_change(self) -> None:
        self.audio_filter.force_mute = bool(self.mute_switch.get())

    def _update_monitor_warning_banner(self) -> None:
        if bool(self.monitor_switch.get()):
            self.monitor_warn_frame.grid(row=2, column=0, columnspan=3, sticky="ew", padx=12, pady=(0, 10))
        else:
            self.monitor_warn_frame.grid_forget()

    def _turn_off_monitor(self) -> None:
        self.monitor_switch.deselect()
        self._on_monitor_change()

    def _on_monitor_change(self) -> None:
        want = bool(self.monitor_switch.get())
        _, _, mon_idx = self._get_selected_device_indices()
        if want and not self.audio_filter.get_telemetry().running:
            self._toggle_running()
        self.audio_filter.set_monitor(want, mon_idx)
        self._update_monitor_warning_banner()

    def _on_monitor_device_change(self) -> None:
        self._save_config()
        if self.monitor_switch.get():
            _, _, mon_idx = self._get_selected_device_indices()
            self.audio_filter.set_monitor(True, mon_idx)

    def _get_selected_device_indices(self) -> tuple[int, int, int]:
        in_name = self.in_var.get()
        out_name = self.out_var.get()
        mon_name = self.mon_var.get()
        in_idx = next((d.index for d in self.inputs if d.name == in_name), -1)
        out_idx = next((d.index for d in self.outputs if d.name == out_name), -1)
        mon_idx = next((d.index for d in self.outputs if d.name == mon_name), -1)
        return in_idx, out_idx, mon_idx

    def _toggle_running(self) -> None:
        if self._calibrating or self._downloading_model or self._installing_vbcable:
            return
        if self.audio_filter.get_telemetry().running:
            self.audio_filter.stop()
            self.monitor_switch.deselect()
            self._update_monitor_warning_banner()
            self.start_btn.configure(text=self.tr("btn_start"), fg_color="#16a34a", hover_color="#15803d")
            self.in_menu.configure(state="normal")
            self.out_menu.configure(state="normal")
            return

        in_idx, out_idx, mon_idx = self._get_selected_device_indices()
        if in_idx < 0 or out_idx < 0:
            messagebox.showerror(self.tr("err_title"), self.tr("err_devices"))
            return

        self._on_slider_change(save=True)
        try:
            self.audio_filter.set_monitor(bool(self.monitor_switch.get()), mon_idx)
            self.audio_filter.start(in_idx, out_idx, mon_idx)
            self._update_monitor_warning_banner()
            self.start_btn.configure(text=self.tr("btn_stop"), fg_color="#dc2626", hover_color="#b91c1c")
            self.in_menu.configure(state="disabled")
            self.out_menu.configure(state="disabled")
        except Exception as exc:
            messagebox.showerror(self.tr("err_title"), self.tr("err_stream", err=str(exc)))

    # ---------------- Calibration ----------------

    def _start_calibration(self, duration: float = 10.0, append: bool = False) -> None:
        if self._calibrating or self._installing_vbcable:
            return
        if not self.speaker_engine.is_ready:
            messagebox.showinfo(self.tr("err_title"), self.tr("err_model_not_ready"))
            return
        in_idx, _, _ = self._get_selected_device_indices()
        if in_idx < 0:
            messagebox.showerror(self.tr("err_title"), self.tr("err_no_mic"))
            return

        was_running = self.audio_filter.get_telemetry().running
        if was_running:
            self.audio_filter.stop()
            self.start_btn.configure(text=self.tr("btn_start"), fg_color="#16a34a", hover_color="#15803d")

        self._calibrating = True
        self._calib_cancel.clear()
        self._cal_progress_frac = 0.0
        self._cal_rem_sec = duration
        self._cal_db = -80.0
        self._cal_phase = "RECORDING"
        self._cal_result = None
        use_dn = bool(self.denoise_switch.get() and self.denoiser.is_ready)

        self.cal_new_btn.configure(state="disabled")
        self.cal_add_btn.configure(state="disabled")
        self.cal_clear_btn.configure(state="disabled")
        self.start_btn.configure(state="disabled")
        self.cal_progress.set(0.0)

        def _worker():
            try:
                def _prog(frac: float, rem: float, db: float):
                    self._cal_progress_frac = frac
                    self._cal_rem_sec = rem
                    self._cal_db = db

                wav_16k = record_calibration_audio(
                    in_idx,
                    duration_sec=duration,
                    denoiser=self.denoiser,
                    use_denoiser=use_dn,
                    on_progress=_prog,
                    cancel_event=self._calib_cancel,
                )
                if wav_16k.size == 0:
                    self._cal_result = (0, -80.0, was_running, self.tr("cal_cancelled"))
                    self._cal_phase = "DONE"
                    return

                self._cal_phase = "PROCESSING"
                n_added, avg_db = self.speaker_engine.enroll_from_audio(wav_16k, append=append)
                self._cal_result = (n_added, avg_db, was_running, "")
                self._cal_phase = "DONE"
            except Exception as exc:
                self._cal_result = (0, -80.0, was_running, str(exc))
                self._cal_phase = "DONE"

        threading.Thread(target=_worker, daemon=True).start()

    def _finish_calibration(self, n_added: int, avg_db: float, restart: bool, err: str) -> None:
        self._calibrating = False
        self.cal_new_btn.configure(state="normal")
        self.cal_add_btn.configure(state="normal")
        self.cal_clear_btn.configure(state="normal")
        self.start_btn.configure(state="normal")
        self.cal_progress.set(1.0 if n_added > 0 else 0.0)
        self._update_profile_label()

        if err:
            messagebox.showerror(self.tr("cal_err_title"), err)
        elif n_added == 0:
            messagebox.showwarning(self.tr("cal_quiet_title"), self.tr("cal_quiet_msg"))
        else:
            suggested_db = max(-54.0, min(-20.0, avg_db - 16.0))
            self.db_slider.set(suggested_db)
            self.db_val_lbl.configure(text=f"{suggested_db:.0f} dB")
            self._on_slider_change(save=True)
            messagebox.showinfo(
                self.tr("cal_ok_title"),
                self.tr("cal_ok_msg", n=self.speaker_engine.sample_count, db=avg_db, gate=suggested_db),
            )

        if restart:
            self._toggle_running()

    def _clear_profile(self) -> None:
        self.speaker_engine.clear_profile()
        self.cal_progress.set(0.0)
        self._update_profile_label()

    def _update_profile_label(self) -> None:
        if self.speaker_engine.has_profile:
            self.profile_badge.configure(
                text=self.tr("profile_loaded", n=self.speaker_engine.sample_count),
                fg_color="#14532d",
                text_color="#86efac",
            )
        else:
            self.profile_badge.configure(
                text=self.tr("profile_missing"),
                fg_color="#78350f",
                text_color="#fde68a",
            )

    # ---------------- Main-Thread Telemetry & Tray Event Loop ----------------

    def _poll_telemetry(self) -> None:
        if self._show_event is not None:
            try:
                if ctypes.windll.kernel32.WaitForSingleObject(self._show_event, 0) == _WAIT_OBJECT_0:
                    self.show_from_tray()
            except Exception:
                pass

        while True:
            try:
                cmd = self._tray_cmds.get_nowait()
            except queue.Empty:
                break
            if cmd == "SHOW":
                self.show_from_tray()
            elif cmd == "TOGGLE_RUN":
                self._toggle_running()
            elif cmd == "TOGGLE_MON":
                if self.monitor_switch.get():
                    self.monitor_switch.deselect()
                else:
                    self.monitor_switch.select()
                self._on_monitor_change()
            elif cmd == "HOTKEY_BYPASS":
                if self.bypass_switch.get():
                    self.bypass_switch.deselect()
                else:
                    self.bypass_switch.select()
                self._on_bypass_change()
                self._play_headphone_cue(rising=bool(self.bypass_switch.get()))
            elif cmd == "HOTKEY_MUTE":
                if self.mute_switch.get():
                    self.mute_switch.deselect()
                else:
                    self.mute_switch.select()
                self._on_mute_change()
                self._play_headphone_cue(rising=not bool(self.mute_switch.get()))
            elif cmd == "QUIT":
                self.quit_completely()
                return

        if self._installing_vbcable:
            pct = int(round(self._vbcable_frac * 100))
            self.status_banner.configure(
                text=self.tr("vbcable_installing", pct=pct),
                fg_color="#1d4ed8",
                text_color="#ffffff",
            )
            if self._vbcable_done:
                self._installing_vbcable = False
                self.vbcable_btn.configure(state="normal")
                self.start_btn.configure(state="normal")
                self._populate_devices()
                self._update_vbcable_banner()
                self._save_config()
                if self._vbcable_error:
                    messagebox.showerror(self.tr("err_title"), self._vbcable_error)
                elif is_vbcable_installed(self.outputs):
                    messagebox.showinfo(self.tr("vbcable_ok_title"), self.tr("vbcable_ok_msg"))
        elif self._downloading_model:
            pct = int(round(self._download_frac * 100))
            self.cal_progress.set(self._download_frac)
            self.status_banner.configure(
                text=self.tr("status_downloading", model=self._download_label, size=self._download_size, pct=pct),
                fg_color="#1d4ed8",
                text_color="#ffffff",
            )
            if self._download_done:
                self._downloading_model = False
                self.cal_new_btn.configure(state="normal")
                self.cal_add_btn.configure(state="normal")
                self.start_btn.configure(state="normal")
                self.tier_switch.configure(state="normal")
                self.cal_progress.set(0.0)
                self._update_profile_label()
                if self._download_error:
                    messagebox.showerror(self.tr("err_title"), self._download_error)
        elif self._calibrating:
            if self._cal_phase == "RECORDING":
                self.cal_progress.set(self._cal_progress_frac)
                self.status_banner.configure(
                    text=self.tr("status_recording", rem=self._cal_rem_sec, db=self._cal_db),
                    fg_color="#7f1d1d",
                    text_color="#ffffff",
                )
                self.db_bar.set(max(0.0, min(1.0, (self._cal_db + 60.0) / 60.0)))
                self.db_readout.configure(text=f"{self._cal_db:.1f} dB")
            elif self._cal_phase == "PROCESSING":
                self.cal_progress.set(1.0)
                self.status_banner.configure(
                    text=self.tr("status_processing"),
                    fg_color="#1d4ed8",
                    text_color="#ffffff",
                )
            elif self._cal_phase == "DONE" and self._cal_result is not None:
                res = self._cal_result
                self._cal_result = None
                self._cal_phase = ""
                self._finish_calibration(*res)
        else:
            t = self.audio_filter.get_telemetry()
            if t.running and t.stream_stalled and (time.perf_counter() - self._last_recovery_t) > 3.5:
                self._last_recovery_t = time.perf_counter()
                self._recover_stalled_stream()
                self.after(35, self._poll_telemetry)
                return

            if self._tray_icon is not None and t.running != self._tray_last_running_state:
                self._tray_last_running_state = t.running
                try:
                    self._tray_icon.icon = create_tray_icon_image(active=t.running)
                except Exception:
                    pass

            db_norm = max(0.0, min(1.0, (t.db + 60.0) / 60.0))
            self.db_bar.set(db_norm)
            self.db_readout.configure(text=f"{t.db:.1f} dB")
            self.db_bar.configure(progress_color="#3b82f6" if t.db >= self.audio_filter.db_threshold else "#4b5563")

            sim_pct = int(round(t.similarity * 100))
            self.match_bar.set(t.similarity)
            self.match_readout.configure(text=f"{sim_pct} %")
            self.match_bar.configure(
                progress_color="#22c55e" if t.similarity >= self.audio_filter.match_threshold else "#ef4444"
            )

            if t.running:
                dn_txt = f"{self.tr('on')} (Eco)" if (t.denoise_active and t.eco_sleep) else (self.tr("on") if t.denoise_active else self.tr("off"))
                self.latency_label.configure(
                    text=self.tr("latency_live", ms=t.inference_ms, buf=int(self.audio_filter.lookahead_ms), dn=dn_txt)
                )
            else:
                self.latency_label.configure(text=self.tr("latency_idle"))

            state_styles = {
                "STOPPED": (self.tr("status_stopped"), "#2b2d31", "#d0d3d8"),
                "SILENCE": (self.tr("status_silence"), "#1f2937", "#9ca3af"),
                "USER": (self.tr("status_user"), "#14532d", "#86efac"),
                "FOREIGN": (self.tr("status_foreign"), "#7f1d1d", "#fca5a5"),
                "BYPASS": (self.tr("status_bypass"), "#713f12", "#fde047"),
                "MUTED": (self.tr("status_muted"), "#450a0a", "#f87171"),
                "NO_PROFILE": (self.tr("status_noprofile"), "#7c2d12", "#fdba74"),
            }
            text, bg, fg = state_styles.get(t.state, state_styles["STOPPED"])
            self.status_banner.configure(text=text, fg_color=bg, text_color=fg)

        self.after(35, self._poll_telemetry)


if __name__ == "__main__":
    _mutex, _show_evt = acquire_single_instance_lock()
    if _mutex is None:
        sys.exit(0)
    try:
        minimized = "--minimized" in sys.argv
        app = VoiceLockApp(start_minimized=minimized, show_event=_show_evt)
        app.mainloop()
    finally:
        if _show_evt:
            ctypes.windll.kernel32.CloseHandle(_show_evt)
        if _mutex:
            ctypes.windll.kernel32.CloseHandle(_mutex)
