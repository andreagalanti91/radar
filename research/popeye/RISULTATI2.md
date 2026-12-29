# Strategia Popeye, secondo giro · RISULTATI (29/12/2026)
**Verdetto: tutte e nove le varianti respinte.** Criteri e impronte in `PREREG2.md` (commit ceb2936, prima del lancio). Regole e codice derivano da post per abbonati e non sono qui.

R medio netto per operazione, BTC + ETH:

| Variante | 2018–2024 | n | p placebo | 2025–11/2026 | n | lordo 2018–24 / 2025–26 |
|---|---|---|---|---|---|---|
| N1 apertura di New York, base | −0,21 | 2.031 | 0,002 | −0,51 | 641 | +0,13 / −0,14 |
| N2 | −0,23 | 364 | 0,36 | −0,53 | 142 | +0,03 / −0,26 |
| N3 | −0,23 | 999 | 0,06 | −0,40 | 299 | +0,11 / −0,04 |
| N4 | −0,21 | 153 | 0,41 | −0,40 | 48 | +0,06 / −0,16 |
| N5 | −0,35 | 153 | 0,88 | −0,40 | 48 | −0,08 / −0,16 |
| R1 range versione 2 | −0,05 | 634 | 0,33 | −0,13 | 188 | +0,04 / −0,01 |
| R2 | −0,07 | 681 | 0,23 | −0,08 | 204 | +0,05 / +0,10 |
| R3 | −0,10 | 290 | 0,56 | +0,03 | 108 | +0,02 / +0,20 |
| R4 | −0,03 | 265 | 0,14 | +0,04 | 82 | +0,11 / +0,26 |

## Che cosa dice
- **Apertura di New York:** nel 2018–2024 N1 fa meglio del caso (Holm 0,018) ma il vantaggio lordo, +0,13R, è meno della metà dei costi (circa 0,34R: stop mediano 0,47%). Con costi bassi resta negativa (−0,06R). Nel 2025–26 perde anche al lordo.
- **Range versione 2:** meno peggio di V1 e V2, mai positiva in sviluppo. R3 e R4 sono appena sopra zero solo nella prova, che per i range non è vergine.
- **Vicini:** 6 per N e 4 per R, nessuno positivo in sviluppo. R3 e R4 arrivano a +0,17/+0,18R in prova con altri parametri, sempre con sviluppo negativo.
- **V5 resta sulla carta**, senza sostituzioni.

## La selezione conta più della regola
Nei giorni in cui Popeye ha pubblicato un'operazione all'apertura (8 con segnale, 19/11–21/12/2026) la stessa regola N1 fa +4,0R netti; su tutti i giorni dal 2018 perde. Due spiegazioni, non distinguibili con questi dati: sceglie bene i giorni, oppure si vedono soprattutto i giorni andati bene.
Fra le sue 25 operazioni chiuse note: 8 pubblicate prima dell'esito, +0,10R in tutto; 17 pubblicate a risultato già visibile, +23,35R (14 sono il diario di settembre). Per HYPE long il risultato è calcolato dal target dichiarato (+2,9R, senza contare il parziale).
Le operazioni senza risultato dichiarato in R non sono contate, e almeno due sono andate male. Può averle annunciate prima altrove.

## Controlli
- N1 su BTC ricalcolata con codice separato: 200 giorni estratti a caso, 200 uguali. Range ricalcolati togliendo i dati futuri: 29 istanti su 29 uguali.
- Revisione indipendente da parte di un altro agente: non fatta.

## Limiti
- Traduzione meccanica: i range disegnati a mano da lui coincidono solo 1 volta su 8. Prezzi spot Binance, lui opera sui perpetui Bybit.
- Per N la prova comprende gli ultimi 8 giorni di borsa di novembre 2026, visti durante la taratura (solo segnali, nessun rendimento).
