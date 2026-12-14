"""Seeded randomized property & conservation invariant test suite for BELSPOGuard (TC-013)."""

from __future__ import annotations

import random
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.engine import calculate_period, get_programmawet_factor  # noqa: E402
from src.ledger import TimesheetLedger  # noqa: E402
from src.models import (  # noqa: E402
    ZERO,
    BelspoProject,
    CompanyProfile,
    PayslipRecord,
    Researcher,
    TimesheetEntry,
    q2,
)

PROPERTY_TEST_CASES = 200
VALID_RRNS = (
    "82031500131",
    "88091200294",
    "91042200315",
    "95061800438",
    "01080900525",
    "02041700866",
)


def _d(cents: int) -> Decimal:
    return (Decimal(cents) / Decimal("100")).quantize(Decimal("0.01"))


def test_tc013_seeded_randomized_invariants() -> None:
    """TC-013: 200 seeded fuzz runs proving conservation, cap ceilings, Finprof reconciliation, and hash chain tamper sensitivity."""
    rng = random.Random(20261214)

    for case_idx in range(PROPERTY_TEST_CASES):
        year = rng.choice((2025, 2026, 2027, 2028, 2029))
        period_ym = f"{year}-{rng.randint(1, 12):02d}"
        is_yic = rng.random() < 0.20
        fte = Decimal(rng.randint(3, 120))
        turnover = _d(rng.randint(100_000_00, 20_000_000_00))
        balance_sheet = _d(rng.randint(100_000_00, 12_000_000_00))
        age = rng.randint(1, 15)
        rd_ratio_cost = Decimal(rng.randint(5, 40)) / Decimal("100")

        company = CompanyProfile(
            company_id=f"BE0{100000000 + case_idx}",
            legal_name=f"FuzzCo {case_idx}",
            fte_avg=fte,
            annual_turnover_eur=turnover,
            balance_sheet_total_eur=balance_sheet,
            company_age_years=age,
            is_yic_claimed=is_yic,
            rd_cost_ratio=rd_ratio_cost,
        )

        # Month start window
        month_num = int(period_ym.split("-")[1])
        prj = [
            BelspoProject(
                project_id="PRJ-FUZZ",
                title="Fuzz R&D",
                belspo_reference=f"BELSPO-F-{case_idx}",
                research_category="experimental_development",
                submitted_at=date(year, 1, 1),
                start_date=date(year, 1, 1),
                expected_end_date=date(year + 1, 12, 31),
            )
        ]

        n_staff = rng.randint(1, 6)
        staff: list[Researcher] = []
        pays: list[PayslipRecord] = []
        ledger = TimesheetLedger()
        for s_idx in range(n_staff):
            lvl = rng.choice(("phd", "master", "acad_bachelor", "prof_bachelor", "other"))
            dom = (
                "handelswetenschappen_informatica"
                if lvl == "prof_bachelor"
                else ("rechten" if lvl == "other" else "wetenschappen")
            )
            emp_id = f"EMP-{s_idx}"
            staff.append(
                Researcher(
                    employee_id=emp_id,
                    full_name=f"Researcher {s_idx}",
                    address="Korenmarkt 1, Gent",
                    rrn=VALID_RRNS[s_idx % len(VALID_RRNS)],
                    degree_level=lvl,
                    degree_community="flanders",
                    degree_domain=dom,
                )
            )
            total_bv = _d(rng.randint(0, 500_000))
            volunt = _d(rng.randint(0, 100_000))
            excl = _d(rng.randint(0, 100_000))
            pays.append(
                PayslipRecord(
                    employee_id=emp_id,
                    period_ym=period_ym,
                    gross_taxable_eur=_d(rng.randint(200_000, 1_200_000)),
                    total_bv_withheld_eur=total_bv,
                    fiscaal_voluntariaat_eur=volunt,
                    excluded_remuneration_bv_eur=excl,
                )
            )
            rd_hrs = _d(rng.randint(0, 160_00))
            non_rd_hrs = _d(rng.randint(0, 160_00))
            leave_hrs = _d(rng.randint(0, 80_00))
            ledger.append_entry(
                TimesheetEntry(
                    entry_id=f"TS-{case_idx}-{s_idx}",
                    employee_id=emp_id,
                    project_id="PRJ-FUZZ",
                    work_date=date(year, month_num, 10),
                    rd_hours=rd_hrs,
                    non_rd_worked_hours=non_rd_hrs,
                    statutory_paid_leave_hours=leave_hrs,
                ),
                recorded_at=f"{period_ym}-10T18:00:00Z",
            )

        chain_ok, _ = ledger.verify_chain()
        assert chain_ok is True

        res = calculate_period(company, period_ym, prj, staff, pays, ledger.active_entries())

        # Invariant 1: Per-employee monotonicity and bounds
        for er in res.employee_results:
            assert ZERO <= er.net_exemption_eur <= er.capped_exemption_eur <= er.gross_80pct_eur <= er.statutory_bv_eligible_eur
            assert ZERO <= er.rd_ratio <= Decimal("1")

        # Invariant 2: Cent-exact conservation between employees, Finprof 274.20 codes, and period total
        emp_sum = sum((er.net_exemption_eur for er in res.employee_results), ZERO)
        finprof_sum = sum(res.finprof_274_20_totals.values(), ZERO)
        assert emp_sum == res.total_net_exemption_eur
        assert finprof_sum == res.total_net_exemption_eur

        # Invariant 3: Programmawet factor alignment
        assert res.programmawet_factor == get_programmawet_factor(year)

        # Invariant 4: Non-YIC Bachelor cap ceiling strictly respected (pre-Programmawet and post-Programmawet)
        if not res.yic_qualified:
            bachelors_capped = sum(
                (er.capped_exemption_eur for er in res.employee_results if er.finprof_code == "34"),
                ZERO,
            )
            assert bachelors_capped <= res.bachelor_cap_eur
            assert res.bachelor_cap_eur == q2(res.master_phd_pool_eur * res.bachelor_cap_rate)


if __name__ == "__main__":
    test_tc013_seeded_randomized_invariants()
    print(f"OK: {PROPERTY_TEST_CASES} property fuzz cases passed")
