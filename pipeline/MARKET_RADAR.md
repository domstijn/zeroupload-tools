# Commercial ROI & Follow-the-Money Market Radar

- **Radar Agent Conversation ID:** `fb4a3e59-d8d5-40c7-97b7-e1c8983cfb6f`
- **Peer Builder Agent Conversation ID:** `1b7fc9cb-b155-4489-bbd3-454f2a96958d`
- **Scan Timestamp:** `2026-11-22T16:29:14+01:00`
- **Portfolio Baseline:** 8 projects tracked in `pipeline/state.json` (active completed project: `stripe-payout-xero-qbo-splitter` / `StripePayoutBridge`; 9 Stripe products live in `pipeline/stripe_catalog.json` including All-Access Bundle)
- **Active Distribution Constraint (Kaizen Cycle 10):** Chrome Web Store is at its `2/2` extension quota (`LinearBridge` + `NotionGuestBridge`). All Top 5 candidates target **Zero-Install 100% Client-Side Browser Web Apps (`saas-addon`)** deployed to GitHub Pages (`docs/`) paired with zero-dependency Python `.whl` CLIs.

---

## Top 5 Ranked Commercial Opportunities

| Rank | ID | Product Title | Ecosystem | Persona | Incumbent SaaS Unbundled | Eff. | Comm. | Sat. | DIY-Res | Composite | Verdict |
| :---: | :--- | :--- | :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **1** | `e-invoice-xml-batch-converter` | **EInvoiceLocal**: XRechnung, ZUGFeRD & Peppol UBL/CII XML Validator, Printable PDF & DATEV/Xero Batch Converter | `saas-addon` | `commercial` | Lexoffice / SevDesk / DATEV UO (€19–€79/mo) | 88.25 | 89.25 | 8.5 | 8.5 | **88.5** | **GO** |
| **2** | `camt053-mt940-qbo-xero-converter` | **BankFeedBridge**: ISO 20022 CAMT.053 XML & MT940 to QuickBooks (`.QBO`), Xero (`.OFX`/CSV) & DATEV Converter | `saas-addon` | `commercial` | ProperSoft ($19.99–$49.98/mo), MoneyThumb ($24.95/pack–$599/yr) | 88.25 | 88.0 | 8.5 | 8.5 | **87.75** | **GO** |
| **3** | `eu-oss-vat-return-compiler` | **OssVatBridge**: Stripe, Shopify & Lemon Squeezy to EU VAT OSS Portal Bulk CSV/XML Compiler | `saas-addon` | `commercial` | Quaderno ($49–$149/mo), Lovat ($35–$115/mo), Hellotax/Anrok ($99–$299/mo) | 88.25 | 86.75 | 8.0 | 8.5 | **87.0** | **GO** |
| **4** | `amazon-settlement-xero-qbo-splitter` | **AmzSettlementBridge**: Amazon Seller Flat-File V2 (`.TXT`/`.TSV`) to Xero, QuickBooks & DATEV Clearing Journal Compiler | `saas-addon` | `commercial` | A2X ($29–$199/mo), Link My Books ($17–$199/mo), Synder ($52–$150+/mo) | 86.5 | 86.75 | 8.0 | 8.5 | **86.5** | **GO** |
| **5** | `woo-shopify-metafield-migrator` | **ShopMetaShift**: WooCommerce-to-Shopify Variant Metafield, >3-Option Overflow & 301 Redirect CSV Compiler | `saas-addon` | `commercial` | Matrixify ($20–$200/mo), Cart2Cart/LitExtension ($79–$299+) | 84.5 | 83.0 | 8.0 | 8.0 | **83.25** | **GO** |

> **Pipeline Overlap Note:** None of these 5 slugs have been built in `pipeline/state.json` `projects` yet. `#1 e-invoice-xml-batch-converter` (updated from 86.0 to 88.5 with verified DATEV EXTF `BU-Schlüssel` & dual UBL/CII math validation) and `#5 woo-shopify-metafield-migrator` (83.25) already appear in `opportunities`; `#2`, `#3`, and `#4` are net-new opportunities discovered in this scan.

---

## Deep-Dive Specs (Top 5)

