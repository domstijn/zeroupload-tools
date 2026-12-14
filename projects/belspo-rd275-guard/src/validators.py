"""Primary statutory validators: Belgian RRN/BIS Mod-97, BELSPO filing windows, Art. 275/3 §2 diplomas, Art. 1:24 WVV."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from .models import (
    BelspoProject,
    CompanyProfile,
    Diagnostic,
    Researcher,
)


def validate_belgian_rrn(rrn: str) -> bool:
    """Validate 11-digit Belgian Rijksregisternummer / BIS number using Federal Mod-97 rules."""
    raise NotImplementedError("Stage 3 implementation pending")


def validate_belspo_project(project: BelspoProject) -> tuple[bool, list[Diagnostic], date | None, date | None]:
    """Verify BELSPO pre-notification and mandatory expected_end_date (Cassation 6 Jan 2023)."""
    raise NotImplementedError("Stage 3 implementation pending")


def classify_researcher_diploma(researcher: Researcher) -> tuple[str, list[Diagnostic]]:
    """Map researcher qualification to Finprof code ('32' | '33' | '34' | 'INELIGIBLE') with diagnostics."""
    raise NotImplementedError("Stage 3 implementation pending")


def is_small_company_wvv(company: CompanyProfile) -> bool:
    """Evaluate Art. 1:24 §1-6 WVV size thresholds (small if <= 1 threshold exceeded)."""
    raise NotImplementedError("Stage 3 implementation pending")


def is_yic_qualified(company: CompanyProfile) -> tuple[bool, list[Diagnostic]]:
    """Check Young Innovative Company (code 31) statutory conditions."""
    raise NotImplementedError("Stage 3 implementation pending")
