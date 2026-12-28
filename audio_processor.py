"""
VoiceLock v1.2 - Real-Time Audio Pipeline:
  - Optional 48kHz DeepFilterNet AI Noise & Keyboard Suppressor (ON/OFF live toggle!)
  - Fast dB Proximity Gate + Rolling WeSpeaker (Plus/Pro) Verification
  - Lookahead Delay Buffer + Click-Free Gain Envelope
  - Dual Output: Primary Virtual Cable (Discord) + Live Toggleable Headphone Monitor ("Hear Yourself")
"""
from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass
from math import gcd
from typing import Optional

import numpy as np
import sounddevice as sd
from scipy.signal import resample_poly

from speaker_engine import (
    MODEL_SAMPLE_RATE,
    SpeakerEngine,
    StreamingDeepFilterDenoiser,
    compute_db,
)


@dataclass
class AudioDeviceInfo:
    index: int
    name: str
    is_input: bool
    channels: int
    samplerate: int


@dataclass
class EngineTelemetry:
    running: bool = False
    db: float = -80.0
    similarity: float = 0.0
    gate_open: bool = False
    gain: float = 0.0
    state: str = "STOPPED"  # STOPPED | SILENCE | USER | FOREIGN | BYPASS | MUTED | NO_PROFILE
    inference_ms: float = 0.0
    denoise_active: bool = False
    monitor_active: bool = False
    error: str = ""


class _SampleFIFO:
    """Thread-safe sample-level circular FIFO matching arbitrary input/output frame sizes."""

    def __init__(self, capacity: int):
        self._buf = np.zeros(capacity, dtype=np.float32)
        self._cap = capacity
        self._r = 0
        self._w = 0
        self._size = 0
        self._lock = threading.Lock()

    def clear(self) -> None:
        with self._lock:
            self._r = 0
            self._w = 0
            self._size = 0

    def available(self) -> int:
        with self._lock:
            return self._size

    def write(self, data: np.ndarray) -> None:
        n = len(data)
        if n == 0:
            return
        with self._lock:
            if n >= self._cap:
                data = data[-self._cap :]
                n = self._cap
                self._r = 0
                self._w = 0
                self._size = 0
            overflow = (self._size + n) - self._cap
            if overflow > 0:
                self._r = (self._r + overflow) % self._cap
                self._size -= overflow

            first = min(n, self._cap - self._w)
            self._buf[self._w : self._w + first] = data[:first]
            rem = n - first
            if rem > 0:
                self._buf[0:rem] = data[first:]
            self._w = (self._w + n) % self._cap
            self._size += n

    def read(self, n: int) -> np.ndarray:
        out = np.zeros(n, dtype=np.float32)
        with self._lock:
            take = min(n, self._size)
            if take == 0:
                return out
            first = min(take, self._cap - self._r)
            out[:first] = self._buf[self._r : self._r + first]
            rem = take - first
            if rem > 0:
                out[first:take] = self._buf[0:rem]
            self._r = (self._r + take) % self._cap
            self._size -= take
        return out


def list_audio_devices() -> tuple[list[AudioDeviceInfo], list[AudioDeviceInfo]]:
    """Return (inputs, outputs) preferring Windows DirectSound (shared-mode safe with Discord/Broadcast)."""
    hostapis = sd.query_hostapis()
    preferred_api = None
    for target in ("Windows DirectSound", "MME", "Windows WASAPI"):
        for idx, api in enumerate(hostapis):
            if target in api["name"]:
                preferred_api = idx
                break
        if preferred_api is not None:
            break

    inputs: list[AudioDeviceInfo] = []
    outputs: list[AudioDeviceInfo] = []
    for idx, dev in enumerate(sd.query_devices()):
        if preferred_api is not None and dev["hostapi"] != preferred_api:
            continue
        sr = int(dev["default_samplerate"])
        if dev["max_input_channels"] > 0:
            inputs.append(AudioDeviceInfo(idx, dev["name"], True, dev["max_input_channels"], sr))
        if dev["max_output_channels"] > 0:
            outputs.append(AudioDeviceInfo(idx, dev["name"], False, dev["max_output_channels"], sr))
    return inputs, outputs


