"""
VoiceLock - Local AI Voice Filter for Discord & Streaming (EN / SK)
Only lets YOUR voice through; automatically mutes other people & background voices.
"""
from __future__ import annotations

import json
import sys
import threading
import webbrowser
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from audio_processor import (
    AudioDeviceInfo,
    RealTimeVoiceFilter,
    list_audio_devices,
    record_calibration_audio,
)
from speaker_engine import MODEL_TIERS, SpeakerEngine, ensure_model_downloaded


# =============================================================================
# CHANGE THIS URL TO YOUR OWN KO-FI / PAYPAL.ME / BUY ME A COFFEE LINK (€0.99)
# =============================================================================
SUPPORT_URL = "https://paypal.me/voicelock/0.99EUR"
GITHUB_URL = "https://github.com/firefoxxx-cyber/VoiceLock"
APP_VERSION = "1.1.0"


def get_app_dir() -> Path:
    """Return folder where VoiceLock.exe or app.py lives (writable for profile & config)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def get_model_path(tier: str = "plus") -> Path:
    """Locate ONNX model for the given tier ('plus' = ResNet34, 'pro' = ResNet293)."""
    filename = MODEL_TIERS[tier]["filename"]
    app_dir = get_app_dir()
    local = app_dir / "models" / filename
    if local.exists():
        return local
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bundled = Path(meipass) / "models" / filename
        if bundled.exists():
            return bundled
    return local


def get_profile_path(tier: str = "plus") -> Path:
    """Each model tier has its own voice profile so ResNet34 & ResNet293 vectors never mix."""
    return get_app_dir() / MODEL_TIERS[tier]["profile_name"]


APP_DIR = get_app_dir()
CONFIG_PATH = APP_DIR / "config.json"


TRANSLATIONS = {
    "en": {
        "window_title": f"VoiceLock v{APP_VERSION} — AI Personal Voice Filter",
        "header_title": "🎙️ VoiceLock — AI Personal Voice Filter",
        "support_btn": "❤️ Support €0.99",
        "profile_loaded": "✅ Voice Profile ({n} samples)",
        "profile_missing": "⚠️ No Voice Recorded Yet",
        "mic_level": "Microphone Level (dB):",
        "ai_match": "Voice Match (AI):",
        "latency_idle": "AI latency: -- ms",
        "latency_live": "AI latency: {ms:.1f} ms | Buffer: {buf} ms",
        "btn_start": "▶ Start Filter",
        "btn_stop": "⏹ Stop Filter",
        "sw_bypass": "Bypass (No Filter)",
        "sw_mute": "Mute All",
        "sec_cal": "1. Voice Calibration (Read Alphabet / Short Text)",
        "cal_text": (
            "Read aloud in your normal Discord voice:\n"
            "\"A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y, Z.\n"
            "Hello, this is my voice. Only I should be heard clearly in game and on Discord.\""
        ),
        "btn_cal_new": "🎙️ Record My Voice (10 s)",
        "btn_cal_add": "➕ Add Extra Sample (6 s)",
        "btn_cal_clear": "🗑️ Delete Profile",
        "sec_dev": "2. Audio Devices (Microphone → Virtual Cable for Discord)",
        "lbl_in": "Input (Microphone):",
        "lbl_out": "Output (To Discord):",
        "btn_test_hp": "🎧 Test in Headphones",
        "dev_hint": (
            "💡 Discord setup: Install free VB-Audio Virtual Cable, keep Output on \"CABLE Input\", "
            "and in Discord go to Settings → Voice & Video → Input Device → \"CABLE Output\".\n"
            "For a quick test right now, click \"Test in Headphones\" and speak vs. another voice!"
        ),
        "sec_tune": "3. Fine-Tuning (dB Proximity Gate + AI Strictness)",
        "lbl_db": "Volume Gate (dB):",
        "lbl_match": "AI Match Strictness:",
        "lbl_hold": "Word Hold Time:",
        "lbl_look": "Lookahead Buffer:",
        "lbl_gain": "Output Gain:",
        "status_stopped": "⏹️ STOPPED — Click \"Start Filter\"",
        "status_silence": "⚪ SILENCE (Below dB Gate) — Muted",
        "status_user": "🟢 YOUR VOICE — LIVE",
        "status_foreign": "🔴 OTHER VOICE — AUTO-MUTED!",
        "status_bypass": "🟡 BYPASS — Passing All Audio",
        "status_muted": "🔇 MUTED (Manual Mute)",
        "status_noprofile": "🟠 NO VOICE PROFILE — dB Gate Only (Record Your Voice!)",
        "status_recording": "🔴 RECORDING YOUR VOICE... {rem:.1f} s left ({db:.0f} dB)",
        "status_processing": "⚙️ Computing your AI voiceprint...",
        "status_downloading": "⬇️ Downloading {model} ({size})... {pct} %",
        "lbl_model_tier": "AI Model:",
        "tier_hint": "Plus (ResNet34) = ultra-fast ~15 ms | Pro (ResNet293) = max accuracy (auto-downloads ~110 MB on first use)",
        "err_title": "Error",
        "err_devices": "Please select a valid microphone and output device.",
        "err_stream": "Could not start audio stream:\n{err}",
        "err_no_mic": "Please select an input microphone first.",
        "err_model_not_ready": "AI model is still downloading. Please wait a few seconds.",
        "cal_cancelled": "Recording cancelled.",
        "cal_err_title": "Calibration Error",
        "cal_quiet_title": "Recording Too Quiet",
        "cal_quiet_msg": "Not enough voice detected. Speak closer to your microphone and try again.",
        "cal_ok_title": "Voice Profile Saved!",
        "cal_ok_msg": (
            "Your voice profile has been saved ({n} samples).\n"
            "Your average loudness: {db:.1f} dB\n"
            "Auto-tuned dB Gate: {gate:.0f} dB\n\n"
            "Now click \"Start Filter\"!"
        ),
        "support_title": "Support VoiceLock (€0.99)",
        "support_body": (
            "VoiceLock is 100% free & open-source — running locally on your PC with zero subscriptions.\n\n"
            "If VoiceLock helps keep your Discord voice chat clean, you can support the project with €0.99!"
        ),
        "support_open_btn": "☕ Open Support Page (€0.99)",
        "support_close_btn": "Maybe Later",
    },
    "sk": {
        "window_title": f"VoiceLock v{APP_VERSION} — AI Filter len pre tvoj hlas",
        "header_title": "🎙️ VoiceLock — AI Filter len pre tvoj hlas",
        "support_btn": "❤️ Podporiť 0,99 €",
        "profile_loaded": "✅ Profil uložený ({n} vzoriek)",
        "profile_missing": "⚠️ Hlas ešte nie je nahraný",
        "mic_level": "Hlasitosť mikrofónu (dB):",
        "ai_match": "Zhoda s tvojím hlasom (AI):",
        "latency_idle": "AI odozva: -- ms",
        "latency_live": "AI odozva: {ms:.1f} ms | Buffer: {buf} ms",
        "btn_start": "▶ Spustiť filter",
        "btn_stop": "⏹ Zastaviť filter",
        "sw_bypass": "Bypass (bez filtra)",
        "sw_mute": "Stlmiť všetko (Mute)",
        "sec_cal": "1. Kalibrácia tvojho hlasu (Abeceda / krátky text)",
        "cal_text": (
            "Prečítaj nahlas normálnym hlasom (ako na Discorde):\n"
            "„A, B, C, D, E, F, G, H, CH, I, J, K, L, M, N, O, P, R, S, T, U, V, Z.\n"
            "Ahoj, toto je môj hlas. Chcem, aby ma bolo čisto počuť v hre aj na Discorde.“"
        ),
        "btn_cal_new": "🎙️ Nahrať môj hlas (10 s)",
        "btn_cal_add": "➕ Pridať ďalšiu vzorku (6 s)",
        "btn_cal_clear": "🗑️ Zmazať profil",
        "sec_dev": "2. Audio zariadenia (Mikrofón → Virtuálny kábel pre Discord)",
        "lbl_in": "Vstup (Mikrofón):",
        "lbl_out": "Výstup (Do Discordu):",
        "btn_test_hp": "🎧 Test v slúchadlách",
        "dev_hint": (
            "💡 Pre Discord: Nainštaluj bezplatný VB-Audio Virtual Cable, Výstup nechaj na „CABLE Input“ "
            "a v Discorde vyber Nastavenia → Voice & Video → Input Device → „CABLE Output“.\n"
            "Na rýchly test klikni na „Test v slúchadlách“ a vyskúšaj svoj hlas vs. cudzí hlas!"
        ),
        "sec_tune": "3. Jemné doladenie (dB prah + AI prísnosť)",
        "lbl_db": "Prah hlasitosti (dB Gate):",
        "lbl_match": "Prísnosť rozpoznania hlasu:",
        "lbl_hold": "Podržanie po slove (Hold):",
        "lbl_look": "Ochranný buffer (Lookahead):",
        "lbl_gain": "Zosilnenie výstupu (Gain):",
        "status_stopped": "⏹️ VYPNUTÉ — Klikni na „Spustiť filter“",
        "status_silence": "⚪ TICHO (pod prahom dB) — Stlmené",
        "status_user": "🟢 TVOJ HLAS — PUSTENÉ",
        "status_foreign": "🔴 CUDZÍ HLAS — AUTOMATICKY STLMENÉ!",
        "status_bypass": "🟡 BYPASS — Pustená všetka reč bez filtra",
        "status_muted": "🔇 STLMENÉ (Manual Mute)",
        "status_noprofile": "🟠 BEZ PROFILU — Funguje len dB Gate (nahraj hlas!)",
        "status_recording": "🔴 NAHRÁVAM TVOJ HLAS... zostáva {rem:.1f} s ({db:.0f} dB)",
        "status_processing": "⚙️ Vypočítavam tvoj hlasový odtlačok (AI)...",
        "status_downloading": "⬇️ Sťahujem {model} ({size})... {pct} %",
        "lbl_model_tier": "AI Model:",
        "tier_hint": "Plus (ResNet34) = ultra rýchly ~15 ms | Pro (ResNet293) = max. presnosť (stiahne ~110 MB pri prvom použití)",
        "err_title": "Chyba",
        "err_devices": "Vyber platný mikrofón aj výstupné zariadenie.",
        "err_stream": "Nepodarilo sa spustiť audio stream:\n{err}",
        "err_no_mic": "Najprv vyber vstupný mikrofón.",
        "err_model_not_ready": "AI model sa ešte sťahuje. Počkaj pár sekúnd.",
        "cal_cancelled": "Nahrávanie zrušené.",
        "cal_err_title": "Chyba kalibrácie",
        "cal_quiet_title": "Príliš tiché nahrávanie",
        "cal_quiet_msg": "Nepodarilo sa zachytiť dostatok hlasu. Hovor bližšie pri mikrofóne a skús znova.",
        "cal_ok_title": "Hlas uložený!",
        "cal_ok_msg": (
            "Tvoj hlasový profil bol uložený ({n} vzoriek).\n"
            "Tvoja priemerná hlasitosť: {db:.1f} dB\n"
            "Automaticky nastavený dB Gate: {gate:.0f} dB\n\n"
            "Teraz klikni na „Spustiť filter“!"
        ),
        "support_title": "Podporiť VoiceLock (0,99 €)",
        "support_body": (
            "VoiceLock je 100 % zadarmo a open-source — beží lokálne na tvojom PC bez predplatného.\n\n"
            "Ak ti VoiceLock pomáha udržať čistý hlas na Discorde, môžeš vývoj podporiť sumou 0,99 €!"
        ),
        "support_open_btn": "☕ Otvoriť podporu (0,99 €)",
        "support_close_btn": "Možno neskôr",
    },
}


class VoiceLockApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.config_data = self._load_config()
        self.lang: str = self.config_data.get("language", "en")
        if self.lang not in TRANSLATIONS:
            self.lang = "en"
        self.model_tier: str = self.config_data.get("model_tier", "plus")
        if self.model_tier not in MODEL_TIERS:
            self.model_tier = "plus"

        self.geometry("820x830")
        self.minsize(740, 740)

        self.speaker_engine = SpeakerEngine(
            get_model_path(self.model_tier),
            get_profile_path(self.model_tier),
            tier=self.model_tier,
            num_threads=2,
        )
        self.audio_filter = RealTimeVoiceFilter(self.speaker_engine)
        self.inputs: list[AudioDeviceInfo] = []
        self.outputs: list[AudioDeviceInfo] = []

        self._calibrating = False
        self._calib_cancel = threading.Event()
        self._cal_progress_frac: float = 0.0
        self._cal_rem_sec: float = 0.0
        self._cal_db: float = -80.0
        self._cal_phase: str = ""  # "" | "RECORDING" | "PROCESSING" | "DONE"
        self._cal_result: tuple[int, float, bool, str] | None = None

        self._downloading_model = False
        self._download_frac: float = 0.0
        self._download_error: str = ""
        self._download_done: bool = False

        self._build_ui()
        self._populate_devices()
        self._apply_saved_config()
        self._apply_language()

        if not self.speaker_engine.is_ready:
            self._start_model_download()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(35, self._poll_telemetry)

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
            "input_device_name": self.in_var.get(),
            "output_device_name": self.out_var.get(),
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

        # Header row: Title | Language switcher | Support €0.99 button | Profile badge
        header = ctk.CTkFrame(container, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        header.grid_columnconfigure(0, weight=1)

        self.title_lbl = ctk.CTkLabel(
            header,
            text="",
            font=ctk.CTkFont(size=20, weight="bold"),
            anchor="w",
        )
        self.title_lbl.grid(row=0, column=0, sticky="w")

        right_hdr = ctk.CTkFrame(header, fg_color="transparent")
        right_hdr.grid(row=0, column=1, sticky="e")

        self.lang_switch = ctk.CTkSegmentedButton(
            right_hdr,
            values=["EN", "SK"],
            width=82,
            height=30,
            command=self._on_language_change,
        )
        self.lang_switch.set(self.lang.upper())
        self.lang_switch.grid(row=0, column=0, padx=(0, 8))

        self.support_btn = ctk.CTkButton(
            right_hdr,
            text="",
            width=132,
            height=30,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#be185d",
            hover_color="#9d174d",
            command=self._open_support_dialog,
        )
        self.support_btn.grid(row=0, column=1, padx=(0, 8))

        self.profile_badge = ctk.CTkLabel(
            right_hdr,
            text="",
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=8,
            padx=10,
            pady=4,
        )
        self.profile_badge.grid(row=0, column=2)

        # Live Status Card
        status_card = ctk.CTkFrame(container, corner_radius=12)
        status_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        status_card.grid_columnconfigure(0, weight=1)

        self.status_banner = ctk.CTkLabel(
            status_card,
            text="",
            font=ctk.CTkFont(size=18, weight="bold"),
            fg_color="#2b2d31",
            text_color="#d0d3d8",
            corner_radius=10,
            height=48,
        )
        self.status_banner.grid(row=0, column=0, columnspan=2, sticky="ew", padx=14, pady=(14, 10))

        self.mic_level_lbl = ctk.CTkLabel(status_card, text="", anchor="w")
        self.mic_level_lbl.grid(row=1, column=0, sticky="w", padx=14)
        self.db_readout = ctk.CTkLabel(status_card, text="-80.0 dB", font=ctk.CTkFont(weight="bold"))
        self.db_readout.grid(row=1, column=1, sticky="e", padx=14)

        self.db_bar = ctk.CTkProgressBar(status_card, height=14, corner_radius=7)
        self.db_bar.set(0.0)
        self.db_bar.grid(row=2, column=0, columnspan=2, sticky="ew", padx=14, pady=(2, 10))

        self.ai_match_lbl = ctk.CTkLabel(status_card, text="", anchor="w")
        self.ai_match_lbl.grid(row=3, column=0, sticky="w", padx=14)
        self.match_readout = ctk.CTkLabel(status_card, text="0 %", font=ctk.CTkFont(weight="bold"))
        self.match_readout.grid(row=3, column=1, sticky="e", padx=14)

        self.match_bar = ctk.CTkProgressBar(status_card, height=14, corner_radius=7, progress_color="#22c55e")
        self.match_bar.set(0.0)
        self.match_bar.grid(row=4, column=0, columnspan=2, sticky="ew", padx=14, pady=(2, 8))

        self.latency_label = ctk.CTkLabel(
            status_card,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="#9ca3af",
            anchor="e",
        )
        self.latency_label.grid(row=5, column=0, columnspan=2, sticky="e", padx=14, pady=(0, 10))

        # Main Controls Row
        ctrl_row = ctk.CTkFrame(container, fg_color="transparent")
        ctrl_row.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        ctrl_row.grid_columnconfigure((0, 1, 2), weight=1)

        self.start_btn = ctk.CTkButton(
            ctrl_row,
            text="",
            height=42,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color="#16a34a",
            hover_color="#15803d",
            command=self._toggle_running,
        )
        self.start_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.bypass_switch = ctk.CTkSwitch(ctrl_row, text="", command=self._on_bypass_change)
        self.bypass_switch.grid(row=0, column=1, padx=8)

        self.mute_switch = ctk.CTkSwitch(
            ctrl_row,
            text="",
            progress_color="#dc2626",
            command=self._on_mute_change,
        )
        self.mute_switch.grid(row=0, column=2, padx=(6, 0))

        # AI Model Tier Selector (Plus = ResNet34 | Pro = ResNet293)
        tier_card = ctk.CTkFrame(container, corner_radius=12)
        tier_card.grid(row=3, column=0, sticky="ew", pady=(0, 12))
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

        # Calibration Card
        cal_card = ctk.CTkFrame(container, corner_radius=12)
        cal_card.grid(row=4, column=0, sticky="ew", pady=(0, 12))
        cal_card.grid_columnconfigure(0, weight=1)

        self.sec_cal_lbl = ctk.CTkLabel(
            cal_card, text="", font=ctk.CTkFont(size=15, weight="bold"), anchor="w"
        )
        self.sec_cal_lbl.grid(row=0, column=0, sticky="w", padx=14, pady=(12, 4))

        self.cal_hint = ctk.CTkLabel(
            cal_card, text="", justify="left", anchor="w", text_color="#d1d5db", wraplength=710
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

        # Audio Devices Card
        dev_card = ctk.CTkFrame(container, corner_radius=12)
        dev_card.grid(row=5, column=0, sticky="ew", pady=(0, 12))
        dev_card.grid_columnconfigure(1, weight=1)

        self.sec_dev_lbl = ctk.CTkLabel(
            dev_card, text="", font=ctk.CTkFont(size=15, weight="bold"), anchor="w"
        )
        self.sec_dev_lbl.grid(row=0, column=0, columnspan=3, sticky="w", padx=14, pady=(12, 8))

        self.lbl_in_widget = ctk.CTkLabel(dev_card, text="", anchor="w")
        self.lbl_in_widget.grid(row=1, column=0, sticky="w", padx=(14, 8), pady=4)
        self.in_var = ctk.StringVar(value="")
        self.in_menu = ctk.CTkOptionMenu(
            dev_card, variable=self.in_var, values=[""], command=lambda _: self._save_config()
        )
        self.in_menu.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(0, 14), pady=4)

        self.lbl_out_widget = ctk.CTkLabel(dev_card, text="", anchor="w")
        self.lbl_out_widget.grid(row=2, column=0, sticky="w", padx=(14, 8), pady=4)
        self.out_var = ctk.StringVar(value="")
        self.out_menu = ctk.CTkOptionMenu(
            dev_card, variable=self.out_var, values=[""], command=lambda _: self._save_config()
        )
        self.out_menu.grid(row=2, column=1, sticky="ew", padx=(0, 8), pady=4)

        self.test_hp_btn = ctk.CTkButton(
            dev_card,
            text="",
            width=165,
            fg_color="#374151",
            hover_color="#4b5563",
            command=self._select_speakers_for_test,
        )
        self.test_hp_btn.grid(row=2, column=2, padx=(0, 14), pady=4)

        self.dev_hint_lbl = ctk.CTkLabel(
            dev_card,
            text="",
            justify="left",
            anchor="w",
            font=ctk.CTkFont(size=11),
            text_color="#9ca3af",
            wraplength=710,
        )
        self.dev_hint_lbl.grid(row=3, column=0, columnspan=3, sticky="ew", padx=14, pady=(6, 12))

        # Fine-Tuning Card
        tune_card = ctk.CTkFrame(container, corner_radius=12)
        tune_card.grid(row=6, column=0, sticky="ew", pady=(0, 12))
        tune_card.grid_columnconfigure(1, weight=1)

        self.sec_tune_lbl = ctk.CTkLabel(
            tune_card, text="", font=ctk.CTkFont(size=15, weight="bold"), anchor="w"
        )
        self.sec_tune_lbl.grid(row=0, column=0, columnspan=3, sticky="w", padx=14, pady=(12, 8))

        self.db_lbl, self.db_slider, self.db_val_lbl = self._add_slider(
            tune_card, 1, -60.0, -10.0, -42.0, lambda v: f"{v:.0f} dB", self._on_slider_change
        )
        self.match_lbl, self.match_slider, self.match_val_lbl = self._add_slider(
            tune_card, 2, 0.15, 0.80, 0.38, lambda v: f"{int(round(v * 100))} %", self._on_slider_change
        )
        self.hold_lbl, self.hold_slider, self.hold_val_lbl = self._add_slider(
            tune_card, 3, 150.0, 1000.0, 550.0, lambda v: f"{int(round(v))} ms", self._on_slider_change
        )
        self.look_lbl, self.lookahead_slider, self.lookahead_val_lbl = self._add_slider(
            tune_card, 4, 0.0, 320.0, 180.0, lambda v: f"{int(round(v))} ms", self._on_slider_change
        )
        self.gain_lbl, self.gain_slider, self.gain_val_lbl = self._add_slider(
            tune_card, 5, -6.0, 12.0, 4.0, lambda v: f"{v:+.1f} dB", self._on_slider_change, bottom_pad=12
        )

    def _add_slider(self, parent, row: int, from_: float, to: float, initial: float, fmt, on_change, bottom_pad: int = 4):
        lbl = ctk.CTkLabel(parent, text="", anchor="w")
        lbl.grid(row=row, column=0, sticky="w", padx=(14, 10), pady=(4, bottom_pad))
        val_lbl = ctk.CTkLabel(parent, text=fmt(initial), width=64, anchor="e", font=ctk.CTkFont(weight="bold"))
        val_lbl.grid(row=row, column=2, sticky="e", padx=(8, 14), pady=(4, bottom_pad))

        def _cb(val):
            val_lbl.configure(text=fmt(float(val)))
            on_change()

        slider = ctk.CTkSlider(parent, from_=from_, to=to, command=_cb)
        slider.set(initial)
        slider.grid(row=row, column=1, sticky="ew", pady=(4, bottom_pad))
        return lbl, slider, val_lbl

    def _on_language_change(self, choice: str) -> None:
        self.lang = choice.lower()
        self._apply_language()
        self._save_config()

    def _apply_language(self) -> None:
        self.title(self.tr("window_title"))
        self.title_lbl.configure(text=self.tr("header_title"))
        self.support_btn.configure(text=self.tr("support_btn"))
        self.mic_level_lbl.configure(text=self.tr("mic_level"))
        self.ai_match_lbl.configure(text=self.tr("ai_match"))
        running = self.audio_filter.get_telemetry().running
        self.start_btn.configure(text=self.tr("btn_stop") if running else self.tr("btn_start"))
        self.bypass_switch.configure(text=self.tr("sw_bypass"))
        self.mute_switch.configure(text=self.tr("sw_mute"))
        self.sec_cal_lbl.configure(text=self.tr("sec_cal"))
        self.cal_hint.configure(text=self.tr("cal_text"))
        self.cal_new_btn.configure(text=self.tr("btn_cal_new"))
        self.cal_add_btn.configure(text=self.tr("btn_cal_add"))
        self.cal_clear_btn.configure(text=self.tr("btn_cal_clear"))
        self.sec_dev_lbl.configure(text=self.tr("sec_dev"))
        self.lbl_in_widget.configure(text=self.tr("lbl_in"))
        self.lbl_out_widget.configure(text=self.tr("lbl_out"))
        self.test_hp_btn.configure(text=self.tr("btn_test_hp"))
        self.dev_hint_lbl.configure(text=self.tr("dev_hint"))
        self.sec_tune_lbl.configure(text=self.tr("sec_tune"))
        self.tier_lbl.configure(text=self.tr("lbl_model_tier"))
        self.tier_hint_lbl.configure(text=self.tr("tier_hint"))
        self.db_lbl.configure(text=self.tr("lbl_db"))
        self.match_lbl.configure(text=self.tr("lbl_match"))
        self.hold_lbl.configure(text=self.tr("lbl_hold"))
        self.look_lbl.configure(text=self.tr("lbl_look"))
        self.gain_lbl.configure(text=self.tr("lbl_gain"))
        self._update_profile_label()

    def _open_support_dialog(self) -> None:
        dlg = ctk.CTkToplevel(self)
        dlg.title(self.tr("support_title"))
        dlg.geometry("430x220")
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
            wraplength=380,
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
            self._start_model_download()

    def _start_model_download(self) -> None:
        self._downloading_model = True
        self._download_frac = 0.0
        self._download_error = ""
        self._download_done = False
        tier = self.model_tier
        target_path = get_model_path(tier)
        self.cal_new_btn.configure(state="disabled")
        self.cal_add_btn.configure(state="disabled")
        self.start_btn.configure(state="disabled")
        self.tier_switch.configure(state="disabled")

        def _dl():
            try:
                ensure_model_downloaded(tier, target_path, on_progress=lambda f: setattr(self, "_download_frac", f))
                self.speaker_engine.initialize_model()
            except Exception as exc:
                self._download_error = str(exc)
            finally:
                self._download_done = True

        threading.Thread(target=_dl, daemon=True).start()

    def _populate_devices(self) -> None:
        self.inputs, self.outputs = list_audio_devices()
        in_names = [d.name for d in self.inputs]
        out_names = [d.name for d in self.outputs]

        if in_names:
            self.in_menu.configure(values=in_names)
            default_in = next(
                (n for n in in_names if "NVIDIA Broadcast" in n),
                next((n for n in in_names if "Realtek" in n or "Microphone" in n), in_names[0]),
            )
            self.in_var.set(default_in)

        if out_names:
            self.out_menu.configure(values=out_names)
            default_out = next(
                (n for n in out_names if "CABLE Input" in n),
                next((n for n in out_names if "Voicemeeter Input" in n), out_names[0]),
            )
            self.out_var.set(default_out)

    def _apply_saved_config(self) -> None:
        cfg = self.config_data
        in_names = [d.name for d in self.inputs]
        out_names = [d.name for d in self.outputs]
        if cfg.get("input_device_name") in in_names:
            self.in_var.set(cfg["input_device_name"])
        if cfg.get("output_device_name") in out_names:
            self.out_var.set(cfg["output_device_name"])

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

    def _select_speakers_for_test(self) -> None:
        out_names = [d.name for d in self.outputs]
        spk = next((n for n in out_names if "Speakers" in n and "Realtek" in n), None)
        if not spk:
            spk = next((n for n in out_names if "Speakers" in n or "Headphones" in n), None)
        if spk:
            self.out_var.set(spk)
            self._save_config()
            if self.audio_filter.get_telemetry().running:
                self._toggle_running()
            self._toggle_running()

    def _get_selected_device_indices(self) -> tuple[int, int]:
        in_name = self.in_var.get()
        out_name = self.out_var.get()
        in_idx = next((d.index for d in self.inputs if d.name == in_name), -1)
        out_idx = next((d.index for d in self.outputs if d.name == out_name), -1)
        return in_idx, out_idx

    def _toggle_running(self) -> None:
        if self._calibrating or self._downloading_model:
            return
        if self.audio_filter.get_telemetry().running:
            self.audio_filter.stop()
            self.start_btn.configure(text=self.tr("btn_start"), fg_color="#16a34a", hover_color="#15803d")
            self.in_menu.configure(state="normal")
            self.out_menu.configure(state="normal")
            return

        in_idx, out_idx = self._get_selected_device_indices()
        if in_idx < 0 or out_idx < 0:
            messagebox.showerror(self.tr("err_title"), self.tr("err_devices"))
            return

        self._on_slider_change(save=True)
        try:
            self.audio_filter.start(in_idx, out_idx)
            self.start_btn.configure(text=self.tr("btn_stop"), fg_color="#dc2626", hover_color="#b91c1c")
            self.in_menu.configure(state="disabled")
            self.out_menu.configure(state="disabled")
        except Exception as exc:
            messagebox.showerror(self.tr("err_title"), self.tr("err_stream", err=str(exc)))

    def _start_calibration(self, duration: float = 10.0, append: bool = False) -> None:
        if self._calibrating:
            return
        if not self.speaker_engine.is_ready:
            messagebox.showinfo(self.tr("err_title"), self.tr("err_model_not_ready"))
            return
        in_idx, _ = self._get_selected_device_indices()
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
            suggested_db = max(-52.0, min(-18.0, avg_db - 14.0))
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

    def _poll_telemetry(self) -> None:
        if self._downloading_model:
            pct = int(round(self._download_frac * 100))
            meta = MODEL_TIERS[self.model_tier]
            self.cal_progress.set(self._download_frac)
            self.status_banner.configure(
                text=self.tr("status_downloading", model=meta["label"], size=meta["size_label"], pct=pct),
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
                self.latency_label.configure(
                    text=self.tr("latency_live", ms=t.inference_ms, buf=int(self.audio_filter.lookahead_ms))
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

    def _on_close(self) -> None:
        self._calib_cancel.set()
        self.audio_filter.stop()
        self._save_config()
        self.destroy()


if __name__ == "__main__":
    app = VoiceLockApp()
    app.mainloop()
