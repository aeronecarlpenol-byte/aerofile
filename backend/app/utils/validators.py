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
    "ico":  [b"\x00\x00\x01\x00"],
    "avif": [],                # ISO BMFF ftypavif / ftypavis
    # Office Open XML (DOCX, PPTX, XLSX) & EPUB & ZIP are PKZIP-based
    "zip":  [b"PK\x03\x04", b"PK\x05\x06"],
    "tar":  [],                # ustar at offset 257
    "gz":   [b"\x1f\x8b"],
    "txt":  [],                # text — no magic, detect by decoding
    "csv":  [],                # csv — text-based
    "tsv":  [],                # tsv — text-based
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
    ".ico":  "ico",
    ".avif": "avif",
    ".docx": "docx",
    ".doc":  "doc",
    ".pptx": "pptx",
    ".ppt":  "ppt",
    ".xlsx": "xlsx",
    ".csv":  "csv",
    ".tsv":  "tsv",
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
    ".zip":  "zip",
    ".tar":  "tar",
    ".gz":   "gz",
    ".tgz":  "gz",
    ".mp3":  "mp3",
    ".wav":  "wav",
    ".flac": "flac",
    ".mp4":  "mp4",
    ".mov":  "mov",
    ".mkv":  "mkv",
    ".webm": "webm",
}

IMAGE_TYPES = {"png", "jpg", "jpeg", "webp", "bmp", "gif", "tiff", "ico", "avif"}
DOCUMENT_TYPES = {"pdf", "docx", "doc", "odt"}
SPREADSHEET_TYPES = {"xlsx", "csv", "tsv"}
PRESENTATION_TYPES = {"pptx", "ppt", "odp"}
TEXT_TYPES = {"txt", "rtf", "md", "json", "xml", "html", "svg"}
ARCHIVE_TYPES = {"zip", "tar", "gz"}
AUDIO_TYPES = {"mp3", "wav", "flac"}
VIDEO_TYPES = {"mp4", "mov", "mkv", "webm"}

