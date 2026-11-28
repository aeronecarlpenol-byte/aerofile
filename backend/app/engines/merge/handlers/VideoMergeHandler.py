"""
AEROFILE — Video Merge Handler
Concatenates MP4, MOV, MKV, and WEBM files using FFmpeg (auto-enabled when ffmpeg is on PATH).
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


class VideoMergeHandler(BaseMergeHandler):
    name = "video"
    category = "video"
    supported_input_types = {"mp4", "mov", "mkv", "webm"}
    supported_output_formats = ["mp4", "mkv", "mov", "webm"]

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
            errors.append("Video merging requires FFmpeg, which is not installed.")
        return ValidationReport(
            valid=len(errors) == 0,
            errors=errors,
            handler_name=self.name,
            recommended_output_format=files[0].detected_type.lower() if files else "mp4",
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
            raise ConversionError("Video merging requires FFmpeg.")

        fmt = (options.output_format or files[0].detected_type).lower()
        out_filename = f"merged.{fmt}"
        out_path = output_dir / out_filename

        concat_list = output_dir / "concat_list.txt"
        concat_list.write_text(
            "\n".join(f"file '{item.path.as_posix()}'" for item in files),
            encoding="utf-8",
        )

        cmd = [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", str(concat_list),
            "-c:v", "libx264" if options.video_codec == "h264" else "copy",
            "-crf", str(options.video_quality),
            "-c:a", "aac",
            str(out_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        concat_list.unlink(missing_ok=True)
        if proc.returncode != 0:
            raise ConversionError(f"FFmpeg video merge failed: {proc.stderr[-400:]}")

        return MergeResult(
            job_id=job_id,
            output_path=out_path,
            output_filename=out_filename,
            output_format=fmt,
            size_bytes=out_path.stat().st_size,
            metadata={"clip_count": len(files)},
        )
