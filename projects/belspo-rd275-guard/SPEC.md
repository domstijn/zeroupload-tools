# Product & Technical Spec: BELSPOGuard (`belspo-rd275-guard`)

- **Ecosystem**: `saas-addon`
- **Host Software**: Belgian Payroll (SD Worx / Acerta / Partena / Securex / Liantis) + BELSPO / Finprof 274.20
- **Monetization Provider**: `polar`

## 1. Pain & Evidence
- **Exact Friction**: Belgian tech, engineering, and biotech SMEs claiming EUR 50,000–500,000/year under **Article 275/3 WIB 92** (80% withholding-tax exemption for R&D researchers) face aggressive FOD Financiën clawbacks across 3–7 tax years plus negligence interest/penalties when relying on editable/retroactive Excel timesheets or generic timers (`Clockify`, `Toggl`, `TimeChimp`, `Jira`), or pay 15–25% contingency fees (EUR 10,000–50,000/year) to Big-4 / R&D consultancies (`Leyton`, `BDO`, `Moore`), while `belsimple.be` is quote-only without Art. 275/3 BV math, Bachelor-cap enforcement, or Finprof `274.20` export.
- **Evidence URLs**:
  - [BELSPO R&D Withholding Tax Portal](https://www.belspo.be)
  - [VLAIO — Vrijstelling doorstorting bedrijfsvoorheffing O&O](https://www.vlaio.be)
  - [Securex — Art. 275/3 WIB 92 & Finprof Codes 31–34](https://www.securex.be)
  - [Acerta — Kwalificerende diploma's, fiscaal voluntariaat & bachelorplafond](https://www.acerta.be)
  - [Belsimple — Quote-only Belgian R&D timesheet grid](https://belsimple.be)
  - [Leyton Belgium — R&D Payroll Exemption Consulting](https://www.leyton.com)

## 2. Target Persona & Value Proposition
- **Who pays**: Belgian software/SaaS, biotech, engineering, and industrial SMEs (`5–200` staff) claiming Art. 275/3 WIB 92 exemptions, alongside Belgian `ITAA` accountants and payroll advisors managing multi-client R&D compliance files.
- **10x Relief**: Replaces fragile retroactive Excel sheets and 15–25% contingency consultants with a deterministic, audit-proof Belgian Art. 275/3 WIB 92 compliance engine: enforces BELSPO prior-notification & mandatory end-date gates, captures SHA-256 hash-chained weekly researcher timesheets, computes exact `Decimal` 80% BV exemptions with `Art. 1:24 WVV` `25%`/`50%` Bachelor-cap & Jan 1, 2027 `97%` Programmawet factors, and exports ready-to-file `Finprof 274.20` + FOD Financiën `Nominatieve Lijst` CSVs and 1-click Audit Defense ZIPs.

## 3. Free vs. Pro Feature Split
- **Free Tier (`audit-readiness`)**: 1 BELSPO project, up to 3 researchers, single-month statutory exemption & `25%`/`50%` Bachelor-cap simulation + compliance violation flags (Cassation pre-notification check, RRN checksum check, diploma whitelist check, `fiscaal voluntariaat` deduction check) with watermarked preview (no `Finprof 274.20` export, no `Nominatieve Lijst` CSV, no Audit Defense ZIP).
- **Pro Tier (€149/mo — Polar License Key Gated)**: Unlimited BELSPO projects, up to 15 researchers, SHA-256 hash-chained immutable weekly timesheet ledger & amendment log, monthly `Finprof 274.20` CSV (`codes 31/32/33/34`) + FOD Financiën `Nominatieve Lijst` CSV exports, multi-year Programmawet factor (`2026–2029+`), and 1-click SHA-256-verified Audit Defense ZIP.
- **Scale / ITAA Accountant Tier (€299/mo — Polar License Key Gated)**: Up to 50 researchers or multi-client entity workspaces + annual 12-month Bachelor-cap reconciliation true-up report.

## 4. Minimal Architecture & File Map
- `DOMAIN_CONTRACT.md` — Primary Belgian statutory oracles, state machine, invariants, zero unverified assumptions
- `TEST_MATRIX.md` — Full `TC-001`..`TC-014` matrix across all 6 mandatory categories before coding
- `ADVERSARIAL_AUDIT.md` — Independent QA findings, live checks & `REG-xxx` regressions
- `PILOT_SHADOW_LOG.md` — Pre-build Belgian buyer outreach/commitments + real practitioner shadow runs
- `src/` — Deterministic ZeroUpload domain engine + `license_client` Polar integration:
  - `src/models.py` — Typed `Decimal`-only dataclasses, statutory constants (`Art. 275/3 §2` diploma domains, `Art. 1:24 WVV` thresholds, `2026–2029+` Programmawet factors, `Finprof` codes `31`/`32`/`33`/`34`), and structured diagnostics/exceptions
  - `src/validators.py` — Belgian `Rijksregisternummer` (RRN / BIS) 11-digit Mod-97 checksum validator, BELSPO prior-notification & mandatory end-date validator, and `Art. 275/3 §2` diploma eligibility + NARIC foreign-diploma verifier
  - `src/ledger.py` — Tamper-evident SHA-256 hash-chained weekly timesheet ledger (`append_entry`, `append_amendment`, `verify_chain`, idempotent `entry_id` replay, hardened European CSV importer)
  - `src/engine.py` — Exact `Decimal` (`ROUND_HALF_UP`) Art. 275/3 WIB 92 monthly & 12-month annual true-up calculator (BELSPO date windowing, excluded pay stripping, active-hour R&D ratio with inherited paid leave, `Art. 1:24 WVV` small-company evaluator, penny-exact largest-remainder Bachelor-cap pro-rata allocator, YIC `code 31` bypass, Programmawet multi-year factor)
  - `src/exports.py` — Formula-injection-hardened FOD Financiën `Nominatieve Lijst` CSV, `Finprof 274.20` declaration CSV, and deterministic Audit Defense ZIP packager (`manifest.json`, CSVs, `timesheet_chain.json`, `chain_verification.json`)
  - `src/cli.py` — Local CLI + license activation workflow (`--activate`, `--audit`, `--export-zip`)
  - `src/web/` — Local 100% browser/client-side interactive calculator & Audit Packager UI (Stage 3 after Green core)
- `tests/` — Strict Red-Green TDD contract, property & regression tests (`tests/fixtures/` + `test_contract.py` + `test_properties.py`)
- `launch/` — Buyer validation outreach (`VALIDATION_OUTREACH.md`), landing page (`landing.html`), and distribution playbook (`LAUNCH_KIT.md`)

## 5. Verification Plan
1. `python3 scripts/quality_gate.py check-contract --slug belspo-rd275-guard` & `record-red-phase` before writing `src/` implementation
2. `python3 scripts/quality_gate.py check-tdd --slug belspo-rd275-guard` & `check-audit --slug belspo-rd275-guard` before `STAGE_4_LAUNCH`
3. `python3 scripts/ship_check.py --slug belspo-rd275-guard --package` & `check-pilot --slug belspo-rd275-guard` before `COMPLETED`
