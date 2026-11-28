"""
AEROFILE — Office & PDF Rendering Converter
Auto-enables DOCX, XLSX, PPTX, and PDF-to-image conversions only when their
runtime libraries (python-docx, openpyxl, LibreOffice, PyMuPDF) are installed.
"""
import csv
import importlib.util
import shutil
import subprocess
from pathlib import Path

from app.utils.exceptions import ConversionError


def has_fitz() -> bool:
    return importlib.util.find_spec("fitz") is not None


def has_docx() -> bool:
    return importlib.util.find_spec("docx") is not None


def has_openpyxl() -> bool:
    return importlib.util.find_spec("openpyxl") is not None


def has_libreoffice() -> bool:
    return shutil.which("soffice") is not None


def pdf_to_image_fitz(src_path: Path, out_path: Path, fmt: str, quality: int = 85) -> Path:
    if not has_fitz():
        raise ConversionError("PDF-to-image conversion requires PyMuPDF (fitz), which is not installed.")
    import fitz
    from PIL import Image
    import io

    doc = fitz.open(str(src_path))
    if doc.page_count == 0:
        doc.close()
        raise ConversionError("PDF has 0 pages.")
    pix = doc[0].get_pixmap(matrix=fitz.Matrix(2.0, 2.0), alpha=False)
    doc.close()
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    if fmt in ("jpg", "jpeg"):
        img.convert("RGB").save(str(out_path), "JPEG", quality=quality)
    else:
        img.save(str(out_path), fmt.upper())
    return out_path


def docx_to_txt(src_path: Path, out_path: Path) -> Path:
    if not has_docx():
        raise ConversionError("DOCX conversion requires python-docx.")
    import docx
    d = docx.Document(str(src_path))
    text = "\n\n".join(p.text for p in d.paragraphs if p.text.strip())
    out_path.write_text(text + "\n", encoding="utf-8")
    return out_path


def xlsx_to_csv(src_path: Path, out_path: Path) -> Path:
    if not has_openpyxl():
        raise ConversionError("XLSX conversion requires openpyxl.")
    import openpyxl
    wb = openpyxl.load_workbook(str(src_path), read_only=True, data_only=True)
    ws = wb.active
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        for row in ws.iter_rows(values_only=True):
            writer.writerow(["" if v is None else v for v in row])
    wb.close()
    return out_path


def csv_to_xlsx(src_path: Path, out_path: Path) -> Path:
    if not has_openpyxl():
        raise ConversionError("XLSX conversion requires openpyxl.")
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    with open(src_path, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            ws.append(row)
    wb.save(str(out_path))
    return out_path


def libreoffice_convert(src_path: Path, out_dir: Path, target_fmt: str, expected_out: Path) -> Path:
    if not has_libreoffice():
        raise ConversionError("LibreOffice (soffice) is not installed on this server.")
    proc = subprocess.run(
        ["soffice", "--headless", "--convert-to", target_fmt, "--outdir", str(out_dir), str(src_path)],
        capture_output=True, text=True, timeout=120,
    )
    if proc.returncode != 0:
        raise ConversionError(f"LibreOffice conversion failed: {proc.stderr[-300:]}")
    generated = out_dir / f"{src_path.stem}.{target_fmt}"
    if not generated.exists():
        raise ConversionError("LibreOffice did not produce expected output file.")
    if generated != expected_out:
        generated.replace(expected_out)
    return expected_out
