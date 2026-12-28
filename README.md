# <img src="assets/voicelock.png" width="34" valign="middle" /> VoiceLock — Free AI Personal Voice Filter for Discord

**VoiceLock** is a **100% free & open-source** Windows app that learns **your unique voice** in 10 seconds, removes keyboard & background noise with **DeepFilterNet**, and automatically mutes everyone else in your room — before their voice ever reaches Discord, TeamSpeak, or your stream.

[![Free & Open Source](https://img.shields.io/badge/Price-100%25%20FREE-16a34a?style=for-the-badge)](../../releases)
[![Support €0.99](https://img.shields.io/badge/Support%20on%20PayPal-%E2%82%AC0.99-0070ba?style=for-the-badge&logo=paypal)](https://paypal.me/voicelock/0.99EUR)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge)](LICENSE)

---

## 🎯 What Does VoiceLock Do?

Normally, noise cancellation (like Krisp or NVIDIA Broadcast) removes fans and keyboard clicks — **but it still lets other human voices through**.

**VoiceLock** does both:
1. **AI Voice Lock:** Record a quick **10-second sample** of your voice. Whenever **you** talk (even softly!), your mic opens smoothly (**🟢 YOUR VOICE — LIVE**). Whenever **someone else** talks, VoiceLock detects it's not you and **automatically mutes your mic** (**🔴 OTHER VOICE — AUTO-MUTED!**).
2. **48 kHz DeepFilterNet Noise & Keyboard Isolation (Toggleable ON/OFF):** Built-in 48 kHz streaming DeepFilterNet cleans mechanical keyboard clicks, mouse clicks, and fan noise on any CPU (**0% GPU required** — works on AMD, Intel, and NVIDIA!).

---

## 💡 When Is VoiceLock Great For You?

- **Sharing a room with someone** (sibling, roommate, partner) — they can talk freely without your Discord friends hearing them.
- **Noisy home / family in the background** — conversations in the room or hallway won't interrupt your voice chat.
- **Late-night quiet talking** — built-in **Quiet-Speech Hysteresis (-9 dB)** and **Quiet-Voice Boost** keep your voice clear and unmuted even when you lower your voice at night!
- **TV, YouTube, or speakers playing nearby** — other people's voices from videos won't trigger your mic.
- **Mechanical Keyboards & Gaming** — DeepFilterNet eliminates keyboard clatter with **0% GPU usage** (zero FPS loss in games!).

---

## ✨ What's New in v1.3.0

- **🎯 Official VoiceLock Crosshair-Mic Icon:** Custom app icon across Windows Explorer, Taskbar, Titlebar, and System Tray.
- **🔈 Quiet-Speech Hysteresis & Auto-Boost:** `-9 dB` sustain hysteresis + gentle upward boost so speaking softly or whispering mid-sentence never mutes you.
- **⚡ 1-Click Virtual Cable Auto-Installer:** If VB-Cable isn't installed yet, VoiceLock offers a 1-click installer inside the app that automatically preserves your real headphones & microphone as Windows defaults + hides virtual cable outputs from Mic Input to prevent feedback loops.
- **🎧 "Hear Yourself (Test)" Echo Guard:** Prominent live banner whenever headphone self-monitoring is active so you never accidentally leave it on and hear yourself twice.
- **🔒 Single-Instance & Zero-Jitter Audio Pipeline:** Allows max 1 window at a time (re-opening brings existing window from Tray) and uses a blocking zero-jitter DSP queue for rock-solid Discord audio.
- **🌍 4 Languages Built-In (`EN` | `SK` | `DE` | `PL`)** + **Plus (`ResNet34`) & Pro (`ResNet293`)** free AI models.

---

## 🎧 Mini Tutorial: How to Set Up VoiceLock with Discord (2 Minutes)

### Step 1: Download & Launch VoiceLock
1. Download **`VoiceLock-Windows.zip`** from **[Releases](../../releases)**, extract it, and run **`VoiceLock.exe`**.
2. If you don't have VB-Cable yet, click **⚡ Install Virtual Cable (1-Click Free)** right inside VoiceLock *(automatically keeps your real headphones & mic as Windows defaults!)*.

### Step 2: Record Your Voice
1. Select your real microphone under **Input (Microphone)** and leave **Output (To Discord)** on **`CABLE Input (VB-Audio Virtual Cable)`**.
2. Click **🎙️ Record My Voice (10 s)** and read the short prompt aloud.
3. Click **▶ Start Filter** *(flip **🎧 Hear Yourself (Test)** ON for a few seconds to test, then click **Turn Off**)*.

### Step 3: Select It in Discord
1. Open **Discord → Settings (⚙️) → Voice & Video**.
2. Set **Input Device** to **`CABLE Output (VB-Audio Virtual Cable)`** *(keep Speaker/Output on your real headphones!)*.
3. Set **Noise Suppression** to **None** *(DeepFilterNet inside VoiceLock already cleans your audio!)*.
4. Turn **OFF** *Automatically Adjust Input Sensitivity* and drag the sensitivity bar to the left.

---

## 🛠️ Run from Source (Developers)

```bash
git clone https://github.com/firefoxxx-cyber/VoiceLock.git
cd VoiceLock
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

---

## ❤️ Support VoiceLock (€0.99)

VoiceLock is **100% free** to use and share with friends.  
If it helps keep your Discord voice chat clean, you can support the project with **€0.99** on PayPal:

👉 **[Support €0.99 via PayPal](https://paypal.me/voicelock/0.99EUR)** (`https://paypal.me/voicelock`)

---

## 📄 License

MIT License — see [LICENSE](LICENSE).  
Powered by [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), WeSpeaker VoxCeleb ResNet34/293, and DPDFNet2 48kHz DeepFilterNet (Apache-2.0 / MIT).
