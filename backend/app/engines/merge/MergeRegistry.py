"""
AEROFILE — Merge Registry
Maintains registered format handlers, checks runtime availability,
and resolves the appropriate handler for a given set of files.
"""
from typing import Optional

from app.engines.merge.base import BaseMergeHandler, MergeFileItem
from app.engines.merge.handlers import (
    PDFMergeHandler,
    ImageMergeHandler,
    DocumentMergeHandler,
    SpreadsheetMergeHandler,
    PresentationMergeHandler,
    AudioMergeHandler,
    VideoMergeHandler,
)


class MergeRegistry:
    """Central registry of format-specific merge handlers."""

    def __init__(self) -> None:
        self._handlers: list[BaseMergeHandler] = []
        self._register_defaults()

    def _register_defaults(self) -> None:
        self.register(PDFMergeHandler())
        self.register(ImageMergeHandler())
        self.register(DocumentMergeHandler())
        self.register(SpreadsheetMergeHandler())
        self.register(PresentationMergeHandler())
        self.register(AudioMergeHandler())
        self.register(VideoMergeHandler())

    def register(self, handler: BaseMergeHandler) -> None:
        self._handlers.append(handler)

    def enabled_handlers(self) -> list[BaseMergeHandler]:
        return [h for h in self._handlers if h.is_available()]

    def find_handler(
        self,
        files: list[MergeFileItem],
        output_format: Optional[str] = None,
    ) -> Optional[BaseMergeHandler]:
        for handler in self.enabled_handlers():
            if handler.can_handle(files, output_format):
                return handler
        return None

    def find_handler_for_single(self, item: MergeFileItem) -> Optional[BaseMergeHandler]:
        return self.find_handler([item], None)

    def get_capabilities(self) -> dict:
        """
        Return ONLY the formats and handlers that are actually functional
        in the current runtime environment.
        """
        enabled_formats: set[str] = set()
        handlers_info: list[dict] = []
        unavailable: list[dict] = []

        for h in self._handlers:
            if not h.is_available():
                unavailable.append({
                    "handler": h.name,
                    "category": h.category,
                    "reason": h.unavailable_reason() or "Required runtime dependency is missing.",
                })
                continue

            if hasattr(h, "available_input_types"):
                inputs = sorted(h.available_input_types())
            else:
                inputs = sorted(h.supported_input_types)

            enabled_formats.update(inputs)
            handlers_info.append({
                "handler": h.name,
                "category": h.category,
                "input_formats": inputs,
                "output_formats": list(h.supported_output_formats),
            })

        return {
            "enabled_formats": sorted(enabled_formats),
            "handlers": handlers_info,
            "unavailable_handlers": unavailable,
        }