### 1. `e-invoice-xml-batch-converter` (`EInvoiceLocal`) — **88.5 GO**
- **Follow-the-Money Driver:** Mandatory 2025–2026 EU & German B2B e-invoicing laws (*Wachstumschancengesetz* EN 16931 XRechnung/ZUGFeRD, Belgium Peppol 2026, EU ViDA) force SMBs, freelancers, and *Steuerberater* to receive and process raw UBL/CII `.xml` invoices, while GoBD/GDPR rules forbid uploading confidential supplier IBANs, VAT IDs, and line-item pricing to random third-party cloud converters.
- **Verified Competitors & Pricing:** Lexoffice, SevDesk, and DATEV Unternehmen online charge €19–€79/mo recurring; browser tools like Docfaro focus on basic preview/CSV split without unified DATEV `EXTF_Buchungsstapel` `BU-Schlüssel` tax-key mapping, and cloud converters (e.g., Zeit.io, PDF24 online) require off-device processing or only render one file at a time.
- **Why the 2-Minute Free Escape Hatch Fails:** Opening an XRechnung `.xml` in Chrome/Edge or Excel dumps raw `<cbc:...>` / `<cac:...>` tags, fails across dual **UBL 2.1 vs. UN/CEFACT CII** XML syntaxes, cannot verify EN 16931 line-net + VAT = gross math rules, and cannot batch-consolidate hundreds of XML invoices into a balanced DATEV `EXTF_Buchungsstapel.csv` or Xero Bills CSV.
- **1-Paragraph Solution & Free/Pro Split:** A 100% local in-browser Web App (+ Python `.whl` CLI) that parses and validates EN 16931 rules across both UBL 2.1 and CII XML invoices in memory, renders clean printable A4 HTML/PDF invoice views, and batch-compiles directories of XMLs into DATEV `EXTF_Buchungsstapel.csv` (with automatic `BU-Schlüssel` tax keys), Xero Bills CSV, and QuickBooks CSV. **Free:** Validate & render up to 3 XML invoices/batch. **Pro (€29 one-time / €49 Bundle):** Unlimited XML batch consolidation, DATEV EXTF / Xero / QBO batch exports, and CLI folder processing.

