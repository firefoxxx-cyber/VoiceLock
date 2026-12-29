"""
VoiceLock v1.3 - Multilingual UI Dictionary (EN default, SK, DE, PL)
"""
from __future__ import annotations

SUPPORTED_LANGUAGES = ("en", "sk", "de", "pl")

TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        "window_title": "VoiceLock v{ver} — AI Personal Voice Filter",
        "header_title": "VoiceLock — AI Personal Voice Filter",
        "support_btn": "❤️ Support €0.99",
        "tray_btn": "🗕 Tray",
        "profile_loaded": "✅ Profile ({n})",
        "profile_missing": "⚠️ No Voice Profile",
        "mic_level": "Microphone Level (dB):",
        "ai_match": "Voice Match (AI):",
        "latency_idle": "AI latency: -- ms",
        "latency_live": "AI: {ms:.1f} ms | Buffer: {buf} ms | DeepFilterNet: {dn}",
        "on": "ON",
        "off": "OFF",
        "btn_start": "▶ Start Filter",
        "btn_stop": "⏹ Stop Filter",
        "sw_monitor": "🎧 Hear Yourself (Test)",
        "sw_denoise": "🔇 DeepFilterNet (Noise & Keyboard)",
        "sw_quiet_boost": "🔈 Quiet-Voice Boost",
        "sw_bypass": "Bypass",
        "sw_mute": "Mute All",
        "monitor_warn": "⚠️ \"Hear Yourself\" is ON — turn it OFF after testing so you don't hear yourself twice!",
        "monitor_off_btn": "Turn Off",
        "lbl_model_tier": "AI Voice Model:",
        "tier_hint": "Plus (ResNet34) = ultra-fast ~15 ms | Pro (ResNet293) = max accuracy (downloads ~110 MB once)",
        "sec_cal": "1. Voice Calibration (Read Alphabet / Short Text)",
        "cal_text": (
            "Read aloud in your normal Discord voice:\n"
            "\"A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y, Z.\n"
            "Hello, this is my voice. Only I should be heard clearly in game and on Discord.\""
        ),
        "btn_cal_new": "🎙️ Record My Voice (10 s)",
        "btn_cal_add": "➕ Add Extra Sample (6 s)",
        "btn_cal_clear": "🗑️ Delete Profile",
        "sec_dev": "2. Audio Devices (Discord Cable + Headphones Monitor)",
        "vbcable_missing": "⚠️ Virtual Cable for Discord is not installed yet.",
        "btn_install_vbcable": "⚡ Install Virtual Cable (1-Click Free)",
        "vbcable_installing": "⬇️ Installing Virtual Cable (confirm Windows prompt)... {pct} %",
        "vbcable_ok_title": "Virtual Cable Installed!",
        "vbcable_ok_msg": (
            "VB-Audio Virtual Cable is installed and your real headphones & microphone were kept as Windows defaults!\n\n"
            "Output is now set to \"CABLE Input\". In Discord, select Input Device = \"CABLE Output\"."
        ),
        "lbl_in": "Input (Microphone):",
        "lbl_out": "Output (To Discord):",
        "lbl_mon_dev": "Headphones (For Test):",
        "dev_hint": (
            "💡 Keep Output on \"CABLE Input\" and set Discord Input Device to \"CABLE Output\". "
            "Virtual cable outputs are hidden from Input so you can never accidentally create a feedback loop!"
        ),
        "sec_tune": "3. Fine-Tuning (dB Proximity Gate + AI Strictness)",
        "lbl_db": "Volume Gate (dB):",
        "lbl_match": "AI Match Strictness:",
        "lbl_hold": "Word Hold Time:",
        "lbl_look": "Lookahead Buffer:",
        "lbl_gain": "Output Gain:",
        "sec_sys": "4. Startup, Hotkeys & System Tray",
        "sw_autostart": "Start automatically with Windows (in Tray)",
        "sw_close_tray": "Minimize to System Tray when closing window (X)",
        "sw_hotkeys": "🎮 In-Game Hotkeys: Ctrl+Shift+B (Bypass) | Ctrl+Shift+M (Mute)",
        "btn_quit": "✕ Quit Completely",
        "status_reconnecting": "🔄 Audio device changed / woke up — Auto-reconnecting...",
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
            "Auto-tuned dB Gate: {gate:.0f} dB (with -9 dB quiet-speech sustain!)\n\n"
            "Now click \"Start Filter\"!"
        ),
        "support_title": "Support VoiceLock (€0.99)",
        "support_body": (
            "VoiceLock is 100% free & open-source — running locally on your PC with zero subscriptions.\n\n"
            "If VoiceLock helps keep your Discord voice chat clean, you can support the project with €0.99!"
        ),
        "support_open_btn": "☕ Support €0.99 (PayPal)",
        "support_close_btn": "Maybe Later",
        "tray_open": "Open VoiceLock",
        "tray_toggle": "Start / Stop Filter",
        "tray_monitor": "Hear Yourself (Test)",
        "tray_quit": "Quit VoiceLock",
    },
    "sk": {
        "window_title": "VoiceLock v{ver} — AI Filter len pre tvoj hlas",
        "header_title": "VoiceLock — AI Filter len pre tvoj hlas",
        "support_btn": "❤️ Podporiť 0,99 €",
        "tray_btn": "🗕 Do lišty",
        "profile_loaded": "✅ Profil ({n})",
        "profile_missing": "⚠️ Hlas nenahraný",
        "mic_level": "Hlasitosť mikrofónu (dB):",
        "ai_match": "Zhoda s tvojím hlasom (AI):",
        "latency_idle": "AI odozva: -- ms",
        "latency_live": "AI: {ms:.1f} ms | Buffer: {buf} ms | DeepFilterNet: {dn}",
        "on": "ZAP",
        "off": "VYP",
        "btn_start": "▶ Spustiť filter",
        "btn_stop": "⏹ Zastaviť filter",
        "sw_monitor": "🎧 Počuť sa (Test)",
        "sw_denoise": "🔇 DeepFilterNet (Šum a klávesnica)",
        "sw_quiet_boost": "🔈 Tichá reč (Boost)",
        "sw_bypass": "Bypass",
        "sw_mute": "Stlmiť (Mute)",
        "monitor_warn": "⚠️ „Počuť sa (Test)“ je ZAPNUTÉ — po teste ho VYPNI, aby si sa nepočul dvakrát!",
        "monitor_off_btn": "Vypnúť",
        "lbl_model_tier": "AI Model hlasu:",
        "tier_hint": "Plus (ResNet34) = ultra rýchly ~15 ms | Pro (ResNet293) = max. presnosť (stiahne ~110 MB pri 1. zapnutí)",
        "sec_cal": "1. Kalibrácia tvojho hlasu (Abeceda / krátky text)",
        "cal_text": (
            "Prečítaj nahlas normálnym hlasom (ako na Discorde):\n"
            "„A, B, C, D, E, F, G, H, CH, I, J, K, L, M, N, O, P, R, S, T, U, V, Z.\n"
            "Ahoj, toto je môj hlas. Chcem, aby ma bolo čisto počuť v hre aj na Discorde.“"
        ),
        "btn_cal_new": "🎙️ Nahrať môj hlas (10 s)",
        "btn_cal_add": "➕ Pridať ďalšiu vzorku (6 s)",
        "btn_cal_clear": "🗑️ Zmazať profil",
        "sec_dev": "2. Audio zariadenia (Kábel pre Discord + Slúchadlá na test)",
        "vbcable_missing": "⚠️ Virtuálny kábel pre Discord ešte nie je nainštalovaný.",
        "btn_install_vbcable": "⚡ Nainštalovať Virtual Cable (1-klik zadarmo)",
        "vbcable_installing": "⬇️ Inštalujem Virtual Cable (potvrď okno Windows)... {pct} %",
        "vbcable_ok_title": "Virtual Cable nainštalovaný!",
        "vbcable_ok_msg": (
            "VB-Audio Virtual Cable bol nainštalovaný a tvoje slúchadlá aj mikrofón ostali predvolené vo Windows!\n\n"
            "Výstup je nastavený na „CABLE Input“. V Discorde vyber Input Device = „CABLE Output“."
        ),
        "lbl_in": "Vstup (Mikrofón):",
        "lbl_out": "Výstup (Do Discordu):",
        "lbl_mon_dev": "Slúchadlá (Na odposluch):",
        "dev_hint": (
            "💡 Výstup nechaj trvalo na „CABLE Input“ a v Discorde nastav Input Device = „CABLE Output“. "
            "Virtuálne výstupy sú vo Vstupe automaticky skryté, takže sa mikrofón nikdy nezacyklí!"
        ),
        "sec_tune": "3. Jemné doladenie (dB prah + AI prísnosť)",
        "lbl_db": "Prah hlasitosti (dB Gate):",
        "lbl_match": "Prísnosť rozpoznania hlasu:",
        "lbl_hold": "Podržanie po slove (Hold):",
        "lbl_look": "Ochranný buffer (Lookahead):",
        "lbl_gain": "Zosilnenie výstupu (Gain):",
        "sec_sys": "4. Štart so systémom, Skratky v hre a System Tray",
        "sw_autostart": "Spúšťať automaticky so štartom Windows (v lište)",
        "sw_close_tray": "Pri zatvorení okna (X) schovať do System Tray lišty",
        "sw_hotkeys": "🎮 Skratky v hre: Ctrl+Shift+B (Bypass) | Ctrl+Shift+M (Mute)",
        "btn_quit": "✕ Úplne ukončiť",
        "status_reconnecting": "🔄 Zvukové zariadenie sa obnovilo — Automaticky prepájam...",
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
            "Automaticky nastavený dB Gate: {gate:.0f} dB (s -9 dB toleranciou pre tichú reč!)\n\n"
            "Teraz klikni na „Spustiť filter“!"
        ),
        "support_title": "Podporiť VoiceLock (0,99 €)",
        "support_body": (
            "VoiceLock je 100 % zadarmo a open-source — beží lokálne na tvojom PC bez predplatného.\n\n"
            "Ak ti VoiceLock pomáha udržať čistý hlas na Discorde, môžeš vývoj podporiť sumou 0,99 €!"
        ),
        "support_open_btn": "☕ Podporiť 0,99 € (PayPal)",
        "support_close_btn": "Možno neskôr",
        "tray_open": "Otvoriť VoiceLock",
        "tray_toggle": "Spustiť / Zastaviť filter",
        "tray_monitor": "Počuť sa (Test)",
        "tray_quit": "Ukončiť VoiceLock",
    },
    "de": {
        "window_title": "VoiceLock v{ver} — KI-Sprachfilter nur für deine Stimme",
        "header_title": "VoiceLock — KI-Sprachfilter",
        "support_btn": "❤️ Support 0,99 €",
        "tray_btn": "🗕 Tray",
        "profile_loaded": "✅ Profil ({n})",
        "profile_missing": "⚠️ Kein Stimmprofil",
        "mic_level": "Mikrofonpegel (dB):",
        "ai_match": "Stimmübereinstimmung (KI):",
        "latency_idle": "KI-Latenz: -- ms",
        "latency_live": "KI: {ms:.1f} ms | Puffer: {buf} ms | DeepFilterNet: {dn}",
        "on": "EIN",
        "off": "AUS",
        "btn_start": "▶ Filter starten",
        "btn_stop": "⏹ Filter stoppen",
        "sw_monitor": "🎧 Sich selbst hören (Test)",
        "sw_denoise": "🔇 DeepFilterNet (Rauschen & Tastatur)",
        "sw_quiet_boost": "🔈 Leise-Stimme-Boost",
        "sw_bypass": "Bypass",
        "sw_mute": "Alles stumm",
        "monitor_warn": "⚠️ „Sich selbst hören“ ist EIN — nach dem Test AUSSCHALTEN, damit du dich nicht doppelt hörst!",
        "monitor_off_btn": "Ausschalten",
        "lbl_model_tier": "KI-Sprachmodell:",
        "tier_hint": "Plus (ResNet34) = ultraschnell ~15 ms | Pro (ResNet293) = max. Genauigkeit (lädt einmalig ~110 MB)",
        "sec_cal": "1. Stimmkalibrierung (Alphabet / kurzen Text vorlesen)",
        "cal_text": (
            "Lies laut mit deiner normalen Discord-Stimme vor:\n"
            "„A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y, Z.\n"
            "Hallo, das ist meine Stimme. Nur ich soll im Spiel und auf Discord klar zu hören sein.“"
        ),
        "btn_cal_new": "🎙️ Meine Stimme aufnehmen (10 s)",
        "btn_cal_add": "➕ Weitere Probe hinzufügen (6 s)",
        "btn_cal_clear": "🗑️ Profil löschen",
        "sec_dev": "2. Audiogeräte (Discord-Kabel + Kopfhörer-Test)",
        "vbcable_missing": "⚠️ Virtuelles Kabel für Discord ist noch nicht installiert.",
        "btn_install_vbcable": "⚡ Virtual Cable installieren (1-Klick kostenlos)",
        "vbcable_installing": "⬇️ Installiere Virtual Cable (Windows-Abfrage bestätigen)... {pct} %",
        "vbcable_ok_title": "Virtual Cable installiert!",
        "vbcable_ok_msg": (
            "VB-Audio Virtual Cable wurde installiert und deine echten Kopfhörer & Mikrofon blieben Windows-Standard!\n\n"
            "Ausgang steht jetzt auf „CABLE Input“. Wähle in Discord Eingabegerät = „CABLE Output“."
        ),
        "lbl_in": "Eingang (Mikrofon):",
        "lbl_out": "Ausgang (Zu Discord):",
        "lbl_mon_dev": "Kopfhörer (Für Test):",
        "dev_hint": (
            "💡 Lass den Ausgang auf „CABLE Input“ und wähle in Discord „CABLE Output“ als Eingabegerät. "
            "Virtuelle Kabelausgänge sind im Eingang ausgeblendet, um Rückkopplungen sicher zu verhindern!"
        ),
        "sec_tune": "3. Feineinstellung (dB-Gate + KI-Strenge)",
        "lbl_db": "Lautstärke-Gate (dB):",
        "lbl_match": "KI-Erkennungsstrenge:",
        "lbl_hold": "Haltezeit nach Wörtern:",
        "lbl_look": "Lookahead-Puffer:",
        "lbl_gain": "Ausgangsverstärkung:",
        "sec_sys": "4. Autostart, In-Game-Hotkeys & System Tray",
        "sw_autostart": "Automatisch mit Windows starten (im System Tray)",
        "sw_close_tray": "Beim Schließen (X) in den System Tray minimieren",
        "sw_hotkeys": "🎮 In-Game-Hotkeys: Ctrl+Shift+B (Bypass) | Ctrl+Shift+M (Stumm)",
        "btn_quit": "✕ Komplett beenden",
        "status_reconnecting": "🔄 Audiogerät gewechselt / aufgewacht — Verbinde automatisch neu...",
        "status_stopped": "⏹️ GESTOPPT — Klicke auf „Filter starten“",
        "status_silence": "⚪ STILLE (unter dB-Schwelle) — Stumm",
        "status_user": "🟢 DEINE STIMME — AKTIV",
        "status_foreign": "🔴 FREMDE STIMME — AUTOMATISCH STUMM!",
        "status_bypass": "🟡 BYPASS — Alle Töne aktiv",
        "status_muted": "🔇 STUMM (Manuell)",
        "status_noprofile": "🟠 KEIN PROFIL — Nur dB-Gate (Stimme aufnehmen!)",
        "status_recording": "🔴 NEHME STIMME AUF... noch {rem:.1f} s ({db:.0f} dB)",
        "status_processing": "⚙️ Berechne deinen KI-Stimmabdruck...",
        "status_downloading": "⬇️ Lade {model} herunter ({size})... {pct} %",
        "err_title": "Fehler",
        "err_devices": "Bitte wähle ein gültiges Mikrofon und Ausgabegerät.",
        "err_stream": "Audiostream konnte nicht gestartet werden:\n{err}",
        "err_no_mic": "Bitte wähle zuerst ein Mikrofon aus.",
        "err_model_not_ready": "Das KI-Modell wird noch heruntergeladen. Bitte kurz warten.",
        "cal_cancelled": "Aufnahme abgebrochen.",
        "cal_err_title": "Kalibrierungsfehler",
        "cal_quiet_title": "Aufnahme zu leise",
        "cal_quiet_msg": "Zu wenig Stimme erkannt. Sprich näher am Mikrofon und versuche es erneut.",
        "cal_ok_title": "Stimmprofil gespeichert!",
        "cal_ok_msg": (
            "Dein Stimmprofil wurde gespeichert ({n} Proben).\n"
            "Durchschnittliche Lautstärke: {db:.1f} dB\n"
            "Automatisch eingestelltes dB-Gate: {gate:.0f} dB (mit -9 dB Toleranz für leises Sprechen!)\n\n"
            "Klicke jetzt auf „Filter starten“!"
        ),
        "support_title": "VoiceLock unterstützen (0,99 €)",
        "support_body": (
            "VoiceLock ist 100 % kostenlos & Open Source — läuft komplett lokal auf deinem PC ohne Abo.\n\n"
            "Wenn VoiceLock deinen Discord-Chat sauber hält, kannst du das Projekt mit 0,99 € unterstützen!"
        ),
        "support_open_btn": "☕ Mit 0,99 € unterstützen (PayPal)",
        "support_close_btn": "Vielleicht später",
        "tray_open": "VoiceLock öffnen",
        "tray_toggle": "Filter starten / stoppen",
        "tray_monitor": "Sich selbst hören (Test)",
        "tray_quit": "VoiceLock beenden",
    },
    "pl": {
        "window_title": "VoiceLock v{ver} — Filtr AI tylko dla Twojego głosu",
        "header_title": "VoiceLock — Filtr głosu AI",
        "support_btn": "❤️ Wesprzyj 0,99 €",
        "tray_btn": "🗕 Zasobnik",
        "profile_loaded": "✅ Profil ({n})",
        "profile_missing": "⚠️ Brak profilu",
        "mic_level": "Poziom mikrofonu (dB):",
        "ai_match": "Zgodność z Twoim głosem (AI):",
        "latency_idle": "Opóźnienie AI: -- ms",
        "latency_live": "AI: {ms:.1f} ms | Bufor: {buf} ms | DeepFilterNet: {dn}",
        "on": "WŁ",
        "off": "WYŁ",
        "btn_start": "▶ Uruchom filtr",
        "btn_stop": "⏹ Zatrzymaj filtr",
        "sw_monitor": "🎧 Słysz siebie (Test)",
        "sw_denoise": "🔇 DeepFilterNet (Szum i klawiatura)",
        "sw_quiet_boost": "🔈 Wzmocnienie cichego głosu",
        "sw_bypass": "Bypass",
        "sw_mute": "Wycisz wszystko",
        "monitor_warn": "⚠️ „Słysz siebie (Test)” jest WŁĄCZONE — wyłącz po teście, aby nie słyszeć się podwójnie!",
        "monitor_off_btn": "Wyłącz",
        "lbl_model_tier": "Model głosu AI:",
        "tier_hint": "Plus (ResNet34) = ultraszybki ~15 ms | Pro (ResNet293) = maks. dokładność (pobiera raz ~110 MB)",
        "sec_cal": "1. Kalibracja głosu (Przeczytaj alfabet / krótki tekst)",
        "cal_text": (
            "Przeczytaj na głos swoim normalnym głosem z Discorda:\n"
            "„A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, R, S, T, U, W, Y, Z.\n"
            "Cześć, to jest mój głos. Tylko mnie ma być wyraźnie słychać w grze i na Discordzie.”"
        ),
        "btn_cal_new": "🎙️ Nagraj mój głos (10 s)",
        "btn_cal_add": "➕ Dodaj próbkę (6 s)",
        "btn_cal_clear": "🗑️ Usuń profil",
        "sec_dev": "2. Urządzenia audio (Kabel do Discorda + Słuchawki do testu)",
        "vbcable_missing": "⚠️ Wirtualny kabel dla Discorda nie jest jeszcze zainstalowany.",
        "btn_install_vbcable": "⚡ Zainstaluj Virtual Cable (1-klik za darmo)",
        "vbcable_installing": "⬇️ Instalowanie Virtual Cable (potwierdź okno Windows)... {pct} %",
        "vbcable_ok_title": "Virtual Cable zainstalowany!",
        "vbcable_ok_msg": (
            "VB-Audio Virtual Cable został zainstalowany, a Twoje słuchawki i mikrofon pozostały domyślne w Windows!\n\n"
            "Wyjście ustawiono na „CABLE Input”. W Discordzie wybierz Urządzenie wejściowe = „CABLE Output”."
        ),
        "lbl_in": "Wejście (Mikrofon):",
        "lbl_out": "Wyjście (Do Discorda):",
        "lbl_mon_dev": "Słuchawki (Do odsłuchu):",
        "dev_hint": (
            "💡 Zostaw Wyjście na „CABLE Input”, a w Discordzie wybierz Urządzenie wejściowe = „CABLE Output”. "
            "Wirtualne wyjścia są ukryte w Wejściu, więc nigdy przypadkowo nie zapętlisz dźwięku!"
        ),
        "sec_tune": "3. Dostrajanie (Bramka dB + Czułość AI)",
        "lbl_db": "Bramka głośności (dB):",
        "lbl_match": "Czułość rozpoznawania AI:",
        "lbl_hold": "Podtrzymanie po słowie:",
        "lbl_look": "Bufor wyprzedzenia:",
        "lbl_gain": "Wzmocnienie wyjścia:",
        "sec_sys": "4. Autostart, Skróty w grze i zasobnik (Tray)",
        "sw_autostart": "Uruchamiaj automatycznie z systemem Windows (w zasobniku)",
        "sw_close_tray": "Minimalizuj do zasobnika systemowego przy zamykaniu (X)",
        "sw_hotkeys": "🎮 Skróty w grze: Ctrl+Shift+B (Bypass) | Ctrl+Shift+M (Wycisz)",
        "btn_quit": "✕ Zamknij całkowicie",
        "status_reconnecting": "🔄 Urządzenie audio wybudzone — Automatyczne łączenie...",
        "status_stopped": "⏹️ ZATRZYMANO — Kliknij „Uruchom filtr”",
        "status_silence": "⚪ CISZA (poniżej progu dB) — Wyciszono",
        "status_user": "🟢 TWÓJ GŁOS — AKTYWNY",
        "status_foreign": "🔴 OBCY GŁOS — AUTOMATYCZNIE WYCISZONY!",
        "status_bypass": "🟡 BYPASS — Przepuszczanie wszystkiego",
        "status_muted": "🔇 WYCISZONO (Ręcznie)",
        "status_noprofile": "🟠 BRAK PROFILU — Działa tylko bramka dB (nagraj głos!)",
        "status_recording": "🔴 NAGRYWANIE GŁOSU... pozostało {rem:.1f} s ({db:.0f} dB)",
        "status_processing": "⚙️ Obliczanie odcisku Twojego głosu (AI)...",
        "status_downloading": "⬇️ Pobieranie {model} ({size})... {pct} %",
        "err_title": "Błąd",
        "err_devices": "Wybierz prawidłowy mikrofon oraz urządzenie wyjściowe.",
        "err_stream": "Nie udało się uruchomić strumienia audio:\n{err}",
        "err_no_mic": "Najpierw wybierz mikrofon wejściowy.",
        "err_model_not_ready": "Model AI nadal się pobiera. Poczekaj kilka sekund.",
        "cal_cancelled": "Nagrywanie anulowane.",
        "cal_err_title": "Błąd kalibracji",
        "cal_quiet_title": "Zbyt ciche nagranie",
        "cal_quiet_msg": "Wykryto za mało głosu. Mów bliżej mikrofonu i spróbuj ponownie.",
        "cal_ok_title": "Profil głosu zapisany!",
        "cal_ok_msg": (
            "Twój profil głosu został zapisany ({n} próbek).\n"
            "Średnia głośność: {db:.1f} dB\n"
            "Automatycznie ustawiona bramka dB: {gate:.0f} dB (z tolerancją -9 dB dla cichej mowy!)\n\n"
            "Teraz kliknij „Uruchom filtr”!"
        ),
        "support_title": "Wesprzyj VoiceLock (0,99 €)",
        "support_body": (
            "VoiceLock jest w 100% darmowy i open-source — działa lokalnie na Twoim PC bez abonamentu.\n\n"
            "Jeśli VoiceLock pomaga utrzymać czysty czat na Discordzie, możesz wesprzeć projekt kwotą 0,99 €!"
        ),
        "support_open_btn": "☕ Wesprzyj 0,99 € (PayPal)",
        "support_close_btn": "Może później",
        "tray_open": "Otwórz VoiceLock",
        "tray_toggle": "Uruchom / Zatrzymaj filtr",
        "tray_monitor": "Słysz siebie (Test)",
        "tray_quit": "Zakończ VoiceLock",
    },
}
