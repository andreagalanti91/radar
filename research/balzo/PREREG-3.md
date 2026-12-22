# Ciclo 4 · «Compra il crollo» · fissato il 22/12/2026, 22:49 UTC
**Da dove viene:** non da un'idea fatta prima, ma dai risultati di `regole.txt`: dopo un'accensione al ribasso il prezzo sale in media dell'1,0% in 24 ore, nello sviluppo e nella prova, e lo short perde. **Quindi le 12 monete dal 2021 non bastano a dichiararla valida.** Servono dati mai guardati. Studi vicini già bocciati, ma su candele giornaliere: lezioni 68, 69, 72, 92, 116.

## Regola
Segnale: accensione al ribasso di PREREG.md (15 minuti: z ≤ −6, volume ≥ 5 volte, acquisti a mercato ≤ 45%; una per moneta in 24 ore). Entrata long un minuto dopo. s = ampiezza della discesa dei 15 minuti (fra 0,5% e 10%).
**Scelta delle uscite solo sullo sviluppo** (12 monete, 2021 → 06/2024), 27 varianti: stop 1, 2, 3 × s (massimo 10%); obiettivo 1 × s, 2 × s, nessuno (15%); durata 4, 24, 72 ore. Si prende la variante con il t delle settimane più alto; poi non si tocca più.

## Prove, con la variante congelata
1. **Prova A (già vista nella descrizione, vale poco):** 12 monete, 07/2024 → 21/12/2026.
2. **Prova B (mai vista):** 20 perp nuovi, 2021 → 21/12/2026: TRX DOT BCH ATOM UNI FIL NEAR AAVE ETC XLM XTZ ALGO XMR SAND MANA RUNE AXS CRV SNX COMP. Costo 0,12% per lato.
3. **Prova C (mai vista):** spot Binance 2018 → 2020 di BTC ETH BNB LTC XRP ADA TRX LINK (dalla quotazione). Stessi costi.
Costi e funding come PREREG.md. p per settimane (i crolli arrivano insieme su tutte le monete: le settimane, non le operazioni, sono il campione).

## Passa se
In B **e** in C: media > 0 con p < 0,05 (Holm su 2), PF ≥ 1,2, positiva a costi doppi e con 5 minuti di ritardo. In più, per l'uso vero (l'utente non vuole molta operatività sulle altcoin): su **BTC, ETH, SOL, ZEC** media > 0 in sviluppo e in prova A, calo massimo ≤ 10% a rischio 1%, al più 50 operazioni l'anno.
Se passa va sulla carta, non nel conto. Se fallisce si chiude.
