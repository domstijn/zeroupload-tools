"""Typed domain models, statutory constants, and exceptions for BELSPOGuard (Art. 275/3 WIB 92)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

ZERO = Decimal("0.00")
EXEMPTION_RATE = Decimal("0.80")
SMALL_BACHELOR_CAP_RATE = Decimal("0.50")
LARGE_BACHELOR_CAP_RATE = Decimal("0.25")
WVV_MAX_FTE = Decimal("50")
WVV_MAX_TURNOVER_EUR = Decimal("11250000.00")
WVV_MAX_BALANCE_SHEET_EUR = Decimal("6000000.00")
YIC_MIN_RD_COST_RATIO = Decimal("0.15")
YIC_MAX_AGE_YEARS = 10

FINPROF_CODE_NAMES = {
    "31": "Young Innovative Company (YIC) — Art. 275/3 §1, 3°",
    "32": "Doctorate (PhD) / Civil Engineer — Art. 275/3 §2, 1°",
    "33": "Master (or equivalent) — Art. 275/3 §2, 2°",
    "34": "Academic / Professional Bachelor — Art. 275/3 §2, 3°-4°",
}

PROGRAMMAWET_FACTORS = {
    2026: Decimal("1.0000"),
    2027: Decimal("0.9700"),
    2028: Decimal("0.9335"),
    2029: Decimal("0.9590"),
}

# Art. 275/3 §2 WIB 92 statutory diploma domains (Flemish & Francophone Communities)
PHD_DOMAINS = frozenset({
    "wetenschappen",
    "toegepaste_wetenschappen",
    "exacte_wetenschappen",
    "geneeskunde",
    "diergeneeskunde",
    "farmaceutische_wetenschappen",
    "burgerlijk_ingenieur",
    "sciences",
    "sciences_appliquees",
    "ingenieur_civil",
})

MASTER_AND_ACAD_BACHELOR_DOMAINS = frozenset({
    # Flemish Community
    "wetenschappen",
    "toegepaste_wetenschappen",
    "toegepaste_biologische_wetenschappen",
    "biowetenschappen",
    "geneeskunde",
    "diergeneeskunde",
    "farmaceutische_wetenschappen",
    "biomedische_wetenschappen",
    "industriele_wetenschappen_en_technologie",
    "nautische_wetenschappen",
    "biotechniek",
    "architectuur",
    "productontwikkeling",
    "burgerlijk_ingenieur",
    # Francophone Community
    "sciences",
    "ingenieur",
    "agronomie_et_bio_ingenieur",
    "sciences_biomedicales_et_pharmaceutiques",
    "medecine",
    "medecine_veterinaire",
    "architecture_et_urbanisme",
    "sciences_industrielles",
    "sciences_agronomiques_appliquees",
})

PROF_BACHELOR_DOMAINS = frozenset({
    # Flemish Community
    "biotechniek",
    "gezondheidszorg",
    "industriele_wetenschappen_en_technologie",
    "nautische_wetenschappen",
    "handelswetenschappen_informatica",
    # Francophone Community
    "paramedical",
    "technique_biotechnique",
    "technique_sciences_industrielles",
})


def q2(value: Decimal) -> Decimal:
    """Quantize a Decimal amount to 2 decimal places using ROUND_HALF_UP."""
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class BELSPODomainError(ValueError):
    """Raised when deterministic statutory or structural invariants are violated."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(f"[{code}] {message}")


class ProLicenseError(PermissionError):
    """Raised when a Pro feature is invoked without a valid Polar license."""

    def __init__(self, reason: str) -> None:
        self.code = "ERR_PRO_LICENSE_REQUIRED"
        super().__init__(f"[ERR_PRO_LICENSE_REQUIRED] {reason}")


@dataclass(frozen=True)
class Diagnostic:
    code: str
    severity: str  # "ERROR" | "WARN" | "INFO"
    message: str
    subject_id: str = ""
    row_number: Optional[int] = None


@dataclass(frozen=True)
class CompanyProfile:
    company_id: str
    legal_name: str
    fte_avg: Decimal
    annual_turnover_eur: Decimal
    balance_sheet_total_eur: Decimal
    company_age_years: int = 5
    is_yic_claimed: bool = False
    rd_cost_ratio: Decimal = Decimal("0.00")
    region: str = "flanders"


@dataclass(frozen=True)
class BelspoProject:
    project_id: str
    title: str
    belspo_reference: str
    research_category: str
    submitted_at: Optional[date]
    start_date: Optional[date]
    expected_end_date: Optional[date]


@dataclass(frozen=True)
class Researcher:
    employee_id: str
    full_name: str
    address: str
    rrn: str
    degree_level: str  # "phd" | "master" | "acad_bachelor" | "prof_bachelor" | "other"
    degree_community: str  # "flanders" | "french" | "foreign"
    degree_domain: str
    degree_title: str = ""
    foreign_diploma: bool = False
    naric_verified: bool = False
    belspo_advice_ref: Optional[str] = None


@dataclass(frozen=True)
class PayslipRecord:
    employee_id: str
    period_ym: str
    gross_taxable_eur: Decimal
    total_bv_withheld_eur: Decimal
    fiscaal_voluntariaat_eur: Decimal = ZERO
    excluded_remuneration_bv_eur: Decimal = ZERO


@dataclass(frozen=True)
class TimesheetEntry:
    entry_id: str
    employee_id: str
    project_id: str
    work_date: date
    rd_hours: Decimal
    non_rd_worked_hours: Decimal = ZERO
    statutory_paid_leave_hours: Decimal = ZERO
    evidence_ref: str = ""
    supersedes_entry_id: Optional[str] = None
    amendment_reason: str = ""


@dataclass(frozen=True)
class ChainRecord:
    seq: int
    entry_id: str
    recorded_at: str
    prev_hash: str
    entry_hash: str
    entry: TimesheetEntry
    superseded: bool = False


@dataclass(frozen=True)
class EmployeeExemptionResult:
    employee_id: str
    full_name: str
    rrn: str
    finprof_code: str  # "31" | "32" | "33" | "34" | "INELIGIBLE"
    eligible_rd_hours: Decimal
    actual_worked_hours: Decimal
    statutory_paid_leave_hours: Decimal
    rd_ratio: Decimal
    statutory_bv_eligible_eur: Decimal
    gross_80pct_eur: Decimal
    capped_exemption_eur: Decimal
    net_exemption_eur: Decimal
    gross_taxable_eur: Decimal = ZERO
    total_bv_withheld_eur: Decimal = ZERO
    diagnostics: tuple[Diagnostic, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class PeriodCalculationResult:
    company_id: str
    period_ym: str
    tax_year: int
    is_small_company: bool
    yic_qualified: bool
    bachelor_cap_rate: Decimal
    master_phd_pool_eur: Decimal
    bachelor_cap_eur: Decimal
    programmawet_factor: Decimal
    total_net_exemption_eur: Decimal
    finprof_274_20_totals: dict[str, Decimal]
    employee_results: tuple[EmployeeExemptionResult, ...]
    diagnostics: tuple[Diagnostic, ...]
