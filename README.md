# 🎙️ VoiceLock — Free AI Personal Voice Filter for Discord

**VoiceLock** is a **100% free & open-source** Windows app that learns **your unique voice** in 10 seconds and automatically mutes everyone else in your room — before their voice ever reaches Discord, TeamSpeak, or your stream.

[![Free & Open Source](https://img.shields.io/badge/Price-100%25%20FREE-16a34a?style=for-the-badge)](../../releases)
[![Support €0.99](https://img.shields.io/badge/Support%20on%20PayPal-%E2%82%AC0.99-0070ba?style=for-the-badge&logo=paypal)](https://paypal.me/voicelock/0.99EUR)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge)](LICENSE)

---

## 🎯 What Does VoiceLock Do?

Normally, noise cancellation (like Krisp or NVIDIA Broadcast) removes fans and keyboard clicks — **but it still lets other human voices through**.

**VoiceLock** solves that:
1. You record a quick **10-second sample** of your voice (e.g., reading the alphabet).
2. VoiceLock creates your **local AI voiceprint** right on your PC.
3. Whenever you talk, your mic opens smoothly (**🟢 YOUR VOICE — LIVE**).
4. Whenever **someone else talks**, VoiceLock detects it's not you and **automatically mutes your mic** (**🔴 OTHER VOICE — AUTO-MUTED!**).

---

## 💡 When Is VoiceLock Great For You?

- **Sharing a room with someone** (sibling, roommate, partner) — they can talk freely without your Discord friends hearing them.
- **Noisy home / family in the background** — conversations in the room or hallway won't interrupt your voice chat.
- **TV, YouTube, or speakers playing nearby** — other people's voices from videos won't trigger your mic.
- **Gaming & Streaming** — uses **0% GPU** (zero FPS loss in games), only **~2–5% CPU** while speaking, and **~190 MB RAM**.
- **100% Private & Free** — runs completely offline on your PC. No account, no cloud, no subscription.

---

## ✨ What You Get

- **Two AI Tiers Built-In (Both 100% Free!):**
  - **Plus (`ResNet34`):** Ultra-fast (~15 ms, ~25 MB, bundled offline) — ideal for any PC or laptop.
  - **Pro (`ResNet293 LM`):** Maximum speaker accuracy (~110 MB, auto-downloads in 1 click inside the app) — best for separating very similar voices or noisy rooms.
- **Dual Protection:** Instant **dB Proximity Gate** (blocks quieter distant voices with 0 ms delay) + local ONNX AI voiceprint verification.
- **Lookahead Buffer & Smooth Fading:** Prevents cutting off your first word while blocking other voices before they go live.
- **Bilingual UI (`EN` / `SK`):** Switch between English and Slovak anytime in the top bar.
- **One-Click Headphone Test:** Test how it sounds in your headphones before joining Discord.

---

## 🎧 Mini Tutorial: How to Set Up VoiceLock with Discord (2 Minutes)

### Step 1: Download VoiceLock & VB-Cable (Both Free)
1. Download **`VoiceLock-Windows.zip`** from **[Releases](../../releases)** and extract the folder.
2. Download and install the free **[VB-Audio Virtual Cable](https://vb-audio.com/Cable/)** *(this creates a virtual microphone that connects VoiceLock to Discord)*.
   - *Tip:* After installing VB-Cable, check your Windows Sound settings so your default **Speakers** and **Microphone** stay on your real headset.

### Step 2: Record Your Voice in VoiceLock
1. Run **`VoiceLock.exe`**.
2. Select your real microphone under **Input (Microphone)**.
3. Click **🎙️ Record My Voice (10 s)** and read the short text aloud in your normal voice.
4. *(Optional)* Click **🎧 Test in Headphones** to hear yourself live and verify it mutes other voices.
5. Set **Output (To Discord)** to **`CABLE Input (VB-Audio Virtual Cable)`** and click **▶ Start Filter**.

### Step 3: Select It in Discord
1. Open **Discord → Settings (⚙️) → Voice & Video**.
2. Set **Input Device** to **`CABLE Output (VB-Audio Virtual Cable)`**.
3. Set **Noise Suppression** to **None** *(for the cleanest sound, since VoiceLock already filters your mic)*.
4. Turn **OFF** *Automatically Adjust Input Sensitivity* and drag the sensitivity bar all the way to the left.
5. Click **Let's Check** — you're ready to go!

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

On first launch, VoiceLock automatically downloads the `wespeaker_en_voxceleb_resnet34.onnx` model (~25 MB) into `models/`.

---

## ❤️ Support VoiceLock (€0.99)

VoiceLock is **100% free** to use and share with friends.  
If it helps keep your Discord voice chat clean, you can support the project with **€0.99** on PayPal:

👉 **[Support €0.99 via PayPal](https://paypal.me/voicelock/0.99EUR)** (`https://paypal.me/voicelock`)

---

## 📄 License

MIT License — see [LICENSE](LICENSE).  
Powered by [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) and WeSpeaker VoxCeleb ResNet34 (Apache-2.0).
