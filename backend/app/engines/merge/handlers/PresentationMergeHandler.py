"""
AEROFILE — Presentation Merge Handler
Combines PPTX presentations when python-pptx is installed.
"""
import importlib.util
from copy import deepcopy
from pathlib import Path
from typing import Optional

from app.engines.merge.base import (
    BaseMergeHandler,
    MergeFileItem,
    MergeOptions,
    MergeResult,
    ValidationReport,
)
from app.utils.exceptions import ConversionError


class PresentationMergeHandler(BaseMergeHandler):
    name = "presentation"
    category = "presentations"
    supported_input_types = {"pptx"}
    supported_output_formats = ["pptx"]

    @classmethod
    def is_available(cls) -> bool:
        return importlib.util.find_spec("pptx") is not None

    @classmethod
    def unavailable_reason(cls) -> Optional[str]:
        if not cls.is_available():
            return "python-pptx is not installed in the current runtime."
        return None

    def can_handle(self, files: list[MergeFileItem], output_format: Optional[str] = None) -> bool:
        if not self.is_available() or not files:
            return False
        if output_format and output_format.lower() != "pptx":
            return False
        return all(f.detected_type.lower() == "pptx" for f in files)

    def validate(self, files: list[MergeFileItem], options: MergeOptions) -> ValidationReport:
        errors: list[str] = []
        if not self.is_available():
            errors.append("PPTX merging is not available: python-pptx is not installed.")
            return ValidationReport(valid=False, errors=errors, handler_name=self.name)

        from pptx import Presentation
        for item in files:
            try:
                Presentation(str(item.path))
            except Exception as e:
                errors.append(f"PPTX '{item.original_name}' is corrupted or unreadable: {e}")

        return ValidationReport(
            valid=len(errors) == 0,
            errors=errors,
            handler_name=self.name,
            recommended_output_format="pptx",
            supported_output_formats=["pptx"],
        )

    def merge(
        self,
        files: list[MergeFileItem],
        options: MergeOptions,
        output_dir: Path,
        job_id: str,
    ) -> MergeResult:
        if not self.is_available():
            raise ConversionError("PPTX merging requires python-pptx.")

        from pptx import Presentation

        out_path = output_dir / "merged.pptx"
        master = Presentation(str(files[0].path))
        blank_layout = master.slide_layouts[-1]

        for item in files[1:]:
            src = Presentation(str(item.path))
            for src_slide in src.slides:
                dst_slide = master.slides.add_slide(blank_layout)
                for shape in src_slide.shapes:
                    dst_slide.shapes._spTree.insert_element_before(
                        deepcopy(shape.element), "p:extLst"
                    )

        master.save(str(out_path))
        verify = Presentation(str(out_path))
        slide_count = len(verify.slides)

        return MergeResult(
            job_id=job_id,
            output_path=out_path,
            output_filename="merged.pptx",
            output_format="pptx",
            size_bytes=out_path.stat().st_size,
            page_count=slide_count,
            metadata={"slide_count": slide_count},
        )
