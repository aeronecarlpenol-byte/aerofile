"""
AEROFILE Backend — Advanced PDF Service
Uses pypdf natively for reliable, dependency-free PDF manipulation,
with optional PyMuPDF (fitz) acceleration for image recompression when available.
"""
import io
import uuid
import zipfile
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter
from pypdf.constants import UserAccessPermissions

try:
    import fitz  # PyMuPDF (optional)
except ImportError:
    fitz = None  # type: ignore

from app.config import settings
from app.utils.exceptions import ConversionError


def _job_path(job_id: str, filename: str) -> Path:
    jdir = settings.TEMP_DIR / "jobs" / job_id
    jdir.mkdir(parents=True, exist_ok=True)
    return jdir / filename


def _open_unencrypted_reader(pdf_path: Path) -> PdfReader:
    try:
        reader = PdfReader(str(pdf_path))
    except Exception as e:
        raise ConversionError(f"Cannot read PDF (file may be corrupted): {e}")
    if reader.is_encrypted:
        raise ConversionError("PDF is password-protected. Unlock it first with the authorized password.")
    if len(reader.pages) == 0:
        raise ConversionError("PDF contains 0 pages.")
    return reader


def _write_and_verify(writer: PdfWriter, out_path: Path) -> None:
    with open(out_path, "wb") as f:
        writer.write(f)
    # Verify readable
    check = PdfReader(str(out_path))
    if len(check.pages) == 0:
        raise ConversionError("Generated PDF has 0 pages.")


def get_page_count(pdf_path: Path) -> int:
    try:
        reader = PdfReader(str(pdf_path))
        return 0 if reader.is_encrypted else len(reader.pages)
    except Exception:
        return 0


def rotate_pages(pdf_path: Path, pages: list[int], angle: int = 90) -> tuple[str, Path]:
    if angle not in (90, 180, 270, -90, -180, -270):
        raise ConversionError(f"Invalid rotation angle: {angle}. Use 90, 180, or 270.")
    reader = _open_unencrypted_reader(pdf_path)
    total = len(reader.pages)
    targets = set(pages) if pages else set(range(1, total + 1))

    writer = PdfWriter()
    for idx, page in enumerate(reader.pages):
        writer.add_page(page)
        if (idx + 1) in targets:
            writer.pages[-1].rotate(angle)

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "rotated.pdf")
    _write_and_verify(writer, out_path)
    return job_id, out_path


def delete_pages(pdf_path: Path, pages: list[int]) -> tuple[str, Path]:
    if not pages:
        raise ConversionError("No pages specified for deletion.")
    reader = _open_unencrypted_reader(pdf_path)
    total = len(reader.pages)
    delete_set = {p for p in pages if 1 <= p <= total}
    if len(delete_set) >= total:
        raise ConversionError("Cannot delete all pages from a PDF.")

    writer = PdfWriter()
    for idx, page in enumerate(reader.pages):
        if (idx + 1) not in delete_set:
            writer.add_page(page)

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "deleted.pdf")
    _write_and_verify(writer, out_path)
    return job_id, out_path


def extract_pages(pdf_path: Path, pages: list[int]) -> tuple[str, Path]:
    if not pages:
        raise ConversionError("No pages specified for extraction.")
    reader = _open_unencrypted_reader(pdf_path)
    total = len(reader.pages)
    valid_pages = [p for p in pages if 1 <= p <= total]
    if not valid_pages:
        raise ConversionError(f"Requested pages {pages} are out of range (1-{total}).")

    writer = PdfWriter()
    for p in valid_pages:
        writer.add_page(reader.pages[p - 1])

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "extracted.pdf")
    _write_and_verify(writer, out_path)
    return job_id, out_path


