---
name: direct-buyer-outreach
description: >-
  Optional Stage 2 / B2B buyer-validation outreach protocol for verified SMEs and portfolio multipliers.
  Load ONLY when validating demand via direct email/DM; skip for marketplace waitlists, warm referrals, or consumer SEO.
---

# Direct B2B Buyer Outreach Validation (Optional)

## When to Load
Use this skill **only** when executing direct cold/warm email or DM validation against named B2B companies or portfolio multipliers (e.g., ITAA accountants, agencies) before writing Stage 3 code.

Full specification: [DIRECT_OUTREACH_VALIDATION_SPEC.md](../../../pipeline/DIRECT_OUTREACH_VALIDATION_SPEC.md)

## Execution Checklist

1. **Verify Targets Live**:
   - Confirm active domains, decision-maker names/roles (`CFO` / `Founder` / `Partner`), regional language (`NL-BE`, `EN`, `DE`), and `direct` vs. `catch-all` inbox in `projects/<slug>/launch/*TARGETS*.md`.
2. **Draft Anti-Salesy Email #1 (`40–75` words, max `95`)**:
   - State transparent developer intent (*"Ik ben softwareontwikkelaar en bekijk of het zinvol is om software te bouwen..."* / *"I'm a Belgian software developer looking into whether..."*).
   - Zero product names, zero pricing, zero beta-bait, zero fake *"we"*, zero em-dashes (`—`), zero cold data asks, zero unverified magic claims, zero double greetings after catch-all forwarding (`Beste,\n\nZou u onderstaande korte vraag kunnen doorsturen naar ...?`).
   - Verify local statutory accuracy (e.g., Belgian `274.10` employees vs. `274.20` directors).
3. **Run >=2 Independent Persona Review Rounds + Gate**:
   - Audit drafts with fresh read-only `research` subagents matching each target persona until converged on regional authenticity and credibility.
   - Run deterministic guard:
     ```bash
     python3 scripts/quality_gate.py check-outreach --slug "<slug>"
     ```
4. **MIME Pre-Flight & Draft Approval**:
   - Never use AppleScript `make new outgoing message` in Apple Mail 16 (creates forwarded `<blockquote>` wrappers); use native `mailto:`.
   - Keep drafts unsent until explicit user approval; run zero-external-recipient Pre-Flight MIME test when switching signature per language (`Algemene info` vs. `None`).
   - Verify `N/N` sent in `sent mailbox` (`0` blockquotes, `0` signature leaks), then delete only matching outreach drafts by `id`.
5. **Log Every Reply (Positive & Negative)**:
   - Record all replies + bounces in `projects/<slug>/PILOT_SHADOW_LOG.md` Sections 1 & 1b with exact workflow/segmentation learnings before deciding on Stage 3.
