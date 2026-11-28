"""
AEROFILE Backend — PDF Tools Router
Rotate, delete pages, split, compress.
"""
from fastapi import APIRouter, HTTPException
from pathlib import Path

from app.models.file_models import (
    RotateRequest, DeletePagesRequest, SplitRequest,
    CompressRequest, JobResult,
)
from app.services.pdf_service import (
    rotate_pages, delete_pages, split_pdf, compress_pdf, get_page_count
)
from app.services.file_service import get_file_path, get_session
from app.utils.exceptions import ConversionError, SessionNotFoundError
from app.config import settings

router = APIRouter(prefix="/api/pdf", tags=["pdf-tools"])


def _resolve_pdf(session_id: str, file_id: str) -> tuple:
    try:
        session = get_session(session_id)
    except SessionNotFoundError as e:
        raise HTTPException(404, e.message)
    meta = next((f for f in session.files if f.file_id == file_id), None)
    if not meta:
        raise HTTPException(404, f"File {file_id} not found in session.")
    if meta.detected_type != "pdf":
        raise HTTPException(422, f"File must be a PDF. Got: {meta.detected_type}")
    try:
        path = get_file_path(session_id, file_id)
    except FileNotFoundError:
        raise HTTPException(404, "PDF file not found on disk.")
    return meta, path


@router.post("/rotate", response_model=JobResult)
async def rotate_pdf_pages(req: RotateRequest):
    """Rotate specified pages (or all pages) of a PDF."""
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_path = rotate_pages(pdf_path, req.pages, req.angle)
        return JobResult(
            job_id=job_id,
            output_filename=f"rotated_{meta.original_name}",
            output_format="pdf",
            size_bytes=out_path.stat().st_size,
            page_count=get_page_count(out_path),
            download_url=f"/api/download/{job_id}",
        )
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.post("/delete-pages", response_model=JobResult)
async def delete_pdf_pages(req: DeletePagesRequest):
    """Delete specified pages from a PDF."""
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_path = delete_pages(pdf_path, req.pages)
        return JobResult(
            job_id=job_id,
            output_filename=f"edited_{meta.original_name}",
            output_format="pdf",
            size_bytes=out_path.stat().st_size,
            page_count=get_page_count(out_path),
            download_url=f"/api/download/{job_id}",
        )
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.post("/split")
async def split_pdf_endpoint(req: SplitRequest):
    """
    Split a PDF into multiple documents.
    split_at_pages: list of 1-based page numbers to split before.
    Example: [3, 6] on 10-page PDF → pages 1-2, 3-5, 6-10.
    """
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_paths = split_pdf(pdf_path, req.split_at_pages)
        parts = []
        for i, p in enumerate(out_paths):
            parts.append({
                "part": i + 1,
                "filename": p.name,
                "size_bytes": p.stat().st_size,
                "page_count": get_page_count(p),
                "download_url": f"/api/download/{job_id}/{p.name}",
            })
        return {"job_id": job_id, "parts": parts}
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.post("/compress", response_model=JobResult)
async def compress_pdf_endpoint(req: CompressRequest):
    """Compress a PDF by reducing embedded image quality."""
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    orig_size = pdf_path.stat().st_size
    try:
        job_id, out_path = compress_pdf(pdf_path, req.quality)
        new_size = out_path.stat().st_size
        savings_pct = round((1 - new_size / orig_size) * 100, 1) if orig_size > 0 else 0
        return JobResult(
            job_id=job_id,
            output_filename=f"compressed_{meta.original_name}",
            output_format="pdf",
            size_bytes=new_size,
            page_count=get_page_count(out_path),
            download_url=f"/api/download/{job_id}",
            warnings=(
                [f"Note: compressed to {new_size // 1024} KB (saved {savings_pct}%)."]
                if savings_pct > 0
                else ["Compression had minimal effect — file may already be optimised."]
            ),
        )
    except ConversionError as e:
        raise HTTPException(422, e.message)
