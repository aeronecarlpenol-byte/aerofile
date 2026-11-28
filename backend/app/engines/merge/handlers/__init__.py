"""AEROFILE Universal Merge Engine — Format Handlers."""
from app.engines.merge.handlers.PDFMergeHandler import PDFMergeHandler
from app.engines.merge.handlers.ImageMergeHandler import ImageMergeHandler
from app.engines.merge.handlers.DocumentMergeHandler import DocumentMergeHandler
from app.engines.merge.handlers.SpreadsheetMergeHandler import SpreadsheetMergeHandler
from app.engines.merge.handlers.PresentationMergeHandler import PresentationMergeHandler
from app.engines.merge.handlers.AudioMergeHandler import AudioMergeHandler
from app.engines.merge.handlers.VideoMergeHandler import VideoMergeHandler

__all__ = [
    "PDFMergeHandler",
    "ImageMergeHandler",
    "DocumentMergeHandler",
    "SpreadsheetMergeHandler",
    "PresentationMergeHandler",
    "AudioMergeHandler",
    "VideoMergeHandler",
]
