# Zero-PII & Zero-Secret Pilot Data Guide (`OriginLedger` — EU Preferential Origin & LLV/LTSD)

## Nederlands (Vlaams) — Geanonimiseerde LLV- & stuklijstcheck

Om zonder vertrouwelijkheidsdrempel te testen hoe snel ontbrekende, vervallen of vormelijk foutieve langlopende leveranciersverklaringen (LLV's) opvallen richting 2027, is er **geen enkele commerciële of persoonsdata** nodig:
- **GEEN** echte namen of btw-nummers van leveranciers (`SUP-01`, `SUP-02`...)
- **GEEN** echte artikelomschrijvingen of geheime tekeningen (`CMP-101`, plus 6-cijferige HS-code)
- **GEEN** echte inkoop- of verkoopprijzen (geschaalde indexwaarden of enkel `bom_component_cost_eur` vs `finished_exw_price_eur` in verhouding volstaan)

Vul 1 geanonimiseerde export-BOM of LLV-lijst in [`originledger_llv_pilot_template.csv`](originledger_llv_pilot_template.csv) in.

**Resultaat binnen 24 uur:**
- Overzicht van **vervallen of ontbrekende LLV's**, ontbrekende handtekeningen/datums, en ongeldige geldigheidsvensters (art. 62 UVo DWU, max. 2 jaar)
- Vlaggen per bestemmingsland (VK, Zwitserland, Noorwegen, gesplitste PEM-matrix)
- Indicatief niet-preferentieel kostenaandeel op stuklijstniveau (`Ex-Works`-drempelcheck)

---

## English — Zero-Confidentiality Supplier Declaration & BOM Check

No real supplier names, SKU descriptions, or sensitive margins are required (`SUP-01`, `CMP-101`, indexed cost ratios). Returns a 24h validation report on expired/missing LTSDs, Art. 62 UCC IA date errors, formal signature gaps, and destination-country rule alerts.
