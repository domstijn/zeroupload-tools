# Zero-PII Pilot Data Guide (`BELSPOGuard`)

## Nederlands (Vlaams) — Geanonimiseerde Proefcheck (Geen GDPR-drempel)

Voor onze gratis 1-maand proefcheck (incl. impactberekening van de **97%-correctiefactor vanaf 1 januari 2027**) hebben we **geen enkel persoonsgegeven** nodig:
- **GEEN** namen of adressen van werknemers
- **GEEN** rijksregisternummers (RRN / BIS)
- **GEEN** echte projectnamen of BELSPO-beschrijvingen

Vul gewoon **1 geanonimiseerde maand** in [`pilot_template_anonymized.csv`](pilot_template_anonymized.csv) in (of plak een geanonimiseerde export zonder namen/RRN) en vermeld enkel deze 3 bedrijfsparameters:
1. **Maand / Jaar** (bv. `2026-11`)
2. **Vennootschapsgrootte (Art. 1:24 WVV):** `Kleine vennootschap (50% bachelorplafond)` of `Grote vennootschap (25% bachelorplafond)` — eventueel `YIC (<10 jaar & >=15% O&O-kosten)`
3. **Totaal geclaimde O&O-vrijstelling** op jullie Finprof `274.20` aangifte voor die maand (per code `31/32/33/34` indien gekend)

**Wat u terugkrijgt binnen 24 uur:**
- 1-op-1 cijfervergelijking (`EUR 0,01`-nauwkeurig) van jullie vrijstelling en bachelorplafond-verdeling
- Overzicht van eventuele FOD Financiën auditrisico's (tijdig BELSPO-venster, `fiscaal voluntariaat`, uitgesloten premies, diplomacode)
- Exacte simulatie voor **2027 (`97%`)** en **2028 (`93,35%`)** onder de Programmawet

---

## English — Zero-PII Anonymized 1-Month Shadow Check

Zero personal data or GDPR DPA is required for this benchmark check:
- **NO** employee names or home addresses
- **NO** Belgian national registry numbers (RRN / BIS)
- **NO** confidential R&D project descriptions

Fill 1 historical month into [`pilot_template_anonymized.csv`](pilot_template_anonymized.csv) (synthetic IDs `EMP-01`, `EMP-02`...) and include:
1. **Tax period (`YYYY-MM`)**
2. **Company size under Art. 1:24 WVV:** `Small (50% Bachelor cap)` or `Large (25% Bachelor cap)`, or `YIC (<10 yrs & >=15% R&D cost ratio)`
3. **Total Finprof `274.20` exemption claimed** for that month (broken down by codes `31/32/33/34` if available)

You receive within 24h: penny-exact parity diff, audit exposure flags, and your exact **2027 (`97%`) / 2028 (`93.35%`)** Programmawet projection.
