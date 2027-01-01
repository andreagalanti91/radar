# La formula dei livelli Dwell (01/01/2027, scritto prima dei risultati). Solo BTC

Richiesta dell'utente: «cerca modo per determinare dwell level», «cerca formula e poi creami su infraday tool apposito».

**Già visto (non decide nulla):** le linee dell'autore del metodo (grafico Bybit, 5 minuti e 4 ore) non coincidono al decimo con aperture, massimi, minimi o chiusure di nessun timeframe più che per caso:
sono messe a mano. Le due di dicembre 2023 (44.274,8 e 40.699,9) stanno sui bordi del consolidamento. Regola a parole: «dove il mercato è stato più a lungo, con ombre e consolidamento».

## Passo 1, quale formula ritrova le linee
Bersagli (8, doppioni uniti): 40.700 · 44.270 · 46.362 · 47.850 · 49.568 · 50.637 · 51.674 · 52.411. Dati fino al 14/12/2026 00:00 UTC, mai dopo.
Formule: 7 punteggi × 3 timeframe (1h, 4h, 1D) × 4 storie (90 giorni, 1 anno, 3 anni, tutto dal 2020) = 84.
1 `tempo` candele che coprono il prezzo · 2 `estremi` massimi e minimi vicini (σ 0,15%) · 3 `chiusure` · 4 `pivot` estremi di 3 candele per lato · 5 `ombre` candele in cui il prezzo è nell'ombra, non nel corpo ·
6 `ombre×tempo` radice del prodotto · 7 `bordi` salto del tempo fra ±0,5%.
Uguale per tutte: fasce dello 0,05%, rapporto con la media locale (±3%), i 16 picchi più alti fra 39.000 e 54.000 con distanza minima 1,2%. Trovata = entro 0,25%.
Confronto: 2.000 gruppi di 8 linee a caso (distanza minima 1,5%), sempre tenendo la migliore delle 84. **La formula è ritrovata** se la migliore batte almeno il 95% dei gruppi a caso.

## Passo 2, i livelli servono? (la formula migliore del passo 1, qualunque sia l'esito, e quella di oggi a 10 giorni)
Livelli ricalcolati ogni giorno con le sole candele chiuse, 2018-26, dati Binance al minuto.
- Tocchi: +1% prima di −0,5% entro 24 ore contro 40 serie con gli stessi livelli spostati a caso (±0,5-3%).
- Regole Infraday e Rottura identiche a quelle online, con i nuovi livelli: conto da 60.000 $, per anno, 2026 a parte.
**Si usa per i segnali** solo se batte i livelli di oggi dal 2018 e nel 2026 e almeno il 95% delle serie a caso. Se no lo strumento è una **mappa**, dichiarata come tale, e i segnali restano quelli di oggi.

## Aggiunta (dopo i passi 1 e 2, prima dei suoi risultati: esplorativa)
`stabile.py`: le linee vengono dall'ultima volta che BTC è stato a quei prezzi (dicembre 2023 - marzo 2024); i giorni della visita in corso spostano i livelli. Versione «memoria»: stessa formula, giornaliere
Binance, ultimi 1.500 giorni **tranne gli ultimi 90**. Una sola prova, stessi criteri del passo 2. Se non passa, i livelli «memoria» vanno nello strumento come mappa.
