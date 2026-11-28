"""
AEROFILE Backend — PDF Service
Real PDF manipulation: rotate, delete pages, split, compress.
All operations use PyMuPDF (fitz).
"""
import uuid
import shutil
from pathlib import Path
from typing import Optional

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None  # type: ignore

from app.config import settings
from app.utils.exceptions import ConversionError


def _job_path(job_id: str, filename: str) -> Path:
    jdir = settings.TEMP_DIR / "jobs" / job_id
    jdir.mkdir(parents=True, exist_ok=True)
    return jdir / filename


def rotate_pages(
    pdf_path: Path,
    pages: list[int],       # 1-based; empty = all
    angle: int = 90,
) -> tuple[str, Path]:
    """Rotate specified pages by angle. Returns (job_id, output_path)."""
    if angle not in (90, 180, 270, -90, -180, -270):
        raise ConversionError(f"Invalid rotation angle: {angle}. Use 90, 180, or 270.")

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "rotated.pdf")

    try:
        doc = fitz.open(str(pdf_path))
        total = doc.page_count
        targets = set(pages) if pages else set(range(1, total + 1))

        for pg_num in targets:
            idx = pg_num - 1
            if 0 <= idx < total:
                page = doc[idx]
                page.set_rotation((page.rotation + angle) % 360)

        doc.save(str(out_path), garbage=4, deflate=True)
        doc.close()
        return job_id, out_path
    except ConversionError:
        raise
    except Exception as e:
        raise ConversionError(f"Rotation failed: {e}")


def delete_pages(
    pdf_path: Path,
    pages: list[int],       # 1-based
) -> tuple[str, Path]:
    """Delete specified pages from PDF. Returns (job_id, output_path)."""
    if not pages:
        raise ConversionError("No pages specified for deletion.")

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "deleted.pdf")

    try:
        doc = fitz.open(str(pdf_path))
        total = doc.page_count
        # Convert to 0-based, sort descending to avoid index shifting
        indices = sorted(
            [p - 1 for p in pages if 1 <= p <= total],
            reverse=True,
        )
        if len(indices) >= total:
            raise ConversionError("Cannot delete all pages from a PDF.")
        for idx in indices:
            doc.delete_page(idx)
        doc.save(str(out_path), garbage=4, deflate=True)
        doc.close()
        return job_id, out_path
    except ConversionError:
        raise
    except Exception as e:
        raise ConversionError(f"Page deletion failed: {e}")


def split_pdf(
    pdf_path: Path,
    split_at: list[int],    # 1-based page numbers to split BEFORE
) -> tuple[str, list[Path]]:
    """
    Split PDF into multiple documents.
    split_at=[3, 6] on a 10-page PDF → pages 1-2, 3-5, 6-10.
    Returns (job_id, list of output paths).
    """
    job_id = str(uuid.uuid4())
    jdir = settings.TEMP_DIR / "jobs" / job_id
    jdir.mkdir(parents=True, exist_ok=True)

    try:
        doc = fitz.open(str(pdf_path))
        total = doc.page_count

        # Build page ranges
        boundaries = sorted(set([1] + [p for p in split_at if 1 < p <= total] + [total + 1]))
        ranges = [(boundaries[i], boundaries[i + 1] - 1) for i in range(len(boundaries) - 1)]

        output_paths = []
        for i, (start, end) in enumerate(ranges):
            new_doc = fitz.open()
            new_doc.insert_pdf(doc, from_page=start - 1, to_page=end - 1)
            out_path = jdir / f"part_{i + 1:02d}.pdf"
            new_doc.save(str(out_path), garbage=4, deflate=True)
            new_doc.close()
            output_paths.append(out_path)

        doc.close()
        return job_id, output_paths
    except ConversionError:
        raise
    except Exception as e:
        raise ConversionError(f"PDF split failed: {e}")


def compress_pdf(
    pdf_path: Path,
    quality: int = 75,
) -> tuple[str, Path]:
    """
    Compress PDF by downsampling images and deflating streams.
    quality: 1–100 (image JPEG quality for embedded images).
    Returns (job_id, output_path).
    """
    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "compressed.pdf")

    try:
        doc = fitz.open(str(pdf_path))
        processed_xrefs: set[int] = set()
        for page in doc:
            # Compress images on each page
            for img in page.get_images(full=True):
                xref = img[0]
                if xref in processed_xrefs:
                    continue
                processed_xrefs.add(xref)
                try:
                    img_dict = doc.extract_image(xref)
                    if img_dict and img_dict["image"]:
                        from PIL import Image
                        import io
                        orig_bytes = img_dict["image"]
                        pil = Image.open(io.BytesIO(orig_bytes)).convert("RGB")
                        buf = io.BytesIO()
                        pil.save(buf, "JPEG", quality=quality, optimize=True)
                        new_bytes = buf.getvalue()
                        if len(new_bytes) < len(orig_bytes):
                            page.replace_image(xref, stream=new_bytes)
                except Exception:
                    pass  # Skip images that can't be compressed

        doc.save(
            str(out_path),
            garbage=4,
            deflate=True,
            deflate_images=True,
            deflate_fonts=True,
        )
        doc.close()
        return job_id, out_path
    except ConversionError:
        raise
    except Exception as e:
        raise ConversionError(f"PDF compression failed: {e}")


def get_page_count(pdf_path: Path) -> int:
    try:
        doc = fitz.open(str(pdf_path))
        count = doc.page_count
        doc.close()
        return count
    except Exception as e:
        raise ConversionError(f"Cannot read PDF page count: {e}")
