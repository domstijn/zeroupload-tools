"""Strict Red-Green contract test suite for BELSPOGuard (TC-001..TC-012, TC-014).

Locked by scripts/quality_gate.py record-red-phase before Stage 3 implementation.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import tempfile
import time
import zipfile
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.engine import (  # noqa: E402
    allocate_largest_remainder_cents,
    calculate_period,
    get_programmawet_factor,
    reconcile_annual_bachelor_cap,
)
from src.exports import (  # noqa: E402
    build_audit_zip,
    export_finprof_274_20_csv,
    export_nominatieve_lijst_csv,
    sanitize_csv_text,
    sanitize_html_text,
)
from src.ledger import TimesheetLedger, parse_timesheets_csv  # noqa: E402
from src.models import (  # noqa: E402
    BelspoProject,
    CompanyProfile,
    PayslipRecord,
    ProLicenseError,
    Researcher,
    TimesheetEntry,
    q2,
)
from src.validators import (  # noqa: E402
    classify_researcher_diploma,
    is_small_company_wvv,
    is_yic_qualified,
    validate_belgian_rrn,
    validate_belspo_project,
)


def _load_fixture_inputs(name: str):
    raw = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
    c_raw = raw["company"]
    company = CompanyProfile(
        company_id=c_raw["company_id"],
        legal_name=c_raw["legal_name"],
        fte_avg=Decimal(str(c_raw["fte_avg"])),
        annual_turnover_eur=Decimal(str(c_raw["annual_turnover_eur"])),
        balance_sheet_total_eur=Decimal(str(c_raw["balance_sheet_total_eur"])),
        company_age_years=int(c_raw["company_age_years"]),
        is_yic_claimed=bool(c_raw["is_yic_claimed"]),
        rd_cost_ratio=Decimal(str(c_raw["rd_cost_ratio"])),
        region=c_raw["region"],
    )
    projects = [
        BelspoProject(
            project_id=p["project_id"],
            title=p["title"],
            belspo_reference=p["belspo_reference"],
            research_category=p["research_category"],
            submitted_at=date.fromisoformat(p["submitted_at"]) if p.get("submitted_at") else None,
            start_date=date.fromisoformat(p["start_date"]) if p.get("start_date") else None,
            expected_end_date=date.fromisoformat(p["expected_end_date"]) if p.get("expected_end_date") else None,
        )
        for p in raw["projects"]
    ]
    researchers = [
        Researcher(
            employee_id=e["employee_id"],
            full_name=e["full_name"],
            address=e["address"],
            rrn=e["rrn"],
            degree_level=e["degree_level"],
            degree_community=e["degree_community"],
            degree_domain=e["degree_domain"],
            degree_title=e.get("degree_title", ""),
            foreign_diploma=bool(e.get("foreign_diploma", False)),
            naric_verified=bool(e.get("naric_verified", False)),
            belspo_advice_ref=e.get("belspo_advice_ref"),
        )
        for e in raw["employees"]
    ]
    payslips = [
        PayslipRecord(
            employee_id=ps["employee_id"],
            period_ym=ps["period_ym"],
            gross_taxable_eur=Decimal(str(ps["gross_taxable_eur"])),
            total_bv_withheld_eur=Decimal(str(ps["total_bv_withheld_eur"])),
            fiscaal_voluntariaat_eur=Decimal(str(ps.get("fiscaal_voluntariaat_eur", "0.00"))),
            excluded_remuneration_bv_eur=Decimal(str(ps.get("excluded_remuneration_bv_eur", "0.00"))),
        )
        for ps in raw["payslips"]
    ]
    timesheets = [
        TimesheetEntry(
            entry_id=ts["entry_id"],
            employee_id=ts["employee_id"],
            project_id=ts["project_id"],
            work_date=date.fromisoformat(ts["work_date"]),
            rd_hours=Decimal(str(ts["rd_hours"])),
            non_rd_worked_hours=Decimal(str(ts.get("non_rd_worked_hours", "0.00"))),
            statutory_paid_leave_hours=Decimal(str(ts.get("statutory_paid_leave_hours", "0.00"))),
            evidence_ref=ts.get("evidence_ref", ""),
        )
        for ts in raw["timesheets"]
    ]
    return raw["period_ym"], company, projects, researchers, payslips, timesheets, raw["expected"]


def _grant_pro_license(cache_dir: Path, app_slug: str = "belspo-rd275-guard") -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    (cache_dir / "license.json").write_text(
        json.dumps(
            {
                "valid": True,
                "tier": "pro",
                "provider": "polar",
                "reason": "ok",
                "checked_at": time.time(),
                "key_hint": "TEST",
            }
        ),
        encoding="utf-8",
    )


def test_tc001_happy_path_canonical_sme_2026() -> None:
    """TC-001: Canonical 2026 Flemish small SME with PhD/Master/IT Bachelors, excluded Economics, pre-BELSPO cutoff."""
    period_ym, company, projects, researchers, payslips, timesheets, exp = _load_fixture_inputs(
        "canonical_sme_2026.json"
    )
    res = calculate_period(company, period_ym, projects, researchers, payslips, timesheets)
    assert res.is_small_company is True
    assert res.bachelor_cap_rate == Decimal(exp["bachelor_cap_rate"])
    assert res.master_phd_pool_eur == Decimal(exp["master_phd_pool_eur"])
    assert res.bachelor_cap_eur == Decimal(exp["bachelor_cap_eur"])
    assert res.programmawet_factor == Decimal(exp["programmawet_factor"])
    assert res.total_net_exemption_eur == Decimal(exp["total_net_exemption_eur"])

    by_emp = {e.employee_id: e for e in res.employee_results}
    assert by_emp["EMP-PHD-01"].net_exemption_eur == Decimal("2200.00")
    assert by_emp["EMP-MSC-02"].rd_ratio == Decimal("0.8")
    assert by_emp["EMP-MSC-02"].net_exemption_eur == Decimal("2320.00")
    assert by_emp["EMP-BAC-03"].net_exemption_eur + by_emp["EMP-BAC-04"].net_exemption_eur == Decimal("2260.00")
    assert by_emp["EMP-ECON-05"].finprof_code == "INELIGIBLE"
    assert by_emp["EMP-ECON-05"].net_exemption_eur == Decimal("0.00")
    assert any(d.code == "ERR_DIPLOMA_INELIGIBLE" for d in by_emp["EMP-ECON-05"].diagnostics)
    assert any(d.code == "ERR_BELSPO_HOURS_BEFORE_FILING" for d in res.diagnostics)

    for code, expected_neg in exp["finprof_274_20"].items():
        assert res.finprof_274_20_totals[code] == Decimal(expected_neg.lstrip("-"))


def test_tc002_boundary_math_rounding_zero_master_and_wvv() -> None:
    """TC-002: Half-up 0.005 rounding, zero-Master cap, 3-way Bachelor cent split, zero worked hours, WVV thresholds."""
    assert q2(Decimal("10.005")) == Decimal("10.01")
    assert q2(Decimal("10.004")) == Decimal("10.00")

    alloc = allocate_largest_remainder_cents(
        Decimal("100.00"),
        [("B1", Decimal("1")), ("B2", Decimal("1")), ("B3", Decimal("1"))],
    )
    assert sum(alloc.values()) == Decimal("100.00")
    assert alloc == {"B1": Decimal("33.34"), "B2": Decimal("33.33"), "B3": Decimal("33.33")}

    # Art. 1:24 WVV boundary checks (<=1 exceeded => small 50%; >=2 exceeded => large 25%)
    assert is_small_company_wvv(
        CompanyProfile("C1", "Edge0", Decimal("50"), Decimal("11250000.00"), Decimal("6000000.00"))
    ) is True
    assert is_small_company_wvv(
        CompanyProfile("C2", "Edge1", Decimal("55"), Decimal("11250000.00"), Decimal("6000000.00"))
    ) is True
    assert is_small_company_wvv(
        CompanyProfile("C3", "Edge2", Decimal("55"), Decimal("11250000.01"), Decimal("6000000.00"))
    ) is False

    # Zero-Master + Zero-Worked-Hours with paid leave
    company = CompanyProfile("C4", "BachOnly", Decimal("10"), Decimal("1000000.00"), Decimal("500000.00"))
    prj = [
        BelspoProject("P1", "Tooling", "BELSPO-1", "experimental_development", date(2026, 1, 1), date(2026, 1, 2), date(2026, 12, 31))
    ]
    staff = [
        Researcher("B1", "Zero Hours Master", "Gent", "82031500131", "master", "flanders", "wetenschappen"),
        Researcher("B2", "Only Active Bach", "Gent", "95061800438", "prof_bachelor", "flanders", "handelswetenschappen_informatica"),
    ]
    pays = [
        PayslipRecord("B1", "2026-04", Decimal("4000.00"), Decimal("1200.00")),
        PayslipRecord("B2", "2026-04", Decimal("4500.00"), Decimal("1500.00")),
    ]
    ts = [
        TimesheetEntry("T1", "B1", "P1", date(2026, 4, 10), Decimal("0.00"), Decimal("0.00"), Decimal("160.00")),
        TimesheetEntry("T2", "B2", "P1", date(2026, 4, 10), Decimal("160.00"), Decimal("0.00"), Decimal("0.00")),
    ]
    res = calculate_period(company, "2026-04", prj, staff, pays, ts)
    by_emp = {e.employee_id: e for e in res.employee_results}
    assert by_emp["B1"].rd_ratio == Decimal("0")
    assert by_emp["B1"].net_exemption_eur == Decimal("0.00")
    assert res.master_phd_pool_eur == Decimal("0.00")
    assert res.bachelor_cap_eur == Decimal("0.00")
    assert by_emp["B2"].capped_exemption_eur == Decimal("0.00")


def test_tc003_malformed_csv_input_diagnostics() -> None:
    """TC-003: BOM-prefixed semicolon European CSV + malformed negative/bad-RRN/truncated rows fail cleanly."""
    raw_csv = (FIXTURES / "malformed_timesheets.csv").read_text(encoding="utf-8")
    bom_csv = "\ufeff" + raw_csv
    entries, diags = parse_timesheets_csv(bom_csv, known_project_ids={"PRJ-1"}, validate_rrn=True)

    # First row (7,50 / 0,50 semicolon decimal) is valid
    assert len(entries) == 1
    assert entries[0].entry_id == "TS-OK-1"
    assert entries[0].rd_hours == Decimal("7.50")
    assert entries[0].non_rd_worked_hours == Decimal("0.50")

    diag_codes = {d.code for d in diags}
    assert "ERR_INVALID_RRN_CHECKSUM" in diag_codes
    assert "ERR_MALFORMED_CSV" in diag_codes
    assert all(d.row_number is not None and d.row_number >= 2 for d in diags)
    assert len(diags) >= 4


def test_tc004_state_recovery_chain_idempotency_and_pro_gate() -> None:
    """TC-004: Immutable SHA-256 chain append, duplicate idempotency, amendment log, tamper detection & Pro gate."""
    ledger = TimesheetLedger()
    e1 = TimesheetEntry("E-001", "EMP-1", "PRJ-1", date(2026, 3, 10), Decimal("32.00"), Decimal("8.00"))
    r1 = ledger.append_entry(e1, recorded_at="2026-03-10T17:00:00Z")
    r1_dup = ledger.append_entry(e1, recorded_at="2026-03-10T17:05:00Z")
    assert r1.entry_hash == r1_dup.entry_hash
    assert len(ledger.records) == 1

    e1_amended = TimesheetEntry("E-002", "EMP-1", "PRJ-1", date(2026, 3, 10), Decimal("36.00"), Decimal("4.00"))
    ledger.append_amendment("E-001", e1_amended, reason="Corrected sprint ticket mapping", recorded_at="2026-03-11T09:00:00Z")
    assert len(ledger.records) == 2
    active = ledger.active_entries()
    assert len(active) == 1
    assert active[0].entry_id == "E-002"
    assert active[0].rd_hours == Decimal("36.00")

    valid, chain_diags = ledger.verify_chain()
    assert valid is True
    assert chain_diags == []

    # Mutating a recorded entry in place must break chain verification
    tampered = ChainMutator = ledger._records[0]
    ledger._records[0] = type(tampered)(
        seq=tampered.seq,
        entry_id=tampered.entry_id,
        recorded_at=tampered.recorded_at,
        prev_hash=tampered.prev_hash,
        entry_hash=tampered.entry_hash,
        entry=TimesheetEntry("E-001", "EMP-1", "PRJ-1", date(2026, 3, 10), Decimal("40.00"), Decimal("0.00")),
        superseded=tampered.superseded,
    )
    valid_after, diags_after = ledger.verify_chain()
    assert valid_after is False
    assert any(d.code == "ERR_CHAIN_TAMPERED" for d in diags_after)

    # Unlicensed Pro export must fail closed
    period_ym, company, projects, researchers, payslips, timesheets, _ = _load_fixture_inputs("canonical_sme_2026.json")
    res = calculate_period(company, period_ym, projects, researchers, payslips, timesheets)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            export_finprof_274_20_csv(res, cache_dir=Path(tmp))
            raise AssertionError("Expected ProLicenseError on unlicensed export_finprof_274_20_csv")
        except ProLicenseError as exc:
            assert exc.code == "ERR_PRO_LICENSE_REQUIRED"
        try:
            build_audit_zip(res, TimesheetLedger(), cache_dir=Path(tmp))
            raise AssertionError("Expected ProLicenseError on unlicensed build_audit_zip")
        except ProLicenseError as exc:
            assert exc.code == "ERR_PRO_LICENSE_REQUIRED"


def test_tc005_security_csv_formula_and_xss_injection() -> None:
    """TC-005: Formula injection (=, +, -, @) and HTML/XSS payloads neutralized while keeping negative Finprof numbers."""
    assert sanitize_csv_text("=CMD|' /C calc'!A0").startswith("'=")
    assert sanitize_csv_text("+HYPERLINK(\"http://evil\")").startswith("'+")
    assert sanitize_csv_text("-2+3").startswith("'-")
    assert sanitize_csv_text("@SUM(A1)").startswith("'@")
    assert "<script>" not in sanitize_html_text("<script>alert(1)</script><b>Safe</b>")

    company = CompanyProfile("BE0111222333", "=EVIL_CO<script>alert(1)</script>", Decimal("10"), Decimal("500000.00"), Decimal("300000.00"))
    prj = [BelspoProject("P1", "+PROJ", "BELSPO-SEC", "industrial_research", date(2026, 1, 1), date(2026, 1, 2), date(2026, 12, 31))]
    staff = [Researcher("E1", "=HYPERLINK(\"x\")", "@Admin<script>x</script>", "82031500131", "phd", "flanders", "wetenschappen")]
    pays = [PayslipRecord("E1", "2026-03", Decimal("6000.00"), Decimal("2000.00"))]
    ts = [TimesheetEntry("T1", "E1", "P1", date(2026, 3, 10), Decimal("160.00"))]
    res = calculate_period(company, "2026-03", prj, staff, pays, ts)

    with tempfile.TemporaryDirectory() as tmp:
        cdir = Path(tmp)
        _grant_pro_license(cdir)
        nom_csv = export_nominatieve_lijst_csv(res, cache_dir=cdir)
        rows = list(csv.DictReader(io.StringIO(nom_csv)))
        assert len(rows) == 1
        assert rows[0]["full_name"].startswith("'=")
        assert rows[0]["address"].startswith("'@")
        assert "<script>" not in rows[0]["address"]

        finprof_csv = export_finprof_274_20_csv(res, cache_dir=cdir)
        frows = list(csv.DictReader(io.StringIO(finprof_csv)))
        assert frows[0]["finprof_code"] == "32"
        # Negative numeric field in Finprof must remain pure numeric "-1600.00", NOT escaped as "'-1600.00"
        assert frows[0]["exemption_negative_eur"] == "-1600.00"


def test_tc006_oracle_parity_large_company_and_2027_2029_factors() -> None:
    """TC-006: Large enterprise 25% Bachelor cap + Programmawet multi-year factor parity (2026..2029)."""
    assert get_programmawet_factor(2026) == Decimal("1.0000")
    assert get_programmawet_factor(2027) == Decimal("0.9700")
    assert get_programmawet_factor(2028) == Decimal("0.9335")
    assert get_programmawet_factor(2029) == Decimal("0.9590")

    period_ym, company, projects, researchers, payslips, timesheets, exp = _load_fixture_inputs(
        "canonical_large_2027.json"
    )
    res = calculate_period(company, period_ym, projects, researchers, payslips, timesheets)
    assert res.is_small_company is False
    assert res.bachelor_cap_rate == Decimal(exp["bachelor_cap_rate"])
    assert res.master_phd_pool_eur == Decimal(exp["master_phd_pool_eur"])
    assert res.bachelor_cap_eur == Decimal(exp["bachelor_cap_eur"])
    assert res.programmawet_factor == Decimal(exp["programmawet_factor"])
    assert res.total_net_exemption_eur == Decimal(exp["total_net_exemption_eur"])
    for code, expected_neg in exp["finprof_274_20"].items():
        assert res.finprof_274_20_totals[code] == Decimal(expected_neg.lstrip("-"))


def test_tc007_oracle_parity_belspo_cassation_prior_filing_gate() -> None:
    """TC-007: Cassation 6 Jan 2023 prior-filing & mandatory end-date hard gates."""
    ok, diags, _, _ = validate_belspo_project(
        BelspoProject("P-NOEND", "Missing End", "BELSPO-X", "industrial_research", date(2026, 1, 1), date(2026, 1, 2), None)
    )
    assert ok is False
    assert any(d.code == "ERR_BELSPO_END_DATE_MISSING" for d in diags)

    ok2, diags2, _, _ = validate_belspo_project(
        BelspoProject("P-NOREF", "Unfiled", "", "industrial_research", None, date(2026, 1, 2), date(2026, 12, 31))
    )
    assert ok2 is False
    assert any(d.code == "ERR_BELSPO_PRE_NOTIFICATION_MISSING" for d in diags2)

    # Project filed mid-month (2026-05-15) with expected_end_date (2026-05-20)
    company = CompanyProfile("BE01", "DateGate BV", Decimal("10"), Decimal("500000.00"), Decimal("300000.00"))
    prj = [
        BelspoProject("P-WIN", "Windowed", "BELSPO-W", "experimental_development", date(2026, 5, 15), date(2026, 5, 10), date(2026, 5, 20))
    ]
    staff = [Researcher("E1", "Dev", "Gent", "82031500131", "master", "flanders", "wetenschappen")]
    pays = [PayslipRecord("E1", "2026-05", Decimal("6000.00"), Decimal("2000.00"))]
    ts = [
        TimesheetEntry("T-BEFORE", "E1", "P-WIN", date(2026, 5, 12), Decimal("40.00")),  # before submitted_at -> excluded R&D, still worked
        TimesheetEntry("T-VALID", "E1", "P-WIN", date(2026, 5, 18), Decimal("80.00")),   # inside window -> eligible
        TimesheetEntry("T-AFTER", "E1", "P-WIN", date(2026, 5, 25), Decimal("40.00")),   # after end_date -> excluded R&D, still worked
    ]
    res = calculate_period(company, "2026-05", prj, staff, pays, ts)
    e1 = res.employee_results[0]
    assert e1.eligible_rd_hours == Decimal("80.00")
    assert e1.actual_worked_hours == Decimal("160.00")
    assert e1.rd_ratio == Decimal("0.5")
    assert e1.net_exemption_eur == Decimal("800.00")
    codes = {d.code for d in res.diagnostics}
    assert "ERR_BELSPO_HOURS_BEFORE_FILING" in codes
    assert "ERR_BELSPO_AFTER_END_DATE" in codes


def test_tc008_oracle_parity_diploma_whitelist_and_naric() -> None:
    """TC-008: Art. 275/3 §2 qualifying domains & foreign NARIC/BELSPO gate."""
    c1, d1 = classify_researcher_diploma(
        Researcher("1", "A", "G", "82031500131", "phd", "flanders", "wetenschappen")
    )
    assert c1 == "32" and d1 == []

    c2, _ = classify_researcher_diploma(
        Researcher("2", "B", "G", "88091200294", "master", "french", "ingenieur")
    )
    assert c2 == "33"

    c3, _ = classify_researcher_diploma(
        Researcher("3", "C", "G", "95061800438", "prof_bachelor", "flanders", "handelswetenschappen_informatica")
    )
    assert c3 == "34"

    c4, d4 = classify_researcher_diploma(
        Researcher("4", "D", "G", "89011000618", "master", "flanders", "rechten")
    )
    assert c4 == "INELIGIBLE"
    assert any(d.code == "ERR_DIPLOMA_INELIGIBLE" for d in d4)

    c5, d5 = classify_researcher_diploma(
        Researcher("5", "E", "G", "87251400723", "master", "foreign", "wetenschappen", foreign_diploma=True, naric_verified=False, belspo_advice_ref=None)
    )
    assert c5 == "INELIGIBLE"
    assert any(d.code == "ERR_FOREIGN_DIPLOMA_UNVERIFIED" for d in d5)

    c6, d6 = classify_researcher_diploma(
        Researcher("6", "F", "G", "87251400723", "master", "foreign", "wetenschappen", foreign_diploma=True, naric_verified=True)
    )
    assert c6 == "33" and d6 == []


def test_tc009_happy_path_yic_code_31_and_fallback() -> None:
    """TC-009: YIC <10 yrs, small company, >=15% R&D uses code 31 & bypasses Bachelor cap; >=10 yrs falls back."""
    period_ym, company, projects, researchers, payslips, timesheets, exp = _load_fixture_inputs(
        "yic_startup_2027.json"
    )
    res = calculate_period(company, period_ym, projects, researchers, payslips, timesheets)
    assert res.yic_qualified is True
    assert res.total_net_exemption_eur == Decimal(exp["total_net_exemption_eur"])
    assert res.finprof_274_20_totals == {"31": Decimal("2665.56")}

    # Aged-out company (10 years old) fails YIC and falls back cleanly to standard 33/34 + 50% Bachelor cap
    aged = CompanyProfile(
        company_id=company.company_id,
        legal_name=company.legal_name,
        fte_avg=company.fte_avg,
        annual_turnover_eur=company.annual_turnover_eur,
        balance_sheet_total_eur=company.balance_sheet_total_eur,
        company_age_years=10,
        is_yic_claimed=True,
        rd_cost_ratio=company.rd_cost_ratio,
        region=company.region,
    )
    yic_ok, yic_diags = is_yic_qualified(aged)
    assert yic_ok is False
    assert any(d.code == "WARN_YIC_CRITERIA_UNMET" for d in yic_diags)
    res_fallback = calculate_period(aged, period_ym, projects, researchers, payslips, timesheets)
    assert res_fallback.yic_qualified is False
    assert res_fallback.bachelor_cap_eur == Decimal("774.00")


def test_tc010_boundary_math_belgian_rrn_and_bis_checksums() -> None:
    """TC-010: Belgian Federal RRN & BIS 11-digit Mod-97 checksum rules (pre-2000 & post-2000)."""
    assert validate_belgian_rrn("82031500131") is True     # pre-2000 valid
    assert validate_belgian_rrn("82.03.15-001.31") is True # formatted valid
    assert validate_belgian_rrn("01080900525") is True     # post-2000 valid
    assert validate_belgian_rrn("87251400723") is True     # BIS month +20 valid
    assert validate_belgian_rrn("82031500132") is False    # bad check digit
    assert validate_belgian_rrn("820315001") is False      # wrong length
    assert validate_belgian_rrn("ABCDEFGHIJK") is False    # non-digits


def test_tc011_oracle_parity_paid_statutory_leave_and_exclusions() -> None:
    """TC-011: Statutory paid leave inherits active R&D ratio; fiscaal voluntariaat & severance excluded."""
    company = CompanyProfile("BE01", "LeaveCo", Decimal("10"), Decimal("500000.00"), Decimal("300000.00"))
    prj = [BelspoProject("P1", "Algo", "BELSPO-L", "industrial_research", date(2026, 7, 1), date(2026, 7, 1), date(2027, 6, 30))]
    staff = [Researcher("E1", "Onderzoeker", "Gent", "82031500131", "master", "flanders", "wetenschappen")]
    pays = [
        PayslipRecord(
            employee_id="E1",
            period_ym="2026-07",
            gross_taxable_eur=Decimal("6800.00"),
            total_bv_withheld_eur=Decimal("2500.00"),
            fiscaal_voluntariaat_eur=Decimal("200.00"),
            excluded_remuneration_bv_eur=Decimal("300.00"),
        )
    ]
    ts = [
        TimesheetEntry(
            "T1",
            "E1",
            "P1",
            date(2026, 7, 15),
            rd_hours=Decimal("80.00"),
            non_rd_worked_hours=Decimal("0.00"),
            statutory_paid_leave_hours=Decimal("80.00"),
        )
    ]
    res = calculate_period(company, "2026-07", prj, staff, pays, ts)
    e1 = res.employee_results[0]
    assert e1.statutory_bv_eligible_eur == Decimal("2000.00")
    assert e1.actual_worked_hours == Decimal("80.00")
    assert e1.statutory_paid_leave_hours == Decimal("80.00")
    assert e1.rd_ratio == Decimal("1")
    assert e1.net_exemption_eur == Decimal("1600.00")


def test_tc012_happy_path_audit_defense_zip_integrity() -> None:
    """TC-012: Pro Audit Defense ZIP bundle contains manifest SHA-256s matching every file & valid chain."""
    period_ym, company, projects, researchers, payslips, timesheets, _ = _load_fixture_inputs(
        "canonical_sme_2026.json"
    )
    ledger = TimesheetLedger()
    for idx, entry in enumerate(timesheets):
        ledger.append_entry(entry, recorded_at=f"2026-03-1{min(idx, 9)}T10:00:00Z")
    res = calculate_period(company, period_ym, projects, researchers, payslips, ledger.active_entries())

    with tempfile.TemporaryDirectory() as tmp:
        cdir = Path(tmp)
        _grant_pro_license(cdir)
        zip_bytes = build_audit_zip(res, ledger, cache_dir=cdir)
        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            names = set(zf.namelist())
            assert {
                "manifest.json",
                "nominatieve_lijst.csv",
                "finprof_274_20.csv",
                "timesheet_chain.json",
                "chain_verification.json",
            }.issubset(names)
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            for fname, expected_sha in manifest["sha256"].items():
                assert hashlib.sha256(zf.read(fname)).hexdigest() == expected_sha
            verif = json.loads(zf.read("chain_verification.json").decode("utf-8"))
            assert verif["valid"] is True


def test_tc014_state_recovery_annual_bachelor_cap_true_up() -> None:
    """TC-014: Multi-month annual Bachelor-cap reconciliation tracks provisional claims vs annual Master/PhD ceiling."""
    company = CompanyProfile("BE01", "AnnualCap BV", Decimal("15"), Decimal("1500000.00"), Decimal("800000.00"))
    prj = [BelspoProject("P1", "Core", "BELSPO-A", "experimental_development", date(2026, 1, 1), date(2026, 1, 2), date(2026, 12, 31))]
    master = Researcher("M1", "Master One", "Gent", "88091200294", "master", "flanders", "wetenschappen")
    bach = Researcher("B1", "Bach One", "Gent", "95061800438", "prof_bachelor", "flanders", "handelswetenschappen_informatica")

    # Month 1 (Jan): Master BV=2500 -> 80%=2000; Bachelor BV=500 -> 80%=400 (under Jan cap 1000 -> claims 400)
    r_jan = calculate_period(
        company,
        "2026-01",
        prj,
        [master, bach],
        [PayslipRecord("M1", "2026-01", Decimal("6000"), Decimal("2500")), PayslipRecord("B1", "2026-01", Decimal("2500"), Decimal("500"))],
        [
            TimesheetEntry("TJ-M", "M1", "P1", date(2026, 1, 15), Decimal("160")),
            TimesheetEntry("TJ-B", "B1", "P1", date(2026, 1, 15), Decimal("160")),
        ],
    )
    # Month 2 (Feb): Master leaves (0 BV), Bachelor BV=1000 -> 80%=800 (Feb monthly cap=0 -> claims 0)
    r_feb = calculate_period(
        company,
        "2026-02",
        prj,
        [master, bach],
        [PayslipRecord("B1", "2026-02", Decimal("3500"), Decimal("1000"))],
        [TimesheetEntry("TF-B", "B1", "P1", date(2026, 2, 15), Decimal("160"))],
    )
    annual = reconcile_annual_bachelor_cap([r_jan, r_feb])
    assert annual["annual_master_phd_pool_eur"] == Decimal("2000.00")
    assert annual["annual_bachelor_cap_eur"] == Decimal("1000.00")
    assert annual["monthly_bachelor_claimed_eur"] == Decimal("400.00")
    assert annual["annual_bachelor_eligible_eur"] == Decimal("1000.00")
    assert annual["annual_true_up_delta_eur"] == Decimal("600.00")
    assert annual["overclaimed"] is False


ALL_CONTRACT_TESTS = [
    test_tc001_happy_path_canonical_sme_2026,
    test_tc002_boundary_math_rounding_zero_master_and_wvv,
    test_tc003_malformed_csv_input_diagnostics,
    test_tc004_state_recovery_chain_idempotency_and_pro_gate,
    test_tc005_security_csv_formula_and_xss_injection,
    test_tc006_oracle_parity_large_company_and_2027_2029_factors,
    test_tc007_oracle_parity_belspo_cassation_prior_filing_gate,
    test_tc008_oracle_parity_diploma_whitelist_and_naric,
    test_tc009_happy_path_yic_code_31_and_fallback,
    test_tc010_boundary_math_belgian_rrn_and_bis_checksums,
    test_tc011_oracle_parity_paid_statutory_leave_and_exclusions,
    test_tc012_happy_path_audit_defense_zip_integrity,
    test_tc014_state_recovery_annual_bachelor_cap_true_up,
]


if __name__ == "__main__":
    for fn in ALL_CONTRACT_TESTS:
        fn()
    print(f"OK: {len(ALL_CONTRACT_TESTS)} contract tests passed")
