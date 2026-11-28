"""
AEROFILE Backend — File Validators
Validates via magic bytes (file signatures), not just extensions.
"""
import io
from pathlib import Path
from typing import Optional

# Magic byte signatures
MAGIC_BYTES: dict[str, list[bytes]] = {
    "pdf":  [b"%PDF"],
    "png":  [b"\x89PNG\r\n\x1a\n"],
    "jpg":  [b"\xff\xd8\xff"],
    "jpeg": [b"\xff\xd8\xff"],
    "webp": [b"RIFF"],         # additional check below
    "bmp":  [b"BM"],
    "gif":  [b"GIF87a", b"GIF89a"],
    "tiff": [b"II*\x00", b"MM\x00*"],
    # Office Open XML (DOCX, PPTX, XLSX) are ZIP-based
    "zip":  [b"PK\x03\x04"],
    "txt":  [],                # text — no magic, detect by decoding
    "csv":  [],                # csv — text-based
    "json": [],                # json — text-based
    "xml":  [],                # xml — text-based
    "html": [],                # html — text-based
    "svg":  [],                # svg — xml text-based
    "rtf":  [b"{\\rtf"],
    "mp3":  [b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"],
    "wav":  [b"RIFF"],
    "flac": [b"fLaC"],
    "mkv":  [b"\x1a\x45\xdf\xa3"],
    "webm": [b"\x1a\x45\xdf\xa3"],
}

SUPPORTED_MIME_TYPES: dict[str, str] = {
    ".pdf":  "pdf",
    ".png":  "png",
    ".jpg":  "jpg",
    ".jpeg": "jpeg",
    ".webp": "webp",
    ".bmp":  "bmp",
    ".gif":  "gif",
    ".tiff": "tiff",
    ".tif":  "tiff",
    ".docx": "docx",
    ".doc":  "doc",
    ".pptx": "pptx",
    ".ppt":  "ppt",
    ".xlsx": "xlsx",
    ".csv":  "csv",
    ".odt":  "odt",
    ".odp":  "odp",
    ".txt":  "txt",
    ".rtf":  "rtf",
    ".md":   "md",
    ".json": "json",
    ".xml":  "xml",
    ".html": "html",
    ".htm":  "html",
    ".svg":  "svg",
    ".mp3":  "mp3",
    ".wav":  "wav",
    ".flac": "flac",
    ".mp4":  "mp4",
    ".mov":  "mov",
    ".mkv":  "mkv",
    ".webm": "webm",
}

IMAGE_TYPES = {"png", "jpg", "jpeg", "webp", "bmp", "gif", "tiff"}
DOCUMENT_TYPES = {"pdf", "docx", "doc", "odt"}
SPREADSHEET_TYPES = {"xlsx", "csv"}
PRESENTATION_TYPES = {"pptx", "ppt", "odp"}
TEXT_TYPES = {"txt", "rtf", "md", "json", "xml", "html", "svg"}
AUDIO_TYPES = {"mp3", "wav", "flac"}
VIDEO_TYPES = {"mp4", "mov", "mkv", "webm"}

ALL_SUPPORTED = (
    IMAGE_TYPES
    | DOCUMENT_TYPES
    | SPREADSHEET_TYPES
    | PRESENTATION_TYPES
    | TEXT_TYPES
    | AUDIO_TYPES
    | VIDEO_TYPES
)


def detect_file_type(header: bytes, extension: str) -> Optional[str]:
    """
    Detect file type using magic bytes + extension.
    Returns the canonical type string or None if unsupported.
    """
    ext = extension.lower()
    declared_type = SUPPORTED_MIME_TYPES.get(ext)

    if declared_type is None:
        return None

    # Validate magic bytes
    if declared_type == "pdf":
        if not header.startswith(b"%PDF"):
            return None
    elif declared_type in ("png", "jpg", "jpeg", "bmp", "gif", "tiff"):
        sigs = MAGIC_BYTES.get(declared_type, [])
        if sigs and not any(header.startswith(sig) for sig in sigs):
            return None
    elif declared_type == "webp":
        if not (header[:4] == b"RIFF" and header[8:12] == b"WEBP"):
            return None
    elif declared_type in ("docx", "pptx", "xlsx", "doc", "ppt", "odt", "odp"):
        # Office Open XML / ODF are ZIP-based
        if declared_type in ("docx", "pptx", "xlsx", "odt", "odp"):
            if not header[:4] == b"PK\x03\x04":
                return None
        elif declared_type in ("doc", "ppt"):
            # Legacy OLE2 Compound File Binary Format (or RTF saved as .doc)
            ole2_sig = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
            if not (header.startswith(ole2_sig) or (declared_type == "doc" and header.startswith(b"{\\rtf"))):
                return None
    elif declared_type in ("txt", "md", "csv", "json", "xml", "html", "svg"):
        if b"\x00" in header:
            return None
        try:
            header.decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            try:
                header.decode("latin-1")
            except UnicodeDecodeError:
                return None
    elif declared_type == "rtf":
        if not header.startswith(b"{\\rtf"):
            return None
    elif declared_type == "mp3":
        if not any(header.startswith(sig) for sig in MAGIC_BYTES["mp3"]):
            return None
    elif declared_type == "wav":
        if not (header[:4] == b"RIFF" and header[8:12] == b"WAVE"):
            return None
    elif declared_type == "flac":
        if not header.startswith(b"fLaC"):
            return None
    elif declared_type in ("mp4", "mov"):
        if len(header) < 8 or header[4:8] != b"ftyp":
            return None
    elif declared_type in ("mkv", "webm"):
        if not header.startswith(b"\x1a\x45\xdf\xa3"):
            return None

    return declared_type


def validate_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal."""
    # Strip directory components
    name = Path(filename).name
    # Remove dangerous characters
    safe = "".join(c for c in name if c.isalnum() or c in ".-_ ()")
    return safe[:200] or "unnamed_file"
