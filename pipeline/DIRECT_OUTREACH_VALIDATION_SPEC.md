# Direct B2B Buyer Outreach Validation Specification (Optional Protocol)

> **Scope:** Optional validation protocol for `STAGE_2_VALIDATION` (or targeted B2B discovery). Invoke **only when appropriate** for direct B2B/regional outreach — never force onto marketplace waitlists, warm referral networks, or consumer/self-serve products.

---

## 1. Purpose & Applicability Gate

### Real Goal
Validate **before writing production code (Stage 3)** whether real decision-makers experience recurring operational pain and commercial need.
- The goal of Email #1 is **learning and signal truth, not brute-force selling**.
- An honest negative reply explaining *why* there is no pain (e.g., *"only 1 R&D project, reviewed 2×/year with HR"*) is high-value segmentation intelligence: it prevents building for the wrong sub-segment and sharpens the ICP toward higher-pain buyers.

### When to Use vs. When to Skip
- **Use this protocol when:**
  - Validating a deep-vertical or regional B2B workflow before Stage 3 without an active waitlist.
  - Contacting named SMEs, deep-tech firms, or **portfolio multipliers** (accountants, ITAA partners, agencies, consultancies managing 20–100 client dossiers) via cold/warm email or LinkedIn DM.
- **Do NOT use when:**
  - Warm personal referrals already secure `>=3` committed pilot partners.
  - Validation happens natively inside an app-marketplace listing or opt-in waitlist.
  - The product is horizontal consumer or PLG developer software driven by public docs/search.

---

## 2. Phase 1 — Live Target, Role, Domain & Language Verification

Verify every single prospect against live public sources before writing a draft:
1. **Domain authenticity:** Confirm the live website matches the intended company and industry (avoid domain collisions such as accidentally targeting a similarly named parts supplier).
2. **Named decision-makers & exact roles:** Identify the real person owning the pain (`CFO` / `Finance`, `Co-Founder` / `CEO` / `CTO`, or `ITAA Partner`), rather than blasting unnamed inboxes blindly.
3. **Regional language & register:** Record language per recipient (`NL-BE` Vlaams vs. `NL-NL` Nederlands vs. `EN` vs. `DE`). Do not send untranslated local bureaucracy jargon to international CFOs, and do not mix `NL-NL` idioms into `NL-BE` copy.
4. **Inbox routing & wave design:**
   - Tag `direct` emails vs. `catch-all` (`info@`, `hello@`, `hey@`, `kantoor@`) vs. web-form/LinkedIn-only targets.
   - Split outreach into **Wave 1** (direct founders + high-leverage portfolio multipliers), **Wave 2** (core R&D/vertical operators), and **Wave 3** (regional mid-market firms).

---

## 3. Phase 2 — Anti-Salesy, Transparent Email #1 Specification

Email #1 exists strictly to verify whether recurring pain exists and trigger an honest 1–2 sentence reply.

### Hard Prohibitions for Email #1
- **No product pitch:** No invented product brand names, no pricing/tiers, no feature lists.
- **No beta-bait / premature bribes:** Never offer *"6 maanden Pro gratis"*, *"levenslange partnervoorwaarden"*, or *"gratis proefcheck"* in cold Email #1.
- **No fake "we":** Solo builders speak honestly in the first person (*"Ik ben softwareontwikkelaar..."* / *"I'm a Belgian software developer..."*).
- **No cold data/export requests:** Never ask for payroll files, CSVs, or sensitive exports before pain is confirmed.
- **No unsolicited statutory lecturing:** Do not lecture tax directors or founders on statutory amendments to prove credibility.
- **No AI/sales formatting tells:**
  - Zero em-dashes (`—`).
  - Zero synthetic `{{niche}} in {{city}}` template openers.
  - Zero unsubstantiated magic claims (e.g., *"zonder extra tijdsregistratie"* when statutory audits strictly require demonstrable employee R&D hours).
  - Zero cold-outreach closing clichés (*"Eén zin (ook 'loopt prima') helpt me al goed op weg"*, *"Een kort antwoord volstaat."*, *"Even a quick reply helps."*, *"("Sorted" or "still manual" is plenty.)"*).

