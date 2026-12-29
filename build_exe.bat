@echo off
cd /d "%~dp0"
set PYI=pyinstaller
if exist ".venv\Scripts\pyinstaller.exe" set PYI=.venv\Scripts\pyinstaller.exe
echo Building portable VoiceLock.exe v1.3.1...
"%PYI%" --noconfirm --clean --onedir --windowed ^
  --name VoiceLock ^
  --icon "assets\voicelock.ico" ^
  --add-data "assets;assets" ^
  --collect-all customtkinter ^
  --collect-all sherpa_onnx ^
  --collect-all sounddevice ^
  --collect-all pystray ^
  app.py
echo Done! Output in dist\VoiceLock\
pause
