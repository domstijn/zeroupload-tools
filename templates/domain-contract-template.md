# Domain Contract: <TITLE> (`<SLUG>`)

- **Host Software / Ecosystem**: <HOST_SOFTWARE> (`<ECOSYSTEM>`)
- **Last Verified Against Oracles**: `<YYYY-MM-DD>`

## Primary Sources & Domain Oracles
Every rule, schema field, tax/accounting logic, and API payload in this project MUST cite a primary source (official specification, vendor API docs, sandbox endpoint, or anonymized practitioner ground truth). No rules from memory.

1. **Primary Docs / Spec URL**: <ORACLE_PRIMARY_URL>
2. **Official Validator / Sandbox / Schema**: <ORACLE_VALIDATOR_OR_SANDBOX>
3. **Practitioner Ground Truth / Sample Fixtures**: `tests/fixtures/` (<ORACLE_PRACTITIONER_NOTE>)

## State Machine & Flows
Define every valid state, transition, trigger, and side effect before writing code:

| Flow / State | Trigger | Allowed Next States | Idempotency / Retry Rule |
| :--- | :--- | :--- | :--- |
| `<FLOW_NAME>` | `<TRIGGER_EVENT>` | `<NEXT_STATES>` | `<IDEMPOTENCY_KEY_RULE>` |

## Mathematical & Structural Invariants
Specify exact numeric representation (e.g., integer cents / `Decimal` `ROUND_HALF_UP`), rounding rules, sign conventions, conservation laws, and non-negotiable data invariants:

1. **Exact Arithmetic & Rounding**: <EXACT_ARITHMETIC_AND_ROUNDING_RULE>
2. **Conservation / Balance Law**: <CONSERVATION_OR_BALANCE_INVARIANT>
3. **Encoding, Delimiter & Locale Rules**: <ENCODING_AND_LOCALE_INVARIANT>

## Failure Modes & Honest Errors
Every error path must surface an actionable, specific cause to the user. Never swallow exceptions or show misleading generic messages:

| Failure Condition | Exact User-Visible Behavior / Message | Test Case ID |
| :--- | :--- | :--- |
| Missing or unattached runtime/permission | <ACTIONABLE_ERROR_OR_FALLBACK> | `TC-004` |
| Malformed input / wrong encoding / schema drift | <FAIL_FAST_DIAGNOSTIC_ERROR> | `TC-003` |

## Open Unverified Items
Tag any unresolved domain rule below with `[UNVERIFIED — NEEDS ORACLE]`. Coding cannot advance to `STAGE_3_BUILD` while ANY `[UNVERIFIED` marker remains in this file.

- [UNVERIFIED — NEEDS ORACLE]: Verify exact rule against <ORACLE_PRIMARY_URL> or pilot sample fixture before writing production code.
