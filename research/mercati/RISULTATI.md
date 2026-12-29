# Mercati: risultati (29/12/2026)
Studio eseguito una volta sola dopo il commit 167a4ad (`PREREG.md`): 343 crypto, 1.821 giorni, voti dal 01/01/2023 al 29/12/2026.

## Le misure dicono dove andrà il prezzo?
Guadagno = errore di Brier della frequenza media meno errore della misura, per 10.000. Positivo = la misura aiuta.

| Misura | 1 giorno | Holm | 7 giorni | Holm | Verdetto |
|---|---|---|---|---|---|
| Tendenza di fondo | −0,01 | 1,00 | −3,48 | 1,00 | Non aiuta |
| Fase | −0,13 | 1,00 | −7,86 | 1,00 | Non aiuta |
| Posizione nel range | −0,25 | 1,00 | −2,18 | 1,00 | Non aiuta |
| Ritracciamento | −0,91 | 1,00 | −7,16 | 1,00 | Non aiuta |
| Forza contro BTC | **+1,08** | **0,001** | +0,33 | 1,00 | Aiuta solo a 1 giorno |

La forza contro BTC aiuta in entrambi i periodi (+1,46 nel 2023–24, +0,71 nel 2025–26) ma l'effetto è minuscolo: a un giorno salgono 46,9 monete su 100 nel gruppo di mezzo, 45,1 fra le più forti e 45,3 fra le più
deboli. Meno di due casi su cento: non basta a coprire le commissioni e non è un segnale.

## La fascia probabile regge?
| Orizzonte | Dentro la fascia dell'80% | 2023 | 2024 | 2025 | 2026 | Verdetto |
|---|---|---|---|---|---|---|
| 7 giorni | 78,9% | 79,0 | 74,2 | 81,7 | 80,9 | Regge |
| 30 giorni | 75,7% | 74,9 | 75,2 | 78,9 | 73,7 | Regge, vicino al limite del 75% |

## Limiti
- Contano solo le coppie che la fonte conserva ancora: qualche moneta sparita può mancare.
- Nelle prime due settimane dopo il primo ingresso nell'elenco il ritracciamento mancava nello studio (storia oraria corta): dal vivo c'è. Per il resto dal vivo e studio danno le stesse classi (controllo del 29/12/2026).
- Le 45 crypto si muovono insieme: i giorni indipendenti sono molti meno dei casi. Per questo il voto è medio al giorno e i ricampionamenti sono a blocchi.
- Azioni, indici e oro in versione token hanno circa 200 giorni di storia (l'oro di più): fascia e frequenze non sono state verificate, quindi la pagina non le mostra.

## Rifare i numeri
`g.py`, `uni.py`, `ore.py` (dati), `prova.py` (studio, circa 80 secondi), `seme.py` (stato iniziale dal vivo).
