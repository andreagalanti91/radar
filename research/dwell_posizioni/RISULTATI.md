# Dwell e posizioni aperte dei futures · risultati (26/12/2026)
**Verdetto: 0 regole promosse su 8.** Una sola pista: su BTC i tocchi forti rendono di più quando l'open interest è sceso nelle 24 ore prima. Non è confermata: resta da osservare dal vivo, Infraday non cambia.

## BTC, settembre 2020 - 24/12/2026, 60.000 $, rischio 0,5%
| Tocchi forti | Operazioni | Vinte | Conto finale | Calo | Guadagni/perdite | Media (R) |
|---|---|---|---|---|---|---|
| tutti (Infraday) | 314 | 52% | 79.667 $ | 4,8% | 1,38 | +0,18 |
| posizioni in calo | 167 | 57% | 77.842 $ | 3,6% | 1,73 | +0,32 |
| posizioni in aumento | 157 | 47% | 62.414 $ | 6,0% | 1,10 | +0,05 |

Tenere solo i tocchi «in calo» non fa guadagnare di più in totale: quasi lo stesso profitto con metà operazioni.

## Le prove su «posizioni in calo»
| Prova | R con | R senza | p |
|---|---|---|---|
| sei monete dello studio (qui è nata) | +0,087 | −0,026 | 0,007 (Holm su 8: 0,059) |
| sei monete nuove, regola congelata | −0,043 | −0,021 | 0,70: **fallita** |
| BTC 2018 - agosto 2020, margine Bitfinex | +0,114 | −0,025 | 0,24: verso giusto, non basta |

A favore, ma guardando gli stessi dati: effetto graduale (quinti da +0,18R a −0,02R), stabile con ritardo del dato 5-60 minuti e finestre 4-48 ore, nessuna di 40 serie di livelli spostati lo eguaglia. Contro: 2025 fermo (0,00R su BTC, −0,05R sulle sei monete), altcoin nuove negative.
La prova Bitfinex è debole: sui 74 tocchi da settembre 2020 a marzo 2021 le due fonti concordano nel 64% dei casi, contro il 50% atteso per caso. Il confronto era previsto fino al 2022: fermato a marzo 2021 per il limite di richieste della fonte.
Deviazione dichiarata: la prova Bitfinex è partita una prima volta con 71 tocchi su 239 (vedi PREREG).

## Le altre sette
Premio del perpetual (p 0,43), conti piccoli (0,07), voto a tre (0,014, Holm 0,10), doppio livello (0,69), due monete insieme (0,19), Dwell largo a 30-90 giorni (0,29; perde nel 2023-26): non passano. Livelli costruiti sulle posizioni aperte: battono i livelli a caso (0,020) ma rendono meno dei Dwell normali (+0,014R contro +0,053R), quindi non servono.
File: `Dwell_posizioni.xlsx` (operazioni, anno per anno, regole, conferme), `filtri.json`, `conferma.json`, `prova_btc.json`; test `test_pos.py` (8).
