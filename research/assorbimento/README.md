# Assorbimento come setup di breve termine (Grains, 11/12/2026) · BTC ed ETH

**Verdetto: respinto.** Le 6 varianti preregistrate perdono in sviluppo e in prova; nessuna modifica al tool.

| Dal 01/01/2021, 10.000 $, rischio 1% per trade | Capitale finale | Rendimento | DD | Trade | WR |
|---|---|---|---|---|---|
| V1 assorbimento + rottura del massimo (regola dell'autore) | 8.035 $ | −19,6% | −19,8% | 120 | 39% |
| V2 assorbimento, ingresso subito | 6.103 $ | −39,0% | −39,0% | 283 | 36% |
| V3 assorbimento + conferma spot | 8.693 $ | −13,1% | −13,5% | 95 | 41% |
| V4 speculare short | 9.328 $ | −6,7% | −11,7% | 72 | 42% |
| Buy & hold BTC / ETH | 20.311 $ / 22.814 $ | +103% / +128% | −76,7% / −79,4% | | |
| W3.2 in uso (RESEARCH.md) | 78.474 $ | +685% | −21,1% | | 92% |

- Regole, soglie e criteri: `PREREG.md` (commit 32be36c, prima dell'esecuzione). Risultati completi: `RISULTATI.md`.
- Codice: `ab_data.py` (dati), `ab_engine.py` (motore), `ab_run.py` (lanci), test con `python3 -I test_ab_engine.py` e
  `python3 -I test_ab_data.py`.
- Limite: «assorbimento» stimato da delta taker e prezzo a 1 minuto del solo Binance, senza book.
