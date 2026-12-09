# margini_w32 · margini di miglioramento di W3.2 dalle idee della revisione esterna (09/12/2026)

**Verdetto: nessuna modifica a W3.2.** 8 varianti preregistrate (PREREG 990ea42): 5 respinte, 3 inerti su BTC; l'eccesso
short fuori campione ha un solo evento chiuso e resta ipotesi. Dettagli, criteri e deviazioni in `RISULTATI.md`.

| (BTC dal 01/01/2018, 10.000 $, costi inclusi) | Capitale | DD | MAR | Trade cambiati | Verdetto |
|---|---|---|---|---|---|
| W3.2 | 284.575 $ | −37,3% | 1,22 | – | in uso |
| Buy & hold | 34.510 $ | −81,2% | 0,18 | – | – |
| H1 banda ±0,2 sul flusso | 171.829 $ | −37,3% | 1,01 | 5 | respinta |
| H2a soglie di distribuzione dimezzate | 299.557 $ | −33,5% | 1,38 | 6 | respinta (ETH DD −40,4%, 2024+ peggiora, vicini incoerenti) |
| H2b distribuzione su funding_z ±2 | 254.402 $ | −45,4% | 0,96 | 7 | respinta |
| H3a trailing con ATRw della miglior chiusura | 260.193 $ | −37,3% | 1,18 | 3 | respinta |
| H3b trailing con ATRw dell'ingresso | 254.488 $ | −32,2% | 1,36 | 7 | respinta (solo a ritardo 0, solo il long del 2019) |
| H4a salta l'ingresso oltre 0,5 ATRw (8 h) | = W3.2 a 8 h | | | 0 | inerte |
| H4b stop iniziale dal prezzo eseguito (8 h) | = W3.2 a 8 h | | | 0 | inerte |
| H5 rischio dimezzato dopo 2 stop | = W3.2 | | | 0 | inerte |
| H6 eccesso short su Bitstamp ≤ 2017 | 1 evento chiuso (+0,04 log) | | | – | campione insufficiente |

Dal 01/01/2021 (BTC): W3.2 99.396 $, DD −21,1%, 14 trade, WR 93%, MAR 2,24; buy & hold 16.365 $; nessuna variante la supera
in modo utile (H2a 100.498 $ con MAR 2,20; le altre sotto).

File: `PREREG.md` (ipotesi e criteri), `motore.py` (estensione del motore di w33_verifica, modifiche spente per default),
`identita.py` / `identita.txt` (identità con `radar.weekly.simulate`), `esegui.py`, `dati.py` e `dati/` (Bitstamp 2011–2017),
`risultati.txt` e CSV, `RISULTATI.md` (tabelle, deviazioni, lezione 142 proposta).
Riesecuzione: `python3 research/margini_w32/esegui.py` (circa 7 minuti).
