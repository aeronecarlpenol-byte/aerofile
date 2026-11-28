"""
AEROFILE Backend — Merge Router
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.models.file_models import MergeRequest, JobResult
from app.services.merge_service import execute_merge
from app.utils.exceptions import (
    EmptyMergeError,
    ConversionError,
    SessionNotFoundError,
)

router = APIRouter(prefix="/api", tags=["merge"])


@router.post("/merge", response_model=JobResult)
async def merge_files(request: MergeRequest):
    """
    Merge multiple files (in any supported format) into a single PDF.
    Supports custom ordering, page rotation, and page deletion.
    """
    try:
        job_id, out_path, warnings = execute_merge(request)
        size = out_path.stat().st_size

        import fitz
        doc = fitz.open(str(out_path))
        page_count = doc.page_count
        doc.close()

        return JobResult(
            job_id=job_id,
            output_filename="merged.pdf",
            output_format="pdf",
            size_bytes=size,
            page_count=page_count,
            download_url=f"/api/download/{job_id}",
            warnings=warnings,
        )
    except EmptyMergeError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except ConversionError as e:
        raise HTTPException(status_code=422, detail=e.message)
    except SessionNotFoundError as e:
        raise HTTPException(status_code=404, detail=e.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Merge failed: {str(e)}")
