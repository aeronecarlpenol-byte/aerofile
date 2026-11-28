"""
AEROFILE — Audio & Video Converter
Gated strictly behind `has_ffmpeg()`. Never advertises audio/video pairs unless ffmpeg is installed.
"""
import shutil
import subprocess
from pathlib import Path
from typing import Optional

from app.utils.exceptions import ConversionError

AUDIO_EXTENSIONS = {"mp3", "wav", "flac", "aac", "ogg", "m4a", "opus"}
VIDEO_EXTENSIONS = {"mp4", "webm", "mov", "avi", "mkv"}


def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def convert_media(
    src_path: Path,
    src_type: str,
    target_fmt: str,
    out_path: Path,
    bitrate: Optional[str] = None,
    fps: Optional[int] = None,
    trim_start: Optional[float] = None,
    trim_duration: Optional[float] = None,
) -> Path:
    if not has_ffmpeg():
        raise ConversionError("Audio/Video conversion requires FFmpeg, which is not installed on this server.")

    tgt = target_fmt.lower()
    cmd = ["ffmpeg", "-y", "-i", str(src_path)]

    if trim_start is not None and trim_start >= 0:
        cmd.extend(["-ss", str(trim_start)])
    if trim_duration is not None and trim_duration > 0:
        cmd.extend(["-t", str(trim_duration)])

    if tgt in AUDIO_EXTENSIONS:
        cmd.append("-vn")
        if bitrate:
            cmd.extend(["-b:a", bitrate])
    elif tgt == "gif":
        rate = fps or 12
        cmd.extend(["-vf", f"fps={rate},scale=640:-1:flags=lanczos"])
    elif tgt in VIDEO_EXTENSIONS:
        if fps:
            cmd.extend(["-r", str(fps)])
        if bitrate:
            cmd.extend(["-b:v", bitrate])

    cmd.append(str(out_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if proc.returncode != 0 or not out_path.exists():
        raise ConversionError(f"FFmpeg conversion ({src_type} -> {tgt}) failed: {proc.stderr[-300:]}")
    return out_path
