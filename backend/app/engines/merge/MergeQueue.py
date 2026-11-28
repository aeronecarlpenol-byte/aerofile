"""
AEROFILE — Merge Queue
Groups compatible files into merge sessions and preserves user ordering.
"""
from dataclasses import dataclass, field
from app.engines.merge.base import MergeFileItem


@dataclass
class MergeGroup:
    """A group of files that share a compatible merge strategy."""
    group_id: str
    category: str
    handler_name: str
    recommended_output_format: str
    supported_output_formats: list[str]
    files: list[MergeFileItem] = field(default_factory=list)


class MergeQueue:
    """Manages ordered files and groups compatible formats together."""

    def __init__(self, items: list[MergeFileItem] | None = None):
        self.items: list[MergeFileItem] = list(items or [])

    def add(self, item: MergeFileItem) -> None:
        self.items.append(item)

    def reorder(self, file_ids: list[str]) -> list[MergeFileItem]:
        by_id = {item.file_id: item for item in self.items}
        ordered = [by_id[fid] for fid in file_ids if fid in by_id]
        self.items = ordered
        return self.items

    def group_compatible(self, registry) -> tuple[list[MergeGroup], list[MergeFileItem]]:
        """
        Partition queued files into compatible merge groups based on enabled handlers.
        Returns (groups, unsupported_items).
        """
        groups_by_handler: dict[str, MergeGroup] = {}
        unsupported: list[MergeFileItem] = []

        for item in self.items:
            handler = registry.find_handler_for_single(item)
            if handler is None:
                unsupported.append(item)
                continue
            if handler.name not in groups_by_handler:
                groups_by_handler[handler.name] = MergeGroup(
                    group_id=f"group-{handler.name}",
                    category=handler.category,
                    handler_name=handler.name,
                    recommended_output_format=handler.supported_output_formats[0],
                    supported_output_formats=list(handler.supported_output_formats),
                )
            groups_by_handler[handler.name].files.append(item)

        return list(groups_by_handler.values()), unsupported
