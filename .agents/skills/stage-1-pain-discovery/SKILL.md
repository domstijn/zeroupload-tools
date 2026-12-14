---
name: stage-1-pain-discovery
description: >-
  Discover recurring B2B / deep-vertical workflow pain points, verify direct native marketplace supply,
  cite primary domain oracles, score via score_opportunity.py, and pause at Gate 1.
---

# Stage 1: Discovery, Marketplace Audit & Oracle Verification

## Goal
Find high-moat recurring B2B or local/regional deep-vertical workflows backed by primary oracles, prove native marketplaces don't already solve them cheaply, score cleanly, and stop at **Gate 1**.

## Steps

1. **Check pipeline state**:
   ```bash
   python3 scripts/pipeline_ctl.py status
   python3 scripts/pipeline_ctl.py set-stage --stage STAGE_1_DISCOVERY
   ```

2. **Direct Marketplace-First & Primary Oracle Audit (Mandatory Before Pitching)**:
   - Run targeted searches directly inside the host ecosystem's official app store / integrations directory (`search_web` on `site:marketplace...` / vendor app store) **before** scoring or pitching.
   - Verify primary domain oracles (official XSD/API sandbox/government spec or practitioner ground truth) exist.
   - Reject stateless 1-off converters (`--workflow-type stateless-converter` triggers automatic `NO-GO`).

3. **Score & Save Top 3 Candidates via `scripts/score_opportunity.py --save`**:
   Every candidate MUST include `--workflow-type recurring-workflow`, `--marketplace-audit`, `--oracle-source`, and `--validation-plan` alongside the 8 dimension scores:
   ```bash
   python3 scripts/score_opportunity.py \
     --id "<slug>" --title "<Title>" --ecosystem "<ecosystem>" \
     --target-software "<Host>" --workflow-type recurring-workflow \
     --pain "<1-line pain>" --solution "<1-line fix>" \
     --existing-alternatives "<Verified marketplace competitors & why they fail>" \
     --free-escape-hatch "<Best 2-min free workaround & why it fails >=50%>" \
     --marketplace-audit "<Exact marketplace URLs/names checked & verified gap>" \
     --oracle-source "<Primary doc URL, official validator/sandbox, or practitioner sample>" \
     --validation-plan "<Exact 10 buyers & >=3 pilot commitment criteria>" \
     --buyer-persona "<commercial|b2b-operator|prosumer|dev-config>" \
     --pain-severity <1-10> --willingness-to-pay <1-10> \
     --existing-alternative-saturation <1-10> --diy-resistance <1-10> \
     --solution-effectiveness <1-10> --build-speed <1-10> \
     --distribution-clarity <1-10> --platform-safety <1-10> \
     --save
   ```
   Confirm `python3 scripts/quality_gate.py check-discovery --slug "<slug>"` passes (`GO` only).

4. **Pitch Top 3 & Stop at Gate 1**:
   Present comparison table + competitor/oracle citations + Free/Pro split + Pre-Build Buyer Validation Plan (`>=3` pilot commitments), then **STOP** and call `ask_question` for user selection.
