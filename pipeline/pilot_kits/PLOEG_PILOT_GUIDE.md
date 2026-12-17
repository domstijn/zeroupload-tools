# Zero-PII Pilot Data Guide (`PloegGuard` — Art. 275/5 WIB 92)

## Nederlands (Vlaams) — Geanonimiseerde 1-maand proefcheck

Voor een geanonimiseerde controle van 1 maand (zowel **§ 5 werken in onroerende staat** als **§ 1 / § 1/1 ploegenarbeid incl. bis-variant**) is er **geen enkel persoonsgegeven** nodig:
- **GEEN** namen of adressen van werknemers
- **GEEN** rijksregisternummers (RRN / BIS)
- **GEEN** echte klantennamen of exacte werfadressen (`WERF-A`, `WERF-B` volstaat)

Vul 1 geanonimiseerde maand in [`ploegguard_275_5_pilot_template.csv`](ploegguard_275_5_pilot_template.csv) in en vermeld kort:
1. **Maand / Jaar** (bv. `2026-11`) en stelsel (`werken in onroerende staat § 5`, `klassieke ploegenarbeid § 1/bis`, of beide)
2. **Totaal geclaimde vrijstelling (codes 17 / 24 / 29 / bis)** op aangifte `274.10` voor die maand

**Resultaat binnen 24 uur:**
- 1-op-1 check van de **1/3de-norm** per werknemer (`WRK-01`, `WRK-02`...) en uurloon-/ploegpremiegrens
- Voor § 1/1: volledige dag-per-dag **omvangvergelijking en bis-correctiefactor** (Circulaire 2025/C/50)
- Lijst van eventuele dossiergaten (ontbrekende nominatieve koppeling, uren onder 1/3de-norm) vóór fiscale controle

---

## English — Zero-PII 1-Month Shadow Check (`Art. 275/5`)

Zero employee PII is required:
- Use synthetic worker IDs (`WRK-01`, `WRK-02`) and anonymized site/line codes (`WERF-A`, `LIJN-1`).
- Specify period (`YYYY-MM`), regime (`§ 5 on-site immovable works` vs `§ 1/§ 1/1 shift work + bis pro-rata`), and total `274.10` exemption claimed.