ALL_SUPPORTED = (
    IMAGE_TYPES
    | DOCUMENT_TYPES
    | SPREADSHEET_TYPES
    | PRESENTATION_TYPES
    | TEXT_TYPES
    | ARCHIVE_TYPES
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
    elif declared_type in ("png", "jpg", "jpeg", "bmp", "gif", "tiff", "ico"):
        sigs = MAGIC_BYTES.get(declared_type, [])
        if sigs and not any(header.startswith(sig) for sig in sigs):
            return None
    elif declared_type == "avif":
        if len(header) < 12 or header[4:8] != b"ftyp" or b"avif" not in header[8:24] and b"avis" not in header[8:24]:
            return None
    elif declared_type == "webp":
        if not (header[:4] == b"RIFF" and header[8:12] == b"WEBP"):
            return None
    elif declared_type == "zip":
        if not any(header.startswith(sig) for sig in MAGIC_BYTES["zip"]):
            return None
    elif declared_type == "tar":
        # POSIX ustar magic at offset 257 (if header >= 265 bytes), or allow valid tar header
        if len(header) >= 265 and header[257:262] != b"ustar":
            return None
    elif declared_type == "gz":
        if not header.startswith(b"\x1f\x8b"):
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
    elif declared_type in ("txt", "md", "csv", "tsv", "json", "xml", "html", "svg"):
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


def detect_signature_format(header: bytes) -> Optional[str]:
    """Identify binary format strictly from magic bytes (ignoring extension)."""
    if header.startswith(b"%PDF"):
        return "pdf"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if header.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "webp"
    if header[:4] == b"RIFF" and header[8:12] == b"WAVE":
        return "wav"
    if header.startswith(b"BM"):
        return "bmp"
    if header.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if header.startswith((b"II*\x00", b"MM\x00*")):
        return "tiff"
    if header.startswith(b"\x00\x00\x01\x00"):
        return "ico"
    if len(header) >= 12 and header[4:8] == b"ftyp":
        if b"avif" in header[8:24] or b"avis" in header[8:24]:
            return "avif"
        return "mp4"
    if header.startswith(b"{\\rtf"):
        return "rtf"
    if header.startswith(b"\x1f\x8b"):
        return "gz"
    if len(header) >= 265 and header[257:262] == b"ustar":
        return "tar"
    if header.startswith(b"PK\x03\x04"):
        return "zip"
    if header.startswith(b"fLaC"):
        return "flac"
    if any(header.startswith(sig) for sig in MAGIC_BYTES["mp3"]):
        return "mp3"
    if header.startswith(b"\x1a\x45\xdf\xa3"):
        return "mkv"
    return None


def get_format_category(fmt: str) -> str:
    f = fmt.lower()
    if f in IMAGE_TYPES:
        return "image"
    if f in DOCUMENT_TYPES:
        return "document"
    if f in SPREADSHEET_TYPES:
        return "spreadsheet"
    if f in PRESENTATION_TYPES:
        return "presentation"
    if f in ARCHIVE_TYPES:
        return "archive"
    if f in AUDIO_TYPES:
        return "audio"
    if f in VIDEO_TYPES:
        return "video"
    if f in TEXT_TYPES:
        return "text"
    return "unknown"


MIME_BY_FORMAT: dict[str, str] = {
    "pdf": "application/pdf",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "bmp": "image/bmp",
    "gif": "image/gif",
    "tiff": "image/tiff",
    "ico": "image/x-icon",
    "avif": "image/avif",
    "svg": "image/svg+xml",
    "txt": "text/plain",
    "md": "text/markdown",
    "csv": "text/csv",
    "tsv": "text/tab-separated-values",
    "json": "application/json",
    "xml": "application/xml",
    "html": "text/html",
    "rtf": "application/rtf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "odt": "application/vnd.oasis.opendocument.text",
    "odp": "application/vnd.oasis.opendocument.presentation",
    "zip": "application/zip",
    "tar": "application/x-tar",
    "gz": "application/gzip",
    "mp3": "audio/mpeg",
    "wav": "audio/wav",
    "flac": "audio/flac",
    "mp4": "video/mp4",
    "mov": "video/quicktime",
    "mkv": "video/x-matroska",
    "webm": "video/webm",
}


def inspect_file_format(header: bytes, filename: str) -> dict:
    """Inspect magic bytes + extension, flagging mismatches and returning metadata."""
    ext = Path(filename).suffix.lower()
    declared = SUPPORTED_MIME_TYPES.get(ext)
    sig_fmt = detect_signature_format(header)
    warnings: list[str] = []
    mismatched = False

    # ZIP-based containers (docx, xlsx, pptx, odt, odp) share PK\x03\x04 signature
    zip_containers = {"docx", "xlsx", "pptx", "odt", "odp", "zip"}
    mkv_containers = {"mkv", "webm"}
    mp4_containers = {"mp4", "mov"}

    if sig_fmt and declared:
        norm_declared = "jpg" if declared == "jpeg" else declared
        if sig_fmt != norm_declared:
            if not (
                (sig_fmt == "zip" and norm_declared in zip_containers)
                or (sig_fmt == "mkv" and norm_declared in mkv_containers)
                or (sig_fmt == "mp4" and norm_declared in mp4_containers)
            ):
                mismatched = True
                warnings.append(
                    f"Extension '.{declared}' does not match file signature ({sig_fmt.upper()})."
                )

    actual = sig_fmt if mismatched else (declared or sig_fmt)
    if actual == "jpeg":
        actual = "jpg"

    return {
        "filename": validate_filename(filename),
        "declared_extension": ext.lstrip(".") or None,
        "detected_format": actual,
        "signature_format": sig_fmt,
        "mismatched_extension": mismatched,
        "category": get_format_category(actual) if actual else "unknown",
        "mime_type": MIME_BY_FORMAT.get(actual or "", "application/octet-stream"),
        "warnings": warnings,
    }


def validate_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal."""
    # Strip directory components
    name = Path(filename).name
    # Remove dangerous characters
    safe = "".join(c for c in name if c.isalnum() or c in ".-_ ()")
    return safe[:200] or "unnamed_file"
