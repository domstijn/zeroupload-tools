---
name: stage-4-launch-and-monetize
description: >-
  Run pilot shadow datasets, package verified builds with ship_check.py, log Kaizen learnings,
  and pause at Gate 2 for user checkout credentials and GA sign-off.
---

# Stage 4: Pilot Shadow Verification, Packaging & Continuous Kaizen (Gate 2)

## Goal
Prove correctness on real anonymized practitioner datasets in shadow mode, package verified artifacts, capture systemic Kaizen improvements, and stop at **Gate 2**.

## Steps

1. **Advance Stage (Enforced by TDD + Adversarial Audit Gates)**:
   ```bash
   python3 scripts/pipeline_ctl.py set-stage --stage STAGE_4_LAUNCH
   ```

2. **Customize Sales Landing Page & Launch Kit**:
   - Replace every placeholder in `projects/<slug>/launch/landing.html` and `LAUNCH_KIT.md`.
   - Run full packaging & E2E verification (runs `quality_gate` checks automatically for v2 projects):
   ```bash
   python3 scripts/ship_check.py --slug "<slug>" --package
   ```

3. **Run Pilot Shadow Mode (`>=2` Real Practitioner Datasets)**:
   - Execute dry/shadow runs on real anonymized pilot data and diff line-by-line against practitioner expectations.
   - Any discrepancy MUST produce a permanent `REG-xxx` test in `tests/` + `pipeline/kaizen.json` entry (and new rule in `scripts/quality_gate.py` + `tests/test_quality_gates.py` if systemic).
   - Record `PILOT-01`, `PILOT-02`, and `Pilot Sign-Off: APPROVED` in `projects/<slug>/PILOT_SHADOW_LOG.md`, then verify:
   ```bash
   python3 scripts/quality_gate.py check-all --slug "<slug>" --up-to pilot
   ```

4. **Pause at Gate 2 (`ask_question`)**:
   Report test counts, audit verdict, pilot shadow parity, packaged artifacts, and `check-all` output. Call `ask_question` before marking `COMPLETED` (`pipeline_ctl.py set-stage --stage COMPLETED` enforces `check-pilot` + `check-kaizen`) or going live with billing.
