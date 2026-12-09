# Scalping sugli short squeeze · RISULTATI (fase 2, 09/12/2026)

## Deviazioni dal codice committato (f56d2cb)
Scritte PRIMA di rilanciare gli script interessati; nessuna cambia regole, soglie o campioni del PREREG.
1. `sq_data.py`, `read_zip`: i file Binance più vecchi non hanno l'intestazione, quelli più recenti sì; concatenati, pandas
   unisce le colonne per nome (10 colonne invece di 5) e la costruzione si ferma con un errore (nessun dato prodotto).
   Correzione: le colonne lette si rinominano per posizione (`df.columns = range(ncol)`) prima della concatenazione.

Nessun'altra deviazione: `sq_run.py --fase2` è girato una sola volta con il codice di f56d2cb (45 s, 2.000 permutazioni).
Dati costruiti (`dati/qualita.txt`): 1m completi 01/01/2020 → 30/11/2026 per entrambi (0 minuti mancanti), funding
sempre a 8 h, OI BTC dal 01/09/2020 (13 giorni con < 280 campioni, quasi tutti nel 2020–21), ETH dal 01/12/2021 (1 giorno).

## Verdetto
**Tutte e sei le varianti: RESPINTE** (par. 10), come atteso a priori (lezioni 78 e 82). Nessuna ha rendimento > 0 a tutti
i ritardi in sviluppo e in prova, nessuna ha PF ≥ 1,2 in prova, nessun p di Holm < 0,05 (minimo 0,16, V6), e la condizione
squeeze non aggiunge nulla ai semplici giorni di spinta (placebo b, prova: p 0,16–0,61).
- **H1 fade (V1, V3), l'idea di Grains/Chento:** perde in sviluppo (V1 −20,3%, PF 0,62; V3 −17,0%) e nel 2021–23; nella
  prova è appena positiva a ritardo 0–1 (V1 +2,0%, PF 1,08) ma negativa a 5 minuti e con slippage stress.
- **H2 ride (V2, V4):** è la direzione che guadagnava in sviluppo (V2 +14,8%, PF 1,28, p placebo 0,02 non corretto) ma nella
  prova si spegne (V2 +1,4%, PF 1,04; V4 −4,3%) e il 2026 è negativo per entrambe. Il vantaggio 2021–24 non è tenuto.
- **Controlli (V5, V6):** shortare ogni spinta di 2σ distrugge il conto (V5 −66% in sviluppo, −27% in prova); comprarla è a
  pareggio prima dei costi di stress (V6 PF 1,00). Le spinte intraday tendono, debolmente, a proseguire: il contrario
  dell'ipotesi "spinta e poi discesa".

## Tabella comparativa (10.000 $, BTC + ETH in un conto, rischio 1% per trade, rendimento netto %)
Sviluppo: con OI BTC 09/2020 / ETH 12/2021 → 12/2024 (V1, V2, V5, V6); senza OI 02/2020 → 12/2024 (V3, V4). Prova
01/2025 → 30/11/2026. PF e trade a ritardo 1 minuto, costi base.

| | Svil. d0 | d1 | d5 | d1 stress | PF d1 | n | Prova d0 | d1 | d5 | d1 stress | PF d1 | n | DD prova |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V1 fade squeeze | −18,0 | −20,3 | −22,4 | −22,1 | 0,62 | 98 | +3,5 | +2,0 | −1,5 | −2,5 | 1,08 | 58 | −8,5 |
| V2 ride squeeze | +14,8 | +14,8 | +17,3 | +12,0 | 1,28 | 98 | +0,4 | +1,4 | +1,9 | −1,0 | 1,04 | 58 | −14,4 |
| V3 fade senza OI | −8,6 | −17,0 | −23,9 | −21,6 | 0,80 | 157 | +4,2 | +1,2 | −3,4 | −5,5 | 1,03 | 91 | −10,1 |
| V4 ride senza OI | +18,3 | +17,2 | +20,7 | +12,4 | 1,22 | 157 | −5,2 | −4,3 | +3,9 | −6,8 | 0,93 | 91 | −23,6 |
| V5 fade ogni spinta | −64,2 | −66,4 | −71,2 | −73,1 | 0,74 | 726 | −24,0 | −26,8 | −31,5 | −37,5 | 0,81 | 377 | −34,9 |
| V6 ride ogni spinta | +2,5 | +0,9 | +23,2 | −20,0 | 1,00 | 726 | −4,5 | −0,6 | +3,6 | −12,2 | 1,00 | 377 | −33,1 |
| B&H BTC (1x) | +684 (dal 09/2020) | | | | | | −37,0 (DD −53,0) | | | | | | |
| B&H ETH (1x) | −27,3 (dal 12/2021) | | | | | | −50,4 (DD −67,6) | | | | | | |