def _resample_fast(mono: np.ndarray, src_sr: int, dst_sr: int) -> np.ndarray:
    if src_sr == dst_sr or mono.size == 0:
        return mono
    if src_sr == 48000 and dst_sr == 16000:
        return resample_poly(mono, 1, 3).astype(np.float32)
    out_len = max(1, int(round(len(mono) * (dst_sr / float(src_sr)))))
    x_old = np.linspace(0.0, 1.0, len(mono), dtype=np.float32)
    x_new = np.linspace(0.0, 1.0, out_len, dtype=np.float32)
    return np.interp(x_new, x_old, mono).astype(np.float32)


def record_calibration_audio(
    input_device_index: int,
    duration_sec: float = 10.0,
    denoiser: Optional[StreamingDeepFilterDenoiser] = None,
    use_denoiser: bool = False,
    on_progress=None,
    cancel_event: Optional[threading.Event] = None,
) -> np.ndarray:
    """Record mono audio from selected microphone (optionally cleaned by DeepFilterNet) -> 16kHz float32."""
    dev = sd.query_devices(input_device_index)
    sr = int(dev["default_samplerate"])
    chunks: list[np.ndarray] = []
    start_t = time.perf_counter()

    def cb(indata, frames, time_info, status):
        mono = indata[:, 0].copy() if indata.ndim > 1 else indata.copy()
        chunks.append(mono)

    with sd.InputStream(
        device=input_device_index,
        channels=1,
        samplerate=sr,
        blocksize=0,
        dtype="float32",
        callback=cb,
    ):
        while True:
            elapsed = time.perf_counter() - start_t
            if on_progress is not None:
                recent_db = compute_db(chunks[-1]) if chunks else -80.0
                on_progress(min(1.0, elapsed / duration_sec), max(0.0, duration_sec - elapsed), recent_db)
            if elapsed >= duration_sec:
                break
            if cancel_event is not None and cancel_event.is_set():
                return np.array([], dtype=np.float32)
            time.sleep(0.05)

    if not chunks:
        return np.array([], dtype=np.float32)

    raw = np.concatenate(chunks).astype(np.float32)
    raw_sr = sr
    if use_denoiser and denoiser is not None and denoiser.is_ready:
        denoiser.reset()
        raw, raw_sr = denoiser.process(raw, sr)

    if raw_sr == MODEL_SAMPLE_RATE:
        return raw
    if raw_sr == 48000:
        return resample_poly(raw, 1, 3).astype(np.float32)
    g = gcd(raw_sr, MODEL_SAMPLE_RATE)
    return resample_poly(raw, MODEL_SAMPLE_RATE // g, raw_sr // g).astype(np.float32)


class RealTimeVoiceFilter:
    """
    Non-blocking real-time voice pipeline:
      - _input_callback pushes raw mic audio into _raw_queue (< 0.02 ms, zero DSP in callback!)
      - _dsp_loop runs optional 48kHz DeepFilterNet denoiser, dB gate, lookahead buffer, smooth gain ramp,
        and writes processed audio to _out_fifo (Discord cable) AND optional _mon_fifo ("Hear Yourself")
      - _verify_loop runs WeSpeaker (Plus ResNet34 or Pro ResNet293) speaker verification
    """

    def __init__(
        self,
        speaker_engine: SpeakerEngine,
        denoiser: Optional[StreamingDeepFilterDenoiser] = None,
    ):
        self.speaker_engine = speaker_engine
        self.denoiser = denoiser

        # Live-adjustable parameters
        self.denoise_enabled: bool = True
        self.db_threshold: float = -42.0
        self.match_threshold: float = 0.38
        self.hold_ms: float = 550.0
        self.lookahead_ms: float = 180.0
        self.output_gain_db: float = 4.0
        self.bypass: bool = False
        self.force_mute: bool = False

        # Live Headphone Monitor ("Hear Yourself" like Discord Mic Test)
        self._monitor_enabled: bool = False
        self._monitor_device: int = -1
        self._mon_stream: Optional[sd.OutputStream] = None
        self._mon_sr: int = 48000
        self._mon_channels: int = 2
        self._mon_fifo = _SampleFIFO(96000)
        self._mon_lock = threading.Lock()

        # Primary streams & threads
        self._running = False
        self._stop_event = threading.Event()
        self._in_stream: Optional[sd.InputStream] = None
        self._out_stream: Optional[sd.OutputStream] = None
        self._dsp_thread: Optional[threading.Thread] = None
        self._verify_thread: Optional[threading.Thread] = None

        self._raw_queue: queue.SimpleQueue[np.ndarray] = queue.SimpleQueue()
        self._delay_fifo = _SampleFIFO(96000)
        self._out_fifo = _SampleFIFO(96000)
        self._ai_queue: queue.SimpleQueue[tuple[np.ndarray, int, float, bool]] = queue.SimpleQueue()

        self._current_similarity = 0.0
        self._last_user_match_time = 0.0
        self._last_above_db_time = 0.0
        self._foreign_streak = 0
        self._gate_open = False
        self._current_gain = 0.0
        self._last_db = -80.0
        self._last_inference_ms = 0.0
        self._state = "STOPPED"
        self._error = ""

        self._in_sr = 48000
        self._out_sr = 48000
        self._out_channels = 2
        self._out_device = -1

    def get_telemetry(self) -> EngineTelemetry:
        dn_active = bool(self.denoise_enabled and self.denoiser is not None and self.denoiser.is_ready)
        return EngineTelemetry(
            running=self._running,
            db=self._last_db,
            similarity=self._current_similarity,
            gate_open=self._gate_open,
            gain=self._current_gain,
            state=self._state,
            inference_ms=self._last_inference_ms,
            denoise_active=dn_active,
            monitor_active=(self._monitor_enabled and self._mon_stream is not None),
            error=self._error,
        )

    def set_monitor(self, enabled: bool, monitor_device: int = -1) -> None:
        """Toggle 'Hear Yourself' headphone monitor live without interrupting Discord output!"""
        with self._mon_lock:
            if monitor_device >= 0:
                self._monitor_device = monitor_device
            self._monitor_enabled = enabled
            self._close_monitor_stream_locked()
            if enabled and self._running and self._monitor_device >= 0:
                # Avoid opening duplicate stream if primary output is already the exact same speaker
                if self._monitor_device != self._out_device:
                    self._open_monitor_stream_locked()

    def _open_monitor_stream_locked(self) -> None:
        if self._monitor_device < 0:
            return
        try:
            m_info = sd.query_devices(self._monitor_device)
            self._mon_sr = int(m_info["default_samplerate"])
            self._mon_channels = min(2, max(1, int(m_info["max_output_channels"])))
            self._mon_fifo = _SampleFIFO(max(96000, self._mon_sr * 2))
            self._mon_stream = sd.OutputStream(
                device=self._monitor_device,
                channels=self._mon_channels,
                samplerate=self._mon_sr,
                blocksize=0,
                dtype="float32",
                callback=self._monitor_callback,
            )
            self._mon_stream.start()
        except Exception:
            self._mon_stream = None

    def _close_monitor_stream_locked(self) -> None:
        if self._mon_stream is not None:
            try:
                self._mon_stream.abort()
                self._mon_stream.close()
            except Exception:
                pass
            self._mon_stream = None
        self._mon_fifo.clear()

    def start(self, input_device: int, output_device: int, monitor_device: int = -1) -> None:
        self.stop()
        self._error = ""
        self._stop_event.clear()

        in_info = sd.query_devices(input_device)
        out_info = sd.query_devices(output_device)
        self._in_sr = int(in_info["default_samplerate"])
        self._out_sr = int(out_info["default_samplerate"])
        self._out_channels = min(2, max(1, int(out_info["max_output_channels"])))
        self._out_device = output_device
        if monitor_device >= 0:
            self._monitor_device = monitor_device

        if self.denoiser is not None and self.denoiser.is_ready:
            self.denoiser.reset()

        self._delay_fifo = _SampleFIFO(96000)
        self._out_fifo = _SampleFIFO(max(96000, self._out_sr * 2))
        for q in (self._raw_queue, self._ai_queue):
            while not q.empty():
                try:
                    q.get_nowait()
                except queue.Empty:
                    break

        self._current_similarity = 0.0
        self._last_user_match_time = 0.0
        self._last_above_db_time = 0.0
        self._foreign_streak = 0
        self._gate_open = False
        self._current_gain = 0.0
        self._last_db = -80.0
        self._state = "SILENCE"

        try:
            self._in_stream = sd.InputStream(
                device=input_device,
                channels=1,
                samplerate=self._in_sr,
                blocksize=0,
                dtype="float32",
                callback=self._input_callback,
            )
            self._out_stream = sd.OutputStream(
                device=output_device,
                channels=self._out_channels,
                samplerate=self._out_sr,
                blocksize=0,
                dtype="float32",
                callback=self._output_callback,
            )
            self._running = True
            self._dsp_thread = threading.Thread(target=self._dsp_loop, daemon=True)
            self._verify_thread = threading.Thread(target=self._verify_loop, daemon=True)
            self._dsp_thread.start()
            self._verify_thread.start()
            self._out_stream.start()
            self._in_stream.start()

            with self._mon_lock:
                if self._monitor_enabled and self._monitor_device >= 0 and self._monitor_device != self._out_device:
                    self._open_monitor_stream_locked()
        except Exception as exc:
            self._error = str(exc)
            self.stop()
            raise

    def stop(self) -> None:
        self._running = False
        self._stop_event.set()
        with self._mon_lock:
            self._close_monitor_stream_locked()
        for stream in (self._in_stream, self._out_stream):
            if stream is not None:
                try:
                    stream.abort()
                    stream.close()
                except Exception:
                    pass
        self._in_stream = None
        self._out_stream = None
        for th in (self._dsp_thread, self._verify_thread):
            if th is not None and th.is_alive():
                th.join(timeout=1.0)
        self._dsp_thread = None
        self._verify_thread = None
        self._gate_open = False
        self._current_gain = 0.0
        self._state = "STOPPED"

    def _input_callback(self, indata, frames, time_info, status):
        if not self._running:
            return
        mono = indata[:, 0].copy() if indata.ndim > 1 else indata.copy()
        if self._raw_queue.qsize() < 35:
            self._raw_queue.put_nowait(mono)

    def _output_callback(self, outdata, frames, time_info, status):
        block = self._out_fifo.read(frames)
        if self._out_channels == 1:
            outdata[:, 0] = block
        else:
            outdata[:, 0] = block
            outdata[:, 1] = block

    def _monitor_callback(self, outdata, frames, time_info, status):
        block = self._mon_fifo.read(frames)
        if self._mon_channels == 1:
            outdata[:, 0] = block
        else:
            outdata[:, 0] = block
            outdata[:, 1] = block

    def _dsp_loop(self):
        """Runs streaming DeepFilterNet (when ON), dB gate, lookahead buffer, and smooth gain envelope."""
        prev_dn_state = False
        while not self._stop_event.is_set():
            try:
                raw_mono = self._raw_queue.get_nowait()
            except queue.Empty:
                time.sleep(0.004)
                continue

            use_dn = bool(self.denoise_enabled and self.denoiser is not None and self.denoiser.is_ready)
            if use_dn != prev_dn_state:
                if use_dn and self.denoiser is not None:
                    self.denoiser.reset()
                self._delay_fifo.clear()
                prev_dn_state = use_dn

            if use_dn and self.denoiser is not None:
                work_mono, work_sr = self.denoiser.process(raw_mono, self._in_sr)
                if work_mono.size == 0:
                    continue
            else:
                work_mono, work_sr = raw_mono, self._in_sr

            now = time.perf_counter()
            db = compute_db(work_mono)
            self._last_db = db

            above_db = db >= self.db_threshold
            if above_db:
                self._last_above_db_time = now

            if self._ai_queue.qsize() < 40:
                self._ai_queue.put_nowait((work_mono, work_sr, now, above_db))

            target_delay_samples = int(work_sr * (self.lookahead_ms / 1000.0))
            self._delay_fifo.write(work_mono)
            avail = self._delay_fifo.available()
            if avail <= target_delay_samples:
                delayed = np.zeros(len(work_mono), dtype=np.float32)
            else:
                excess = avail - target_delay_samples - len(work_mono)
                if excess > 0:
                    self._delay_fifo.read(excess)
                delayed = self._delay_fifo.read(len(work_mono))

            hold_sec = self.hold_ms / 1000.0
            recently_above_db = (now - self._last_above_db_time) <= hold_sec
            recently_matched_user = (now - self._last_user_match_time) <= hold_sec

            if self.force_mute:
                target_open = False
                self._state = "MUTED"
            elif self.bypass:
                target_open = True
                self._state = "BYPASS"
            elif not self.speaker_engine.has_profile:
                target_open = recently_above_db
                self._state = "NO_PROFILE" if recently_above_db else "SILENCE"
            else:
                if not recently_above_db:
                    target_open = False
                    self._state = "SILENCE"
                elif recently_matched_user and self._foreign_streak < 3:
                    target_open = True
                    self._state = "USER"
                else:
                    target_open = False
                    self._state = "FOREIGN" if above_db else "SILENCE"

            self._gate_open = target_open

            target_gain = 1.0 if target_open else 0.0
            n = len(delayed)
            if target_gain > self._current_gain:
                step = 1.0 / max(1.0, 0.015 * work_sr)
                gains = np.minimum(1.0, self._current_gain + step * np.arange(1, n + 1, dtype=np.float32))
            elif target_gain < self._current_gain:
                step = 1.0 / max(1.0, 0.045 * work_sr)
                gains = np.maximum(0.0, self._current_gain - step * np.arange(1, n + 1, dtype=np.float32))
            else:
                gains = np.full(n, target_gain, dtype=np.float32)

            self._current_gain = float(gains[-1])
            makeup = float(10.0 ** (self.output_gain_db / 20.0))
            processed = np.clip(delayed * gains * makeup, -1.0, 1.0)

            # 1. Write to Primary Output (Discord CABLE Input)
            out_chunk = _resample_fast(processed, work_sr, self._out_sr)
            max_out_buf = int(self._out_sr * 0.14)
            if self._out_fifo.available() > max_out_buf:
                self._out_fifo.read(self._out_fifo.available() - int(self._out_sr * 0.05))
            self._out_fifo.write(out_chunk)

            # 2. Write to Optional Live Headphone Monitor ("Hear Yourself")
            if self._monitor_enabled and self._mon_stream is not None:
                mon_chunk = _resample_fast(processed, work_sr, self._mon_sr)
                max_mon_buf = int(self._mon_sr * 0.14)
                if self._mon_fifo.available() > max_mon_buf:
                    self._mon_fifo.read(self._mon_fifo.available() - int(self._mon_sr * 0.05))
                self._mon_fifo.write(mon_chunk)

    def _verify_loop(self):
        ring_len = int(MODEL_SAMPLE_RATE * 1.20)
        min_samples = int(MODEL_SAMPLE_RATE * 0.22)
        speech_ring = np.zeros(ring_len, dtype=np.float32)
        ring_filled = 0
        last_speech_t = 0.0
        last_infer_t = 0.0

        while not self._stop_event.is_set():
            got_any = False
            while True:
                try:
                    mono, src_sr, ts, above_db = self._ai_queue.get_nowait()
                    got_any = True
                except queue.Empty:
                    break

                if above_db:
                    if ts - last_speech_t > 0.90:
                        ring_filled = 0
                    last_speech_t = ts
                    chunk_16k = _resample_fast(mono, src_sr, MODEL_SAMPLE_RATE)
                    n = len(chunk_16k)
                    if n >= ring_len:
                        speech_ring[:] = chunk_16k[-ring_len:]
                        ring_filled = ring_len
                    elif n > 0:
                        speech_ring[:-n] = speech_ring[n:]
                        speech_ring[-n:] = chunk_16k
                        ring_filled = min(ring_len, ring_filled + n)

            now = time.perf_counter()
            if (now - last_speech_t) > 0.90:
                self._current_similarity = 0.0
                self._foreign_streak = 0
                ring_filled = 0

            if (
                self.speaker_engine.has_profile
                and not self.bypass
                and not self.force_mute
                and ring_filled >= min_samples
                and (now - last_speech_t) <= 0.45
                and (now - last_infer_t) >= 0.060
            ):
                last_infer_t = now
                t0 = time.perf_counter()
                score = self.speaker_engine.score_audio(speech_ring[-ring_filled:])
                self._last_inference_ms = (time.perf_counter() - t0) * 1000.0

                if score is not None:
                    self._current_similarity = score
                    dur_sec = ring_filled / float(MODEL_SAMPLE_RATE)
                    short_bonus = 0.05 if dur_sec < 0.50 else 0.0
                    open_thr = max(0.15, self.match_threshold - short_bonus)
                    close_thr = max(0.12, open_thr - 0.08)

                    if score >= open_thr:
                        self._last_user_match_time = time.perf_counter()
                        self._foreign_streak = 0
                    elif self._gate_open and score >= close_thr:
                        self._last_user_match_time = time.perf_counter()
                        self._foreign_streak = 0
                    else:
                        self._foreign_streak += 1
                        if self._foreign_streak >= 3:
                            self._last_user_match_time = 0.0

            if not got_any:
                time.sleep(0.015)
