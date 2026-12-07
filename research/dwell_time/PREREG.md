# Preregistrazione · Tempo di permanenza oltre un livello ("dwell time") · BTC ed ETH orari · 07/12/2026

Scritta PRIMA di scaricare qualsiasi dato orario e prima di qualsiasi conteggio di eventi o rendimento. Nessuno script di questa
cartella è stato eseguito (solo `python3 -m py_compile`). Va committata INSIEME al codice delle regole (lezione 132):
`scarica.py`, `congela.py`, `livelli_fam.py`, `motore.py`, `esegui.py`, `w32_dwell.py`. Regole, parametri, vicini, periodi e
soglie non si cambiano dopo; ogni idea nata dai risultati va in una nuova preregistrazione; eventuali «Deviazioni» si
committano PRIMA di lanciare gli script che producono i risultati.

## 1. Domanda dell'utente e ipotesi
Market Profile: una permanenza LUNGA del prezzo oltre un livello = accettazione → il movimento continua; una permanenza BREVE
con rientro = rifiuto → inversione. Contesto dichiarato (non usato per tarare nulla): dicembre 2026, BTC da 59,7k al minimo di
40,8k (05/12, poche ore sotto 42k) e risalita a ~48k.
Ipotesi H1 (direzionale): dopo la rottura oraria di un livello, il rendimento nel verso della rottura misurato dal momento in cui
la classe è nota è più alto per le accettazioni che per i rifiuti (delta A − R > 0), più di quanto accada con livelli casuali.

## 2. Cosa è già escluso e perché questa misura è diversa
- Lezione 138: le rotture orarie dei livelli di struttura sono rumore (4–9 al mese, 70–80% di rientri entro 5 giorni); nota dei
  livelli: 63 rotture giornaliere di supporti di struttura dal 2020, 33/63 rientrate entro 5 giorni, discesa successiva non
  diversa da un qualsiasi calo del 6% (research/preview/rotture_struttura.py). Qui non si chiede SE il prezzo rientra, ma se la
  DURATA della permanenza separa i casi che proseguono da quelli che invertono.
- Lezioni 106/107 (swing su livelli settimanali con stop/TP: non funziona, ingressi sui livelli = ingressi a caso), 68 e 75–77
  (S/R e volume profile al tocco come segnale): qui l'evento è la rottura in chiusura oraria seguita da una classificazione per
  permanenza, non il tocco; il trade di sez. 10 è solo un controllo dei costi, non una strategia candidata.
- Lezioni 69/72/108 (capitolazione e liquidazioni non si distinguono mentre accadono; le liquidazioni ripetono la mossa
  dell'ora precedente): nessuna fonte di liquidazioni qui; il placebo per le regole che riducono una posizione si estrae
  DENTRO i trade (lezione 72, sez. 12).
- Attesa a priori: il risultato più probabile è "nessuna differenza dimostrabile" (lezioni 84, 86, 106, 138). Il valore
  garantito dello studio è la parte descrittiva (sez. 11) per la legenda del Grafico.

## 3. Dati, taglio, costi
- Orari: Binance spot BTCUSDT ed ETHUSDT 1h da data.binance.vision (zip mensili dal 2017-08 + giornalieri del mese in corso,
  checksum SHA256), ore mancanti dopo l'ultimo zip da data-api.binance.vision (`scarica.py`, `python3 -I`). Il fapi è bloccato
  e non serve. Taglio: ultima ora dell'ultimo giorno UTC chiuso alla data del download (o `CUT`). Qualità in `dati/qualita.json`
  (ore mancanti, buchi, candele incoerenti, confronto delle chiusure giornaliere con data/spot.csv ed data/eth_spot.csv).
- Ore mancanti: griglia oraria completa; prezzi riempiti con l'ultima chiusura SOLO per avere indici continui; un evento è
  escluso se manca anche una sola ora in [t0 − 72, t0 + 409) (freschezza + classificazione + 14 giorni di esiti); i giorni senza
  il giorno precedente non hanno livelli.
- Giornaliero per i livelli = aggregazione UTC delle ore presenti (stessa fonte per BTC ed ETH; nessun dato Bitstamp).
- W3.2 (solo sez. 12): frame congelati da `congela.py` (solo lettura di data/): BTC = frame lungo di
  research/short_w2/short_lab.load_long (proxy di flusso CVD spot prima del 2019-09), ETH = build_features(load_asset("ETH")).
  data/ locale oggi finisce il 02/12/2026: se al momento dell'esecuzione è ancora così, la sez. 12 usa i dati fino a lì e lo si
  dichiara; l'uso di `SRC` (dati da un'altra cartella) è ammesso solo con una Deviazione committata prima.
