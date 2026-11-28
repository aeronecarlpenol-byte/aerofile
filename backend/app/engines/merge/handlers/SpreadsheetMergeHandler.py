"""
AEROFILE — Spreadsheet Merge Handler
Handles CSV row-appending with strict column structure validation (always available),
and XLSX workbook merging (enabled when openpyxl is installed).
"""
import csv
import importlib.util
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


def _has_openpyxl() -> bool:
    return importlib.util.find_spec("openpyxl") is not None


class SpreadsheetMergeHandler(BaseMergeHandler):
    name = "spreadsheet"
    category = "spreadsheets"
    supported_input_types = {"csv"} | ({"xlsx"} if _has_openpyxl() else set())
    supported_output_formats = ["csv"] + (["xlsx"] if _has_openpyxl() else [])

    @classmethod
    def available_input_types(cls) -> set[str]:
        types = {"csv"}
        if _has_openpyxl():
            types.add("xlsx")
        return types

    def can_handle(self, files: list[MergeFileItem], output_format: Optional[str] = None) -> bool:
        if not files:
            return False
        types = {f.detected_type.lower() for f in files}
        if not (types <= self.available_input_types()):
            return False
        return len(types) == 1

    def _read_csv_rows(self, path: Path, delimiter: str) -> list[list[str]]:
        for enc in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                with open(path, "r", encoding=enc, newline="") as f:
                    return list(csv.reader(f, delimiter=delimiter))
            except UnicodeDecodeError:
                continue
        raise ConversionError(f"Could not decode CSV '{path.name}'.")

    def validate(self, files: list[MergeFileItem], options: MergeOptions) -> ValidationReport:
        errors: list[str] = []
        warnings: list[str] = []
        types = {f.detected_type.lower() for f in files}

        if len(types) > 1:
            errors.append(
                f"SpreadsheetMergeHandler requires matching formats (all CSV or all XLSX); got {sorted(types)}."
            )
            return ValidationReport(valid=False, errors=errors, handler_name=self.name)

        stype = next(iter(types))
        delimiter = options.csv_delimiter or ","

        if stype == "csv":
            expected_header: Optional[list[str]] = None
            for item in files:
                try:
                    rows = self._read_csv_rows(item.path, delimiter)
                except Exception as e:
                    errors.append(f"CSV '{item.original_name}' could not be parsed: {e}")
                    continue
                if not rows:
                    errors.append(f"CSV '{item.original_name}' has no rows.")
                    continue
                header = rows[0]
                if expected_header is None:
                    expected_header = header
                elif header != expected_header:
                    errors.append(
                        f"CSV '{item.original_name}' has incompatible columns {header}; "
                        f"expected {expected_header}."
                    )
        elif stype == "xlsx":
            if not _has_openpyxl():
                errors.append("XLSX merging requires 'openpyxl', which is not installed.")
            else:
                import openpyxl
                for item in files:
                    try:
                        wb = openpyxl.load_workbook(str(item.path), read_only=True)
                        wb.close()
                    except Exception as e:
                        errors.append(f"XLSX '{item.original_name}' is corrupted or unreadable: {e}")

        return ValidationReport(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            handler_name=self.name,
            recommended_output_format=stype,
            supported_output_formats=[stype],
        )

    def merge(
        self,
        files: list[MergeFileItem],
        options: MergeOptions,
        output_dir: Path,
        job_id: str,
    ) -> MergeResult:
        stype = files[0].detected_type.lower()

        if stype == "csv":
            delimiter = options.csv_delimiter or ","
            out_filename = "merged.csv"
            out_path = output_dir / out_filename
            expected_header: Optional[list[str]] = None
            total_rows = 0

            with open(out_path, "w", encoding="utf-8", newline="") as out_f:
                writer = csv.writer(out_f, delimiter=delimiter)
                for idx, item in enumerate(files):
                    rows = self._read_csv_rows(item.path, delimiter)
                    if not rows:
                        raise ConversionError(f"CSV '{item.original_name}' is empty.")
                    header, data_rows = rows[0], rows[1:]
                    if expected_header is None:
                        expected_header = header
                        writer.writerow(header)
                    elif header != expected_header:
                        raise ConversionError(
                            f"CSV '{item.original_name}' column mismatch: {header} != {expected_header}."
                        )
                    writer.writerows(data_rows)
                    total_rows += len(data_rows)

            # Verify output
            with open(out_path, "r", encoding="utf-8", newline="") as vf:
                parsed = list(csv.reader(vf, delimiter=delimiter))
                if not parsed:
                    raise ConversionError("Merged CSV verification failed.")

            return MergeResult(
                job_id=job_id,
                output_path=out_path,
                output_filename=out_filename,
                output_format="csv",
                size_bytes=out_path.stat().st_size,
                metadata={"row_count": total_rows, "columns": expected_header or []},
            )

        if stype == "xlsx" and _has_openpyxl():
            import openpyxl
            from copy import copy

            out_filename = "merged.xlsx"
            out_path = output_dir / out_filename
            master = openpyxl.Workbook()
            master.remove(master.active)
            used_names: set[str] = set()

            for item in files:
                wb = openpyxl.load_workbook(str(item.path))
                for sheet_name in wb.sheetnames:
                    src_ws = wb[sheet_name]
                    base_name = sheet_name[:28]
                    candidate = base_name
                    counter = 1
                    while candidate in used_names:
                        suffix = f"_{counter}"
                        candidate = f"{base_name[:31 - len(suffix)]}{suffix}"
                        counter += 1
                    used_names.add(candidate)
                    dst_ws = master.create_sheet(title=candidate)
                    for row in src_ws.iter_rows():
                        for cell in row:
                            new_cell = dst_ws.cell(row=cell.row, column=cell.column, value=cell.value)
                            if cell.has_style:
                                new_cell.font = copy(cell.font)
                                new_cell.fill = copy(cell.fill)
                                new_cell.border = copy(cell.border)
                                new_cell.alignment = copy(cell.alignment)
                                new_cell.number_format = cell.number_format
                wb.close()

            master.save(str(out_path))
            verify_wb = openpyxl.load_workbook(str(out_path), read_only=True)
            sheet_count = len(verify_wb.sheetnames)
            verify_wb.close()

            return MergeResult(
                job_id=job_id,
                output_path=out_path,
                output_filename=out_filename,
                output_format="xlsx",
                size_bytes=out_path.stat().st_size,
                metadata={"worksheet_count": sheet_count},
            )

        raise ConversionError(f"Spreadsheet type '{stype}' is not available on this server.")
