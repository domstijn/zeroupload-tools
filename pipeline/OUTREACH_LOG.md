# Outreach & Distribution Log (`2026-11-28`)

## 1. IndexNow Search Submission
- **Date (UTC/CET):** `2026-11-28 08:53 CET`
- **Command:** `python3 scripts/ping_indexnow.py`
- **Result:** `HTTP 200` — **47 sitemap URLs submitted** to `https://api.indexnow.org/indexnow` (including `/products/e-invoice-xml-batch-converter/`, `/de/xrechnung-zugferd-konverter/`, `/embed/xrechnung-viewer/`, and `/tools/xrechnung-viewer-dsgvo-test-2026/`).

## 2. Live Posted GitHub Technical Replies (`?ref=src.gh-sniper`)
All 5 target issues verified `state == "open"`, `locked == false`, `domstijn_comments == 0` immediately prior to posting with transparent tool authorship disclosure:

1. **`Le-Space/belege#932`** — https://github.com/Le-Space/belege/issues/932#issuecomment-7236237805
   - *Topic:* Line-level `BT-151` DATEV `BU-Schlüssel` mapping (`AE -> BU 94/3123`, `K -> BU 91/92`, mixed `7%/19% -> BU 8+9`).
2. **`bitbetterde/paperless-ngx-erechnung#12`** — https://github.com/bitbetterde/paperless-ngx-erechnung/issues/12#issuecomment-7236238021
   - *Topic:* CII `schemeID="VA"` tax ID priority over `FC`, UBL multi-`<cac:TaxTotal>` currency matching, and offline `BR-CO-10/14/15` cross-check.
3. **`Stirling-Tools/Stirling-PDF#2025`** — https://github.com/Stirling-Tools/Stirling-PDF/issues/2025#issuecomment-7236238200
   - *Topic:* Dual UBL 2.1 (`Invoice`/`CreditNote`) + CII parsing & air-gapped `<iframe>` viewer (`/embed/xrechnung-viewer/`).
4. **`ZUGFeRD/quba-viewer#194`** — https://github.com/ZUGFeRD/quba-viewer/issues/194#issuecomment-7236238389
   - *Topic:* Air-gapped browser-local viewer fallback for Linux JCEF crash blocker (`/embed/xrechnung-viewer/`).
5. **`kschulzeEcommerce/14-B2B-Angebotserstellung#16`** — https://github.com/kschulzeEcommerce/14-B2B-Angebotserstellung/issues/16#issuecomment-7236238561
   - *Topic:* Full KoSIT validation vs. lightweight client-side EN 16931 math & `BU-Schlüssel` preview.

## 3. Chrome Web Store (`EInvoiceLocal — XRechnung & ZUGFeRD Local Viewer`)
- **Item ID:** `jfodmamckoobkcmlbffconkpdgppnkjh` (`Status: Submitted for review (2026-11-29)` — submitted by user via Developer Console)
- **Package Ready:** `projects/einvoice-local-chrome-viewer/dist/einvoice-local-chrome-viewer-v1.0.0.zip` (`15,615` bytes, v1.0.0, 118-char CWS-compliant description, zero permissions)
- **Store Assets Ready:** `projects/einvoice-local-chrome-viewer/icons/icon128.png` (`128x128`), `projects/einvoice-local-chrome-viewer/assets/screenshot-1280x800.png` (`1280x800`, 24-bit RGB non-alpha PNG)
- **Listing Summary:** `Winkelvermelding` (`Tools`, `Duits`, German description, Homepage & Support URLs, icon & screenshot), `Privacypraktijken` (single purpose, 0 data collection, all 3 policy certifications checked, Privacy Policy URL), and `Distributie` (`Kosteloos`, `Openbaar`, `Alle regio's`) saved and submitted (`final_step_58.png`).

## 4. Hacker News & LinkedIn (`b134a7df-8045-4aca-a0e9-8d132a07995a`)
- **Hacker News (`news.ycombinator.com/submit`):** Account was logged in; submission attempted with 79-char title (`Show HN: DevTools privacy audit of 9 German XRechnung viewers (0-upload widget)`) + benchmark URL -> HN returned `/showlim` (*"temporarily restricting Show HNs... for users not yet established on HN"*). No item URL created.
- **LinkedIn (`www.linkedin.com/feed/`):** Redirected to login (`AUTH_REQUIRED`) — ready to resume once user signs into LinkedIn in the browser pane.

## 5. DACH Editorial Contacts (`e5f05290-3672-44ae-91c6-4ac9216d7268`)
- Verified live `/impressum` & `/kontakt` emails, editorial leads, and personalized German `<iframe>` widget pitches for top 10 DACH portals (incl. `VGSD`, `Steuerberaten.de`, `Steuerberater-Websites.de`, `Steuertipps.de`, `freelancermap`, `freelance.de`, `Gründerplattform`, `BuchhaltungsButler`, `Deubner Steuern`, `Tax-Tech.de`) -> saved in [DACH_OUTREACH_READY.md](file:///Users/stijndom/Documents/antigravity/joyful-newton/projects/e-invoice-xml-batch-converter/launch/DACH_OUTREACH_READY.md).

## 6. Brand & Repo Migration -> `ZeroUpload Tools` (`2026-11-29`)
- **Primary Repo & Storefront:** Renamed `domstijn/friction-killer-suite` -> `domstijn/zeroupload-tools` (`018896f` live at `https://domstijn.github.io/zeroupload-tools/`, verified `HTTP 200`, `47` sitemap URLs).
- **Zero-Breakage Redirect Stub:** Created public stub repo `domstijn/friction-killer-suite` (`a032413` on GitHub Pages) serving path- and query-preserving redirects (`index.html` + `404.html` -> `https://domstijn.github.io/zeroupload-tools/...`).
- **IndexNow Re-Submission:** `python3 scripts/ping_indexnow.py` -> **`HTTP 202` (`47` URLs)**.
- **DACH Outreach Links Updated:** Updated all 8 pre-filled `mailto:` links in [DACH_OUTREACH_READY.md](file:///Users/stijndom/Documents/antigravity/joyful-newton/projects/e-invoice-xml-batch-converter/launch/DACH_OUTREACH_READY.md) to `zeroupload-tools` URLs, plain `Iframe`, and single signature.

