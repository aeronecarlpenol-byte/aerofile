"""
AEROFILE — Universal Merge Engine
Extensible, format-aware merging system.
"""
from app.engines.merge.base import (
    BaseMergeHandler,
    MergeFileItem,
    MergeOptions,
    MergeResult,
    ValidationReport,
)
from app.engines.merge.MergeEngine import MergeEngine, get_merge_engine
from app.engines.merge.MergeRegistry import MergeRegistry
from app.engines.merge.MergeValidator import MergeValidator
from app.engines.merge.MergeQueue import MergeQueue

__all__ = [
    "BaseMergeHandler",
    "MergeFileItem",
    "MergeOptions",
    "MergeResult",
    "ValidationReport",
    "MergeEngine",
    "get_merge_engine",
    "MergeRegistry",
    "MergeValidator",
    "MergeQueue",
]
