"""
AEROFILE Backend — Convert Service
Converts supported formats to PDF (and from PDF to images).
Uses PyMuPDF, Pillow, python-docx, python-pptx.
LibreOffice used as fallback for DOC/PPT/ODT/ODP.
"""
import io
import uuid
import subprocess
import shutil
from pathlib import Path
from typing import Optional

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None  # type: ignore
from PIL import Image

from app.config import settings
from app.utils.exceptions import ConversionError
from app.utils.validators import IMAGE_TYPES, TEXT_TYPES


def _job_path(job_id: str, filename: str) -> Path:
    jdir = settings.TEMP_DIR / "jobs" / job_id
    jdir.mkdir(parents=True, exist_ok=True)
    return jdir / filename


# ─── Image → PDF ──────────────────────────────────────────────────────────────

def image_to_pdf(image_path: Path) -> tuple[str, Path]:
    """Convert any supported image to PDF using PyMuPDF."""
    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "output.pdf")
    try:
        img = Image.open(str(image_path)).convert("RGB")
        buf = io.BytesIO()
        img.save(buf, format="PDF")
        out_path.write_bytes(buf.getvalue())
        return job_id, out_path
    except Exception as e:
        raise ConversionError(f"Image to PDF failed: {e}")


# ─── TXT → PDF ────────────────────────────────────────────────────────────────

def txt_to_pdf(txt_path: Path) -> tuple[str, Path]:
    """Convert plain text file to PDF using PyMuPDF."""
    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "output.pdf")
    try:
        # Try UTF-8 then latin-1
        try:
            text = txt_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = txt_path.read_text(encoding="latin-1")

        doc = fitz.open()
        page_width, page_height = 595, 842  # A4
        margin = 50
        font_size = 11
        line_height = font_size * 1.4
        usable_height = page_height - 2 * margin
        usable_width = page_width - 2 * margin

        lines = []
        for raw_line in text.splitlines():
            # Word-wrap long lines
            words = raw_line.split()
            if not words:
                lines.append("")
                continue
            cur = ""
            for word in words:
                test = (cur + " " + word).strip()
                if len(test) * (font_size * 0.55) > usable_width:
                    lines.append(cur)
                    cur = word
                else:
                    cur = test
            lines.append(cur)

        y = margin
        page = doc.new_page(width=page_width, height=page_height)
        for line in lines:
            if y + line_height > page_height - margin:
                page = doc.new_page(width=page_width, height=page_height)
                y = margin
            if line:
                page.insert_text(
                    (margin, y),
                    line,
                    fontsize=font_size,
                    color=(0, 0, 0),
                )
            y += line_height

        doc.save(str(out_path), garbage=4, deflate=True)
        doc.close()
        return job_id, out_path
    except ConversionError:
        raise
    except Exception as e:
        raise ConversionError(f"Text to PDF failed: {e}")


# ─── DOCX → PDF ───────────────────────────────────────────────────────────────

def docx_to_pdf(docx_path: Path) -> tuple[str, Path]:
    """
    Convert DOCX to PDF.
    Primary: LibreOffice headless.
    Fallback: python-docx + PyMuPDF text extraction.
    """
    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "output.pdf")

    # Try LibreOffice first
    lo_result = _libreoffice_convert(docx_path, out_path)
    if lo_result:
        return job_id, out_path

    # Fallback: extract text with python-docx and render as PDF
    warnings = []
    try:
        from docx import Document as DocxDocument
        doc = DocxDocument(str(docx_path))

        text_lines = []
        for para in doc.paragraphs:
            text_lines.append(para.text)
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text for cell in row.cells)
                text_lines.append(row_text)

        full_text = "\n".join(text_lines)
        # Write temp txt and reuse txt_to_pdf
        tmp_txt = out_path.parent / "docx_text.txt"
        tmp_txt.write_text(full_text, encoding="utf-8")
        _, txt_pdf_path = txt_to_pdf(tmp_txt)
        shutil.copy2(str(txt_pdf_path), str(out_path))
        return job_id, out_path
    except Exception as e:
        raise ConversionError(
            f"DOCX conversion failed. LibreOffice not available and "
            f"fallback text extraction failed: {e}\n"
            "Install LibreOffice for best DOCX conversion quality."
        )


