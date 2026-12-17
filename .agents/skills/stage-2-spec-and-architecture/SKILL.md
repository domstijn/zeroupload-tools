---
name: stage-2-spec-and-architecture
description: >-
  Lock Gate 1 selection, scaffold v2 workspace, resolve all DOMAIN_CONTRACT & TEST_MATRIX
  oracles with zero unverified assumptions, record failing Red-phase TDD lock, and validate buyers.
---

# Stage 2: Oracle Contract, Test Matrix & Red-Phase Lock

## Goal
Eliminate every domain assumption before writing 1 line of production code, get real buyer pilot commitments, and lock a verified failing contract test suite (`Red` phase).

## Steps

1. **Lock Selection & Scaffold**:
   `select-idea` refuses non-`GO` or Layer-1-incomplete ideas:
   ```bash
   python3 scripts/pipeline_ctl.py select-idea --id "<slug>"
   python3 scripts/scaffold_project.py \
     --slug "<slug>" --title "<Title>" --ecosystem "<ecosystem>" \
     --provider polar --host-software "<Host Software>"
   ```

2. **Resolve Domain Oracles & Complete Specifications**:
   - Fill `projects/<slug>/SPEC.md`.
   - Fill `projects/<slug>/DOMAIN_CONTRACT.md` from primary vendor/statutory docs or real anonymized practitioner samples (zero placeholders; resolve every `[UNVERIFIED — NEEDS ORACLE]` tag — escalate with `ask_question` if any rule lacks a primary oracle).
   - Fill `projects/<slug>/TEST_MATRIX.md` covering all 6 mandatory categories: `happy-path`, `boundary-math`, `malformed-input`, `state-recovery`, `security-injection`, `oracle-parity`.
   - Populate real sample fixtures inside `projects/<slug>/tests/fixtures/`.

3. **Pre-Build Buyer Validation (`STAGE_2_VALIDATION`)**:
   ```bash
   python3 scripts/pipeline_ctl.py set-stage --stage STAGE_2_VALIDATION
   ```
   Log real target buyer outreach and `>=3` pilot commitments in `projects/<slug>/PILOT_SHADOW_LOG.md` Section 1 (or confirm explicit user override before building), and log both positive and negative replies (with segmentation reasoning) in Section 1b.
   - *Optional (when validating via direct B2B email/DM)*: Load `.agents/skills/direct-buyer-outreach/SKILL.md` (`pipeline/DIRECT_OUTREACH_VALIDATION_SPEC.md`), run `>=2` independent recipient-persona reviews + Mail MIME pre-flight, and verify with `python3 scripts/quality_gate.py check-outreach --slug "<slug>"`.

4. **Write Failing Contract & Property Tests First, Then Lock Red Phase**:
   - Write real `TC-001`..`TC-NNN` assertions in `projects/<slug>/tests/test_contract.py` and seeded randomized invariant checks in `tests/test_properties.py` **before** implementing `src/`.
   - Run and lock the Red phase (must FAIL prior to implementation):
   ```bash
   python3 scripts/quality_gate.py check-contract --slug "<slug>"
   python3 scripts/quality_gate.py record-red-phase --slug "<slug>"
   ```
   Only once `record-red-phase` passes cleanly can `pipeline_ctl.py set-stage --stage STAGE_3_BUILD` proceed into `stage-3-mvp-builder`.
