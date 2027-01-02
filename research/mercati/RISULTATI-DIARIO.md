# Diario dei range: risultati della storia (02/01/2027)
Studio eseguito una volta sola dopo il commit babb41b3 (`PREREG-DIARIO.md`, `diario_storia.py`): 251 crypto, elenco delle 45 più scambiate di ogni settimana, 01/2024 → 12/2026, 7.108 uscite contate.

| Prova (media per giorno, netta di 0,2%) | 2024 | 2025 | 2026 | Tutto | p | Holm | Verdetto |
|---|---|---|---|---|---|---|---|
| Uscita: prosegue dopo 1 giorno | −0,23% | −0,45% | −0,38% | −0,35% | 1,00 | 1 | non aiuta |
| Uscita: prosegue dopo 7 giorni | −1,38% | −1,01% | +0,21% | −0,73% | 0,97 | 1 | non aiuta |
| Rientro: verso il bordo opposto | +0,16% | +0,05% | −0,51% | −0,10% | 0,79 | 1 | non aiuta |

| Frequenze | Tutte | Uscite sopra | Uscite sotto |
|---|---|---|---|
| Prosegue dopo 1 giorno | 48 su 100 | 47 | 49 |
| Prosegue dopo 7 giorni | 49 su 100 | 41 | 55 |
| Rientra entro 7 giorni | 90 su 100 | 92 | 89 |
| Dal rientro, bordo opposto prima dello stop | 21 su 100 | 24 | 18 |

Operazione di prova solo su BTC, conto da 60.000 $ a inizio di ogni anno, leva 1x:

| Anno | Operazioni | In utile | Conto finale | Calo massimo (a operazione chiusa) |
|---|---|---|---|---|
| 2024 | 47 | 30% | 64.486 $ | −20,0% |
| 2025 | 46 | 22% | 49.969 $ | −23,6% |
| 2026 | 45 | 22% | 48.213 $ | −20,6% |

## Lezione 204
Uscire da un range o rientrarci non dice dove andrà il prezzo, nemmeno con i bordi fissati prima e con 7.108 casi. Il rientro è quasi certo (90 su 100) ma non porta al bordo opposto (21 su 100): conferma le Lezioni 159 e 163.
I due versi separati (sopra e sotto) non erano fra le ipotesi: si riportano, non si usano.

## Dal vivo
`data/mercati_diario.json`, dall'avvio sul sito. Dopo lo studio è cambiata in `radar/diario_range.py` una sola riga di archivio (gli eventi che non si contano si tolgono dopo 40 giorni): le regole sono quelle preregistrate.