def reorder_pages(pdf_path: Path, page_order: list[int]) -> tuple[str, Path]:
    if not page_order:
        raise ConversionError("Page order list cannot be empty.")
    reader = _open_unencrypted_reader(pdf_path)
    total = len(reader.pages)
    valid = [p for p in page_order if 1 <= p <= total]
    if not valid:
        raise ConversionError(f"All specified page numbers are out of range (1-{total}).")

    writer = PdfWriter()
    for p in valid:
        writer.add_page(reader.pages[p - 1])

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "reordered.pdf")
    _write_and_verify(writer, out_path)
    return job_id, out_path


def duplicate_pages(pdf_path: Path, pages: list[int]) -> tuple[str, Path]:
    if not pages:
        raise ConversionError("No pages specified to duplicate.")
    reader = _open_unencrypted_reader(pdf_path)
    dup_set = set(pages)

    writer = PdfWriter()
    for idx, page in enumerate(reader.pages):
        writer.add_page(page)
        if (idx + 1) in dup_set:
            writer.add_page(page)

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "duplicated.pdf")
    _write_and_verify(writer, out_path)
    return job_id, out_path


def split_pdf(pdf_path: Path, split_at: list[int]) -> tuple[str, list[Path], Path]:
    reader = _open_unencrypted_reader(pdf_path)
    total = len(reader.pages)
    boundaries = sorted(set([1] + [p for p in split_at if 1 < p <= total] + [total + 1]))
    ranges = [(boundaries[i], boundaries[i + 1] - 1) for i in range(len(boundaries) - 1)]

    job_id = str(uuid.uuid4())
    jdir = settings.TEMP_DIR / "jobs" / job_id
    jdir.mkdir(parents=True, exist_ok=True)

    output_paths: list[Path] = []
    for i, (start, end) in enumerate(ranges):
        writer = PdfWriter()
        for pg in range(start - 1, end):
            writer.add_page(reader.pages[pg])
        out_path = jdir / f"part_{i + 1:02d}.pdf"
        _write_and_verify(writer, out_path)
        output_paths.append(out_path)

    zip_path = jdir / "split_parts.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in output_paths:
            zf.write(p, arcname=p.name)

    return job_id, output_paths, zip_path


def compress_pdf(pdf_path: Path, quality: int = 75, preset: str = "balanced") -> tuple[str, Path]:
    preset_quality = {"max_quality": 90, "balanced": 72, "smallest": 45}.get(preset, quality)
    effective_quality = min(quality, preset_quality) if preset in ("max_quality", "balanced", "smallest") else quality

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "compressed.pdf")

    if fitz is not None:
        doc = fitz.open(str(pdf_path))
        processed_xrefs: set[int] = set()
        for page in doc:
            for img in page.get_images(full=True):
                xref = img[0]
                if xref in processed_xrefs:
                    continue
                processed_xrefs.add(xref)
                try:
                    img_dict = doc.extract_image(xref)
                    if img_dict and img_dict["image"]:
                        orig_bytes = img_dict["image"]
                        pil = Image.open(io.BytesIO(orig_bytes)).convert("RGB")
                        buf = io.BytesIO()
                        pil.save(buf, "JPEG", quality=effective_quality, optimize=True)
                        new_bytes = buf.getvalue()
                        if len(new_bytes) < len(orig_bytes):
                            page.replace_image(xref, stream=new_bytes)
                except Exception:
                    pass
        doc.save(str(out_path), garbage=4, deflate=True, deflate_images=True, deflate_fonts=True)
        doc.close()
        return job_id, out_path

    # Native pypdf stream compression fallback
    reader = _open_unencrypted_reader(pdf_path)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
        writer.pages[-1].compress_content_streams()
    _write_and_verify(writer, out_path)
    return job_id, out_path


def _make_overlay_pdf(width: float, height: float, draw_fn) -> PdfReader:
    """Create a transparent-like white-free PDF overlay page using Pillow."""
    scale = 2
    img = Image.new("RGBA", (int(width * scale), int(height * scale)), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)
    draw_fn(draw, int(width * scale), int(height * scale))
    # Convert RGBA to PDF page
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PDF", resolution=72.0 * scale)
    buf.seek(0)
    return PdfReader(buf)


