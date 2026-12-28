# 🎙️ VoiceLock — Free AI Personal Voice Filter for Discord

**VoiceLock** is a **100% free & open-source** Windows app that learns **your unique voice** in 10 seconds, removes keyboard & background noise with **DeepFilterNet**, and automatically mutes everyone else in your room — before their voice ever reaches Discord, TeamSpeak, or your stream.

[![Free & Open Source](https://img.shields.io/badge/Price-100%25%20FREE-16a34a?style=for-the-badge)](../../releases)
[![Support €0.99](https://img.shields.io/badge/Support%20on%20PayPal-%E2%82%AC0.99-0070ba?style=for-the-badge&logo=paypal)](https://paypal.me/voicelock/0.99EUR)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge)](LICENSE)

---

## 🎯 What Does VoiceLock Do?

Normally, noise cancellation (like Krisp or NVIDIA Broadcast) removes fans and keyboard clicks — **but it still lets other human voices through**.

**VoiceLock** does both:
1. **AI Voice Lock:** Record a quick **10-second sample** of your voice. Whenever **you** talk, your mic opens smoothly (**🟢 YOUR VOICE — LIVE**). Whenever **someone else** talks, VoiceLock detects it's not you and **automatically mutes your mic** (**🔴 OTHER VOICE — AUTO-MUTED!**).
2. **48 kHz DeepFilterNet Noise & Keyboard Isolation (Toggleable ON/OFF):** Built-in 48 kHz streaming DeepFilterNet cleans mechanical keyboard clicks, mouse clicks, and fan noise on any CPU (**0% GPU required** — works on AMD, Intel, and NVIDIA!).

---

## 💡 When Is VoiceLock Great For You?

- **Sharing a room with someone** (sibling, roommate, partner) — they can talk freely without your Discord friends hearing them.
- **Noisy home / family in the background** — conversations in the room or hallway won't interrupt your voice chat.
- **TV, YouTube, or speakers playing nearby** — other people's voices from videos won't trigger your mic.
- **Mechanical Keyboards & Gaming** — DeepFilterNet eliminates keyboard clatter with **0% GPU usage** (zero FPS loss in games!).
- **100% Private & Free** — runs completely offline on your PC. No account, no cloud, no subscription.

---

## ✨ What You Get (v1.2.0)

- **Two AI Voice Models (Both 100% Free!):**
  - **Plus (`ResNet34`):** Ultra-fast (~15 ms, ~25 MB, bundled offline) — ideal for any PC or laptop.
  - **Pro (`ResNet293 LM`):** Maximum speaker accuracy (~110 MB, 1-click auto-download) — best for separating very similar voices.
- **Toggleable 48 kHz DeepFilterNet (`ON` / `OFF`):** Studio-grade 48 kHz AI noise & keyboard suppression bundled offline (~10 MB, ~4 ms per frame on CPU).
- **"🎧 Hear Yourself (Test)" Switch:** Just like Discord's *Mic Test* — toggle self-monitoring in your headphones ON anytime to test, then toggle it OFF while the filter keeps running seamlessly for Discord!
- **Windows Auto-Start & System Tray:** Start automatically minimized in the system tray when Windows boots, with quick right-click controls.
- **4 Languages Built-In (`EN` | `SK` | `DE` | `PL`):** Defaults to **English**, with instant switching to **Slovak**, **German**, and **Polish**.

---

## 🎧 Mini Tutorial: How to Set Up VoiceLock with Discord (2 Minutes)

### Step 1: Download VoiceLock & VB-Cable (Both Free)
1. Download **`VoiceLock-Windows.zip`** from **[Releases](../../releases)** and extract the folder.
2. Download and install the free **[VB-Audio Virtual Cable](https://vb-audio.com/Cable/)** *(creates the virtual microphone connecting VoiceLock to Discord)*.
   - *Tip:* After installing VB-Cable, make sure your Windows default **Speakers** and **Microphone** stay set to your real headset.

### Step 2: Record Your Voice in VoiceLock
1. Run **`VoiceLock.exe`**.
2. Select your real microphone under **Input (Microphone)** and leave **Output (To Discord)** on **`CABLE Input (VB-Audio Virtual Cable)`**.
3. Click **🎙️ Record My Voice (10 s)** and read the short prompt aloud.
4. Click **▶ Start Filter** (and flip **🎧 Hear Yourself (Test)** ON for a few seconds to test your filtered voice, then flip it back OFF!).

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
