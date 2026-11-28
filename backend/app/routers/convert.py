"""
AEROFILE Backend — Convert Router
Exposes Universal Conversion Engine capabilities, single conversion, and batch conversion.
"""
from fastapi import APIRouter, HTTPException

from app.engines.convert import get_conversion_engine
from app.models.file_models import BatchConvertRequest, ConvertRequest, JobResult
from app.services.file_service import get_file_path, get_session
from app.utils.exceptions import ConversionError, SessionNotFoundError

router = APIRouter(prefix="/api", tags=["convert"])


@router.get("/convert/capabilities")
async def get_convert_capabilities():
    """Return genuinely supported conversion pairs for the current runtime."""
    return get_conversion_engine().get_capabilities()


@router.post("/convert", response_model=JobResult)
async def convert_file(request: ConvertRequest):
    """Convert a single uploaded file using the Universal Conversion Engine."""
    try:
        session = get_session(request.session_id)
        file_meta = next(
            (f for f in session.files if f.file_id == request.file_id), None
        )
        if not file_meta:
            raise HTTPException(status_code=404, detail="File not found in session.")

        src_path = get_file_path(request.session_id, request.file_id)
        engine = get_conversion_engine()
        res = engine.convert_one(
            src_path=src_path,
            src_type=file_meta.detected_type,
            original_name=file_meta.original_name,
            target_fmt=request.output_format.value,
            quality=request.quality,
            width=request.width,
            height=request.height,
            preserve_aspect_ratio=request.preserve_aspect_ratio,
            preserve_transparency=request.preserve_transparency,
            preserve_metadata=request.preserve_metadata,
        )

        warnings = [f"Processed in {res['duration_ms']} ms."]
        if res.get("is_lossy"):
            warnings.append(f"Lossy conversion: output format {res['output_format'].upper()} uses lossy compression.")

        return JobResult(
            job_id=res["job_id"],
            output_filename=res["output_filename"],
            output_format=res["output_format"],
            size_bytes=res["size_bytes"],
            page_count=res["page_count"],
            download_url=f"/api/download/{res['job_id']}",
            is_lossy=res.get("is_lossy", False),
            warnings=warnings,
        )
    except SessionNotFoundError as e:
        raise HTTPException(status_code=404, detail=e.message)
    except ConversionError as e:
        raise HTTPException(status_code=422, detail=e.message)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Conversion failed: {e}")


@router.post("/convert/batch")
async def convert_batch(request: BatchConvertRequest):
    """Convert multiple files and package all successful outputs into a ZIP archive."""
    if not request.items:
        raise HTTPException(status_code=400, detail="No items provided for batch conversion.")
    try:
        session = get_session(request.session_id)
        file_map = {f.file_id: f for f in session.files}
        prepared = []
        for item in request.items:
            meta = file_map.get(item.file_id)
            if not meta:
                raise HTTPException(status_code=404, detail=f"File {item.file_id} not found in session.")
            src_path = get_file_path(request.session_id, item.file_id)
            prepared.append({
                "file_id": item.file_id,
                "src_path": src_path,
                "src_type": meta.detected_type,
                "original_name": meta.original_name,
                "output_format": item.output_format.value,
                "quality": item.quality,
                "width": item.width,
                "height": item.height,
                "preserve_aspect_ratio": item.preserve_aspect_ratio,
                "preserve_transparency": item.preserve_transparency,
                "preserve_metadata": item.preserve_metadata,
            })
        return get_conversion_engine().convert_batch(prepared)
    except SessionNotFoundError as e:
        raise HTTPException(status_code=404, detail=e.message)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch conversion failed: {e}")
