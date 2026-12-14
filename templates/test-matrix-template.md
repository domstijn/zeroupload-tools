# Test Matrix: <TITLE> (`<SLUG>`)

Every row below MUST map 1-to-1 to an automated assertion inside `projects/<SLUG>/tests/` **before** implementation begins (Red phase verified via `python3 scripts/quality_gate.py record-red-phase --slug <SLUG>`).

All 6 mandatory categories MUST be covered: `happy-path`, `boundary-math`, `malformed-input`, `state-recovery`, `security-injection`, `oracle-parity`.

| Test ID | Category | Scenario & Preconditions | Primary Oracle / Fixture | Expected Output / Assertion |
| :--- | :--- | :--- | :--- | :--- |
| `TC-001` | `happy-path` | Core end-to-end workflow succeeds on canonical input | `tests/fixtures/<FIXTURE_FILE>` | <EXPECTED_HAPPY_PATH_ASSERTION> |
| `TC-002` | `boundary-math` | Half-up rounding (`0.005`), zero/negative amounts, max tier limits | `<ORACLE_REFERENCE>` | Exact integer/Decimal equality; balance invariant holds |
| `TC-003` | `malformed-input` | Corrupted bytes, UTF-8 BOM, comma decimals, missing fields | Negative fixture | Fails gracefully with specific diagnostic; zero silent drops |
| `TC-004` | `state-recovery` | Unattached tab, expired OAuth/token, partial retry idempotency | Mocked runtime / API failure | Actionable recovery message; retries remain idempotent |
| `TC-005` | `security-injection` | Formula injection (`=`, `+`, `-`, `@`), HTML/XSS payload in input | Adversarial fixture | Neutralized output; zero unescaped markup or telemetry leak |
| `TC-006` | `oracle-parity` | Live/official external validator, schema, or practitioner ground truth | `<ORACLE_REFERENCE>` | 100% field-level parity against official oracle output |
