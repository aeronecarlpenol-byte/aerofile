"""
AEROFILE Backend — Pydantic Models
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class FileType(str, Enum):
    PDF   = "pdf"
    PNG   = "png"
    JPG   = "jpg"
    JPEG  = "jpeg"
    WEBP  = "webp"
    BMP   = "bmp"
    GIF   = "gif"
    TIFF  = "tiff"
    DOCX  = "docx"
    DOC   = "doc"
    PPTX  = "pptx"
    PPT   = "ppt"
    XLSX  = "xlsx"
    CSV   = "csv"
    TXT   = "txt"
    RTF   = "rtf"
    ODT   = "odt"
    ODP   = "odp"
    MP3   = "mp3"
    WAV   = "wav"
    FLAC  = "flac"
    MP4   = "mp4"
    MOV   = "mov"
    MKV   = "mkv"
    WEBM  = "webm"


class OutputFormat(str, Enum):
    PDF  = "pdf"
    DOCX = "docx"
    TXT  = "txt"
    RTF  = "rtf"
    CSV  = "csv"
    XLSX = "xlsx"
    PPTX = "pptx"
    PNG  = "png"
    JPG  = "jpg"
    TIFF = "tiff"
    MP3  = "mp3"
    WAV  = "wav"
    FLAC = "flac"
    MP4  = "mp4"
    MOV  = "mov"
    MKV  = "mkv"
    WEBM = "webm"


class UploadedFile(BaseModel):
    file_id: str
    original_name: str
    detected_type: str
    size_bytes: int
    page_count: Optional[int] = None
    uploaded_at: datetime


class SessionInfo(BaseModel):
    session_id: str
    files: list[UploadedFile]
    total_size_bytes: int
    created_at: datetime
    expires_at: datetime


class UploadResponse(BaseModel):
    session_id: str
    files: list[UploadedFile]
    message: str = "Files uploaded successfully."


class PageOperation(BaseModel):
    file_id: str
    page_index: int              # 0-based
    rotation: int = Field(default=0, ge=0, le=270)  # 0,90,180,270


class MergeConfigOptions(BaseModel):
    """Format-specific configuration options for the Universal Merge Engine."""
    # PDF
    preserve_bookmarks: bool = True
    preserve_metadata: bool = True
    # Images
    image_quality: int = Field(default=92, ge=1, le=100)
    image_orientation: str = Field(default="auto")  # auto | portrait | landscape
    image_sizing: str = Field(default="original")   # original | fit_a4 | match_first
    # Documents (TXT / RTF / DOCX)
    add_section_breaks: bool = True
    preserve_styles: bool = True
    # Spreadsheets (CSV / XLSX)
    csv_delimiter: str = ","
    worksheet_mode: str = "separate"  # separate | append
    # Presentations (PPTX)
    preserve_layouts: bool = True
    # Audio / Video (FFmpeg)
    audio_bitrate: str = "192k"
    audio_sample_rate: int = 44100
    audio_channels: int = 2
    video_resolution: str = "original"  # original | 1080p | 720p
    video_codec: str = "h264"
    video_quality: int = Field(default=23, ge=0, le=51)  # CRF


class MergeRequest(BaseModel):
    session_id: str
    file_order: list[str]        # file_ids in desired order
    page_operations: list[PageOperation] = []
    output_format: OutputFormat = OutputFormat.PDF
    deleted_pages: list[PageOperation] = []
    options: MergeConfigOptions = Field(default_factory=MergeConfigOptions)


class MergeValidationRequest(BaseModel):
    session_id: str
    file_order: list[str]
    output_format: Optional[OutputFormat] = None
    options: MergeConfigOptions = Field(default_factory=MergeConfigOptions)


class ConvertRequest(BaseModel):
    session_id: str
    file_id: str
    output_format: OutputFormat
    quality: int = Field(default=85, ge=1, le=100)


class SplitRequest(BaseModel):
    session_id: str
    file_id: str
    split_at_pages: list[int]    # 1-based page numbers to split before


class CompressRequest(BaseModel):
    session_id: str
    file_id: str
    quality: int = Field(default=75, ge=1, le=100)


class RotateRequest(BaseModel):
    session_id: str
    file_id: str
    pages: list[int]             # 1-based; empty = all pages
    angle: int = Field(default=90)   # 90, 180, 270


class DeletePagesRequest(BaseModel):
    session_id: str
    file_id: str
    pages: list[int]             # 1-based page numbers to delete


class JobResult(BaseModel):
    job_id: str
    status: str = "done"
    output_filename: str
    output_format: str
    size_bytes: int
    page_count: Optional[int] = None
    download_url: str
    warnings: list[str] = []


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    code: int