### Word Budget & Honest Commercial Intent
- **Target length:** `40–75` words (**hard cap: `95` words**).
- **Transparent builder framing:** Be upfront that you are exploring building commercial software without sounding stiff or deceptive:
  - **NL-BE (Vlaams):** `"Ik ben softwareontwikkelaar en bekijk of het zinvol is om software te bouwen waarmee ..."` *(ban Hollandism `"betaalde tool"` and stiff `"betalende software"`)*.
  - **EN:** `"I'm a Belgian software developer looking into whether <sector> teams need dedicated software for ..."` *(ban confusing `"evaluating commercial software"`)*.

### Catch-All Forwarding & Pronoun Consistency
- **NL-BE (`Vlaams`) catch-all rule:**
  - Use a single polite greeting + forwarding ask referencing `"onderstaande korte vraag"`:
    `Beste,\n\nZou u onderstaande korte vraag kunnen doorsturen naar [Naam / Team]?`
  - **Ban:** Hollandism *"Kan dit even door naar..."*, stiff *"bezorgen aan"*, pushy *"Alvast bedankt."* on line 1, `"Geachte,"` (clashes with `Vriendelijke groeten`), and `"loopt prima"`.
  - **No double greeting:** Never follow the catch-all opener with a second greeting (`Dag Sam,`).
  - **Pronoun consistency:** Do not mix formal `u`/`uw` with informal `jullie` in the same mail; reference the company by name or stick cleanly to `uw`.
- **EN catch-all rule:**
  - `Hello,\n\nCould you please forward the question below to [First Name]?`
  - **Ban:** Curt *"Mind forwarding"*, clipped *"Thank you."*, and double greetings (`Hi Derek,`).

### Domain & Local Terminology Parity
- Cross-check every legal/form code against official domain docs *before* drafting (e.g., Belgian withholding tax splits **Formulier `274.10`** for employees/Art. 275/3 vs. **`274.20`** for company directors).
- Frame adjacent vendors accurately: e.g., *"in aanvulling op het sociaal secretariaat"* (not *"naast"*, since social secretariats run payroll/274 filings rather than full R&D dossier audit trails), and never assume all teams keep compliance in-house when advisors like Leyton/Big4 may be used.
- Match terminology to the reader: ITAA accountants prefer *"tijdsregistratie"*, *"sluitend houden"*, *"controle op art. 275/3"*; international CFOs understand *"tax-audit file outside payroll"* cleanly without untranslated Dutch agency names (*"FOD Financiën"*) or ISO-ambiguous *"internal audit prep"*.

### Email #2 Rule (Reply-Only)
Only **after** a recipient confirms genuine friction in Email #1, move to the 3-question discovery scorecard:
1. Current workflow (`Excel + social secretariat`, `Leyton/BDO`, internal tracker).
2. Exact failure mode or hours consumed.
3. Optional 1-month zero-PII anonymized shadow check (`PILOT_SHADOW_LOG.md` Section 2).

---

## 4. Phase 3 — Mandatory Multi-Round Independent Recipient-Persona Review

Never let the copy author declare outreach "ready" alone:
1. Run **at least 2 independent review rounds** (repeating until convergence) using fresh read-only `research` subagents embodying each exact recipient persona (e.g., Flemish Tech Co-Founder, Flemish ITAA Partner, International Deep-Tech CFO).
2. Each reviewer independently grades `0–10` across:
   - Authenticity (*does this look like a real developer asking a real question, zero sales cringe?*)
   - Native regional idiom (*zero Hollandisms in Vlaams, natural executive EN*)
   - Domain/statutory accuracy (*form numbers, vendor boundaries, believable claims*)
   - Realistic forward/reply odds on both `direct` and `catch-all` inboxes.
3. Apply fixes across all templates consistently and re-verify with a *fresh* reviewer wave (not the same subagent).
4. Run the deterministic check when using an outreach target sheet:
   ```bash
   python3 scripts/quality_gate.py check-outreach --slug <slug>
   ```

---

## 5. Phase 4 — Technical Formatting, Signature & Delivery Hygiene (Pre-Flight MIME Gate)

