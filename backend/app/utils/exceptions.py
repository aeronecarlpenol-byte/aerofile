"""
AEROFILE Backend — Custom Exceptions
"""
from fastapi import HTTPException


class UnifileException(Exception):
    """Base exception for AEROFILE."""
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class FileTooLargeError(UnifileException):
    def __init__(self, filename: str, size: int, limit: int):
        super().__init__(
            f"File '{filename}' is {size / 1_048_576:.1f} MB, "
            f"exceeding the {limit / 1_048_576:.0f} MB limit.",
            status_code=413,
        )


class UnsupportedFormatError(UnifileException):
    def __init__(self, filename: str, detected: str):
        super().__init__(
            f"File '{filename}' has unsupported format: {detected}. "
            "Supported formats: PDF, PNG, JPG, JPEG, WEBP, BMP, TIFF, "
            "DOCX, DOC, PPTX, PPT, TXT, RTF.",
            status_code=415,
        )


class SessionNotFoundError(UnifileException):
    def __init__(self, session_id: str):
        super().__init__(
            f"Session '{session_id}' not found or expired.",
            status_code=404,
        )


class ConversionError(UnifileException):
    def __init__(self, message: str):
        super().__init__(f"Conversion failed: {message}", status_code=422)


class EmptyMergeError(UnifileException):
    def __init__(self):
        super().__init__(
            "No files provided for merge. Upload at least one file.",
            status_code=400,
        )


class SessionLimitError(UnifileException):
    def __init__(self, message: str):
        super().__init__(message, status_code=413)
