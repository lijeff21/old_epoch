from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


ALLOWED_EXTENSIONS = {".wav", ".wave", ".aif", ".aiff", ".flac", ".ogg"}


@dataclass(frozen=True)
class AudioReadPolicy:
    allowed_root: Path
    max_bytes: int = 200 * 1024 * 1024  # 200MB


def _is_path_allowed(policy: AudioReadPolicy, path: Path) -> bool:
    try:
        resolved = path.expanduser().resolve(strict=True)
    except Exception:
        return False

    if resolved.suffix.lower() not in ALLOWED_EXTENSIONS:
        return False

    try:
        resolved.relative_to(policy.allowed_root)
    except Exception:
        return False

    try:
        if resolved.stat().st_size > policy.max_bytes:
            return False
    except Exception:
        return False

    return True


def analyze_audio_rhythm(deps: Any, audio_path: str, *, allowed_root: str) -> dict[str, Any]:
    """Compute lightweight rhythmic features from a local audio file.

    Notes:
    - This is intentionally conservative and local-first.
    - The file must be inside `allowed_root` and have an allowlisted extension.
    - Uses `librosa` when installed; otherwise returns a friendly error.
    """

    policy = AudioReadPolicy(allowed_root=Path(allowed_root).expanduser().resolve())
    path = Path(audio_path)
    if not _is_path_allowed(policy, path):
        return {
            "ok": False,
            "error": f"Audio path not allowed. Must be within {policy.allowed_root} and one of: {sorted(ALLOWED_EXTENSIONS)}",
        }

    try:
        import numpy as np
        import librosa
    except Exception as exc:
        return {
            "ok": False,
            "error": f"Audio analysis dependencies missing (librosa). Install engine requirements. ({exc})",
        }

    try:
        y, sr = librosa.load(str(path), sr=None, mono=True)
        duration_s = float(librosa.get_duration(y=y, sr=sr))

        # Tempo / beat tracking
        tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
        beat_times = librosa.frames_to_time(beats, sr=sr)
        bpm = float(tempo) if tempo is not None else None

        # Confidence proxy: how regular are beat intervals?
        bpm_conf = None
        if beat_times is not None and len(beat_times) >= 8:
            intervals = np.diff(beat_times)
            mean = float(np.mean(intervals)) if len(intervals) else 0.0
            std = float(np.std(intervals)) if len(intervals) else 0.0
            bpm_conf = float(max(0.0, 1.0 - (std / mean))) if mean > 0 else 0.0

        # Onset density
        onset_frames = librosa.onset.onset_detect(y=y, sr=sr)
        onset_times = librosa.frames_to_time(onset_frames, sr=sr)
        onset_density = float(len(onset_times) / duration_s) if duration_s > 0 else None

        # Swing proxy: ratio of successive beat intervals (captures long-short patterns).
        swing_p50 = None
        swing_p90 = None
        if beat_times is not None and len(beat_times) >= 8:
            intervals = np.diff(beat_times)
            ratios = []
            for a, b in zip(intervals[:-1], intervals[1:]):
                if a > 1e-6 and b > 1e-6:
                    ratios.append(float(max(a, b) / min(a, b)))
            if ratios:
                swing_p50 = float(np.percentile(ratios, 50))
                swing_p90 = float(np.percentile(ratios, 90))

        return {
            "ok": True,
            "duration_s": duration_s,
            "sr": int(sr),
            "bpm": bpm,
            "bpm_confidence": bpm_conf,
            "onset_density_per_s": onset_density,
            "swing_ratio_p50": swing_p50,
            "swing_ratio_p90": swing_p90,
        }
    except Exception as exc:
        return {
            "ok": False,
            "error": f"Audio analysis failed: {exc}",
        }

