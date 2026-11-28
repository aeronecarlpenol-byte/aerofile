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
    ICO   = "ico"
    AVIF  = "avif"
    DOCX  = "docx"
    DOC   = "doc"
    PPTX  = "pptx"
    PPT   = "ppt"
    XLSX  = "xlsx"
    CSV   = "csv"
    TSV   = "tsv"
    TXT   = "txt"
    MD    = "md"
    RTF   = "rtf"
    JSON  = "json"
    XML   = "xml"
    HTML  = "html"
    SVG   = "svg"
    ODT   = "odt"
    ODP   = "odp"
    ODS   = "ods"
    ZIP   = "zip"
    TAR   = "tar"
    GZ    = "gz"
    MP3   = "mp3"
    WAV   = "wav"
    FLAC  = "flac"
    AAC   = "aac"
    OGG   = "ogg"
    M4A   = "m4a"
    OPUS  = "opus"
    MP4   = "mp4"
    MOV   = "mov"
    MKV   = "mkv"
    WEBM  = "webm"
    AVI   = "avi"


class OutputFormat(str, Enum):
    PDF  = "pdf"
    DOCX = "docx"
    TXT  = "txt"
    MD   = "md"
    HTML = "html"
    JSON = "json"
    XML  = "xml"
    RTF  = "rtf"
    CSV  = "csv"
    TSV  = "tsv"
    XLSX = "xlsx"
    ODS  = "ods"
    ODT  = "odt"
    PPTX = "pptx"
    PNG  = "png"
    JPG  = "jpg"
    WEBP = "webp"
    BMP  = "bmp"
    TIFF = "tiff"
    GIF  = "gif"
    ICO  = "ico"
    AVIF = "avif"
    ZIP  = "zip"
    TAR  = "tar"
    GZ   = "gz"
    MP3  = "mp3"
    WAV  = "wav"
    FLAC = "flac"
    AAC  = "aac"
    OGG  = "ogg"
    M4A  = "m4a"
    OPUS = "opus"
    MP4  = "mp4"
    MOV  = "mov"
    MKV  = "mkv"
    WEBM = "webm"
    AVI  = "avi"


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
    width: Optional[int] = Field(default=None, ge=1, le=16384)
    height: Optional[int] = Field(default=None, ge=1, le=16384)
    preserve_aspect_ratio: bool = True
    preserve_transparency: bool = True
    preserve_metadata: bool = True


class BatchConvertItem(BaseModel):
    file_id: str
    output_format: OutputFormat
    quality: int = Field(default=85, ge=1, le=100)
    width: Optional[int] = Field(default=None, ge=1, le=16384)
    height: Optional[int] = Field(default=None, ge=1, le=16384)
    preserve_aspect_ratio: bool = True
    preserve_transparency: bool = True
    preserve_metadata: bool = True


class BatchConvertRequest(BaseModel):
    session_id: str
    items: list[BatchConvertItem]


class SplitRequest(BaseModel):
    session_id: str
    file_id: str
    split_at_pages: list[int]    # 1-based page numbers to split before


class CompressRequest(BaseModel):
    session_id: str
    file_id: str
    quality: int = Field(default=75, ge=1, le=100)
    preset: str = Field(default="balanced")  # max_quality | balanced | smallest


class RotateRequest(BaseModel):
    session_id: str
    file_id: str
    pages: list[int]             # 1-based; empty = all pages
    angle: int = Field(default=90)   # 90, 180, 270


class DeletePagesRequest(BaseModel):
    session_id: str
    file_id: str
    pages: list[int]             # 1-based page numbers to delete


class ExtractPagesRequest(BaseModel):
    session_id: str
    file_id: str
    pages: list[int]             # 1-based page numbers to extract


class ReorderPagesRequest(BaseModel):
    session_id: str
    file_id: str
    page_order: list[int]        # 1-based page numbers in desired order


class DuplicatePagesRequest(BaseModel):
    session_id: str
    file_id: str
    pages: list[int]             # 1-based page numbers to duplicate


class PageNumbersRequest(BaseModel):
    session_id: str
    file_id: str
    position: str = Field(default="bottom_center")  # bottom_center | bottom_right | top_right
    start_number: int = Field(default=1, ge=1)


class WatermarkRequest(BaseModel):
    session_id: str
    file_id: str
    text: str = Field(min_length=1, max_length=120)
    opacity: float = Field(default=0.25, ge=0.05, le=0.9)


class BlankPagesRequest(BaseModel):
    session_id: str
    file_id: str
    insert_at: list[int] = []    # 1-based positions; empty = append 1 blank page at end
    count: int = Field(default=1, ge=1, le=20)


class ProtectPDFRequest(BaseModel):
    session_id: str
    file_id: str
    password: str = Field(min_length=1, max_length=128)
    allow_printing: bool = True
    allow_copying: bool = True


class UnlockPDFRequest(BaseModel):
    session_id: str
    file_id: str
    password: str = Field(min_length=1, max_length=128)


class MetadataUpdateRequest(BaseModel):
    session_id: str
    file_id: str
    title: Optional[str] = None
    author: Optional[str] = None
    subject: Optional[str] = None
    keywords: Optional[str] = None


class JobResult(BaseModel):
    job_id: str
    status: str = "done"
    output_filename: str
    output_format: str
    size_bytes: int
    page_count: Optional[int] = None
    download_url: str
    is_lossy: bool = False
    warnings: list[str] = []


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    code: int
