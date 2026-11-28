"""
AEROFILE — Conversion Registry
Maintains the live matrix of supported (source -> target) conversions
based strictly on installed and functional runtime libraries.
"""
from app.engines.convert.ImageConverter import IMAGE_EXTENSIONS
from app.engines.convert.OfficeConverter import (
    has_docx,
    has_fitz,
    has_libreoffice,
    has_openpyxl,
)


class ConversionRegistry:
    """Computes genuine, executable conversion pairs for the current runtime."""

    def get_conversion_matrix(self) -> dict[str, list[str]]:
        matrix: dict[str, list[str]] = {}

        # 1. Images (Pillow — always available)
        img_targets = ["png", "jpg", "webp", "bmp", "tiff", "pdf"]
        for src in IMAGE_EXTENSIONS:
            matrix[src] = [t for t in img_targets if t != src]

        # 2. Text & Structured Data (stdlib + Pillow — always available)
        matrix["txt"] = ["pdf"]
        matrix["md"] = ["html", "pdf"]
        matrix["html"] = ["md", "txt"]
        matrix["json"] = ["csv", "xml"]
        matrix["csv"] = ["json"] + (["xlsx"] if has_openpyxl() else [])
        matrix["xml"] = ["json"]

        # 3. PDF (pypdf always enables pdf->txt; fitz enables pdf->png/jpg)
        pdf_targets = ["txt"]
        if has_fitz():
            pdf_targets.extend(["png", "jpg"])
        matrix["pdf"] = pdf_targets

        # 4. Office (enabled only when dependencies exist)
        if has_docx():
            matrix["docx"] = ["txt"] + (["pdf"] if has_libreoffice() else [])
        if has_openpyxl():
            matrix["xlsx"] = ["csv"] + (["pdf"] if has_libreoffice() else [])
        if has_libreoffice():
            matrix["pptx"] = ["pdf"]
            matrix["rtf"] = ["docx", "pdf"]
            matrix["odt"] = ["docx", "pdf"]

        return matrix

    def is_supported(self, src_type: str, target_fmt: str) -> bool:
        src = src_type.lower()
        tgt = target_fmt.lower()
        if src == "jpeg":
            src = "jpg"
        if tgt == "jpeg":
            tgt = "jpg"
        return tgt in self.get_conversion_matrix().get(src, [])

    def get_capabilities(self) -> dict:
        matrix = self.get_conversion_matrix()
        return {
            "matrix": matrix,
            "supported_sources": sorted(matrix.keys()),
            "optional_backends": {
                "pymupdf": has_fitz(),
                "python_docx": has_docx(),
                "openpyxl": has_openpyxl(),
                "libreoffice": has_libreoffice(),
            },
        }