1. **Channel Check (Silent Gmail CLI Primary):** `gmail` CLI (`dom.stijn99@gmail.com`) is verified live (`2026-12-17`) with full scopes (`gmail.modify`, `gmail.compose`, `gmail.send`) and is the **primary 100% silent HTTPS delivery channel** (`gmail readonly search`/`read` + `gmail mutate send --body-file` / `gmail mutate reply` / `gmail mutate create-draft` with explicit NL/EN signature in the body file, zero Apple Mail UI focus-stealing, zero `blockquote` wrapping). Use macOS Apple Mail (`mailto:`) **only** as a fallback if Gmail OAuth ever returns `403`.
2. **Apple Mail 16 Blockquote Ban:** **NEVER** construct emails via AppleScript `make new outgoing message with properties {content:...}` (`visible:true` or `visible:false` both wrap bodies in `<div class="Apple-Mail-URLShareWrapperClass"><blockquote type="cite">`, rendering like forwarded spam).
3. **Draft-First & Human Sign-Off (or Standing Bounded Autonomy):** Always save clean, unquoted drafts first so the user can inspect and grant explicit authorization before any external send — **unless** the user has explicitly granted a standing autonomous mandate.
   - **User-Granted Standing Bounded Autonomy Policy (`2026-12-17`):** Under Stijn's explicit mandate (`"send audited waves hands-off under strict guardrails"`), future B2B validation batches may auto-send without per-batch confirmation **only when ALL 4 hard guardrails pass**:
     1. **Independent Persona Gate:** `>=2` fresh recipient-persona review rounds returning `GO`.
     2. **Deterministic Copy Gate:** `python3 scripts/quality_gate.py check-outreach --slug <slug>` -> `PASS` (or identical check on parallel probe sheets).
     3. **Zero-Leak MIME Gate:** Zero-external-recipient Pre-Flight Self-Test confirming `0` `blockquote`, `0` `Apple-Mail-URLShareWrapperClass`, and exact language-matched signature.
     4. **Volume & Idempotency Cap:** Strict limit of **max `15` new cold emails per day** plus `(recipient, subject)` pair deduplication against `sent mailbox` (prevents double-sending even when two targets share a subject).
4. **Signature Separation & Mandatory Pre-Flight MIME Gate:**
   - Leave manual closings out of default-language `mailto:` bodies so Mail inserts the default signature once (no duplicate sign-offs).
   - For secondary languages (e.g., English when Mail's default signature is Dutch `Algemene info`), include the target-language closing in the `mailto:` body, switch the compose toolbar signature pop-up (`pop up button 6`) to `"None"`, and run a **zero-external-recipient Pre-Flight Self-Test** (`__EN_SIG_TEST__` addressed to self, `Cmd+S` to Drafts, verify raw MIME `source` has `0` `blockquote`, `0` `Apple-Mail-URLShareWrapperClass`, and `0` default-language signature leaks, then delete test draft) **before sending any real email**.
5. **Safe Sending & Verification:**
   - Wrap every AppleScript call in `with timeout of 15 seconds`; never loop `close outgoing message` (can hang indefinitely).
   - Always open fresh `mailto:` windows, assert `name of window 1` equals exact expected subject, verify sender & signature pop-ups, check `sent mailbox` top 30 before each send for idempotency, space sends by `~2.5s`, verify `N/N` sent in `sent mailbox` with `0` blockquotes and exact expected signatures, and only *then* delete matching unsent outreach drafts by `id` (never touching unrelated personal drafts).

---

## 6. Phase 5 — Reply Capture & Segmentation Feedback Loop

1. Monitor Inbox for both **bounces** (`0`-bounce verification) and **real replies**.
2. Record **every** response — positive *and* negative — inside `projects/<slug>/PILOT_SHADOW_LOG.md` Section 1 (`Pain Confirmed?`, `Pilot Committed?`) and Section 1b (`Segmentation & Validation Signals Observed`):
   - Capture responder role, channel behavior (e.g., confirmed `info@` forwarding), exact workflow details, and *why* pain is high or low.
3. **Gate Rule:** Keep `pipeline/state.json` strictly at `STAGE_2_VALIDATION` until `>=3` real pilot commitments exist (or explicit user override). If replies show low pain in a specific sub-segment (e.g., single-project product companies), pivot targeting toward higher-pain segments (e.g., ITAA portfolios / multi-project shops) or terminate before spending Stage 3 engineering cycles.