### 2. `camt053-mt940-qbo-xero-converter` (`BankFeedBridge`) — **87.75 GO**
- **Follow-the-Money Driver:** The 2025–2026 global SWIFT ISO 20022 migration phases out legacy flat-text **MT940** statements in favor of deeply nested **CAMT.053** XML bank-to-customer statements, stranding QuickBooks and Xero bookkeepers who refuse to pay ProperSoft ($19.99–$49.98/mo) or MoneyThumb ($24.95/5-pack to $599/yr) just to load bank statements locally.
- **Verified Competitors & Pricing:** ProperSoft (`ProperConvert`) charges $19.99/mo ($179.99/yr) single-user or $49.98/mo ($449.97/yr) team; MoneyThumb charges $24.95/bundle up to $599.95/yr; cloud converters (QuickFinSync, ValidateFin, BankConvert) force corporate treasurers to upload raw bank balances and counterparty IBANs to cloud servers.
- **Why the 2-Minute Free Escape Hatch Fails:** QuickBooks Online and QuickBooks Desktop have zero native CAMT.053 XML importer and reject generic `.ofx` files lacking a whitelisted `<INTU.BID>` Bank ID or deterministic unique `<FITID>` tags; opening CAMT.053 XML in Excel flattens nested `<NtryDtls>` batch breakdowns and breaks `<CdtDbtInd>` (`CRDT`/`DBIT`) debit/credit signs.
- **1-Paragraph Solution & Free/Pro Split:** A 100% client-side Browser Web App (+ Python `.whl` CLI) that parses multi-account ISO 20022 `camt.053.001.02`/`.08` XML and legacy MT940 statements locally, flattens SEPA `EndToEndId` / IBAN / remittance metadata, and outputs QuickBooks Web Connect (`.qbo` with valid `<INTU.BID>` lookup and SHA-derived `<FITID>`), Xero (`.ofx` / CSV), and DATEV bank batch CSVs. **Free:** Convert up to 10 transactions per file (matching ProperSoft's trial cap). **Pro (€29 one-time / €49 Bundle):** Unlimited rows, multi-statement batch merge, `.qbo` bank-ID selector, and DATEV/Xero exports.

### 3. `eu-oss-vat-return-compiler` (`OssVatBridge`) — **87.0 GO**
- **Follow-the-Money Driver:** Businesses migrating off Merchant-of-Record platforms (Lemon Squeezy wind-down) to Stripe Tax or Shopify suddenly inherit quarterly **EU VAT One Stop Shop (OSS)** filing obligations—and face $49–$299/mo SaaS lock-in just to generate 4 quarterly portal upload files per year.
- **Verified Competitors & Pricing:** Quaderno ($49–$149/mo), Lovat Compliance ($35–$115/mo), Hellotax / Taxually / Anrok ($99–$299/mo) all charge monthly recurring subscriptions and require permanent live OAuth credentials to Stripe/Shopify.
- **Why the 2-Minute Free Escape Hatch Fails:** Raw Stripe Tax and Shopify exports list individual per-charge rows across mixed currencies (USD/GBP/SEK) using dot decimals and comma delimiters; national OSS portals (Germany BZSt/BOP with 1,000-row caps, semicolon `;` delimiters, comma decimals, and strict UTF-8; Ireland ROS XML; Finland MyTax CSV) immediately reject un-aggregated Stripe/Shopify CSVs.
- **1-Paragraph Solution & Free/Pro Split:** A 100% local in-browser Web App (+ Python `.whl` CLI) that ingests Stripe Tax, Shopify, and Lemon Squeezy transaction CSVs, normalizes foreign currencies to EUR via ECB quarterly/daily FX tables, aggregates taxable bases and VAT by EU27 Member State of Consumption and rate tier (Standard/Reduced), and exports ready-to-upload Germany BZSt/BOP `;`-CSV, Ireland ROS XML, and EU27 OSS audit ledgers. **Free:** Parse & preview up to 15 rows + Member-State summary. **Pro (€29 one-time / €49 Bundle):** Unlimited rows, multi-CSV merge, BZSt/BOP CSV + ROS XML exports, and credit-note/refund netting.

### 4. `amazon-settlement-xero-qbo-splitter` (`AmzSettlementBridge`) — **86.5 GO**
- **Follow-the-Money Driver:** Natural sister-product expansion following `StripePayoutBridge`: Amazon FBA sellers and e-commerce CPAs reject paying $29–$199/mo recurring + granting permanent SP-API & Xero/QBO OAuth access to A2X or Link My Books for bi-weekly settlement journal creation.
- **Verified Competitors & Pricing:** A2X ($29–$199/mo), Link My Books ($17–$199/mo), Synder ($52–$150+/mo) gate volume by monthly order tiers and require live API connections.
- **Why the 2-Minute Free Escape Hatch Fails:** Amazon Seller Central Flat-File V2 (`.txt`/`.tsv`) dumps thousands of multi-row order/SKU lines across 40+ fee codes (`FBAPerUnitFulfillmentFee`, `Commission`, `StorageFee`, `Advertising`) plus rolling **Account-Level Reserves** (previous reserve release vs. current reserve holdback); manual Excel pivot tables regularly break on multi-currency/cent rounding mismatches.
- **1-Paragraph Solution & Free/Pro Split:** A 100% local in-browser Web App (+ Python `.whl` CLI) that ingests Amazon Flat-File V2 `.txt`/`.tsv` settlements, aggregates 40+ fee/tax/refund/reserve codes into a zero-variance clearing journal, and exports Xero Manual Journal CSV, QuickBooks Journal CSV, and DATEV `EXTF` CSV. **Free:** Preview 1 settlement up to 15 rows. **Pro (€29 one-time / €49 Bundle):** Unlimited rows, multi-settlement batching, rolling reserve carry-forward ledger, and accounting CSV exports.

### 5. `woo-shopify-metafield-migrator` (`ShopMetaShift`) — **83.25 GO**
- **Follow-the-Money Driver:** Agencies and Shopify merchants migrating WooCommerce catalogs refuse Matrixify's recurring SaaS lock-in ($20–$200/mo) or $79–$299+ store-credential migration tools when they simply need deterministic CSV restructuring and SEO URL preservation.
- **Verified Competitors & Pricing:** Matrixify ($20–$200/mo), DataEase, Altera, Cart2Cart / LitExtension ($79–$299+ per store migration).
- **Why the 2-Minute Free Escape Hatch Fails:** Shopify's native Product CSV importer drops variant-level custom fields entirely, enforces a hard 3-option limit, and splits variable products into broken standalone SKUs unless parent/child handles, typed `Variant Metafield: custom.key [type]` columns, and `/product/` to `/products/` 301 redirects are generated cleanly.
- **1-Paragraph Solution & Free/Pro Split:** A 100% local in-browser Web App (+ Python `.whl` CLI) that converts WooCommerce product/variation CSVs into Shopify Admin & Matrixify-compliant multi-row CSVs with typed metafield headers, >3 attribute overflow mapping, and `301-redirects.csv`. **Free:** Up to 15 parent/variant products. **Pro (€29 one-time / €49 Bundle):** Unlimited SKUs, custom metafield typing, >3 option flattening, and 301 redirect map export.

---

## Hard Kill-Switch Audit (Rejected Candidates)

| Candidate | Buyer Persona | Saturation | Verdict & Kill Reason |
| :--- | :---: | :---: | :--- |
| `har-pii-sanitizer` (HAR Cookie/PII Scrubber) | `dev-config` | 3.5 | **NO-GO:** Chrome 130+ introduced native `Export HAR (sanitized)` by default, stripping `Cookie`, `Set-Cookie`, and `Authorization` headers in 1 click (solves >=50% for free). |
| `hubspot-jira-bulk-csv-exporter` | `b2b-operator` | 3.0 | **NO-GO:** HubSpot free-tier native Data Management export (`Imports & Exports`) and Jira JQL `Export to CSV` + a 15-line REST pagination script solve >=80% of cases without $49–$99/mo apps. |
| `claude-project-sync` | `dev-config` | 3.5 | **NO-GO:** `buyer_persona='dev-config'` (`willingness_to_pay < 6.5`) and free Chrome extensions (*Claude Project Downloader*, *Claude Exporter*) already export full projects in 1 click. |
| `ai-agent-undo-shield` | `dev-config` | 4.0 | **NO-GO:** `buyer_persona='dev-config'` (`willingness_to_pay < 6.5`) and native `.claude/settings.local.json` `permissions.deny` + free OSS hooks solve >=50% in 2 minutes. |

---

## Recommended Next Build Sequence for Builder Agent

1. **Build First (`88.5 GO`): `e-invoice-xml-batch-converter` (`EInvoiceLocal`)** — Highest urgency forced statutory deadline (Belgium Peppol B2B live Jan 1, 2026; Germany EN 16931 receipt active Jan 1, 2025 & issuance Jan 1, 2027), strong GoBD/GDPR local-first moat, zero CWS quota dependency (`saas-addon` + `.whl` CLI), and natural cross-sell inside our existing `StripePayoutBridge` / `All-Access Bundle` accounting storefront.
2. **Build Second (`87.75 GO`): `camt053-mt940-qbo-xero-converter` (`BankFeedBridge`)** — Direct forced SWIFT ISO 20022 MT940 deprecation wave with high-WTP QuickBooks/Xero/DATEV bookkeepers fleeing ProperSoft ($180–$450/yr) and MoneyThumb ($599/yr).
3. **Build Third (`87.0 GO`): `eu-oss-vat-return-compiler` (`OssVatBridge`)** — Direct post-`LemonExitBridge` cross-sell capturing Lemon Squeezy / Stripe / Shopify merchants facing quarterly EU OSS filing crunches without paying $49–$299/mo to Quaderno/Lovat/Anrok.

---

## High-Intent Buyer Forums, SEO Wedges & 2026 Compliance Watchlist

### Distribution & Buyer Channels (Top 3)
- **`EInvoiceLocal` (`#1`):** `r/Steuerberater`, `r/selbststaendig`, DATEV Community, Lexware Office forums, Belgian SME/VAT accountant communities. Sniper SEO: `"XRechnung XML zu DATEV CSV ohne Cloud"`, `"ZUGFeRD XML viewer GDPR offline"`, `"Peppol BIS 3.0 XML to Excel CSV batch"`.
- **`BankFeedBridge` (`#2`):** `r/Bookkeeping`, Intuit QuickBooks Community (`INTU.BID` / Web Connect error threads), Xero Central forums. Sniper SEO: `"CAMT.053 XML to QBO Web Connect"`, `"CSV to QBO without ProperSoft"`, `"MT940 deprecated CAMT.053 to Xero OFX"`.
- **`OssVatBridge` (`#3`):** `r/SaaS`, `r/microsaas`, IndieHackers, Shopify Community EU VAT threads, and direct `LemonExitBridge` post-migration users. Sniper SEO: `"Stripe Tax CSV to Germany BZSt BOP OSS CSV"`, `"EU VAT OSS return without Quaderno"`, `"Lemon Squeezy shutdown Stripe Tax EU VAT OSS"`.

### 2026–2027 Compliance & API Shifts Watchlist
- **Belgium Mandatory B2B Peppol E-Invoicing (Jan 1, 2026) & Germany B2B Issuance (Jan 1, 2027):** *Active Tailwind* — Prioritizes Peppol BIS Billing 3.0 UBL `.xml` parsing inside `EInvoiceLocal` alongside German XRechnung (UBL/CII) and ZUGFeRD.
- **Lemon Squeezy Shutdown (Nov 16, 2026 Cutoff / March 31, 2027 EOL):** *Active Tailwind* — Direct funnel synergy between Builder's active `LemonExitBridge` and Radar `#3` `OssVatBridge`.
- **Shopify Scripts EOL (June 30, 2026) & Additional Scripts Deprecation (Aug 2026):** *Watchlist (Low Zero-Backend Fit)* — Requires Shopify Functions / Partner App OAuth rather than zero-backend static web apps.
- **UK HMRC MTD for Income Tax (April 2026):** *Watchlist (API Gate)* — HMRC mandates recognized OAuth API bridging software + Fraud Prevention Headers for quarterly submissions, limiting standalone static CSV tools.

---

## Deep-Vertical Stage 1 Audit (2026-12-14)

Following the machine-enforced 5-Layer Deep-Vertical Quality Protocol (Kaizen Cycle 17/18: no stateless converters, mandatory direct ecosystem/marketplace verification, mandatory primary statutory oracle, and `>=3` pre-build buyer pilot commitments before coding), 39 recurring Benelux/EU compliance and vertical-SaaS candidates were audited directly against live vendor pricing and native suites. **36 were killed as saturated/NO-GO**, leaving **3 verified `GO` survivors**:

### Top 3 Verified `GO` Survivors

| Rank | Slug & Product | Vertical / Region | Score | Verified Incumbent Gap | Recurring Pricing Wedge | Primary Statutory Oracle |
| :---: | :--- | :--- | :---: | :--- | :--- | :--- |
| **1** | `belspo-rd275-guard` (**BELSPOGuard**) | Belgian Art. 275/3 WIB 92 R&D Payroll Exemption | **87.75 GO** | `belsimple.be` is quote-only without BV math/Bachelor-cap/274.20 export; Clockify/TimeChimp/Odoo lack Belgian statutory logic; Big-4/Leyton charge 15–25% contingency (€10k–€50k/yr) | Free readiness/cap audit; Pro **€79–€199/mo** (vs. €10k–€50k/yr contingency fees) | Art. 275/3 WIB 92, Circs 2020/C/115 & 2022/C/56, Art. 1:24 WVV (50% Bachelor cap), BELSPO pre-notification spec, Programmawet 2027 (0.97 factor) |
| **2** | `belgian-shift275-5-guard` (**PloegGuard**) | Belgian Art. 275/5 WIB 92 Shift-Bis & Construction BV Exemption | **83.75 GO** | Protime is quote-only enterprise WFM (€5k–€30k+/yr) tied to hardware; social secretariats pass audit liability to employers; SBEP/Fiabilis charge 15–25% contingency | Free 1-month Excel sanity audit; Pro **€99–€249/mo** | Art. 275/5 WIB 92 (incl. §5 works), Circulaire 2025/C/50 (10% tolerance & 4-step bis math), Law 12 May 2024, Programmawet 2027 (0.97 factor) |
| **3** | `eu-ltsd-origin-ledger` (**OriginLedger**) | EU Preferential Origin & LTSD/LLE Portal + BOM Engine | **83.25 GO** | AEB, FORMAT-WUP, BEX GeneSys, MHP P-CALC, dbh, and SAP GTS are legacy German quote-only enterprise suites with multi-thousand-euro ERP projects | Free 5-SKU / 5-supplier check; Pro **€79–€199/mo** | Reg. (EU) 2015/2447 Art. 61–66 & Annexes 22-15 to 22-18, EU ROSA Rules of Origin, Revised PEM (Decision 1/2023), Reg. (EU) 2026/1183 |

### Audited & Killed (NO-GO — Do Not Revisit)

- **EU Regulations & Compliance Portals:**
  1. **Belgian NIS2 / CCB CyFun:** `CYFORA` (€0 starter plan), `ResiPlan`, `Unicis.Tech`, `Easy Cyber Protection`, free CCB/Asphalia workbooks.
  2. **EU CBAM Reporting:** `CbamTrack`, `CarbonAtlas` (€250/mo SME starter), `cbamguide.com`, `Prospeum`, `Formist`, `kolum.ai`.
  3. **EU EUDR Deforestation:** `EUDRReady` (€103–€129/mo), `Trusty`, `IntegrityNext Starter`, `Meridia Verify`, free `EUDR Tools`.
  4. **EU PPWR Annex VII/VIII DoC:** Entry DoC tools (€49–€300/mo), `PackIntelX`, `ppwrconformity.com` (€499+/yr).
  5. **EU Pay Transparency (2023/970/EU):** `ainm.ai` (€149/mo self-serve), `Justparity`, `Figures.hr`, `Claritava`, plus native `AFAS` Profit 9 modules.
  6. **EU Cyber Resilience Act (CRA):** `CRA-Portal.eu` (€125–€2,000 setup), `resiliencewp.com` (€0–€45/mo), `complair.eu` (€79–€149/mo), free `OSCRAT`.
  7. **EU RED EN 18031 IoT Cybersecurity:** `RedComply`, `Certivo`, `Easynorm` (€200–€1,000/mo).
  8. **EU DORA RoI xBRL-CSV:** `DoraPilot`, `Olive Octagon`, `Izzim` (€1k–€2k/yr), `doraxbrl.nl`, Atlassian apps.
  9. **EU MDR EUDAMED XML / UDI-DI:** `EUDAPrep` (€549 sprint / €39–€349/mo `eudamate.eu`), `EudaMed.com` (€490/yr Starter), `tracekey`, `OpenRegulatory`.
  10. **EU CLP / UFI / PCN Mixtures:** `Chemius` (Starter + €250/yr UFI/PCN add-on), `eQgest` (€125/mo), `EcoMundo` (€550/dossier), free ECHA IUCLID Cloud.
  11. **EU Battery Passport (Feb 2027):** `Batteriepasswerk` (€0–€49/mo pilot, €79–€450/mo plans), `PassPer`, `TaktPass`, `OpenDPP`.
  12. **Conflict Minerals CMRT / EMRT Rollups:** `CMRTHub` (free tier up to ~300 files, $900–$1,500/yr), `CDX`, `Certainty`.
  13. **EASA SORA 2.5 Drone ConOps:** `SORAMATE` (£52.99–£74.99/mo), `DroneDeck`, `Stratomaps`.
  14. **ADR 1000-Point Calculator:** Free `Special Cargo` & `Evofenedex` calculators, `ADR Tool`, `Boxlab`, `Cargoloader`, ERP native CMR support.
  15. **ESPD / UEA Tender XML:** Free Dutch `TenderNed` UEA tool & Belgian BOSA e-Procurement/`MyTelemarc`, plus `TenderWolf` (€0–€79/mo).
  16. **Intrastat OneGate / CBS XML:** Native `Exact`/`Odoo`/`AFAS`, plus `Supertax OneGate` (~€100+/yr Excel add-on).
  17. **EU 1169/2011 / Nutri-Score Labeling:** `EasyEtiket` (free starter tier), `Recipok`, `Eclarion`, `Apicbase`, `PS in foodservice`.
- **Benelux / Regional Deep Verticals & SaaS Marketplaces:**
  18. **Belgian Inhoudingsplicht (30bis) Bulk Checker:** `checkplicht.be` starts at €9/mo with API; `onFact` and `AFAS` include it natively.
  19. **Belgian VME Zelfbeheer:** `Syndic24` (€2/kavel), `VME Manager` (€6/kavel), `OpenVME` (€0–€13/kavel), `Syndic Yourself` (€8/kavel).
  20. **Dutch Wet DBA ZZP Dossier:** `PLAN ZZP` (€0.49/ZZP'er/mo), `Lance Free`, `Yoobi`, free Rijksoverheid Webmodule.
  21. **Belgian Peppol SML/SMP Monitor:** `Sorgera`, `Ademico`, `Peppol.Tools`, `PeppolStatus`, `webcode.be`.
  22. **Flemish Real Estate Sale-Dossier Checklist:** `RealSmart` (CIB/ORIS — OVAM/VIP/eID integrated) + `Whise` Expert (€59–€89/user/mo pand-checklists) + `Omnicasa`.
  23. **Belgian Construction Limosa / A1 / Checkin@Work Portal:** `Labourix`, `My Legal Docs`, `WorkAdministration`, `Vertuoza`/`Bouwflow`.
  24. **Belgian Mobiliteitsbudget (KMO):** `Payflip`, `Mbrella`, `Olympus Mobility`, `Skipr`.
  25. **Belgian ITAA Anti-Witwas (AML/KYC/UBO):** `AdminPulse` (€300/mo incl. 5 users/100 files + KBO/CAP), `FID-Manager`, `1stKYC`.
  26. **Belgian Vorderingsstaat & Prijsherziening `I-2021`:** `Buildwise RevTool` (sector tool), `Bouwsoft`, `Tumlix`, `Bouwflow`.
  27. **Benelux F-gassen / BRL 100 Logboek:** `R-flow` (€400/yr), `Climapulse`, `Climatools`, `Fikst`.
  28. **Belgian Rental Indexation & EPC:** `Smovin` (€4–€10/unit/mo + free calculators), `Rentio`.
  29. **Belgian BV Fiscal Optimization (VVPRbis / Liquidatiereserve / IPT):** `BeanCounter` (€20–€30/dossier/yr), `Silverfin`, `Kluwer`, `Dexxter`/`Accountable`.
  30. **Belgian Meerwaardebelasting 2026 (DEGIRO / IBKR):** `MeerwaardeTool.be`, `MeerwaardeMeester.be`, `Meerwaardebelastingberekenen.be`.
  31. **Belgian Opzegtermijn / Verbrekingsvergoeding:** Free official `opzegging.be` by Claeys & Engels.
  32. **Belgian Successieplanning / Erfbelasting:** `Abbove` (ex-PaxFamilia), `Argeüs` (€690/yr), free `LawBase` / `Wikifin`.
  33. **Dutch WBSO Time Tracking:** `TimeChimp` (€6–€12/user/mo), `TimeTick`, `Yoobi`, `WBSO.ai`, `Timi`.
  34. **Benelux Cross-Border Telework (34-day / 49% A1):** `Frontalio` (€4–€10/user/mo), `BDO Teleworking Tool`.
  35. **Bol.com -> Exact Online / Yuki OSS VAT Sync:** `Webwinkelfacturen.nl` (€80–€180/yr), `Staxxer` (free <=200 tx/mo, €69/mo above), `Combidesk`.
  36. **Belgian VZW Accounting & Griffie:** `Assist Online` (€240–€300/yr flat all-in), `Odoo`.
- **Previously Audited SaaS Ecosystem Kills (Baseline Filter):** `slack-connect-sla-guard` (Slack Marketplace), `linear-client-portal-lite` (Linear Integrations), `stripe-dispute-evidence-pack` (Stripe App Marketplace), Shopify Stocky PO replacements, Shopify EU EPR/GPSR apps, HubSpot Starter Stale Deal views, and Jira External Share apps.

---

## Benelux Inbound Ecosystem Gap Radar (2026-12-17)

Candidate **App-Store-Native Recurring Workflows** identified across Belgian SME accounting/PSA marketplaces (Exact Online App Store BE, Teamleader Focus Marketplace, Yuki, Odoo BE) — queued for Layer-1 direct marketplace-supply audit & scoring only if `BELSPOGuard` / `PloegGuard` / `OriginLedger` direct validation does not hit `>=3` pilots:

1. **Belcotax / Fiche 281.50 Prep Bridge (`Exact Online / Yuki / Octopus / Peppol -> Belcotax-on-web XML`):** Peppol B2B invoices capture structured vendor/line data, yet Belgian SMEs and ITAA firms still export ledgers to Excel or legacy tools to compile annual `281.50` fee/commission fiches and reconcile VAT-to-Belcotax splits.
2. **Teamleader Focus <-> Exact Online Live Credit, Dunning & Analytical Cost-Center Sync:** Belgian B2B agencies/installers using Teamleader front-office + Exact back-office lose credit-hold visibility, batch-payment credit-note reconciliation, and multi-dimensional cost-center alignment.
3. **Two-Speed Belgian AP Exception Router (`Peppol UBL + Non-Belgian PDF -> Master-Data Pre-Check`):** Domestic Belgian suppliers land on Peppol UBL while DE/NL/FR cross-border PDFs and VAT/item-code mismatches stall AP queues inside Yuki/Octopus/Odoo.

### Layer-1 Marketplace Audit Results (2026-12-22)

Following the 3-business-day outbound verdict (`0/48` confirmed pilots across `BELSPOGuard`, `PloegGuard`, and `OriginLedger` as of `2026-12-22 EOD`), direct app-store and statutory oracle audits were executed across `apps.exactonline.com/be`, `marketplace.teamleader.eu`, `apps.odoo.com`, `yuki.be`, `octopus.be`, and `financien.belgium.be`:

1. **Belcotax / Fiche 281.50 Prep Bridge — KILLED (`NO-GO`, Saturated/Native):** Exact Online BE (*Fiscal fiches 281.50 - Belcotax*), Yuki (*Overzicht fiches 281.50*), Octopus (*Lijsten > Fiches 281.50*), and Odoo BE (`l10n_be`) all natively generate Fiche `281.50` + `325.50` Belcotax XML out of the box (with the €250 statutory threshold).
2. **Teamleader Focus <-> Exact Online Credit & Dunning Sync — KILLED (`NO-GO`, Saturated/Native):** Teamleader's native Exact Online integration (€5/mo + Accounting Connector Booster) and Combidesk (€15–€18/mo) already sync outgoing invoices, credit notes (with PDF), and bidirectional bank payment statuses. Only dynamic per-project analytical `CostCenter`/`CostUnit` mapping + multi-entity routing is absent natively, which is narrow (Exact G/L default cost centers + Make/Combidesk cover standard cases) and requires a paid €15/mo Exact Online BE Developer Subscription.
3. **Two-Speed Belgian AP Exception Router (`Peppol UBL + Cross-Border PDF`) — KILLED (`NO-GO`, Saturated):** Heavily saturated at €3.99–€26/mo (`OkiOki Start` €3.99/mo, `ClearFacts/Kyte` €5.99/mo, `TriFact365` €10–€26/mo + €0.18/doc, plus `Basecone` and `Elvy`), while Exact Online, Yuki, Billit, Teamleader, and Odoo BE all act as native Peppol Access Points.
4. **Odoo Belgium (`l10n_be` CODA / SODA / Intervat / 30bis) — KILLED (`NO-GO`, Saturated):** Odoo already ships native `l10n_be_coda`, `l10n_be_soda`, `l10n_be_intervat`, and a native Peppol Access Point, plus third-party Odoo Apps Store modules for Art. 30bis (`Aerya IT Solutions`, `Vintro Pro`, `Dyonysos`).
5. **Sole Unserved Belgian App-Store Gap (`GATED — Needs Human Account/KBO Approval`):** **Exact Online BE Native Art. 30bis/30ter (`billRetainment` API) Payment-Batch Guard & SEPA Split** — `apps.exactonline.com/be` lacks a standalone 30bis app (only full construction ERPs like `Enfin`/`Robaws`/`Exact Online Bouw` exist, while `checkplicht.be` sits outside the Exact App Store). Belgian Social Security's `billRetainment` REST API (`retainmentObligations/search` + `paymentPreparations`) is free, **but** building/listing requires a paid **€15/mo Exact Online BE Developer Subscription** + Belgian KBO / `Chaman` OAuth onboarding (`billretainment30bis@rsz.fgov.be`).

---

## Atlassian Marketplace (Runs on Atlassian Forge) Stage 1 Audit (2026-12-23)

Following Stijn's `2026-12-23` Gate 1 pivot toward a native B2B app marketplace with built-in search & procurement (`$0` listing fee, `$0` Forge serverless compute/KVS hosting, `0%` Atlassian revenue share up to `$1M` lifetime for `Runs on Atlassian` zero-egress apps, built-in 30-day Cloud trials, and the **Jan 31, 2027 Atlassian Connect End of Support** deadline), all candidate categories were audited directly via the official Atlassian Marketplace v2 REST API (`marketplace.atlassian.com/rest/2/addons`, `/reviews`, `/pricing/cloud/live`) and `developer.atlassian.com` Forge scopes on `2026-12-23`.

### Top 3 Verified `GO` Survivors

| Rank | Slug & Product | Host / Surface | Score | Marketplace API Evidence (Installs, Ratings, Pricing) | Primary Forge & REST API Oracle |
| :---: | :--- | :--- | :---: | :--- | :--- |
| **1** | `jira-delegated-field-version-admin` (**DelegateOps**) | Jira Cloud (`manage:jira-configuration`, `manage:jira-project`, `storage:app`) | **85.25 GO** | Combined **2,600+ paying Cloud sites** fragmented across 4 apps (`Subcomponents` 1,590 @ 3.05★ `$0.70/u/mo`; `Octo` 525 @ `$1.45/u/mo`; `Customfield Editor` 456 @ 3.47★ `$0.76/u/mo` w/ 1★ locked-field complaints; `Version & Component Sync` 337 @ `$0.96/u/mo`; `Custom Field Ambassadors` 96 @ 0 reviews) | `/rest/api/3/field/{fieldId}/context/{contextId}/option`, `/rest/api/3/version`, `/rest/api/3/component`, `Runs on Atlassian` zero-egress manifest |
| **2** | `jira-link-scheme-governor` (**LinkGuard**) | Jira Cloud (`jira:workflowValidator` + issue panel + bulk JQL) | **85.0 GO** | **650+ active paid Cloud installs** stuck on low-rated **1.88–3.00★** incumbents: `Ultimate Links Manager` (184 installs, 3.00★, **TRENDING** at `$1.00/u/mo`), `Issue Links Viewer` (394 installs, 2.92★, `$0.27/u/mo`, 1★ Cloud UX reviews), `Simple Issue Links` (72 installs, 1.88★) | `/rest/api/3/issueLink`, `/rest/api/3/issueLinkType`, `/rest/api/3/search/jql`, Forge `jira:workflowValidator` (`issue.links`) + Custom UI config, Tarjan SCC/DFS cycle invariants |
| **3** | `rovo-ready-confluence-auditor` (**RovoReady**) | Confluence Cloud (`v2` pages/spaces/labels + `rovo:agent`/`action`) | **82.75 GO** | **780+ paying Cloud sites** in Year 1 of Rovo with only 2 real contenders: `Pulse: Content Quality, Health & Rovo Readiness` (**570 installs**, 0★ unreviewed, **TRENDING**, `$0.20/u/mo`) and K15t `Scroll Content Quality` (**190 installs**, 5.00★, `$0.50/u/mo`) + `Capable Quality` (20 installs) & `DocLamp` (1 install) | `/wiki/api/v2/pages`, `/wiki/api/v2/spaces`, `/wiki/api/v2/labels`, Confluence ADF JSON schema, granular v2 scopes + `rovo:agent`/`action`, zero-egress `Runs on Atlassian` |

### Audited & Killed (26 Categories — Do Not Revisit)

Direct Marketplace API install/review sampling proved that generic 2026 AI-written compliance/ops micro-Forge apps have near-zero traction (`CapRadar` `1` install, `QuotaLedger` `0`, `Successor` `0`, `AuditBinder` not indexed, `NIS2Shield` not indexed, `ProbePilot` `7`, `On-Call Pay` `18`), already-popular categories are saturated (`PII/Secret Scanners` 6 incumbents including Soteri & miniOrange, `Multilingual Confluence` 5 incumbents, `Cascading Select` 10 incumbents incl. Seibert `4.95★`/1,023 installs, `Markdown` 8 incumbents, `OOO/Approval Delegation` Resolution + AppRL + free tiers, `Permission Audits` 4 apps, `8D/CAPA` 3 apps, `IEC 62304/ISO 13485` 3 apps, `Whistleblowing/DSAR` 4 apps, `Asset Quality Manager` 1,267 installs, `Shift Handoffs` 4 apps, `Epic Roll-up` 6 apps incl. JXL `4.97★`/4,504 installs, `OpenAPI` 5 apps, `Bitbucket CODEOWNERS` DevSensei + native, `Group Delegation` 166 installs, `JPD` missing Forge UI parity), and Jira Automation rule-management REST endpoints explicitly block Forge and OAuth2 apps (`developer.atlassian.com`).



