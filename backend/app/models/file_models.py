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
    TXT   = "txt"
    RTF   = "rtf"
    ODT   = "odt"
    ODP   = "odp"


class OutputFormat(str, Enum):
    PDF  = "pdf"
    DOCX = "docx"
    TXT  = "txt"
    PNG  = "png"
    JPG  = "jpg"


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


class MergeRequest(BaseModel):
    session_id: str
    file_order: list[str]        # file_ids in desired order
    page_operations: list[PageOperation] = []
    output_format: OutputFormat = OutputFormat.PDF
    deleted_pages: list[PageOperation] = []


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
