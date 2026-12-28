"""
VoiceLock v1.2 - Local AI Speaker Verification + 48kHz DeepFilterNet Denoiser
Supports:
  - Plus: WeSpeaker ResNet34 (fast, ~25 MB, ~15 ms)
  - Pro:  WeSpeaker ResNet293 LM (maximum accuracy, ~110 MB)
  - Noise Isolation: DeepFilterNet (DPDFNet2 48kHz HR ONNX, ~10 MB, ~4 ms/frame)
"""
from __future__ import annotations

import os
import urllib.request
from pathlib import Path
from typing import Callable, Optional

import numpy as np
import sherpa_onnx


MODEL_SAMPLE_RATE = 16000

MODEL_TIERS = {
    "plus": {
        "label": "Plus (ResNet34)",
        "filename": "wespeaker_en_voxceleb_resnet34.onnx",
        "profile_name": "voice_profile_plus.npz",
        "size_label": "~25 MB",
        "url": (
            "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
            "speaker-recongition-models/wespeaker_en_voxceleb_resnet34.onnx"
        ),
    },
    "pro": {
        "label": "Pro (ResNet293)",
        "filename": "wespeaker_en_voxceleb_resnet293_LM.onnx",
        "profile_name": "voice_profile_pro.npz",
        "size_label": "~110 MB",
        "url": (
            "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
            "speaker-recongition-models/wespeaker_en_voxceleb_resnet293_LM.onnx"
        ),
    },
}

DENOISER_INFO = {
    "label": "DeepFilterNet 48kHz",
    "filename": "dpdfnet2_48khz_hr.onnx",
    "size_label": "~10 MB",
    "url": (
        "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
        "speech-enhancement-models/dpdfnet2_48khz_hr.onnx"
    ),
}


def compute_db(audio: np.ndarray) -> float:
    """Compute RMS level in dBFS (clamped to [-80.0, 0.0])."""
    if audio.size == 0:
        return -80.0
    rms = float(np.sqrt(np.mean(np.square(audio, dtype=np.float64))))
    if rms < 1e-6:
        return -80.0
    db = 20.0 * np.log10(rms)
    return float(max(-80.0, min(0.0, db)))


def normalize_rms(audio: np.ndarray, target_rms: float = 0.125, max_gain: float = 25.0) -> np.ndarray:
    """Normalize speech slice to consistent volume (~-18 dBFS) so quiet/loud speech gives stable embeddings."""
    if audio.size == 0:
        return audio
    rms = float(np.sqrt(np.mean(np.square(audio, dtype=np.float64))))
    if rms < 1e-5:
        return audio
    gain = min(max_gain, target_rms / rms)
    return np.clip(audio * gain, -1.0, 1.0).astype(np.float32)


def download_file_atomic(
    url: str,
    dest_path: Path,
    min_bytes: int = 1_000_000,
    on_progress: Optional[Callable[[float], None]] = None,
) -> Path:
    """Download a model file atomically if missing."""
    if dest_path.exists() and dest_path.stat().st_size >= min_bytes:
        return dest_path

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.with_suffix(".onnx.part")

    def _reporthook(block_num: int, block_size: int, total_size: int):
        if on_progress is not None and total_size > 0:
            frac = min(1.0, (block_num * block_size) / float(total_size))
            on_progress(frac)

    urllib.request.urlretrieve(url, str(tmp_path), reporthook=_reporthook)
    os.replace(tmp_path, dest_path)
    return dest_path


def ensure_model_downloaded(
    tier: str,
    model_path: Path,
    on_progress: Optional[Callable[[float], None]] = None,
) -> Path:
    return download_file_atomic(MODEL_TIERS[tier]["url"], model_path, min_bytes=10_000_000, on_progress=on_progress)


def ensure_denoiser_downloaded(
    denoiser_path: Path,
    on_progress: Optional[Callable[[float], None]] = None,
) -> Path:
    return download_file_atomic(DENOISER_INFO["url"], denoiser_path, min_bytes=5_000_000, on_progress=on_progress)


