# Ciclo 4 · «Compra il crollo» · fissato il 22/12/2026, 22:47 UTC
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

**Esito (22:50 UTC): bocciata.** B −0,022 R (p 0,64), C −0,006 R (p 0,53). Chiusa.

# Ciclo 5 · «Volume insolito a prezzo fermo, si entra dalla parte che rompe» · fissato il 22/12/2026, 22:52 UTC
Il ciclo 3 dice che dopo un volume insolito a prezzo fermo (15 minuti: V ≥ 8, |movimento| < 1 in unità del ciclo 2) un balzo arriva 3–4 volte più spesso, senza dire da che parte. Regola: al segnale P, due ordini stop a P ± k·σ (σ giornaliera), validi 4 ore; il primo che scatta annulla l'altro; stop alla perdita a P (o sull'altro lato), obiettivo 2 o 4 volte il rischio (massimo 15%), durata 24 ore. Se nello stesso minuto scattano entrambi: perdita. Costo per lato + 0,02% di scivolamento all'ingresso.
BTC, ETH, SOL, ZEC. **8 varianti** (k 0,25 o 0,5; stop a P o sull'altro lato; obiettivo 2 o 4), scelta sullo sviluppo per t delle settimane, poi congelata. **Passa se** in prova: media > 0 con p < 0,05; PF ≥ 1,2; > 0 a costi doppi; positiva su almeno 3 monete su 4; meglio della stessa regola in minuti a caso di pari volatilità (p < 0,05); calo ≤ 10% a rischio 1%.
