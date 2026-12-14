# Domain Contract: BELSPOGuard (`belspo-rd275-guard`)

- **Host Software / Ecosystem**: Belgian Payroll (SD Worx / Acerta / Partena / Securex / Liantis) + BELSPO / Finprof 274.20 (`saas-addon`)
- **Last Verified Against Oracles**: `2026-12-14`

## Primary Sources & Domain Oracles
Every rule, schema field, tax/accounting logic, and API payload in this project MUST cite a primary source (official specification, vendor API docs, sandbox endpoint, or anonymized practitioner ground truth). No rules from memory.

1. **Primary Docs / Spec URL**:
   - Belgian Income Tax Code `Art. 275/3 WIB 92` (§1 exemption rates `80%` & `25%`/`50%` Bachelor cap; §2 qualifying PhD, Master, Academic Bachelor & Professional Bachelor fields; §3 prior BELSPO notification requirement): [FOD Financiën](https://financien.belgium.be), [BELSPO R&D Guide](https://www.belspo.be), [VLAIO Art. 275/3 Guidance](https://www.vlaio.be)
   - `Hof van Cassatie` ruling of `6 January 2023` & `FOD Financiën Circulaire 2023/C/49` (strict prior notification before effective project start date + mandatory realistic expected end date; zero retroactive regularization): [BELSPO Portal](https://www.belspo.be), [Moore Belgium](https://www.moore.be), [Monard Law](https://www.monardlaw.be)
   - `Art. 1:24 §1–6 WVV` indexed small-company thresholds (`50` average annual FTEs, `€11,250,000` annual net turnover excl. VAT, `€6,000,000` balance sheet total — exceeding `<= 1` threshold qualifies for `50%` Bachelor cap; exceeding `>= 2` triggers `25%` cap): [CBN-CNC Official Opinion](https://www.cbn-cnc.be)
   - `Programmawet 30 May 2026` & December 2026 Royal Decree multi-year correction factors (`<= 2026`: `1.0000` (`100%`), `2027`: `0.9700` (`97%`), `2028`: `0.9335` (`93.35%`), `>= 2029`: `0.9590` (`95.9%`)): [VLAIO 2027 Update](https://www.vlaio.be), [Tiberghien](https://www.tiberghien.com), [Securex](https://www.securex.be)
   - `Finprof` (`Formulier 274.20`) category codes (`31` Young Innovative Company, `32` PhD / Burgerlijk Ingenieur, `33` Master or equivalent, `34` Academic/Professional Bachelor) & mandatory `Nominatieve Lijst` audit dossier elements: [Belgium.be Finprof](https://www.belgium.be), [Securex](https://www.securex.be), [Daenens](https://www.daenens.be)
   - Mini-taxshift exclusion of voluntary extra withholding (`fiscaal voluntariaat`), termination compensation (`opzeggingsvergoeding` / `verbrekingsvergoeding`), departure holiday pay (`vertrekvakantiegeld`), and arrears (`achterstallen`): [Acerta](https://www.acerta.be), [CBN-CNC](https://www.cbn-cnc.be)
2. **Official Validator / Sandbox / Schema**:
   - Belgian `Rijksregisternummer` (RRN / BIS) 11-digit Modulo-97 specification (official Belgian federal identifier checksum; pre-2000 `97 - (prefix % 97)`, post-2000 `97 - ((2000000000 + prefix) % 97)`).
   - BELSPO R&D notification fields (`project_id`, `belspo_reference`, `submitted_at`, `start_date`, `expected_end_date`, `research_category` in `{fundamental_research, industrial_research, experimental_development}`).
   - Finprof `274.20` declaration schema (`period`, `finprof_code`, `eligible_bv_base_eur`, `exemption_negative_eur`, `employee_count`, `programmawet_factor`).
3. **Practitioner Ground Truth / Sample Fixtures**: `tests/fixtures/` (`canonical_sme_2026.json`, `canonical_large_2027.json`, `yic_startup_2027.json`, `malformed_timesheets.csv` — verified against published FOD Financiën / VLAIO / Acerta / Securex worked rules).

## State Machine & Flows
Define every valid state, transition, trigger, and side effect before writing code:

| Flow / State | Trigger | Allowed Next States | Idempotency / Retry Rule |
| :--- | :--- | :--- | :--- |
| `Project: DRAFT` | `submit_belspo(submitted_at, expected_end_date, ref)` | `BELSPO_REGISTERED` (fails if `expected_end_date` missing -> `ERR_BELSPO_END_DATE_MISSING`) | Keyed by `(project_id, belspo_reference)`; duplicate identical registration is idempotent |
| `Project: BELSPO_REGISTERED` | Effective start reached (`day >= max(submitted_at, start_date)`) | `ACTIVE`, `CLOSED` | Hours logged before `max(submitted_at, start_date)` are deterministically rejected (`ERR_BELSPO_HOURS_BEFORE_FILING`) |
| `Project: ACTIVE` | Period close or project end (`day > expected_end_date`) | `CLOSED` | Hours logged strictly after `expected_end_date` are rejected (`ERR_BELSPO_AFTER_END_DATE`) |
| `Timesheet: OPEN_WEEK` | `append_entry(entry)` (after RRN, diploma & date-window checks) | `SIGNED_IMMUTABLE` | Keyed by `entry_id`; exact duplicate replay returns existing `ChainRecord` without re-appending; conflicting payload raises `ERR_DUPLICATE_ENTRY_CONFLICT` |
| `Timesheet: SIGNED_IMMUTABLE` | `append_amendment(original_entry_id, new_entry, reason)` | `AMENDED_CHAIN` (supersedes prior entry logically while keeping immutable SHA-256 link) | Original entry remains hashed in chain (`prev_hash -> entry_hash`); tampering any byte breaks `verify_chain()` (`ERR_CHAIN_TAMPERED`) |
| `PayrollPeriod: IMPORTED` | `calculate_period(company, period_ym, staff, payslips, ledger)` | `CALCULATED` | Pure deterministic function of inputs (`Decimal` only); repeated runs yield bit-identical outputs |
| `PayrollPeriod: CALCULATED` | `export_finprof_274_20` / `build_audit_zip` (requires active `polar` Pro license) | `EXPORTED_274_20` | Unlicensed Pro export fails closed with `ERR_PRO_LICENSE_REQUIRED` without emitting files |

## Mathematical & Structural Invariants
Specify exact numeric representation (e.g., integer cents / `Decimal` `ROUND_HALF_UP`), rounding rules, sign conventions, conservation laws, and non-negotiable data invariants:

1. **Exact Arithmetic & Rounding**:
   - All monetary values MUST be parsed and computed as `decimal.Decimal` (never `float`). Final monetary outputs are quantized to `Decimal("0.01")` via `ROUND_HALF_UP` (`q2`). Hours are parsed as `Decimal` quantized to `Decimal("0.01")`. Intermediate `rd_ratio` remains full-precision `Decimal` until monetary multiplication + `q2`.
   - Voluntary withholding and non-active remuneration exclusion:
     `statutory_bv_eligible = max(Decimal("0.00"), total_bv_withheld - fiscaal_voluntariaat_eur - excluded_remuneration_bv_eur)`.
   - Effective time fraction (`Art. 275/3` numerator/denominator):
     If `actual_worked_hours <= Decimal("0.00")`, `rd_ratio = Decimal("0")` (even if paid leave hours > 0, zero active work in the month produces zero exemption). Otherwise `rd_ratio = min(Decimal("1"), eligible_rd_hours / actual_worked_hours)`. Paid statutory leave (`wettelijke vakantie`, guaranteed sick pay, public holidays) is NOT added to `actual_worked_hours` or `eligible_rd_hours`, so paid statutory leave automatically inherits the active R&D work ratio for that period.
   - Base 80% exemption per eligible researcher:
     `gross_80pct_eur = q2(statutory_bv_eligible * rd_ratio * Decimal("0.80"))`.
   - `Art. 1:24 WVV` small-company test:
     Count breaches among `(fte_avg > Decimal("50"), annual_turnover_eur > Decimal("11250000"), balance_sheet_total_eur > Decimal("6000000"))`. Small company `is_small = (breaches <= 1)`.
   - Bachelor cap & penny-exact largest-remainder pro-rata allocation (non-YIC companies):
     `master_phd_pool = sum(r.gross_80pct_eur for r in researchers if r.finprof_code in ("32", "33"))`.
     `cap_rate = Decimal("0.50") if is_small else Decimal("0.25")`.
     `bachelor_cap_eur = q2(master_phd_pool * cap_rate)`.
     If `master_phd_pool == Decimal("0.00")`, then `bachelor_cap_eur = Decimal("0.00")` and ALL Bachelor (`code 34`) exemptions cap to `Decimal("0.00")`.
     Let `bachelor_raw_sum = sum(b.gross_80pct_eur for b in bachelors)`. `bachelor_allowed_total = min(bachelor_raw_sum, bachelor_cap_eur)`.
     If `bachelor_raw_sum > bachelor_allowed_total`, allocate `bachelor_allowed_total` across eligible Bachelors proportional to each Bachelor's `gross_80pct_eur` using integer cents + largest-remainder tie-break (descending remainder, then lexicographical `employee_id`) so `sum(b.capped_exemption_eur) == bachelor_allowed_total` with ZERO cent drift.
   - Young Innovative Company (`YIC`, `code 31`):
     Qualifies if `is_yic_claimed` AND `company_age_years < 10` AND `is_small` AND `rd_cost_ratio >= Decimal("0.15")`. All eligible technical/scientific researchers map to `finprof_code = "31"` and the `25%`/`50%` Bachelor cap does NOT apply (`capped_exemption_eur = gross_80pct_eur`). If YIC eligibility criteria fail, fall back cleanly to standard `32`/`33`/`34` + Bachelor cap with a diagnostic warning (`WARN_YIC_CRITERIA_UNMET`).
   - Multi-year Programmawet correction factor (`Programmawet 30 May 2026`):
     `factor(year) = Decimal("1.0000")` for `year <= 2026`; `Decimal("0.9700")` for `year == 2027`; `Decimal("0.9335")` for `year == 2028`; `Decimal("0.9590")` for `year >= 2029`.
     Per-employee net exemption: `net_exemption_eur = q2(capped_exemption_eur * factor(tax_year))`.
2. **Conservation / Balance Law**:
   - Per researcher: `Decimal("0.00") <= net_exemption_eur <= capped_exemption_eur <= gross_80pct_eur <= statutory_bv_eligible`.
   - Period & Finprof `274.20` conservation: `sum(emp.net_exemption_eur) == sum(-row.exemption_negative_eur for row in finprof_274_20_rows) == period.total_net_exemption_eur` (exact to `€0.01`, zero rounding leakage).
   - Non-YIC Bachelor cap invariant: `sum(emp.capped_exemption_eur for emp in bachelors) <= q2(master_phd_pool * cap_rate)`.
   - Belgian RRN / BIS 11-digit Mod-97 invariant: valid pre-2000 `(97 - (int(digits[:9]) % 97)) == int(digits[9:11])` OR valid post-2000 `(97 - (int("2" + digits[:9]) % 97)) == int(digits[9:11])`. BIS month offset (`+20` or `+40` when unknown gender or not registered) preserves exact Mod-97 rule.
   - Immutable hash chain invariant: `record.entry_hash == sha256(canonical_json({prev_hash, seq, entry_id, timestamp, payload, supersedes_entry_id}))`; mutating any field invalidates `verify_chain()`.
3. **Encoding, Delimiter & Locale Rules**:
   - CSV importer strips UTF-8 BOM (`\ufeff`), auto-detects `;` vs `,` delimiter, and accepts both European comma decimals (`7,50` / `1.234,56`) and standard dot decimals (`7.50`).
   - CSV exporters emit UTF-8 without BOM, comma-delimited RFC 4180 CSV with `.2f` dot-decimal amounts. In `Finprof 274.20`, `exemption_negative_eur` is formatted as a numeric signed negative decimal (`-1234.56`) matching Finprof declaration convention. Every non-numeric text cell starting with `=`, `+`, `-`, `@`, `\t`, or `\r` is sanitized with a leading `'` to neutralize Excel/LibreOffice formula injection, and HTML/script strings are rejected/escaped in UI/manifest outputs.

## Failure Modes & Honest Errors
Every error path must surface an actionable, specific cause to the user. Never swallow exceptions or show misleading generic messages:

| Failure Condition | Exact User-Visible Behavior / Message | Test Case ID |
| :--- | :--- | :--- |
| Project lacks `belspo_reference` or `submitted_at` (`ERR_BELSPO_PRE_NOTIFICATION_MISSING`) | Reject project hours (`eligible_hours = 0.00`) and emit error citing BELSPO prior-notification rule (Cassation `6 Jan 2023` / `Circ. 2023/C/49`) | `TC-001`, `TC-007` |
| Project lacks mandatory `expected_end_date` (`ERR_BELSPO_END_DATE_MISSING`) | Reject project qualification and emit error requiring realistic BELSPO expected end date | `TC-007` |
| Timesheet entry logged before `max(submitted_at, start_date)` or after `expected_end_date` (`ERR_BELSPO_HOURS_BEFORE_FILING`, `ERR_BELSPO_AFTER_END_DATE`) | Exclude entry hours from R&D numerator (still counted in `actual_worked_hours` denominator if worked) and attach actionable date-window diagnostic | `TC-001`, `TC-007` |
| Researcher diploma domain excluded under `Art. 275/3 §2` (`ERR_DIPLOMA_INELIGIBLE`) | Set employee eligible exemption to `0.00` (`finprof_code = "INELIGIBLE"`), flag exact diploma field failure (e.g. generic Economics/Law/Management), never crash period calculation | `TC-001`, `TC-008` |
| Foreign diploma without `naric_verified=True` or `belspo_advice_ref` (`ERR_FOREIGN_DIPLOMA_UNVERIFIED`) | Block employee from exemption and surface NARIC equivalence / `diplom@belspo.be` requirement | `TC-008` |
| Invalid 11-digit Belgian RRN / BIS (`ERR_INVALID_RRN_CHECKSUM`) | Fail validation with diagnostic naming `employee_id`, `rrn`, and expected Mod-97 rule | `TC-003`, `TC-010` |
| Malformed CSV row, negative hours, missing required header, corrupt decimal (`ERR_MALFORMED_CSV`) | Raise/return structured `Diagnostic` with exact 1-based row number and column reason; zero silent drops | `TC-003` |
| Tampered ledger entry or broken `prev_hash` (`ERR_CHAIN_TAMPERED`) | `verify_chain()` returns `valid=False` naming the first broken sequence index and expected vs. actual SHA-256 hash; ZIP packager refuses sealing | `TC-004`, `TC-012` |
| Pro export called without active Polar license (`ERR_PRO_LICENSE_REQUIRED`) | Block `export_finprof_274_20`, `export_nominatieve_lijst`, and `build_audit_zip` with Polar activation instructions (`license_client.require_pro_feature`) | `TC-004` |

## Open Unverified Items
None — all statutory rules verified against primary Belgian legal and administrative oracles on `2026-12-14`.