class StreamingDeepFilterDenoiser:
    """48 kHz High-Resolution Streaming DeepFilterNet (DPDFNet2) via sherpa-onnx C++ runtime."""

    def __init__(self, model_path: str | Path, num_threads: int = 2):
        self.model_path = Path(model_path)
        self.num_threads = num_threads
        self.denoiser: Optional[sherpa_onnx.OnlineSpeechDenoiser] = None
        if self.model_path.exists() and self.model_path.stat().st_size >= 5_000_000:
            self.initialize()

    @property
    def is_ready(self) -> bool:
        return self.denoiser is not None

    def initialize(self) -> None:
        if not self.model_path.exists():
            raise FileNotFoundError(f"Denoiser model not found: {self.model_path}")
        dpdf = sherpa_onnx.OfflineSpeechDenoiserDpdfNetModelConfig(model=str(self.model_path))
        mcfg = sherpa_onnx.OfflineSpeechDenoiserModelConfig(
            dpdfnet=dpdf,
            num_threads=self.num_threads,
            provider="cpu",
        )
        ocfg = sherpa_onnx.OnlineSpeechDenoiserConfig(model=mcfg)
        self.denoiser = sherpa_onnx.OnlineSpeechDenoiser(ocfg)

    def reset(self) -> None:
        if self.denoiser is not None:
            self.denoiser.reset()

    def process(self, mono: np.ndarray, sample_rate: int) -> tuple[np.ndarray, int]:
        """Run streaming DeepFilterNet on mono float32 chunk; returns (clean_samples, out_sample_rate)."""
        if self.denoiser is None or mono.size == 0:
            return mono, sample_rate
        res = self.denoiser.run(np.ascontiguousarray(mono, dtype=np.float32), int(sample_rate))
        out = np.asarray(res.samples, dtype=np.float32)
        return out, int(res.sample_rate)


