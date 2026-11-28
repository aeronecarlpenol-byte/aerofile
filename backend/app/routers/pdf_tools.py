"""
AEROFILE Backend — Advanced PDF Tools Router
Organization, optimization, editing, security, and metadata endpoints.
"""
from fastapi import APIRouter, HTTPException

from app.models.file_models import (
    BlankPagesRequest,
    CompressRequest,
    DeletePagesRequest,
    DuplicatePagesRequest,
    ExtractPagesRequest,
    JobResult,
    MetadataUpdateRequest,
    PageNumbersRequest,
    ProtectPDFRequest,
    ReorderPagesRequest,
    RotateRequest,
    SplitRequest,
    UnlockPDFRequest,
    WatermarkRequest,
)
from app.services.file_service import get_file_path, get_session
from app.services.pdf_service import (
    add_blank_pages,
    add_page_numbers,
    add_watermark,
    compress_pdf,
    delete_pages,
    duplicate_pages,
    extract_pages,
    get_page_count,
    get_pdf_metadata,
    protect_pdf,
    reorder_pages,
    rotate_pages,
    split_pdf,
    unlock_pdf,
    update_pdf_metadata,
)
from app.utils.exceptions import ConversionError, SessionNotFoundError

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


def _pdf_result(job_id: str, out_path, filename: str, warnings: list[str] | None = None) -> JobResult:
    return JobResult(
        job_id=job_id,
        output_filename=filename,
        output_format="pdf",
        size_bytes=out_path.stat().st_size,
        page_count=get_page_count(out_path),
        download_url=f"/api/download/{job_id}",
        warnings=warnings or [],
    )


@router.post("/rotate", response_model=JobResult)
async def rotate_pdf_pages(req: RotateRequest):
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_path = rotate_pages(pdf_path, req.pages, req.angle)
        return _pdf_result(job_id, out_path, f"rotated_{meta.original_name}")
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.post("/delete-pages", response_model=JobResult)
async def delete_pdf_pages(req: DeletePagesRequest):
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_path = delete_pages(pdf_path, req.pages)
        return _pdf_result(job_id, out_path, f"edited_{meta.original_name}")
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.post("/extract", response_model=JobResult)
async def extract_pdf_pages(req: ExtractPagesRequest):
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_path = extract_pages(pdf_path, req.pages)
        return _pdf_result(job_id, out_path, f"extracted_{meta.original_name}")
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.post("/reorder", response_model=JobResult)
async def reorder_pdf_pages(req: ReorderPagesRequest):
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_path = reorder_pages(pdf_path, req.page_order)
        return _pdf_result(job_id, out_path, f"reordered_{meta.original_name}")
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.post("/duplicate", response_model=JobResult)
async def duplicate_pdf_pages(req: DuplicatePagesRequest):
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_path = duplicate_pages(pdf_path, req.pages)
        return _pdf_result(job_id, out_path, f"duplicated_{meta.original_name}")
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.post("/split")
async def split_pdf_endpoint(req: SplitRequest):
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_paths, zip_path = split_pdf(pdf_path, req.split_at_pages)
        parts = [
            {
                "part": i + 1,
                "filename": p.name,
                "size_bytes": p.stat().st_size,
                "page_count": get_page_count(p),
                "download_url": f"/api/download/{job_id}/{p.name}",
            }
            for i, p in enumerate(out_paths)
        ]
        return {
            "job_id": job_id,
            "parts": parts,
            "zip_download_url": f"/api/download/{job_id}/{zip_path.name}",
        }
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.post("/compress", response_model=JobResult)
async def compress_pdf_endpoint(req: CompressRequest):
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    orig_size = pdf_path.stat().st_size
    try:
        job_id, out_path = compress_pdf(pdf_path, req.quality, req.preset)
        new_size = out_path.stat().st_size
        savings_pct = round((1 - new_size / orig_size) * 100, 1) if orig_size > 0 else 0
        warn = (
            [f"Compressed from {orig_size // 1024} KB to {new_size // 1024} KB ({savings_pct}% saved)."]
            if savings_pct > 0
            else ["Compression had minimal effect — file may already be optimised."]
        )
        return _pdf_result(job_id, out_path, f"compressed_{meta.original_name}", warn)
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.post("/page-numbers", response_model=JobResult)
async def add_page_numbers_endpoint(req: PageNumbersRequest):
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_path = add_page_numbers(pdf_path, req.position, req.start_number)
        return _pdf_result(job_id, out_path, f"numbered_{meta.original_name}")
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.post("/watermark", response_model=JobResult)
async def add_watermark_endpoint(req: WatermarkRequest):
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_path = add_watermark(pdf_path, req.text, req.opacity)
        return _pdf_result(job_id, out_path, f"watermarked_{meta.original_name}")
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.post("/blank-pages", response_model=JobResult)
async def add_blank_pages_endpoint(req: BlankPagesRequest):
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_path = add_blank_pages(pdf_path, req.insert_at, req.count)
        return _pdf_result(job_id, out_path, f"expanded_{meta.original_name}")
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.post("/protect", response_model=JobResult)
async def protect_pdf_endpoint(req: ProtectPDFRequest):
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_path = protect_pdf(
            pdf_path, req.password, req.allow_printing, req.allow_copying
        )
        return JobResult(
            job_id=job_id,
            output_filename=f"protected_{meta.original_name}",
            output_format="pdf",
            size_bytes=out_path.stat().st_size,
            page_count=None,
            download_url=f"/api/download/{job_id}",
            warnings=["PDF encrypted with password protection."],
        )
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.post("/unlock", response_model=JobResult)
async def unlock_pdf_endpoint(req: UnlockPDFRequest):
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_path = unlock_pdf(pdf_path, req.password)
        return _pdf_result(job_id, out_path, f"unlocked_{meta.original_name}")
    except ConversionError as e:
        raise HTTPException(422, e.message)


@router.get("/metadata/{session_id}/{file_id}")
async def get_pdf_metadata_endpoint(session_id: str, file_id: str):
    _, pdf_path = _resolve_pdf(session_id, file_id)
    try:
        return get_pdf_metadata(pdf_path)
    except Exception as e:
        raise HTTPException(422, f"Failed to read metadata: {e}")


@router.post("/metadata", response_model=JobResult)
async def update_pdf_metadata_endpoint(req: MetadataUpdateRequest):
    meta, pdf_path = _resolve_pdf(req.session_id, req.file_id)
    try:
        job_id, out_path = update_pdf_metadata(
            pdf_path, req.title, req.author, req.subject, req.keywords
        )
        return _pdf_result(job_id, out_path, f"metadata_{meta.original_name}")
    except ConversionError as e:
        raise HTTPException(422, e.message)