# ─── PPTX → PDF ───────────────────────────────────────────────────────────────

def pptx_to_pdf(pptx_path: Path) -> tuple[str, Path]:
    """
    Convert PPTX to PDF.
    Primary: LibreOffice headless.
    Fallback: python-pptx text extraction → PDF.
    """
    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "output.pdf")

    lo_result = _libreoffice_convert(pptx_path, out_path)
    if lo_result:
        return job_id, out_path

    # Fallback: text extraction
    try:
        from pptx import Presentation
        from pptx.util import Pt
        prs = Presentation(str(pptx_path))

        text_lines = []
        for i, slide in enumerate(prs.slides, 1):
            text_lines.append(f"=== Slide {i} ===")
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        t = para.text.strip()
                        if t:
                            text_lines.append(t)
            text_lines.append("")

        full_text = "\n".join(text_lines)
        tmp_txt = out_path.parent / "pptx_text.txt"
        tmp_txt.write_text(full_text, encoding="utf-8")
        _, txt_pdf_path = txt_to_pdf(tmp_txt)
        shutil.copy2(str(txt_pdf_path), str(out_path))
        return job_id, out_path
    except Exception as e:
        raise ConversionError(
            f"PPTX conversion failed. LibreOffice not available and "
            f"fallback text extraction failed: {e}\n"
            "Install LibreOffice for best PPTX conversion quality."
        )


# ─── LibreOffice helper ────────────────────────────────────────────────────────

def _libreoffice_convert(input_path: Path, output_pdf: Path) -> bool:
    """
    Try to convert a file to PDF using LibreOffice headless.
    Returns True if successful, False if LibreOffice is not available.
    """
    lo = settings.LIBREOFFICE_PATH
    out_dir = output_pdf.parent
    try:
        result = subprocess.run(
            [lo, "--headless", "--convert-to", "pdf",
             "--outdir", str(out_dir), str(input_path)],
            capture_output=True, text=True, timeout=120,
        )
        # LibreOffice names the output based on input filename
        expected = out_dir / (input_path.stem + ".pdf")
        if result.returncode == 0 and expected.exists():
            if expected != output_pdf:
                shutil.move(str(expected), str(output_pdf))
            return True
        return False
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return False


# ─── PDF → Image ──────────────────────────────────────────────────────────────

def pdf_page_to_image(
    pdf_path: Path,
    page_index: int = 0,
    dpi: int = 150,
    output_format: str = "png",
    quality: int = 85,
) -> tuple[str, Path]:
    """Extract a single PDF page as an image file."""
    job_id = str(uuid.uuid4())
    ext = output_format.lower()
    out_path = _job_path(job_id, f"page_{page_index + 1}.{ext}")

    try:
        doc = fitz.open(str(pdf_path))
        if page_index >= doc.page_count:
            raise ConversionError(f"Page {page_index + 1} out of range")
        page = doc[page_index]
        mat = fitz.Matrix(dpi / 72, dpi / 72)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        doc.close()

        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        save_kwargs = {}
        if ext in ("jpg", "jpeg"):
            img.save(str(out_path), "JPEG", quality=quality, optimize=True)
        else:
            img.save(str(out_path), "PNG", optimize=True)

        return job_id, out_path
    except ConversionError:
        raise
    except Exception as e:
        raise ConversionError(f"PDF to image failed: {e}")


# ─── Universal to-PDF dispatcher ──────────────────────────────────────────────

def to_pdf(file_path: Path, file_type: str) -> tuple[str, Path]:
    """
    Convert any supported file type to PDF.
    Returns (job_id, output_pdf_path).
    """
    ft = file_type.lower()

    if ft == "pdf":
        # Already a PDF — copy to job output
        job_id = str(uuid.uuid4())
        out_path = _job_path(job_id, "output.pdf")
        shutil.copy2(str(file_path), str(out_path))
        return job_id, out_path

    if ft in IMAGE_TYPES:
        return image_to_pdf(file_path)

    if ft in TEXT_TYPES or ft in ("rtf", "md"):
        return txt_to_pdf(file_path)

    if ft in ("docx", "doc", "odt"):
        return docx_to_pdf(file_path)

    if ft in ("pptx", "ppt", "odp"):
        return pptx_to_pdf(file_path)

    raise ConversionError(f"Unsupported conversion source type: {ft}")