class SpeakerEngine:
    """Extracts speaker embeddings via sherpa-onnx and matches against the active tier's voice profile."""

    def __init__(self, model_path: str | Path, profile_path: str | Path, tier: str = "plus", num_threads: int = 2):
        self.tier = tier if tier in MODEL_TIERS else "plus"
        self.model_path = Path(model_path)
        self.profile_path = Path(profile_path)
        self.num_threads = num_threads
        self.extractor: Optional[sherpa_onnx.SpeakerEmbeddingExtractor] = None
        self.dim: int = 256

        self.embeddings: Optional[np.ndarray] = None
        self.centroid: Optional[np.ndarray] = None
        self.calibrated_db: Optional[float] = None

        if self.model_path.exists() and self.model_path.stat().st_size > 10_000_000:
            self.initialize_model()

    def switch_tier(self, tier: str, model_path: str | Path, profile_path: str | Path) -> bool:
        self.tier = tier if tier in MODEL_TIERS else "plus"
        self.model_path = Path(model_path)
        self.profile_path = Path(profile_path)
        self.extractor = None
        self.embeddings = None
        self.centroid = None
        self.calibrated_db = None

        if self.model_path.exists() and self.model_path.stat().st_size > 10_000_000:
            self.initialize_model()
            return True
        return False

    @property
    def is_ready(self) -> bool:
        return self.extractor is not None

    def initialize_model(self) -> None:
        if not self.model_path.exists():
            raise FileNotFoundError(f"Speaker model not found: {self.model_path}")
        cfg = sherpa_onnx.SpeakerEmbeddingExtractorConfig(
            model=str(self.model_path),
            num_threads=self.num_threads,
            debug=False,
            provider="cpu",
        )
        self.extractor = sherpa_onnx.SpeakerEmbeddingExtractor(cfg)
        self.dim = self.extractor.dim
        self.load_profile()

    @property
    def has_profile(self) -> bool:
        return self.embeddings is not None and len(self.embeddings) > 0

    @property
    def sample_count(self) -> int:
        return 0 if self.embeddings is None else int(self.embeddings.shape[0])

    def extract_embedding(self, audio_16k: np.ndarray) -> Optional[np.ndarray]:
        if self.extractor is None or audio_16k.size < int(MODEL_SAMPLE_RATE * 0.20):
            return None
        wav = np.ascontiguousarray(normalize_rms(audio_16k), dtype=np.float32)
        stream = self.extractor.create_stream()
        stream.accept_waveform(sample_rate=MODEL_SAMPLE_RATE, waveform=wav)
        stream.input_finished()
        if not self.extractor.is_ready(stream):
            return None
        emb = np.array(self.extractor.compute(stream), dtype=np.float32)
        norm = float(np.linalg.norm(emb))
        if norm < 1e-8 or not np.isfinite(norm):
            return None
        return emb / norm

    def enroll_from_audio(
        self,
        audio_16k: np.ndarray,
        append: bool = False,
        min_speech_db: float = -44.0,
    ) -> tuple[int, float]:
        wav = np.ascontiguousarray(audio_16k, dtype=np.float32)
        frame_len = int(MODEL_SAMPLE_RATE * 0.03)
        speech_chunks: list[np.ndarray] = []
        speech_dbs: list[float] = []

        for start in range(0, len(wav) - frame_len + 1, frame_len):
            frame = wav[start : start + frame_len]
            db = compute_db(frame)
            if db >= min_speech_db:
                speech_chunks.append(frame)
                speech_dbs.append(db)

        if not speech_chunks:
            return 0, -80.0

        active_audio = np.concatenate(speech_chunks)
        avg_db = float(np.percentile(speech_dbs, 65))

        new_embs: list[np.ndarray] = []
        for win_sec, hop_sec in ((1.4, 0.5), (0.7, 0.35)):
            win_len = int(MODEL_SAMPLE_RATE * win_sec)
            hop_len = int(MODEL_SAMPLE_RATE * hop_sec)
            if len(active_audio) < win_len:
                if win_sec == 0.7:
                    emb = self.extract_embedding(active_audio)
                    if emb is not None:
                        new_embs.append(emb)
            else:
                for start in range(0, len(active_audio) - win_len + 1, hop_len):
                    emb = self.extract_embedding(active_audio[start : start + win_len])
                    if emb is not None:
                        new_embs.append(emb)

        if not new_embs:
            return 0, avg_db

        new_arr = np.vstack(new_embs).astype(np.float32)
        if append and self.embeddings is not None and len(self.embeddings) > 0:
            all_embs = np.vstack([self.embeddings, new_arr])
        else:
            all_embs = new_arr

        if len(all_embs) > 60:
            all_embs = all_embs[-60:]

        self.embeddings = all_embs
        centroid = np.mean(all_embs, axis=0)
        c_norm = float(np.linalg.norm(centroid))
        self.centroid = (centroid / c_norm).astype(np.float32) if c_norm > 1e-8 else all_embs[0]
        self.calibrated_db = avg_db
        self.save_profile()
        return len(new_embs), avg_db

    def score_audio(self, audio_16k: np.ndarray) -> Optional[float]:
        if not self.has_profile or self.centroid is None or self.embeddings is None:
            return None
        emb = self.extract_embedding(audio_16k)
        if emb is None:
            return None

        centroid_sim = float(np.dot(emb, self.centroid))
        sims = np.dot(self.embeddings, emb)
        top_k = min(3, len(sims))
        top_sim = float(np.mean(np.sort(sims)[-top_k:]))

        combined = 0.40 * centroid_sim + 0.60 * top_sim
        return float(max(0.0, min(1.0, combined)))

    def save_profile(self) -> None:
        if self.embeddings is None or self.centroid is None:
            return
        self.profile_path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(
            self.profile_path,
            embeddings=self.embeddings,
            centroid=self.centroid,
            calibrated_db=np.array([self.calibrated_db if self.calibrated_db is not None else -22.0], dtype=np.float32),
        )

    def load_profile(self) -> bool:
        if not self.profile_path.exists():
            return False
        try:
            data = np.load(self.profile_path)
            embs = data["embeddings"].astype(np.float32)
            cent = data["centroid"].astype(np.float32)
            if embs.ndim == 2 and embs.shape[1] == self.dim and len(embs) > 0:
                self.embeddings = embs
                self.centroid = cent
                if "calibrated_db" in data:
                    self.calibrated_db = float(data["calibrated_db"][0])
                return True
        except Exception:
            pass
        return False

    def clear_profile(self) -> None:
        self.embeddings = None
        self.centroid = None
        self.calibrated_db = None
        if self.profile_path.exists():
            try:
                os.remove(self.profile_path)
            except OSError:
                pass
