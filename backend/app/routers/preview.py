"""
AEROFILE Backend — Preview Router
Generates page thumbnails for PDFs and images.
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.services.preview_service import get_pdf_page_thumbnail, get_image_thumbnail
from app.services.file_service import get_file_path, get_session
from app.utils.exceptions import ConversionError, SessionNotFoundError
from app.utils.validators import IMAGE_TYPES

router = APIRouter(prefix="/api", tags=["preview"])


@router.get("/preview/{session_id}/{file_id}/{page_index}")
async def get_page_preview(session_id: str, file_id: str, page_index: int = 0):
    """
    Get a PNG thumbnail for a specific page.
    page_index is 0-based.
    For non-PDF files the file is first (internally) converted.
    """
    try:
        session = get_session(session_id)
    except SessionNotFoundError as e:
        raise HTTPException(404, e.message)

    meta = next((f for f in session.files if f.file_id == file_id), None)
    if not meta:
        raise HTTPException(404, "File not found in session.")

    try:
        src_path = get_file_path(session_id, file_id)
    except FileNotFoundError:
        raise HTTPException(404, "File not found on disk.")

    try:
        if meta.detected_type == "pdf":
            png_bytes = get_pdf_page_thumbnail(src_path, page_index)
        elif meta.detected_type in IMAGE_TYPES:
            if page_index > 0:
                raise HTTPException(400, "Images have only one page (page 0).")
            png_bytes = get_image_thumbnail(src_path)
        else:
            # Convert to PDF first, then render
            from app.services.convert_service import to_pdf
            _, pdf_path = to_pdf(src_path, meta.detected_type)
            png_bytes = get_pdf_page_thumbnail(pdf_path, page_index)

        return Response(content=png_bytes, media_type="image/png")
    except ConversionError as e:
        raise HTTPException(422, e.message)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Preview generation failed: {e}")
