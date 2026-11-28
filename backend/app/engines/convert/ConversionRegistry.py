"""
AEROFILE — Conversion Registry
Maintains the live matrix of supported (source -> target) conversions
based strictly on installed and functional runtime libraries.
"""
from app.engines.convert.ArchiveConverter import ARCHIVE_EXTENSIONS
from app.engines.convert.ImageConverter import IMAGE_EXTENSIONS, LOSSY_IMAGE_FORMATS
from app.engines.convert.MediaConverter import AUDIO_EXTENSIONS, VIDEO_EXTENSIONS, has_ffmpeg
from app.engines.convert.OfficeConverter import (
    has_docx,
    has_fitz,
    has_libreoffice,
    has_openpyxl,
)

LOSSY_MEDIA_FORMATS = {"mp3", "aac", "ogg", "m4a", "opus", "mp4", "webm", "mov", "avi", "mkv", "gif"}


class ConversionRegistry:
    """Computes genuine, executable conversion pairs for the current runtime."""

    def get_conversion_matrix(self) -> dict[str, list[str]]:
        matrix: dict[str, list[str]] = {}

        # 1. Images (Pillow 12.x — always available: png, jpg, webp, bmp, tiff, gif, ico, avif)
        img_targets = ["png", "jpg", "webp", "bmp", "tiff", "gif", "ico", "avif", "pdf"]
        for src in IMAGE_EXTENSIONS:
            norm_src = "jpg" if src == "jpeg" else src
            matrix[src] = [t for t in img_targets if t != norm_src]

        # 2. Text & Structured Data (Python stdlib + Pillow — always available)
        matrix["txt"] = ["pdf", "md", "html"]
        matrix["md"] = ["html", "pdf", "txt"]
        matrix["html"] = ["md", "txt", "pdf"]
        matrix["rtf"] = ["txt"] + (["docx", "pdf"] if has_libreoffice() else [])
        matrix["json"] = ["csv", "tsv", "xml"]
        matrix["csv"] = ["json", "tsv"] + (["xlsx"] if has_openpyxl() else [])
        matrix["tsv"] = ["csv", "json"] + (["xlsx"] if has_openpyxl() else [])
        matrix["xml"] = ["json"]

        # 3. Archives (Python stdlib zipfile/tarfile/gzip — always available)
        for src in ARCHIVE_EXTENSIONS:
            matrix[src] = [t for t in sorted(ARCHIVE_EXTENSIONS) if t != src]

        # 4. PDF (pypdf always enables pdf->txt; fitz enables pdf->png/jpg)
        pdf_targets = ["txt"]
        if has_fitz():
            pdf_targets.extend(["png", "jpg"])
        matrix["pdf"] = pdf_targets

        # 5. Office (enabled only when dependencies exist)
        if has_docx():
            matrix["docx"] = ["txt"] + (["pdf", "html", "odt"] if has_libreoffice() else [])
        if has_openpyxl():
            matrix["xlsx"] = ["csv"] + (["pdf", "ods"] if has_libreoffice() else [])
        if has_libreoffice():
            matrix["doc"] = ["docx", "pdf", "txt"]
            matrix["pptx"] = ["pdf"]
            matrix["ppt"] = ["pptx", "pdf"]
            matrix["odp"] = ["pptx", "pdf"]
            matrix["odt"] = ["docx", "pdf", "txt"]

        # 6. Audio & Video (enabled ONLY when FFmpeg is installed on server)
        if has_ffmpeg():
            for a in sorted(AUDIO_EXTENSIONS):
                matrix[a] = [t for t in sorted(AUDIO_EXTENSIONS) if t != a]
            for v in sorted(VIDEO_EXTENSIONS):
                v_targets = [t for t in sorted(VIDEO_EXTENSIONS) if t != v]
                v_targets.extend(["gif", "mp3", "wav", "aac"])
                matrix[v] = v_targets

        return matrix

    def is_supported(self, src_type: str, target_fmt: str) -> bool:
        src = src_type.lower()
        tgt = target_fmt.lower()
        if src == "jpeg":
            src = "jpg"
        if tgt == "jpeg":
            tgt = "jpg"
        return tgt in self.get_conversion_matrix().get(src, [])

    def is_lossy(self, src_type: str, target_fmt: str) -> bool:
        tgt = target_fmt.lower()
        return tgt in LOSSY_IMAGE_FORMATS or tgt in LOSSY_MEDIA_FORMATS

    def get_capabilities(self) -> dict:
        matrix = self.get_conversion_matrix()
        return {
            "matrix": matrix,
            "supported_sources": sorted(matrix.keys()),
            "lossy_targets": sorted(LOSSY_IMAGE_FORMATS | LOSSY_MEDIA_FORMATS),
            "optional_backends": {
                "pymupdf": has_fitz(),
                "python_docx": has_docx(),
                "openpyxl": has_openpyxl(),
                "libreoffice": has_libreoffice(),
                "ffmpeg": has_ffmpeg(),
            },
        }
