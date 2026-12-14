---
name: stage-3-mvp-builder
description: >-
  Implement the deep-vertical MVP to turn locked Red contract tests Green, run independent
  adversarial QA (research/browser), and add REG-xxx regressions for every defect found.
---

# Stage 3: Strict-TDD Implementation & Independent Adversarial QA

## Goal
Turn all locked Red-phase contract & property tests Green without weakening assertions, then have an independent adversarial auditor break the live app until zero `Critical`/`High` defects remain.

## Steps

1. **Advance Stage (Enforced by Contract + Red-Phase Lock)**:
   ```bash
   python3 scripts/pipeline_ctl.py set-stage --stage STAGE_3_BUILD
   ```

2. **Implement Minimal Production Logic & License Gate**:
   - Read `projects/<slug>/DOMAIN_CONTRACT.md`, `SPEC.md`, and `TEST_MATRIX.md`.
   - Implement exact arithmetic (integer cents / `Decimal`), state-machine transitions, and explicit actionable errors in `projects/<slug>/src/` wired to `requireProFeature` / `verifyLicense`.
   - **Never weaken or delete locked contract tests.** Any justified test adjustment MUST increase/preserve assert count and document why in `projects/<slug>/TEST_AMENDMENT_LOG.md`.

3. **Verify Green Strict-TDD Gate**:
   ```bash
   python3 scripts/quality_gate.py check-tdd --slug "<slug>"
   ```

4. **Independent Adversarial Audit (Author Never Grades Their Own Exam)**:
   - Spawn an independent `research` and/or `browser` (`Model="flash"`) subagent to inspect live runtime behavior, real DOM/API payloads, console/network logs, and edge-case failure modes against `DOMAIN_CONTRACT.md`.
   - For every defect discovered, add a permanent `REG-xxx` regression test under `projects/<slug>/tests/`, fix the root cause, log systemic improvements if needed, and complete `projects/<slug>/ADVERSARIAL_AUDIT.md` with `PASS (0 Critical / 0 High open)`.
   - Verify the audit gate passes:
   ```bash
   python3 scripts/quality_gate.py check-audit --slug "<slug>"
   ```
   Once both `check-tdd` and `check-audit` pass, advance cleanly to `stage-4-launch-and-monetize`.
