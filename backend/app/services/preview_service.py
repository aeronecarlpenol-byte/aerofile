"""
AEROFILE Backend — Preview Service
Renders page thumbnails using PyMuPDF and Pillow.
"""
import io
from pathlib import Path
from typing import Optional

from app.config import settings
from app.utils.exceptions import ConversionError


def get_pdf_page_thumbnail(
    pdf_path: Path,
    page_index: int = 0,
    dpi: int = None,
    max_width: int = None,
) -> bytes:
    """
    Render a single PDF page as a PNG thumbnail.
    Returns raw PNG bytes.
    """
    import fitz  # PyMuPDF

    dpi = dpi or settings.PREVIEW_DPI
    max_width = max_width or settings.PREVIEW_MAX_WIDTH

    try:
        doc = fitz.open(str(pdf_path))
        if page_index < 0 or page_index >= doc.page_count:
            raise ConversionError(
                f"Page {page_index + 1} out of range (document has {doc.page_count} pages)"
            )
        page = doc[page_index]
        mat = fitz.Matrix(dpi / 72, dpi / 72)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        doc.close()

        # Downscale if too wide
        if pix.width > max_width:
            scale = max_width / pix.width
            mat2 = fitz.Matrix(scale, scale)
            doc2 = fitz.open(str(pdf_path))
            page2 = doc2[page_index]
            pix = page2.get_pixmap(matrix=mat2, alpha=False)
            doc2.close()

        return pix.tobytes("png")
    except ConversionError:
        raise
    except Exception as e:
        raise ConversionError(f"Failed to render page {page_index + 1}: {e}")


def get_image_thumbnail(image_path: Path, max_width: int = None) -> bytes:
    """Generate a thumbnail for an image file."""
    from PIL import Image
    max_width = max_width or settings.PREVIEW_MAX_WIDTH
    try:
        img = Image.open(str(image_path))
        img = img.convert("RGB")
        if img.width > max_width:
            ratio = max_width / img.width
            new_size = (max_width, int(img.height * ratio))
            img = img.resize(new_size, Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        return buf.getvalue()
    except Exception as e:
        raise ConversionError(f"Failed to render image preview: {e}")