def add_page_numbers(pdf_path: Path, position: str = "bottom_center", start_number: int = 1) -> tuple[str, Path]:
    reader = _open_unencrypted_reader(pdf_path)
    total = len(reader.pages)
    writer = PdfWriter()
    font = ImageFont.load_default()

    for idx, page in enumerate(reader.pages):
        w = float(page.mediabox.width)
        h = float(page.mediabox.height)
        label = f"{start_number + idx} / {start_number + total - 1}"

        # Create minimal transparent PDF overlay using Pillow RGBA -> PNG -> PDF
        scale = 2
        iw, ih = max(100, int(w * scale)), max(100, int(h * scale))
        overlay_img = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay_img)

        if position == "bottom_right":
            xy = (iw - 140, ih - 48)
        elif position == "top_right":
            xy = (iw - 140, 28)
        else:
            xy = (iw // 2 - 30, ih - 48)

        draw.text(xy, label, fill=(30, 41, 59, 220), font=font)
        # Save overlay as RGB with white-merged page? Better: place only text on white page if merging underneath,
        # OR use pypdf merge_page with content stream! Let's write a clean PDF content-stream text operator directly:
        writer.add_page(page)
        target_page = writer.pages[-1]

        # Direct PDF text operator avoids opaque white background covering PDF content
        if position == "bottom_right":
            tx, ty = max(20, w - 90), 24
        elif position == "top_right":
            tx, ty = max(20, w - 90), max(20, h - 32)
        else:
            tx, ty = max(20, w / 2 - 20), 24

        from pypdf.generic import DecodedStreamObject, NameObject
        stream = DecodedStreamObject()
        stream.set_data(f"q BT /F1 10 Tf 0.25 0.30 0.38 rg {tx:.1f} {ty:.1f} Td ({label}) Tj ET Q".encode("latin-1"))
        overlay_writer = PdfWriter()
        opage = overlay_writer.add_blank_page(width=w, height=h)
        opage[NameObject("/Resources")] = overlay_writer._add_object(
            __import__("pypdf.generic", fromlist=["DictionaryObject"]).DictionaryObject({
                NameObject("/Font"): __import__("pypdf.generic", fromlist=["DictionaryObject"]).DictionaryObject({
                    NameObject("/F1"): __import__("pypdf.generic", fromlist=["DictionaryObject"]).DictionaryObject({
                        NameObject("/Type"): NameObject("/Font"),
                        NameObject("/Subtype"): NameObject("/Type1"),
                        NameObject("/BaseFont"): NameObject("/Helvetica"),
                    })
                })
            })
        )
        opage[NameObject("/Contents")] = overlay_writer._add_object(stream)
        obuf = io.BytesIO()
        overlay_writer.write(obuf)
        obuf.seek(0)
        target_page.merge_page(PdfReader(obuf).pages[0])

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "numbered.pdf")
    _write_and_verify(writer, out_path)
    return job_id, out_path


def add_watermark(pdf_path: Path, text: str, opacity: float = 0.25) -> tuple[str, Path]:
    reader = _open_unencrypted_reader(pdf_path)
    writer = PdfWriter()
    safe_text = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    gray = max(0.2, min(0.85, 1.0 - opacity))

    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    for page in reader.pages:
        w = float(page.mediabox.width)
        h = float(page.mediabox.height)
        writer.add_page(page)
        target_page = writer.pages[-1]

        cx, cy = w * 0.22, h * 0.42
        stream = DecodedStreamObject()
        # 45-degree rotated watermark via PDF cm matrix (0.707, 0.707, -0.707, 0.707, cx, cy)
        cmd = (
            f"q {gray:.2f} {gray:.2f} {gray:.2f} rg "
            f"BT /F1 36 Tf 0.707 0.707 -0.707 0.707 {cx:.1f} {cy:.1f} Tm ({safe_text}) Tj ET Q"
        )
        stream.set_data(cmd.encode("latin-1", errors="replace"))

        ow = PdfWriter()
        opage = ow.add_blank_page(width=w, height=h)
        opage[NameObject("/Resources")] = ow._add_object(DictionaryObject({
            NameObject("/Font"): DictionaryObject({
                NameObject("/F1"): DictionaryObject({
                    NameObject("/Type"): NameObject("/Font"),
                    NameObject("/Subtype"): NameObject("/Type1"),
                    NameObject("/BaseFont"): NameObject("/Helvetica-Bold"),
                })
            })
        }))
        opage[NameObject("/Contents")] = ow._add_object(stream)
        obuf = io.BytesIO()
        ow.write(obuf)
        obuf.seek(0)
        target_page.merge_page(PdfReader(obuf).pages[0])

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "watermarked.pdf")
    _write_and_verify(writer, out_path)
    return job_id, out_path