Dal 01/01/2021 a ritardo 1 (tabella standard): V1 8.288 $ (DD −25,6%, MAR −0,12), V2 11.939 $ (DD −14,4%, MAR 0,21),
V3 7.993 $, V4 11.505 $, V5 2.861 $, V6 9.951 $; B&H BTC 20.311 $ (DD −76,7%), ETH 22.814 $ (DD −79,4%); W3.2 in uso
78.474 $ (DD −21,1%, da RESEARCH.md). Per asset nella prova (d1): nessuna variante è positiva su entrambi con PF ≥ 1,2.

## Per anno (ritardo 1, costi base; rendimento % e trade)
| | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (→ 30/11) |
|---|---|---|---|---|---|---|---|
| V1 | −1,9 (7) | −3,4 (5) | −10,0 (57) | −2,7 (12) | −3,9 (17) | +0,1 (16) | +1,9 (42) |
| V2 | −2,5 (7) | +5,3 (5) | +4,2 (57) | +3,9 (12) | +3,2 (17) | +5,3 (16) | −3,7 (42) |
| V3 | +5,0 (20) | −1,9 (12) | −9,9 (83) | −9,1 (23) | −1,7 (19) | +1,9 (28) | −0,7 (63) |
| V4 | −2,5 (20) | −0,3 (12) | +4,8 (83) | +10,8 (23) | +3,8 (19) | +8,3 (28) | −11,6 (63) |
| V5 | −13,9 (53) | −11,2 (114) | −1,8 (182) | −37,7 (172) | −28,1 (205) | −23,9 (193) | −3,8 (184) |
| V6 | +0,8 (53) | −10,1 (114) | −3,5 (182) | +10,1 (172) | +4,8 (205) | +12,8 (193) | −11,9 (184) |

Lo stato squeeze è concentrato nel 2022 e nel 2026 (funding spesso negativo): 99 dei 149 trade di V1/V2 dal 2021.

## Criteri (par. 10; ritardo 1, costi base salvo C1)
| | C1 ritardi e stress | C2 n prova ≥ 50 | C3 Holm (p grezzo → corretto) | C4 senza 3 migliori (svil. / prova) | C5 PF ≥ 1,2 | C6 senza anno migliore | Placebo b | Vicini coerenti | Verdetto |
|---|---|---|---|---|---|---|---|---|---|
| V1 | no | sì (58) | 0,245 → 0,97 | −28,0% / −7,0% | no | no | 0,19 | 5/9 | respinta |
| V2 | no | sì (58) | 0,182 → 0,91 | +1,6% / −11,8% | no | sì | 0,47 | 6/9 | respinta |
| V3 | no | sì (91) | 0,241 → 0,97 | −32,6% / −8,3% | no | no | 0,16 | 5/8 | respinta |
| V4 | no | sì (91) | 0,304 → 0,97 | +3,7% / −18,2% | no | sì | 0,61 | 5/8 | respinta |
| V5 | no | sì (377) | 0,600 → 0,97 | −71,0% / −34,5% | no | no | – | 7/7 (tutti negativi) | respinta |
| V6 | no | sì (377) | 0,028 → 0,16 | −12,7% / −21,1% | no | no | – | 3/7 | respinta |

