# Swing con insieme di canali Donchian · risultati · 21/12/2026

PREREG e codice 6f93ebaa, fase 2 eseguita una volta sullo stesso commit. **Verdetto: RESPINTA.** Revisione indipendente non ancora fatta.

La regola è di Zarattini, Pagani e Barbon (2025). Sui nostri dati si riproduce fino al 19/03/2025: CAGR 29,2% (articolo 30%), Sharpe 1,63 (1,58), calo
19,1% (19%), alfa 13,7% (14%), senza costi.

| Test (Holm m = 3) | Alfa annuo | Errore standard | p | Holm |
|---|---|---|---|---|
| A · BTC+ETH dopo la pubblicazione (21 mesi) | +0,2% | 4,3 | 0,48 | 1 |
| B · 108 alt dopo la pubblicazione | +0,3% | 2,3 | 0,45 | 1 |
| C · oltre W3.2 e compra-e-tieni, dal 2021 | −5,2% | 2,4 | 0,98 | 1 |

| Dopo la pubblicazione, BTC+ETH | 10.000 $ → | Calo massimo |
|---|---|---|
| Donchian | 9.769 | −16,0% |
| Tenere | 6.531 | −68,3% |
| W3.2 (scelta conoscendo questi dati: non è fuori campione) | 14.652 | −19,6% |

- Protegge nel ribasso perché sta quasi sempre fuori (esposizione media su BTC 22%), ma non guadagna: dal 2021 +5,3% l'anno.
- Senza i 3 mesi migliori dal 2021 finisce in perdita (9.630 $). Nessuno dei sei vicini ha alfa positivo oltre W3.2.
- Mescolata 50/50 con W3.2 dal 2021: 31.798 $ contro 69.756 $, calo −15,0% contro −19,6%. CAGR/calo peggiore (1,43 contro 1,97).
- Deviazioni: nessuna. A ha poca potenza (errore 4,3 punti): esclude un alfa del 14% come quello pubblicato, non uno piccolo.
