"""
AEROFILE Backend — Universal Format Detection, Image Tools & Data Tools Router
"""
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.config import settings
from app.engines.convert import get_conversion_engine
from app.engines.convert.DataConverter import format_json_text, format_xml_text
from app.engines.convert.ImageConverter import extract_image_metadata, image_tool_transform
from app.services.file_service import get_file_path, get_session
from app.utils.exceptions import ConversionError, SessionNotFoundError
from app.utils.validators import inspect_file_format

router = APIRouter(prefix="/api", tags=["tools"])


class ImageToolRequest(BaseModel):
    session_id: str
    file_id: str
    output_format: str = "png"
    quality: int = Field(default=85, ge=1, le=100)
    width: Optional[int] = Field(default=None, ge=1, le=16384)
    height: Optional[int] = Field(default=None, ge=1, le=16384)
    preserve_aspect_ratio: bool = True
    rotate_angle: int = Field(default=0)
    crop_left: Optional[int] = Field(default=None, ge=0)
    crop_top: Optional[int] = Field(default=None, ge=0)
    crop_right: Optional[int] = Field(default=None, ge=1)
    crop_bottom: Optional[int] = Field(default=None, ge=1)


class ImageMetadataRequest(BaseModel):
    session_id: str
    file_id: str


class DataToolRequest(BaseModel):
    operation: str = Field(description="format_json | validate_json | format_xml | validate_xml")
    content: str
    indent: int = Field(default=2, ge=0, le=8)


@router.post("/detect")
async def detect_format(file: UploadFile = File(...)):
    """Inspect magic bytes & extension without persisting the file."""
    header = await file.read(1024)
    info = inspect_file_format(header, file.filename or "unnamed")
    engine = get_conversion_engine()
    matrix = engine.registry.get_conversion_matrix()
    detected = info["detected_format"]
    recommended = matrix.get(detected, []) if detected else []
    info["recommended_outputs"] = recommended
    info["is_supported"] = bool(recommended)
    if not recommended and detected:
        info["warnings"].append(
            f"Format '{detected.upper()}' is recognized, but no server-side converter is active for it in this runtime."
        )
    elif not detected:
        info["warnings"].append("Unsupported or unrecognized file format.")
    return info


@router.post("/tools/image/transform")
async def transform_image(req: ImageToolRequest):
    """Compress, resize, crop, rotate, or optimize a session image."""
    try:
        session = get_session(req.session_id)
        meta = next((f for f in session.files if f.file_id == req.file_id), None)
        if not meta:
            raise HTTPException(status_code=404, detail="File not found in session.")
        src_path = get_file_path(req.session_id, req.file_id)

        job_id = str(uuid.uuid4())
        jdir = settings.TEMP_DIR / "jobs" / job_id
        jdir.mkdir(parents=True, exist_ok=True)
        fmt = req.output_format.lower()
        out_name = f"{Path(meta.original_name).stem}_edited.{fmt}"
        out_path = jdir / out_name

        crop_box = None
        if all(v is not None for v in (req.crop_left, req.crop_top, req.crop_right, req.crop_bottom)):
            crop_box = (req.crop_left, req.crop_top, req.crop_right, req.crop_bottom)  # type: ignore

        image_tool_transform(
            src_path=src_path,
            out_path=out_path,
            target_fmt=fmt,
            quality=req.quality,
            width=req.width,
            height=req.height,
            preserve_aspect_ratio=req.preserve_aspect_ratio,
            rotate_angle=req.rotate_angle,
            crop_box=crop_box,
        )
        return {
            "job_id": job_id,
            "output_filename": out_name,
            "output_format": fmt,
            "size_bytes": out_path.stat().st_size,
            "download_url": f"/api/download/{job_id}",
        }
    except SessionNotFoundError as e:
        raise HTTPException(status_code=404, detail=e.message)
    except ConversionError as e:
        raise HTTPException(status_code=422, detail=e.message)


@router.post("/tools/image/metadata")
async def get_image_metadata(req: ImageMetadataRequest):
    """Extract dimensions, format, color mode, transparency, and EXIF metadata."""
    try:
        get_session(req.session_id)
        src_path = get_file_path(req.session_id, req.file_id)
        return extract_image_metadata(src_path)
    except SessionNotFoundError as e:
        raise HTTPException(status_code=404, detail=e.message)
    except ConversionError as e:
        raise HTTPException(status_code=422, detail=e.message)


@router.post("/tools/data/process")
async def process_data_tool(req: DataToolRequest):
    """Stateless JSON/XML formatter and validator."""
    op = req.operation.lower()
    if op in ("format_json", "validate_json"):
        return format_json_text(req.content, indent=req.indent)
    if op in ("format_xml", "validate_xml"):
        return format_xml_text(req.content)
    raise HTTPException(status_code=400, detail=f"Unsupported data tool operation: {req.operation}")
