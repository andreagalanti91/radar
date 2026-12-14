# Dwell Levels (Chento) · README

**Esito: respinta.** La regola «da livello a livello» di Chento (rifiuto di un picco TPO/VP a 10 giorni, stop oltre il livello
successivo, target al livello successivo, filtro RR ≥ 1,5) perde su BTC ed ETH perp 15m. Tutte e 6 le varianti sono respinte.
- Dal 2021: V1 7.498 $ (−25%, DD −35%), contro W3.2 78.474 $ e il buy & hold BTC 20.581 $.
- In prova: rendimento negativo per ogni variante, ritardo e costo; PF 0,45–0,84; R lordo da −0,01 a −0,32.
- Placebo: nessun p di Holm < 0,05 (minimo 0,24); i livelli veri valgono quanto quelli spostati a caso, come nella lezione 140.
- Vicini: 0 su 14 superano i criteri.
- Il filtro RR e le uscite a scalini non aggiungono nulla. La versione del trade d'esempio (V5) perde il 62% dal 2021.

Numeri completi in `RISULTATI.md`; regole e soglie in `PREREG.md` (commit abd202ec), nessuna deviazione.

## Definizione da usare nel Grafico (indipendente dal verdetto: è una mappa)
Usare `dl_levels.py` così com'è, con i parametri primari: `LevelCfg()` = 10 giorni di candele 15m chiuse, griglia logaritmica
allo 0,1%, profilo 0,5·TPO + 0,5·VP normalizzati, picco su ±0,5% sopra il 70° percentile (non piatto), distanza minima 1%.
- Ricalcolo una volta al giorno a mezzanotte UTC: `finestra(t_ms, T_ms)` + `dwell_levels(lo, hi, vol_quote)`, oppure
  `livelli_giornalieri`.
- `radar/dwell_levels.py` (fasce da 50 $, ±2 fasce, unione entro lo 0,15%, 8 per lato) va allineato a questa definizione.
  Limitare il numero di linee mostrate è ammesso solo come scelta grafica.
- Legenda: «Livelli di tempo/volume al prezzo (10 giorni). Mappa, non segnale: nel test "da livello a livello" (lezione 149)
  e nella lezione 140 hanno tenuto quanto livelli casuali».

## Proposta per la lezione 149
**Lezione 149** (14/12/2026; research/dwell_levels, PREREG abd202ec, 6 varianti, Holm m = 6 per famiglia, nessuna deviazione).
La strategia «Dwell Levels» di Chento è stata tradotta in regola meccanica:
- livelli = picchi di tempo e volume al prezzo a 10 giorni, su candele 15m;
- ingresso al rifiuto del livello con chiusura 15m dalla parte di partenza;
- stop oltre il livello successivo, target al livello successivo, filtro RR ≥ 1,5;
- uscita dopo 48 ore.

Non dà vantaggio su BTC/ETH (Binance perp 1m 2020 → 11/2026, costi e funding reali, ritardi 0/1/5 minuti).
- **Tutte respinte.** V1 (long e short) fa −12% in sviluppo e −23% in prova, PF 0,95 / 0,65, R lordo +0,05 / −0,16; dal 2021
  7.498 $ contro 78.474 $ di W3.2.
- Il solo short (V2) fa −6% / −8%. La versione del trade d'esempio (metà a T1, metà a T2, filtro su T2) fa −41% / −39%.
- Senza filtro il WR è del 60% ma l'R lordo è circa 0: precisione alta non vuol dire vantaggio.
- Il filtro RR e le uscite a scalini non aggiungono; 0 vicini su 14 superano i criteri.
- Nessun p di Holm < 0,05. In sviluppo i livelli veri fanno circa 0,1R meglio di quelli spostati, in prova peggio.

Conferma la lezione 140 anche a 15m e con uscita da livello a livello: i picchi di tempo e volume al prezzo sono mappa, non
segnale. Nel Grafico restano solo come mappa, con la definizione di `dl_levels.py`. Nota: il trade dell'esempio (RR 0,88 su T1)
sarebbe stato escluso dal filtro dichiarato. Conferma anche le lezioni 78, 82, 145 e 148.
