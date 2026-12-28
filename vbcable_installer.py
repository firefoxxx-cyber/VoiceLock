"""
VoiceLock v1.3 - 1-Click VB-Audio Virtual Cable Auto-Installer for Windows
Downloads official VB-Cable, runs elevated driver setup, and automatically restores
the user's real Headphones & Microphone as Windows Default Audio Devices so sound never cuts out.
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable, Optional


VBCABLE_URL = "https://download.vb-audio.com/Download_CABLE/VBCABLE_Driver_Pack45.zip"

# Self-contained PowerShell helper using Windows undocumented IPolicyConfig COM interface
# to restore real non-CABLE physical Speakers & Microphone as Default Audio Endpoints.
_RESTORE_DEFAULTS_PS1 = r"""
$ErrorActionPreference = 'SilentlyContinue'
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;

[Guid("f8679f50-850a-41cf-9c72-430f290290c8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IPolicyConfig {
    int GetMixFormat(string pszDeviceName, IntPtr ppFormat);
    int GetDeviceFormat(string pszDeviceName, bool bDefault, IntPtr ppFormat);
    int ResetDeviceFormat(string pszDeviceName);
    int SetDeviceFormat(string pszDeviceName, IntPtr pEndpointFormat, IntPtr MixFormat);
    int GetProcessingPeriod(string pszDeviceName, bool bDefault, IntPtr pmftDefaultPeriod, IntPtr pmftMinimumPeriod);
    int SetProcessingPeriod(string pszDeviceName, IntPtr pmftPeriod);
    int GetShareMode(string pszDeviceName, IntPtr pMode);
    int SetShareMode(string pszDeviceName, IntPtr mode);
    int GetPropertyValue(string pszDeviceName, bool bFxStore, IntPtr key, IntPtr pv);
    int SetPropertyValue(string pszDeviceName, bool bFxStore, IntPtr key, IntPtr pv);
    int SetDefaultEndpoint(string pszDeviceName, int role);
    int SetEndpointVisibility(string pszDeviceName, bool bVisible);
}

[ComImport, Guid("870af99c-171d-4f9e-af0d-e63df40c2bc9")]
class PolicyConfigClient {}

public class AudioEndpointRestorer {
    public static void SetDefault(string id) {
        var client = (IPolicyConfig)new PolicyConfigClient();
        client.SetDefaultEndpoint(id, 0);
        client.SetDefaultEndpoint(id, 1);
        client.SetDefaultEndpoint(id, 2);
    }
}
"@

function Restore-PhysicalEndpoint($regRoot, $prefix, $preferredSubstr) {
    $candidates = @()
    Get-ChildItem $regRoot | ForEach-Object {
        $st = (Get-ItemProperty $_.PSPath).DeviceState
        if ($st -eq 1) {
            $p = Get-ItemProperty "$($_.PSPath)\Properties"
            $n = $p.'{a45c254e-df1c-4efd-8020-67d146a850e0},2'
            $d = $p.'{b3f8fa53-0004-438e-9003-51a46e139bfc},6'
            $full = "$n ($d)"
            if ($full -notmatch 'CABLE|Voicemeeter|Steam Streaming|NVIDIA Broadcast') {
                $candidates += [PSCustomObject]@{ Id = "$prefix.$($_.PSChildName)"; Full = $full }
            }
        }
    }
    $pick = $candidates | Where-Object { $preferredSubstr -and $_.Full -match [regex]::Escape($preferredSubstr) } | Select-Object -First 1
    if (-not $pick) {
        $pick = $candidates | Where-Object { $_.Full -match 'Realtek|Headphones|Speakers|Microphone|USB' } | Select-Object -First 1
    }
    if (-not $pick -and $candidates.Count -gt 0) { $pick = $candidates[0] }
    if ($pick) {
        [AudioEndpointRestorer]::SetDefault($pick.Id)
    }
}

Restore-PhysicalEndpoint 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Render' '{0.0.0.00000000}' $args[0]
Restore-PhysicalEndpoint 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Capture' '{0.0.1.00000000}' $args[1]
"""


def restore_windows_default_audio(preferred_speaker: str = "", preferred_mic: str = "") -> None:
    """Restore physical Speakers and Microphone as Windows Default Audio Devices after VB-Cable install."""
    tmp_ps1 = Path(tempfile.gettempdir()) / "voicelock_restore_audio.ps1"
    try:
        tmp_ps1.write_text(_RESTORE_DEFAULTS_PS1, encoding="utf-8")
        subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(tmp_ps1),
                preferred_speaker,
                preferred_mic,
            ],
            capture_output=True,
            timeout=15,
            creationflags=0x08000000,
        )
    except Exception:
        pass
    finally:
        try:
            tmp_ps1.unlink(missing_ok=True)
        except Exception:
            pass


def install_vbcable(
    preferred_speaker: str = "",
    preferred_mic: str = "",
    on_progress: Optional[Callable[[float], None]] = None,
) -> None:
    """
    Download official VB-Cable Driver Pack, run silent elevated installer (1 UAC click),
    and immediately restore Windows default physical headphones & microphone.
    """
    work_dir = Path(tempfile.mkdtemp(prefix="voicelock_vbcable_"))
    zip_path = work_dir / "VBCABLE_Driver_Pack45.zip"
    extract_dir = work_dir / "extracted"
    try:
        def _hook(block_num: int, block_size: int, total_size: int):
            if on_progress is not None and total_size > 0:
                on_progress(min(0.75, 0.75 * (block_num * block_size) / float(total_size)))

        urllib.request.urlretrieve(VBCABLE_URL, str(zip_path), reporthook=_hook)
        if on_progress is not None:
            on_progress(0.80)

        extract_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(extract_dir)

        setup_exe = extract_dir / "VBCABLE_Setup_x64.exe"
        if not setup_exe.exists():
            raise FileNotFoundError("VBCABLE_Setup_x64.exe not found in downloaded archive.")

        # Launch elevated installer and wait for completion
        ps_cmd = (
            f'$p = Start-Process -FilePath "{setup_exe}" -ArgumentList "-i","-h" -Verb RunAs -Wait -PassThru; '
            f'exit $p.ExitCode'
        )
        subprocess.run(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
            check=False,
            timeout=120,
            creationflags=0x08000000,
        )
        if on_progress is not None:
            on_progress(0.92)

        # Wait briefly for Windows Audio endpoint registration, then restore real headphones & mic
        time.sleep(2.2)
        restore_windows_default_audio(preferred_speaker=preferred_speaker, preferred_mic=preferred_mic)
        if on_progress is not None:
            on_progress(1.0)
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
