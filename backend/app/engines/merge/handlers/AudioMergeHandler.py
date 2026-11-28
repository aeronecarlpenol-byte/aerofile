"""
AEROFILE — Audio Merge Handler
Concatenates MP3, WAV, and FLAC files using FFmpeg (auto-enabled when ffmpeg is on PATH).
"""
import shutil
import subprocess
from pathlib import Path
from typing import Optional

from app.engines.merge.base import (
    BaseMergeHandler,
    MergeFileItem,
    MergeOptions,
    MergeResult,
    ValidationReport,
)
from app.utils.exceptions import ConversionError


class AudioMergeHandler(BaseMergeHandler):
    name = "audio"
    category = "audio"
    supported_input_types = {"mp3", "wav", "flac"}
    supported_output_formats = ["mp3", "wav", "flac"]

    @classmethod
    def is_available(cls) -> bool:
        return shutil.which("ffmpeg") is not None

    @classmethod
    def unavailable_reason(cls) -> Optional[str]:
        if not cls.is_available():
            return "FFmpeg binary is not installed on PATH."
        return None

    def can_handle(self, files: list[MergeFileItem], output_format: Optional[str] = None) -> bool:
        if not self.is_available() or not files:
            return False
        if output_format and output_format.lower() not in self.supported_output_formats:
            return False
        return all(f.detected_type.lower() in self.supported_input_types for f in files)

    def validate(self, files: list[MergeFileItem], options: MergeOptions) -> ValidationReport:
        errors: list[str] = []
        if not self.is_available():
            errors.append("Audio merging requires FFmpeg, which is not installed.")
        return ValidationReport(
            valid=len(errors) == 0,
            errors=errors,
            handler_name=self.name,
            recommended_output_format=files[0].detected_type.lower() if files else "mp3",
            supported_output_formats=list(self.supported_output_formats),
        )

    def merge(
        self,
        files: list[MergeFileItem],
        options: MergeOptions,
        output_dir: Path,
        job_id: str,
    ) -> MergeResult:
        if not self.is_available():
            raise ConversionError("Audio merging requires FFmpeg.")

        fmt = (options.output_format or files[0].detected_type).lower()
        out_filename = f"merged.{fmt}"
        out_path = output_dir / out_filename

        inputs: list[str] = []
        filter_parts: list[str] = []
        for idx, item in enumerate(files):
            inputs.extend(["-i", str(item.path)])
            filter_parts.append(f"[{idx}:a]")

        filter_complex = (
            "".join(filter_parts)
            + f"concat=n={len(files)}:v=0:a=1[outa]"
        )
        cmd = [
            "ffmpeg", "-y", *inputs,
            "-filter_complex", filter_complex,
            "-map", "[outa]",
            "-ar", str(options.audio_sample_rate),
            "-ac", str(options.audio_channels),
        ]
        if fmt == "mp3":
            cmd.extend(["-b:a", options.audio_bitrate])
        cmd.append(str(out_path))

        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise ConversionError(f"FFmpeg audio merge failed: {proc.stderr[-400:]}")

        return MergeResult(
            job_id=job_id,
            output_path=out_path,
            output_filename=out_filename,
            output_format=fmt,
            size_bytes=out_path.stat().st_size,
            metadata={"track_count": len(files)},
        )
