"""Deterministic Decimal calculation engine for Belgian Art. 275/3 WIB 92 R&D exemptions."""

from __future__ import annotations

from decimal import Decimal
from typing import Sequence

from .models import (
    BelspoProject,
    CompanyProfile,
    PayslipRecord,
    PeriodCalculationResult,
    Researcher,
    TimesheetEntry,
)


def get_programmawet_factor(tax_year: int) -> Decimal:
    """Return statutory Programmawet correction factor (<=2026: 1.0000, 2027: 0.9700, 2028: 0.9335, >=2029: 0.9590)."""
    raise NotImplementedError("Stage 3 implementation pending")


def allocate_largest_remainder_cents(
    total_cap_eur: Decimal,
    weights: Sequence[tuple[str, Decimal]],
) -> dict[str, Decimal]:
    """Pro-rata allocate total_cap_eur in integer cents with largest-remainder tie-break."""
    raise NotImplementedError("Stage 3 implementation pending")


def calculate_period(
    company: CompanyProfile,
    period_ym: str,
    projects: Sequence[BelspoProject],
    researchers: Sequence[Researcher],
    payslips: Sequence[PayslipRecord],
    timesheets: Sequence[TimesheetEntry],
) -> PeriodCalculationResult:
    """Compute monthly Art. 275/3 WIB 92 R&D BV exemption, Bachelor cap & Finprof 274.20 totals."""
    raise NotImplementedError("Stage 3 implementation pending")


def reconcile_annual_bachelor_cap(
    monthly_results: Sequence[PeriodCalculationResult],
) -> dict[str, Decimal | bool]:
    """Compute 12-month calendar-year Master/PhD vs Bachelor cap ceiling & true-up delta."""
    raise NotImplementedError("Stage 3 implementation pending")
