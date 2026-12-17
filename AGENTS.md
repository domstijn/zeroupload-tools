# ZeroUpload Deep-Vertical Software Factory

Mission: Build rock-solid, oracle-verified B2B & regional/vertical workflow software anchored in real buyer demand, deterministic TDD, independent adversarial QA, and shadow pilot verification.

## Token-Saving Rules (Strict)

1. **Never dump raw payloads**: Never read raw HTML/API dumps into context. Run `python3 scripts/mine_signals.py` or filter CLI output first.
2. **State first**: Start any pipeline turn with `python3 scripts/pipeline_ctl.py status` instead of reading full project histories.
3. **One skill per stage**: Only read and load the `.agents/skills/stage-*` `SKILL.md` for the active stage.
4. **Delegate heavy isolation**: Use `research` for broad read-only surveys or `browser` (`Model="flash"`) for live DOM/UI checks.

## Mandatory 5-Layer Quality Protocol (Machine-Enforced)

No phase transition can bypass `scripts/quality_gate.py`, `scripts/score_opportunity.py`, `scripts/pipeline_ctl.py`, or `scripts/ship_check.py`:

1. **Layer 1 — Marketplace-First & Primary Domain Oracle (`STAGE_1_DISCOVERY`)**:
   - Stateless 1-off converters (`--workflow-type stateless-converter`) trigger automatic `NO-GO`.
   - Every candidate MUST pass a direct ecosystem app-store/marketplace audit (`--marketplace-audit`) and cite primary vendor docs, XSD/sandbox, or practitioner ground truth (`--oracle-source`) *before* Gate 1.
2. **Layer 2 — Domain Contract & State-Machine Test Matrix (`STAGE_2_SPEC` / `STAGE_2_VALIDATION`)**:
   - Complete `SPEC.md`, `DOMAIN_CONTRACT.md` (zero `[UNVERIFIED — NEEDS ORACLE]` tags remaining), and `TEST_MATRIX.md` (covering all 6 categories: `happy-path`, `boundary-math`, `malformed-input`, `state-recovery`, `security-injection`, `oracle-parity`), plus `>=3` real buyer pilot commitments in `PILOT_SHADOW_LOG.md`.
   - *Optional (`STAGE_2_VALIDATION` via direct B2B outreach)*: When validating directly with named companies or portfolio multipliers via email/DM, apply [DIRECT_OUTREACH_VALIDATION_SPEC.md](pipeline/DIRECT_OUTREACH_VALIDATION_SPEC.md) (`.agents/skills/direct-buyer-outreach/SKILL.md`), log both positive and negative segmentation replies in `PILOT_SHADOW_LOG.md`, and run `python3 scripts/quality_gate.py check-outreach --slug <slug>`.
3. **Layer 3 — Strict Red-Green TDD + Anti-Weakening Guard (`STAGE_3_BUILD`)**:
   - Transition to `STAGE_3_BUILD` is **blocked** until `python3 scripts/quality_gate.py record-red-phase --slug <slug>` proves failing contract tests (`TC-001`..`TC-NNN`) and writes `.quality/contract_tests.lock.json`.
   - Implementer may NOT remove `TC-xxx` IDs, reduce assertions, or alter locked contract tests without a documented entry in `TEST_AMENDMENT_LOG.md`. Requires seeded property tests + real `tests/fixtures/`.
4. **Layer 4 — Independent Adversarial QA (`STAGE_4_LAUNCH`)**:
   - Transition to `STAGE_4_LAUNCH` and `ship_check.py --package` are **blocked** until an independent auditor (`research` / `browser` subagent, never the implementer) completes `ADVERSARIAL_AUDIT.md` with live non-mock verification and `PASS (0 Critical / 0 High open)`.
5. **Layer 5 — Pilot Shadow Runs & Self-Improvement Loop (`COMPLETED`)**:
   - Marking `COMPLETED` is **blocked** until `PILOT_SHADOW_LOG.md` logs `>=2` `PASS` shadow/dry runs on real anonymized practitioner datasets with `Pilot Sign-Off: APPROVED`, plus a `pipeline/kaizen.json` entry.

## Continuous Self-Improvement Contract (10% Kaizen)

Every bug escaped into `ADVERSARIAL_AUDIT.md` or `PILOT_SHADOW_LOG.md` MUST generate all three:
1. A permanent `REG-xxx` regression test inside `projects/<slug>/tests/`
2. A structured cycle lesson inside `pipeline/kaizen.json`
3. If systemic, a new automated enforcement rule in `scripts/quality_gate.py` verified by `tests/test_quality_gates.py`.

## Emergency Human-Input Trigger

Immediately pause and call `ask_question` at any stage if you hit: unresolved `[UNVERIFIED — NEEDS ORACLE]` domain rules, missing practitioner sample fixtures, paid API/account requirements, host-software ToS/legal ambiguity, or an irreversible external action.