- Costi: trade di controllo 0,2% per lato (0,1% commissione + 0,1% slippage) in entrambi i versi, nessun funding; W3.2 con i
  costi di radar/weekly.py (spot 0,1%, perp 0,05% + funding reale, slippage 0,1%). Buy & hold senza costi.

## 4. Famiglie di livelli (senza look-ahead: livelli del giorno t dalle sole ore con apertura < t 00:00 UTC, fissi per il giorno)
| Famiglia | Definizione | Livelli/giorno |
|---|---|---|
| L1 struttura | `radar.livelli.struttura(giornaliero fino a t−1, px = chiusura t−1)` importata (pivot settimanali k = 4, fasce 3,2%, ±40%, 3–6 per lato) | ≤ 12 |
| L2 estremi | massimo e minimo dei 20 e dei 55 giorni completi precedenti | 4 |
| L3 EMA21w | EMA(21, adjust=False) delle chiusure settimanali W-SUN complete fino a t−1 (la EMA21w di W3.2; min. 21 settimane) | 1 |
| L4 tondi | multipli di 5.000 $ (BTC) / 250 $ (ETH) entro ±20% dalla chiusura di t−1 | 0–8 |
| L5 volume | profilo di volume delle ultime 720 ore: griglia logaritmica fissa a passi dello 0,5%, volume in USDT ripartito sulla parte del range orario in ogni fascia; POC, VAH, VAL (area di valore 70%, espansione classica dal POC) | 3 |
| L6 tempo al prezzo | stessa griglia e finestra; TPO = ore il cui range tocca la fascia; fino a 3 picchi locali (il più alto per primo; a parità il più vicino al prezzo) distanti ≥ 4 fasce (~2%) | ≤ 3 |
ATR giornaliero = ATR(14) di Wilder fino a t−1 (stessa formula di `radar.livelli.atr`). Parametri dei livelli FISSI (non si
variano). Controllo obbligatorio prima della misura: su 12 giorni a caso per asset, livelli e ATR ricalcolati sui soli dati
troncati a t coincidono con la tabella (`livelli_fam.verifica_troncamento`).

## 5. Evento e permanenza
- Rottura all'ora t0 (chiusure orarie): C[t0−1] ≤ L < C[t0] (s = +1) oppure C[t0−1] ≥ L > C[t0] (s = −1).
- "Primo attraversamento": le 72 chiusure precedenti sono tutte dal lato di partenza. Più livelli freschi della stessa famiglia
  attraversati nella stessa ora: conta il più vicino a C[t0−1] (il primo attraversato). Per famiglia e asset al massimo un evento ogni 24 ore. Eventi dal 01/02/2018.
- Permanenza D1 = chiusure orarie consecutive oltre il livello da t0 compresa; rientro = prima chiusura non oltre (≤ L se s = +1).
- Classi (griglia: h_r ∈ {4, 12}, h_a ∈ {24, 48}):

| Config | Rifiuto (rientro entro) | Accettazione (almeno) | Ruolo |
|---|---|---|---|
| C1 | 4 ore | 24 ore | vicino |
| **C2** | **12 ore** | **24 ore** | **primaria** |
| C3 | 4 ore | 48 ore | vicino |
| C4 | 12 ore | 48 ore | vicino |
| Q | quota delle chiusure t0+1…t0+72 oltre ≤ 0,25 | quota ≥ 0,75 | secondaria (solo riportata) |

  Classe nota all'ora tc: rifiuto tc = t0 + D1 (ora del rientro); accettazione tc = t0 + h_a − 1; Q tc = t0 + 72. Fra le
  soglie: nessuna classe. La quota su 24 ore non si usa (coincide quasi con C1/C2).

## 6. Esiti (tutti misurati da tc, mai da t0)
- r_g = s · (C[tc + 24g] / C[tc] − 1), g = 1, 3, 7, 14 giorni; **primario: 7 giorni**.
- Barriera simmetrica (da tc+1 a tc+336): +1 ATR nel verso della rottura (high/low) prima di −1 ATR; stessa ora = contraria;
  quota delle favorevoli sul totale (le "nessuna" contano come non favorevoli).
