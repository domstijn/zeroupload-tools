"""Tamper-evident SHA-256 hash-chained weekly timesheet ledger & CSV importer."""

from __future__ import annotations

from typing import Optional

from .models import ChainRecord, Diagnostic, TimesheetEntry


class TimesheetLedger:
    """Append-only SHA-256 hash chain storing researcher timesheet declarations & amendments."""

    def __init__(self) -> None:
        self._records: list[ChainRecord] = []

    @property
    def records(self) -> tuple[ChainRecord, ...]:
        raise NotImplementedError("Stage 3 implementation pending")

    def append_entry(self, entry: TimesheetEntry, recorded_at: Optional[str] = None) -> ChainRecord:
        """Append a timesheet entry idempotently on entry_id, linking prev_hash -> sha256."""
        raise NotImplementedError("Stage 3 implementation pending")

    def append_amendment(
        self,
        original_entry_id: str,
        amended_entry: TimesheetEntry,
        reason: str,
        recorded_at: Optional[str] = None,
    ) -> ChainRecord:
        """Append an amendment superseding an earlier entry while keeping immutable history."""
        raise NotImplementedError("Stage 3 implementation pending")

    def active_entries(self) -> tuple[TimesheetEntry, ...]:
        """Return currently effective non-superseded timesheet entries."""
        raise NotImplementedError("Stage 3 implementation pending")

    def verify_chain(self) -> tuple[bool, list[Diagnostic]]:
        """Recompute every SHA-256 link in sequence order; detect any byte mutation."""
        raise NotImplementedError("Stage 3 implementation pending")

    def to_dicts(self) -> list[dict]:
        """Serialize chain records deterministically for audit defense bundles."""
        raise NotImplementedError("Stage 3 implementation pending")


def parse_timesheets_csv(
    csv_text: str,
    known_project_ids: Optional[set[str]] = None,
    validate_rrn: bool = True,
) -> tuple[list[TimesheetEntry], list[Diagnostic]]:
    """Parse European/standard CSV with BOM stripping and strict row-level diagnostics."""
    raise NotImplementedError("Stage 3 implementation pending")
