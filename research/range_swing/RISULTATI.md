# Range swing BTC: risultati (24/12/2026)
**In breve.** Sì, qualcosa guadagna: la riconquista del mid del range settimanale, con obiettivo l'estremo opposto. Le due versioni migliori sono in utile 9 anni su 9.
Sono state trovate guardando tutto il 2018–2026: da provare sulla carta, non promosse. 10.000 $, rischio 2% per operazione, costi compresi.

| | 4h (V4) | 1h (V5) |
|---|---|---|
| Operazioni | 180 | 235 |
| Vinte | 66,7% | 50,6% |
| Conto finale | 25.111 $ (10,8% annuo) | 54.237 $ (20,7% annuo) |
| Calo massimo (dentro le operazioni) | 10,4% | 13,6% |
| 2018–22 / 2023–26 da 10.000 $ | 15.951 / 16.359 | 27.177 / 19.957 |
| ETH e altre 10 monete in utile | 8 su 11 | 8 su 11 |
| Statistica t sulle 11 monete (per settimana) | 1,86 | 2,17 |
| Correlazione mensile con W3.2 BTC | 0,00 | 0,04 |

- **Prova preregistrata**: 146.880 combinazioni, 7 finaliste scelte sul 2018–22, 0/7 promosse sul 2023–26. Finalista 1 (1h, stop doppio): 90 operazioni, 68,9% vinte, +49%, calo 10,4%,
  p Holm 0,014, ETH in perdita (9.148 $). Le altre 6 in perdita nel 2023–26, pur restando in utile sull'intero periodo.
- **Aggiunta 1** sulla finalista 1: superati a, d, f; non superati b (63% delle vicine nel 2023–26) e c (1 inizio settimana su 6); altre monete 6 su 10 (soglia 7).
- **Caso**: giorni rimescolati, 20 serie. Ricerca 2018–22: miglior voto vero 0,83 contro mediana del caso circa 1,08 (p 0,90). A posteriori 2018–26: rendimento/calo 1,11, superato o eguagliato in 4 serie su 20.
- **Scelta anno per anno**: 2020–26 da 10.000 a 12.506 $, 52% vinte, calo 25,9%; nel 2025–26 sceglie la V4 (+6,2%, +16,0%).
- **Censimento**: 23.012 combinazioni su 75.306 con almeno 60 operazioni sono in utile (31%); 9.987 (13%) in entrambi i periodi; 743 con vinte ≥55% e calo ≤15%.
- **Che cosa conta**: il lato del VWAP mensile migliora i segnali in entrambi i periodi (+1,02% contro −0,75%; +0,48% contro −0,74%). Volume e POC davanti al prezzo no, non con costanza.
  Il range settimanale batte quello a 20–100 candele e l'ultimo swing; il rientro nel range e il ritorno sul VWAP da soli perdono quasi sempre dopo il 2023.
- **Limiti**: il vantaggio dipende dalla settimana che parte di lunedì; V5 non ha una riscrittura indipendente; prezzi spot, funding stimato prima del 2020.
Codice: rs.c, rs.py, run.py, controlli.py, altre.py, c2.py, c3.py, tf.py, confronto.py, excel.py. Prove: test_rs.py.

## Prova sulla carta (24/12/2026)
- Regole e verdetto: PREREG_CARTA.md. Codice: radar/range_carta.py, riscritto da zero: tutti i segnali ammessi coincidono con il motore (BTC 229 a 4h e 322 a 1h; SOL 138 e 218),
  quindi anche la versione 1h ha ora una seconda verifica.
- Giri orari simulati (giri.py, ingresso alla prima candela dopo il giro), da 10.000 $: 4h 2022–metà 2024 13.964 (motore 13.545), metà 2024–2026 12.504 (12.170);
  1h 2025 11.441 (12.056), 2026 10.374 (10.546). Il ritardo non toglie il vantaggio alla 4h e costa qualche punto alla 1h.