- barr_liv (solo accettazioni, descrittiva, la formulazione dell'utente): L + s·ATR toccato prima di una chiusura di nuovo dal
  lato di partenza.

## 7. Placebo
Ogni livello della famiglia spostato di segno casuale × U(0,5; 2,0) × ATR, costante per la vita del livello (chiave = prezzo
in centesimi; ATR del primo giorno in cui il livello compare; L3: un solo spostamento in ATR per ripetizione, moltiplicato per
l'ATR del giorno). Stessi eventi, classi ed esiti; in ogni cella (asset × periodo) e classe, se il placebo ha più eventi del
reale si ricampiona senza rimpiazzo allo stesso numero. 1000 ripetizioni, seme 20261207 (`numpy.random.default_rng([seme,
famiglia, ripetizione])`). Controllo: con spostamento nullo il placebo riproduce esattamente gli eventi reali.
Statistica del test primario per famiglia: S = media dei delta a 7 giorni (A − R, C2) delle 4 celle BTC P1, BTC P2, ETH P1,
ETH P2. p = (1 + #{S_placebo ≥ S_reale}) / 1001, unilaterale; ripetizioni con S indefinito contano come ≥ (prudenza).
Molteplicità: Holm sulle 6 famiglie, α = 0,10.

## 8. Periodi
P1 = 01/02/2018 → 31/12/2022 (bear 2018, 2020–21, bear 2022); P2 = 01/01/2023 → taglio. Assegnazione per ora di t0. Inoltre
"tutto" e, per il trade di controllo, le finestre dal 2021, 2021–23 e 2024→oggi (preferenze dell'utente).

## 9. Criteri "funziona" (per famiglia, TUTTI)
- C1 verso: delta7 (C2) > 0 in tutte e 4 le celle, con almeno 20 accettazioni e 20 rifiuti per cella (meno = non dimostrabile).
- C2 placebo: p di Holm < 0,10.
- C3 vicini: per ogni asset su tutto il periodo delta7 > 0 in almeno 3 delle 4 configurazioni C1–C4, e per C2 anche delta3 > 0
  e delta14 > 0.
- C4 costi: il trade di controllo (sez. 10) chiude sopra 10.000 $ in P1 e in P2 per BTC e per ETH.
Stessi parametri per tutti gli asset; nessuna scelta per asset.

## 10. Trade di controllo dei costi (non una strategia candidata)
Configurazione C2; accettazione → posizione nel verso della rottura, rifiuto → verso opposto; ingresso alla chiusura di tc,
uscita dopo 168 ore; 1x; un trade alla volta (eventi durante un trade ignorati); 10.000 $; costi sez. 3. Riportati per famiglia,
asset e finestra: capitale finale, rendimento, DD massimo su chiusure giornaliere, trade, win rate, MAR (rendimento / |DD|),
capitale senza il trade migliore; a confronto buy & hold e W3.2 com'è (simulazione continua, finestre ribasate) dal 2021.

## 11. Parte descrittiva per la legenda del Grafico (si esegue comunque)
Test = tocco fresco (high/low raggiunge il livello dopo 72 chiusure dallo stesso lato; stesse regole di dedup). Esito entro 14
giorni: tenuta (il prezzo si allontana di 1 ATR dal lato di partenza prima di una rottura accettata), falsa rottura (tenuta dopo
almeno una chiusura oltre), rottura accettata (24 chiusure orarie consecutive oltre), indecisa. Per famiglia e asset dal 2018,
P1 e P2: quote, confronto con 200 placebo (stessi spostamenti) e p. Uscita `affidabilita_famiglie.json` con una frase per
famiglia. Nessun criterio: è una descrizione.

## 12. Uso nella strategia (eseguito SOLO se almeno una famiglia passa la sez. 9)
Motore `w32_dwell.py`: ciclo di `radar.weekly.simulate` con costanti, weekly_bars, exposure e _decide importati. **Controllo
d'identità sempre e per primo**: regola nulla = radar.weekly.simulate al centesimo (trade ed equity), con e senza ore caricate;
se fallisce ci si ferma. W3.2 simulata continua (BTC dal 01/01/2018, ETH dal 01/01/2021), finestre ribasate.
Nota su W3.2: oggi lo stop e il trailing scattano al TOCCO del minimo/massimo giornaliero (uscita a min(apertura, stop)); il
controllo orario `check_intraday` avvisa al tocco sulle candele orarie.
- (a) A12, A24: uscita per stop solo alla chiusura della h-esima ora CONSECUTIVA oltre lo stop (h = 12, 24); un rientro azzera.
  Giorni senza 24 ore complete: regola al tocco (contati). Vicini A4, A48. Controlli: "chiusura1" (stop sulla prima chiusura
  oraria oltre) e "ritardo puro" h (uscita h ore dopo la prima chiusura oltre anche se rientra: stesso ritardo senza
  l'informazione della permanenza; fa da placebo di (a), perché un annullamento casuale non può rispettare il vincolo della
  regola).
- (b) B: trade aperto da almeno un giorno, guadagno ≥ 1 ATRw, rifiuto (C2, famiglie promosse) classificato nel giorno con
  s = verso del trade → vendita del 50% all'apertura del giorno dopo; una volta per trade. Placebo: stesso numero di prese in
  giorni idonei a caso dentro gli stessi trade, 1000 ripetizioni; statistica = media su BTC ed ETH di log(finale / W3.2).
- (c) solo informativo nel tool (livelli e affidabilità nel Grafico): nessun test.
Criteri per A12, A24, B (tutti): finale ≥ W3.2 e DD non peggiore in P1 e P2 (BTC: 2018–22 / 2023→; ETH: 2021–22 / 2023→) per
BTC e per ETH; senza il trade con il guadagno relativo maggiore il rapporto con W3.2 resta ≥ 1; (a) finale ≥ ritardo puro
con lo stesso h in entrambi i periodi e vicini A4 e A48 non sotto W3.2 sul totale; (b) placebo p < 0,10.

## 13. Griglia completa
- Misura: 6 famiglie × 2 asset × 5 configurazioni (C1–C4, Q) × 4 orizzonti + 2 barriere, su P1, P2, tutto. Test primari: 6
  (uno per famiglia, C2, 7 giorni), Holm m = 6.
- Descrittiva: 6 famiglie × 2 asset (+ 200 placebo ciascuna).
- Strategia (condizionata): 3 candidate (A12, A24, B); vicini A4, A48; controlli W3.2, chiusura1, ritardo 4/12/24/48.

## 14. Esito dichiarato prima
Se nessuna famiglia passa: i livelli restano solo mappa informativa nel Grafico, con la loro affidabilità storica dichiarata
(sez. 11); W3.2 non cambia; la sez. 12 non si esegue (solo il controllo d'identità). Se una famiglia passa: si esegue la sez. 12;
anche se una variante passa, l'adozione è solo su decisione dell'utente.

## 15. Ordine di esecuzione e uscite
1. Commit di questo file con il codice (nessun dato). 2. `python3 -I research/dwell_time/scarica.py`. 3.
`python3 research/dwell_time/congela.py`. 4. `python3 research/dwell_time/esegui.py` (si ferma se i controlli falliscono).
5. `python3 research/dwell_time/w32_dwell.py` (identità sempre; varianti solo con famiglie promosse).
Uscite: `dati/` (orari, qualità, frame W3.2, livelli), `risultati/controlli.txt`, `eventi_reali.csv.gz`, `delta.csv`,
`placebo.csv`, `placebo_distribuzioni.csv.gz`, `trade.csv`, `criteri.csv`, `risultati.json`, `descrittiva.csv`,
`dicembre_2026.csv`, `tabelle.md`, `w32_controllo.txt` (+ `w32_varianti.csv`, `w32_criteri.csv` se eseguita);
`affidabilita_famiglie.json` (legenda del Grafico); poi a mano `RISULTATI.md` e `README.md` con verdetto e lezione proposta.

## 16. Limiti noti (dichiarati prima)
- ETH sotto 250 $ (2018–2020) ha pochi numeri tondi: celle L4 possibilmente sotto i 20 eventi (= non dimostrabile).
- L5 e L6 si sovrappongono (POC e primo picco TPO spesso coincidono): sono riportate separatamente, non sommate.
- Gli esiti dei rifiuti partono prima (tc ≤ 12 ore) di quelli delle accettazioni (tc = 23 ore): il confronto è fra due
  informazioni disponibili in momenti diversi, come accadrebbe dal vivo.
- Eventi sovrapposti (orizzonti di 14 giorni): l'inferenza si basa sul placebo, che ha la stessa struttura, non su test
  parametrici.
- W3.2 BTC prima del 2019-09 usa il flusso proxy (lezioni precedenti); funding assente prima del 2020.

## 17. Deviazione 1 (committata prima di ogni esecuzione, 07/12/2026)
`data/` locale finisce al 02/12/2026, prima della capitolazione. `congela.py` si esegue con `SRC` = esportazione dei CSV di
`data/` dal ramo di deploy `origin/claude/vibrant-brahmagupta-fvv2gh` al commit 62209f4 (stessa procedura di research/tp_capitolazione).
I moduli radar/ usati vanno verificati identici a HEAD; altrimenti ci si ferma. Nessun altro cambiamento.
