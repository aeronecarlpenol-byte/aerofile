"""
AEROFILE Backend — Convert Router
"""
from fastapi import APIRouter, HTTPException

from app.models.file_models import ConvertRequest, JobResult
from app.services.convert_service import to_pdf, pdf_page_to_image
from app.services.file_service import get_file_path, get_session
from app.utils.exceptions import ConversionError, SessionNotFoundError

router = APIRouter(prefix="/api", tags=["convert"])


@router.post("/convert", response_model=JobResult)
async def convert_file(request: ConvertRequest):
    """
    Convert a file to the requested output format.
    Supported targets: pdf, png, jpg.
    """
    try:
        session = get_session(request.session_id)
        file_meta = next(
            (f for f in session.files if f.file_id == request.file_id), None
        )
        if not file_meta:
            raise HTTPException(status_code=404, detail="File not found in session.")

        src_path = get_file_path(request.session_id, request.file_id)
        fmt = request.output_format.value

        if fmt == "pdf":
            job_id, out_path = to_pdf(src_path, file_meta.detected_type)
            out_name = src_path.stem + ".pdf"
        elif fmt in ("png", "jpg"):
            # Convert to PDF first if not already
            if file_meta.detected_type != "pdf":
                _, pdf_path = to_pdf(src_path, file_meta.detected_type)
            else:
                pdf_path = src_path
            job_id, out_path = pdf_page_to_image(
                pdf_path, page_index=0,
                output_format=fmt,
                quality=request.quality,
            )
            out_name = src_path.stem + f".{fmt}"
        else:
            raise HTTPException(status_code=400, detail=f"Output format '{fmt}' not supported for conversion.")

        import fitz
        page_count = None
        if fmt == "pdf":
            doc = fitz.open(str(out_path))
            page_count = doc.page_count
            doc.close()

        return JobResult(
            job_id=job_id,
            output_filename=out_name,
            output_format=fmt,
            size_bytes=out_path.stat().st_size,
            page_count=page_count,
            download_url=f"/api/download/{job_id}",
        )
    except SessionNotFoundError as e:
        raise HTTPException(status_code=404, detail=e.message)
    except ConversionError as e:
        raise HTTPException(status_code=422, detail=e.message)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Conversion failed: {e}")
