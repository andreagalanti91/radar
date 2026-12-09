# W3.3 (proposta della revisione esterna) · verifica indipendente · 09/12/2026

**Conclusione:** la W3.3 non si adotta in blocco.
- I numeri principali della revisione si riproducono al centesimo.
- Il TP long del 50% a +2,5R non regge: peggiora ETH e il suo vantaggio su BTC viene da un solo trade (2019).
- L'ETH al 12,5% con tetto congiunto è un taglio di rischio peggiore di un taglio uguale sui due asset; il tetto non lega mai.
- Passa al minimo solo l'eccesso short (6 eventi, tutti positivi, 4 episodi indipendenti di cui 1 aperto): è una candidata da
  presentare all'utente e da seguire, non una regola provata.
- W3.2 resta invariata.

| BTC dal 01/01/2018, 10.000 $ | Capitale | DD | MAR | Dichiarato dalla revisione |
|---|---|---|---|---|
| W3.2 | 284.575 $ | −37,3% | 1,22 | 284.654 · −37,3 · 1,22 |
| + TP long 2,5R | 312.771 $ | −30,4% | 1,55 | 312.858 · −30,4 · 1,55 |
| + eccesso short | 331.939 $ | −37,3% | 1,29 | 331.985 · −37,3 · 1,29 |
| W3.3 (entrambi) | 364.828 $ | −30,4% | 1,63 | 364.878 · −30,4 · 1,63 |
| Buy & hold | 34.510 $ | −81,2% | 0,18 | – |

Dal 01/01/2021: BTC W3.2 99.396 $ (DD −21,1%, 14 trade, WR 93%), W3.3 regole 128.577 $ (−21,1%); buy & hold 16.365 $.
Portafoglio BTC+ETH (10k + 10k): W3.2 142.100 $ (−20,2%), W3.3 completa 152.658 $ (−19,1%), regole W3.3 senza ETH 12,5% 172.803 $.

Dettagli, criteri, deviazioni e lezione proposta: `RISULTATI.md`. Preregistrazione: `PREREG.md` (commit 6a775ca).
Codice: `motore.py` (identico al centesimo a `radar.weekly.simulate` a modifiche spente), `esegui.py`, `extra.py` (diagnostica
non preregistrata), `dati.py`.
