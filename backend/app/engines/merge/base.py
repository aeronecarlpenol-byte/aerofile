"""
AEROFILE — Universal Merge Engine Base Interfaces
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional


@dataclass
class MergeFileItem:
    """Represents a validated file queued for merging."""
    file_id: str
    path: Path
    original_name: str
    detected_type: str
    size_bytes: int
    page_count: Optional[int] = None


@dataclass
class MergeOptions:
    """Format-agnostic and format-specific options passed to handlers."""
    output_format: str = "pdf"
    page_operations: list[Any] = field(default_factory=list)
    deleted_pages: list[Any] = field(default_factory=list)
    # PDF
    preserve_bookmarks: bool = True
    preserve_metadata: bool = True
    # Images
    image_quality: int = 92
    image_orientation: str = "auto"   # auto | portrait | landscape
    image_sizing: str = "original"    # original | fit_a4 | match_first
    # Documents
    add_section_breaks: bool = True
    preserve_styles: bool = True
    # Spreadsheets
    csv_delimiter: str = ","
    worksheet_mode: str = "separate"  # separate | append
    # Presentations
    preserve_layouts: bool = True
    # Audio / Video
    audio_bitrate: str = "192k"
    audio_sample_rate: int = 44100
    audio_channels: int = 2
    video_resolution: str = "original"
    video_codec: str = "h264"
    video_quality: int = 23


@dataclass
class ValidationReport:
    """Result of pre-merge validation."""
    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    duplicates: list[str] = field(default_factory=list)
    handler_name: Optional[str] = None
    recommended_output_format: Optional[str] = None
    supported_output_formats: list[str] = field(default_factory=list)


@dataclass
class MergeResult:
    """Result returned by a merge handler and verified by MergeEngine."""
    job_id: str
    output_path: Path
    output_filename: str
    output_format: str
    size_bytes: int
    page_count: Optional[int] = None
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseMergeHandler(ABC):
    """
    Contract that every format-specific merge handler must implement.
    Methods match the Universal Merge Engine specification:
      - can_handle(files)
      - validate(files)
      - configure(options)
      - merge(files, options)
      - get_output_metadata(result)
    """

    name: str = "base"
    category: str = "general"
    supported_input_types: set[str] = set()
    supported_output_formats: list[str] = []

    @classmethod
    def is_available(cls) -> bool:
        """
        Return True only if all runtime dependencies for this handler
        are installed and functional.
        """
        return True

    @classmethod
    def unavailable_reason(cls) -> Optional[str]:
        """Human-readable reason if is_available() is False."""
        return None

    @abstractmethod
    def can_handle(self, files: list[MergeFileItem], output_format: Optional[str] = None) -> bool:
        """Return True if this handler can merge the provided list of files."""

    @abstractmethod
    def validate(self, files: list[MergeFileItem], options: MergeOptions) -> ValidationReport:
        """Validate file integrity, format compatibility, and options before merging."""

    def configure(self, options: MergeOptions) -> MergeOptions:
        """Normalize and apply handler-specific defaults to MergeOptions."""
        if not options.output_format and self.supported_output_formats:
            options.output_format = self.supported_output_formats[0]
        return options

    @abstractmethod
    def merge(
        self,
        files: list[MergeFileItem],
        options: MergeOptions,
        output_dir: Path,
        job_id: str,
    ) -> MergeResult:
        """Execute the merge and write the output into output_dir."""

    def get_output_metadata(self, result: MergeResult) -> dict[str, Any]:
        """Verify and return metadata for the generated output file."""
        return {
            "handler": self.name,
            "category": self.category,
            "filename": result.output_filename,
            "format": result.output_format,
            "size_bytes": result.size_bytes,
            "page_count": result.page_count,
            **result.metadata,
        }
