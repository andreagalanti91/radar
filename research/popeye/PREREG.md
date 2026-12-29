# Strategia Popeye (range deviation) su BTC ed ETH · PREREGISTRAZIONE (29/12/2026)
Scritto prima di calcolare qualsiasi rendimento. Finora si sono guardati solo i **conteggi** degli ordini. Codice: `radar/popeye_motore.py` (lo stesso che gira
dal vivo), `run.py`; prove `tests/test_popeye_motore.py`. Dopo questo commit le regole non cambiano; ogni deviazione si dichiara qui sotto prima del lancio.

## Domanda
Il setup «range deviation» di @SailorManCrypto, tradotto in regole meccaniche, guadagna dopo i costi? I suoi filtri aggiungono qualcosa al semplice rientro nel range?
Fonti, tutte post pubblici: Range Deviation Setup (19/06/2026), Setup Grading (16/07/2026), Deviations to Avoid (10/09/2026), Weekly Journal (13/09/2026).
**Attesa dichiarata**: probabile respinta. Lezioni 78, 82, 144, 145: il falso breakout 4h non regge; nel range settimanale il rientro da solo perde dopo il 2023.

## Dati
Binance spot BTCUSDT ed ETHUSDT, 15 minuti, 17/08/2017 → 30/11/2026 (spot perché dal vivo i runner leggono solo quello). Candele mancanti = prezzo precedente, volume zero.
Sviluppo: 01/2018 → 12/2024. **Prova finale: 01/2025 → 11/2026.** Tabella dell'utente: dal 01/01/2021. Un'operazione appartiene al giorno d'ingresso.
Controllo descrittivo, fuori dal verdetto: SOL, BNB, XRP, LINK, DOGE, ADA.

## Regole (lato short; il long è lo specchio)
| Passo | Regola |
|---|---|
| Timeframe del range | 4h e 1h insieme, conti separati per asset e timeframe |
| Range | finestra di 180, 120, 90, 60 o 40 candele (la più lunga valida); bordi = pivot 2/2 estremi; almeno 2 tocchi per lato entro 0,5 ATR14 e distanti ≥5 candele; dal primo all'ultimo tocco ≥20 candele; ampiezza ≥3 ATR e ≤35% del prezzo |
| Uscita | massimo sopra il bordo; al più 12 candele e metà dell'ampiezza, altrimenti è rottura vera |
| Rientro | la candela **chiude** dentro il range (lo stoppino non basta) |
| Struttura (MSB) | entro 24 ore dal rientro una candela da 15 minuti chiude sotto l'ultimo minimo di swing confermato dopo l'estremo; un nuovo estremo annulla |
| Ingresso | limite al livello rotto, mai fuori dal range; valido 24 ore; annullato se il prezzo tocca prima la metà del range |
| Ritardo | l'ordine vale dalle hh:15 successive al giro orario che vede il segnale |
| Stop | estremo + 0,1 ATR |
| Obiettivi | metà posizione a metà range e stop in pari; il resto al bordo opposto; rapporto al bordo opposto ≥3 |
| Invalidazione | una candela del timeframe chiude di nuovo fuori; tempo massimo 120 candele |
| Trend | chiusura giornaliera di ieri sotto la SMA200 |
| Volume | nell'uscita una candela supera 1,5 volte la media delle 20 precedenti |
| Costi | 0,07% per lato, 0,03% al giorno sui long; nella stessa candela lo stop viene prima dell'obiettivo |

## Varianti (6)
V1 rientro semplice a mercato · V2 con MSB e retest · V3 = V2 + trend · V4 = V2 + volume · **V5 = V2 + trend + volume (la regola completa, voto A+)** ·
V6 versione nostra: dopo il rientro si aspetta una chiusura oltre la metà del range dal lato giusto del VWAP mensile; stop sulle ultime 5 candele + 0,25 ATR, obiettivo il bordo
opposto, niente parziale. L'idea di V6 viene da research/range_swing, che ha già visto questi anni: **la sua prova finale non è vergine**.

## Misure e verdetto
Misura primaria: R medio netto per operazione, BTC + ETH, 4h + 1h. Conto: 10.000 $, rischio 1% per operazione, capitalizzato alla chiusura.
Placebo: 1.000 serie con ingressi casuali, stesso asset, timeframe, lato e distanze, entro ±180 giorni e con lo stesso filtro di trend. p una coda, Holm su 6 in sviluppo.
- **Regge**: in sviluppo R medio >0 e Holm <0,05; in prova R medio >0, utili/perdite ≥1,2 e ≥20 operazioni; positivo su entrambi i timeframe; positivo senza le 3 migliori.
- **Resta ipotesi**: R medio >0 in sviluppo e in prova. **Respinta**: tutto il resto.
Vicini, solo descrittivi: tocco 0,25 e 0,75 ATR; rapporto minimo 2 e 4; costi doppi.

## Che cosa va dal vivo (deciso ora)
Richiesta dell'utente: algoritmo con le sue regole, avvisi Telegram «Strategia Popeye», confronto con le sue operazioni future.
1. **V5 va dal vivo sulla carta comunque**, con avvisi che riportano l'esito di questo test. Nessun ordine, nessun effetto su W3.2.
2. **Versione migliorata**: fra V1–V4 e V6 quella con la statistica t più alta in sviluppo, solo se ha R medio >0 in sviluppo e in prova e batte V5 in entrambi. Altrimenti nessuna.
3. Confronto con Popeye: R netti, dalla data di avvio; nessun giudizio prima di 30 operazioni chiuse per parte.

## Deviazioni
- Tolleranza del tocco 0,5 ATR invece di 0,25 proposto all'utente, e 1h accanto a 4h: scelta fatta sui soli conteggi (V5: 22 ordini in 9 anni con 0,25 sul 4h).

## Precisazioni scritte DOPO i risultati (29/12/2026, revisione indipendente)
Regole presenti nel codice salvato prima del lancio ma non dichiarate sopra; nessuna cambia il verdetto.
- «Ultimo minimo di swing confermato dopo l'estremo»: il codice richiede che la **rottura** avvenga dopo l'estremo; il minimo può essere precedente (27% dei casi). Con la lettura stretta V5 fa +0,13 / −0,31.
- Stop ad almeno 0,2% dal prezzo (V1–V5). V6: rischio fra 0,5% e 10%, obiettivo ad almeno 0,7%, attesa massima 30 candele.
- Fra segnale e attivazione dell'ordine (al più 75 minuti) non si ricontrolla la chiusura fuori dal range: 1 caso su 169 in V5.