def add_blank_pages(pdf_path: Path, insert_at: list[int], count: int = 1) -> tuple[str, Path]:
    reader = _open_unencrypted_reader(pdf_path)
    w = float(reader.pages[0].mediabox.width)
    h = float(reader.pages[0].mediabox.height)
    insert_set = set(insert_at)
    writer = PdfWriter()

    for idx, page in enumerate(reader.pages, start=1):
        if idx in insert_set:
            for _ in range(count):
                writer.add_blank_page(width=w, height=h)
        writer.add_page(page)

    if not insert_set:
        for _ in range(count):
            writer.add_blank_page(width=w, height=h)

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "with_blank_pages.pdf")
    _write_and_verify(writer, out_path)
    return job_id, out_path


def protect_pdf(
    pdf_path: Path,
    password: str,
    allow_printing: bool = True,
    allow_copying: bool = True,
) -> tuple[str, Path]:
    reader = _open_unencrypted_reader(pdf_path)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)

    perms = UserAccessPermissions.MODIFY
    if allow_printing:
        perms |= UserAccessPermissions.PRINT | UserAccessPermissions.PRINT_TO_REPRESENTATION
    if allow_copying:
        perms |= UserAccessPermissions.EXTRACT | UserAccessPermissions.EXTRACT_TEXT_AND_GRAPHICS

    writer.encrypt(user_password=password, owner_password=password, permissions_flag=perms)

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "protected.pdf")
    with open(out_path, "wb") as f:
        writer.write(f)
    check = PdfReader(str(out_path))
    if not check.is_encrypted:
        raise ConversionError("Failed to apply encryption to PDF.")
    return job_id, out_path


def unlock_pdf(pdf_path: Path, password: str) -> tuple[str, Path]:
    try:
        reader = PdfReader(str(pdf_path))
    except Exception as e:
        raise ConversionError(f"Cannot read PDF: {e}")

    if reader.is_encrypted:
        res = reader.decrypt(password)
        if res == 0:
            raise ConversionError("Incorrect password. Authorization required to unlock PDF.")

    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "unlocked.pdf")
    _write_and_verify(writer, out_path)
    return job_id, out_path


def get_pdf_metadata(pdf_path: Path) -> dict:
    reader = PdfReader(str(pdf_path))
    if reader.is_encrypted:
        return {"encrypted": True, "page_count": None, "metadata": {}}
    meta = {}
    if reader.metadata:
        for k, v in reader.metadata.items():
            meta[str(k).lstrip("/")] = str(v)
    return {"encrypted": False, "page_count": len(reader.pages), "metadata": meta}


def update_pdf_metadata(
    pdf_path: Path,
    title: Optional[str] = None,
    author: Optional[str] = None,
    subject: Optional[str] = None,
    keywords: Optional[str] = None,
) -> tuple[str, Path]:
    reader = _open_unencrypted_reader(pdf_path)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)

    updates = {}
    if title is not None:
        updates["/Title"] = title
    if author is not None:
        updates["/Author"] = author
    if subject is not None:
        updates["/Subject"] = subject
    if keywords is not None:
        updates["/Keywords"] = keywords
    if updates:
        writer.add_metadata(updates)

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "metadata_updated.pdf")
    _write_and_verify(writer, out_path)
    return job_id, out_path
