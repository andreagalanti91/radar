# Palestra · risultati (22/12/2026)
Richiesta: strategie nuove con obiettivo 5–15% e stop ≤10% a operazione, calo del conto ≤10%, su BTC, ETH, SOL, TRX e TradFi, più un ciclo che impara ogni giorno. Regole fissate prima dei risultati in `PREREG.md`, `PREREG-2.md`, `PREREG-3.md`.

## Conclusione
- **I due modelli che imparano, su tre mercati: 0/6 passano** (Holm). Nessuno batte W3.2 portata allo stesso calo del 10%.
- **Una regola su 18 regge: R3, «compressione e rottura»**, solo su crypto. Conferma parziale: bene prima del 2022, debole sulle altre altcoin.
- **TradFi: niente.** 7 regole su 8 perdono in media; R10 (salto in apertura con volume) +0,05 R, Holm 0,187, non passa.
- **Il ciclo giornaliero è costruito e pubblicato il 22/12/2026, solo sulla carta** (`radar/palestra.py`).

## R3 in breve
Le bande di Bollinger (20 giorni, 2 deviazioni) sono nel 20% più stretto degli ultimi 120 giorni; il giorno dopo la chiusura esce dalla banda alta (long) o bassa (short). Si entra all'apertura successiva. Stop 1,5×ATR fra 3 e 10%, obiettivo 1,5×stop fra 5 e 15%, uscita dopo 20 giorni.

| 2022–26, BTC ETH SOL TRX | valore |
|---|---|
| operazioni | 164 (90 long, 74 short), circa 33 l'anno |
| vinte | 54% |
| media quando vince / perde | +7,8% / −6,4% |
| media per operazione, costi inclusi | +1,26% |
| vincite fra 4,5 e 15% | 89% |
| perdita peggiore, costi inclusi | −10,8% |
| per moneta (R) | BTC −0,13 · ETH +0,22 · SOL +0,33 · TRX +0,58 |
| per anno (R) | 2022 +0,39 · 2023 +0,25 · 2024 +0,26 · 2025 −0,01 · 2026 +0,29 |

Prove: p 0,0015, Holm 0,027 su 18 regole; 10 vicini su 10 positivi; costi doppi +0,18 R; prima del 2022 86 operazioni +0,33 R (Holm 0,008); 190 altre altcoin 1.958 operazioni +0,07 R, p per mesi 0,195 (non passa).

## Conti a confronto (2022–26, 10.000 $)
| | finale | all'anno | calo | Sharpe |
|---|---|---|---|---|
| R3 da sola, rischio 1% | 12.483 | 4,6% | −6,5% | 0,76 |
| W3.2 ridotta al 48% | 19.570 | 14,5% | −10,0% | 1,09 |
| W3.2 al 40% + R3 a rischio 1,27% | 23.168 | 18,4% | −10,0% | 1,35 |

L'unione migliora W3.2 ma non è provata: p 0,17. Nella seconda metà rende +33,1% contro +34,9% di W3.2 da sola: tutto il vantaggio viene dalla prima metà. Le quote sono fissate guardando il periodo intero.

## Imparare ogni giorno
| rischio 1,5% | all'anno | calo |
|---|---|---|
| tutte le regole | 3,7% | −14,7% |
| R3 fissa | 5,0% | −8,4% |
| apprendimento, soglia 95% | 3,2% | −12,1% |
| apprendimento, soglia 97,5% | 5,0% | −8,4% (ha tenuto solo R3) |

Le due promozioni in più della soglia 95% (R12 nel 2022, R6 nel 2023) hanno perso. Nel ciclo dal vivo: promozione ≥97,5% e ≥40 operazioni, retrocessione <80%, rischio 1%. La soglia 97,5% è stata scelta **dopo** aver visto questi risultati: più severa di quella prevista, ma non è una prova indipendente.

## Verifica del ciclo dal vivo
`verifica.py`: rivivendo il 2026 giorno per giorno il modulo dà le stesse 484 operazioni dello studio, scarto massimo 0,0005 R, stesse pagelle e stessi titolari.

## Limiti
- Il 2022–26 era già stato guardato in molti studi di questo progetto; la prova vera è quella dal vivo.
- Il calo ≤10% è un obiettivo ottenuto col dimensionamento, non una garanzia: più salti insieme possono superarlo.
- Dal vivo si entra al primo giro dopo la chiusura, non all'apertura esatta. Funding di dicembre 2026: zero nei conti, OKX nel seme.
- TradFi: solo dati giornalieri già in archivio e perp del 2026 (pochi mesi). Le opzioni non sono state provate in questo studio.
