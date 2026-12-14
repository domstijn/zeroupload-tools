# Product & Technical Spec: <TITLE> (`<SLUG>`)

- **Ecosystem**: `<ECOSYSTEM>`
- **Host Software**: <HOST_SOFTWARE>
- **Monetization Provider**: `<PROVIDER>`

## 1. Pain & Evidence
- **Exact Friction**: <Describe the repetitive/broken workflow>
- **Evidence URLs**:
  - <URL 1 from Stage 1 discovery>
  - <URL 2 from Stage 1 discovery>

## 2. Target Persona & Value Proposition
- **Who pays**: <Role / Prosumer / B2B team>
- **10x Relief**: <How this tool eliminates the friction in 1 click / 1 command>

## 3. Free vs. Pro Feature Split
- **Free Tier**: <What works out-of-the-box to prove value>
- **Pro Tier (License Key Gated)**: <Batch mode / advanced export / automation / unlimited usage>

## 4. Minimal Architecture & File Map
- `DOMAIN_CONTRACT.md` — Primary oracles, state machine, invariants, zero unverified assumptions
- `TEST_MATRIX.md` — Full `TC-xxx` matrix across all 6 mandatory categories before coding
- `ADVERSARIAL_AUDIT.md` — Independent QA findings, live checks & `REG-xxx` regressions
- `PILOT_SHADOW_LOG.md` — Pre-build buyer commitments + real practitioner shadow runs
- `src/` — Core ZeroUpload logic + `license_client` integration
- `tests/` — Strict Red-Green TDD contract, property & regression tests (`tests/fixtures/` + `test_*.py`)
- `launch/` — Landing page (`landing.html`) & distribution playbook (`LAUNCH_KIT.md`)

## 5. Verification Plan
1. `python3 scripts/quality_gate.py check-contract --slug <SLUG>` & `record-red-phase` before writing `src/`
2. `python3 scripts/quality_gate.py check-tdd --slug <SLUG>` & `check-audit --slug <SLUG>` before `STAGE_4_LAUNCH`
3. `python3 scripts/ship_check.py --slug <SLUG> --package` & `check-pilot --slug <SLUG>` before `COMPLETED`
