"""Formula-hardened FOD Financien Nominatieve Lijst, Finprof 274.20 & Audit Defense ZIP exporters."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from .ledger import TimesheetLedger
from .models import PeriodCalculationResult


def sanitize_csv_text(value: str) -> str:
    """Neutralize spreadsheet formula injection (=, +, -, @, tab, CR) on non-numeric text cells."""
    raise NotImplementedError("Stage 3 implementation pending")


def sanitize_html_text(value: str) -> str:
    """Escape untrusted HTML/script tags for UI/manifest safety."""
    raise NotImplementedError("Stage 3 implementation pending")


def export_nominatieve_lijst_csv(
    result: PeriodCalculationResult,
    app_slug: str = "belspo-rd275-guard",
    cache_dir: Optional[Path | str] = None,
) -> str:
    """Render Pro-gated FOD Financien Nominatieve Lijst CSV."""
    raise NotImplementedError("Stage 3 implementation pending")


def export_finprof_274_20_csv(
    result: PeriodCalculationResult,
    app_slug: str = "belspo-rd275-guard",
    cache_dir: Optional[Path | str] = None,
) -> str:
    """Render Pro-gated Finprof 274.20 negative exemption summary CSV by code 31/32/33/34."""
    raise NotImplementedError("Stage 3 implementation pending")


def build_audit_zip(
    result: PeriodCalculationResult,
    ledger: TimesheetLedger,
    app_slug: str = "belspo-rd275-guard",
    cache_dir: Optional[Path | str] = None,
) -> bytes:
    """Build deterministic SHA-256-manifested FOD Financien Audit Defense ZIP archive (Pro gated)."""
    raise NotImplementedError("Stage 3 implementation pending")