Vicini (solo informativi, `vicini.csv`): incoerenti per V1–V4 e V6, cioè il segno nella prova dipende dalla soglia scelta
(es. V4: k 2,5 +24,5%, k 1,5 −15,0%); il "funding appena girato" fa 31–46 trade nella prova, troppo pochi per contare.
Uniche regolarità stabili: V5 è negativa in tutti i vicini; il target a 2R peggiora sempre (lezione 82).

## Lezione 144 (proposta)
**Lezione 144** (09/12/2026; research/scalping_squeeze, PREREG f56d2cb, 6 varianti, Holm m = 6): lo "short squeeze
intraday" (spinta ≥ 2σ in 4 ore, OI in aumento, funding regolato ≤ 0) non dà un vantaggio a un bot automatico su BTC/ETH
(Binance 1m, 2020 → 11/2026, costi e funding reali, ritardi 0/1/5 minuti). **Fade dopo la spinta (Grains/Chento): respinto**
(sviluppo −20%, PF 0,62; prova +2% solo senza ritardo, negativo a 5 minuti e con slippage 0,05%). **Ride: respinto**
(sviluppo +15%, PF 1,28, ma prova +1%, PF 1,04, 2026 −4%). La condizione su OI e funding non aggiunge nulla ai semplici
giorni di spinta (placebo b p ≥ 0,16), e shortare le spinte intraday è la scelta peggiore (−66% in sviluppo): se c'è un
effetto, è una lieve prosecuzione, non un'inversione. Conferma le lezioni 78 e 82: un racconto da trader su un singolo
giorno non è una regola; un vantaggio che regge in sviluppo (V2 p 0,02) può sparire nei due anni successivi.

## File
`risultati.txt` (tutte le tabelle), `varianti.csv` (variante × periodo × ritardo × costo × conto × campione), `anni.csv`,
`placebo.csv`, `vicini.csv`, `verdetti.csv`, `trade_V1..V6.csv` (ritardo 1, costi base), `dati/manifest.csv.gz` e
`dati/qualita.txt`. Cartella < 1 MB; dati grezzi e serie 1m solo nella cache in scratchpad.

## Revisione indipendente (09/12/2026)

Esito: verdetti confermati (6/6 respinte), nessun look-ahead, V1 e V2 riprodotte alla cifra (12 celle e trade per trade),
un trade ricalcolato a mano dagli zip grezzi. Le correzioni sotto prevalgono sul testo precedente.

1. Verdetto: «Nessuna supera C1 (V2 è l'unica positiva a tutti i ritardi con costi base, ma perde nella prova con slippage
   0,05%: −1,0%), nessuna ha PF ≥ 1,2 in prova».
2. H2: il p placebo 0,02 non corretto in sviluppo diventa circa 0,11 con Holm anche nello sviluppo; placebo b 0,13; senza i 3
   trade migliori +1,6%. V2 era fragile già in sviluppo.
3. Controlli: V6 batte comunque i giorni a caso in entrambi i campioni (p grezzo 0,017 sviluppo, 0,027 prova; Holm 0,16): una
   prosecuzione relativa che i costi annullano.
4. Deviazioni: la deviazione 1 è stata committata insieme ai risultati (54e938d), non prima del rilancio come chiede il par. 12;
   la costruzione dei dati con f56d2cb si fermava con un errore prima di produrre qualsiasi dato, quindi nessun risultato è stato
   visto prima della correzione. La correzione è solo tecnica (prime 5 colonne per posizione corrette in entrambi i formati).
5. V1 nella prova è positiva a ritardo 0 e 1 (+3,5/+2,0), negativa a 5 minuti e con slippage di stress.
6. Fragilità nella prova: somma R V1 +2,36 (+9,38 dai 3 migliori), V2 +2,24 (+14,47); V2 2026 negativa in entrambi i semestri.

Lezione registrata in RESEARCH.md: lezione 144.
