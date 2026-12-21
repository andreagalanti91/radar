# PREREG · Premi e confronti fra monete (P1a, P1b, P2, P3) · fase 1 · 21/12/2026

Scritto **prima di qualunque rendimento di una regola sui dati reali**. Va committato insieme a codice, dati compatti e file di
fase 1 (elenco `FILE_FASE1` in `pr_run.py`; lezione 132) prima della fase 2, che si lancia **una volta sola**:
`python3 -I research/premi/pr_run.py --fase2`. Il comando rifiuta se un file non è committato o è modificato, se esiste già un
risultato, se l'impronta dei dati non è quella di `MANIFEST.txt`. Dopo, ogni correzione va in un ADDENDUM committato prima di
rilanciare. W3.2 (`radar/weekly.py`) non si tocca; una regola che passa si presenta all'utente e al più va sulla carta.

## 1. Domanda
L'utente cerca altre strategie profittevoli per il capitale reale dal 2027. Le regole di prezzo su BTC sono esaurite (lezioni 86, 152,
154). Qui si provano fonti diverse: un premio pagato dal mercato (funding) e confronti settimanali fra molte monete.

| test | regola | confronto | misura primaria |
|---|---|---|---|
| P1a | cash and carry su BTC, attivo solo quando paga | liquidità (Treasury 13 settimane) | eccesso netto dei costi, **2024–26** |
| P1b | lo stesso su ETH | liquidità | eccesso netto dei costi, **2024–26** |
| P2 | long funding basso, short funding alto | mercato delle alt e BTC | alfa al lordo dei costi, 07/2020–11/2026 |
| P3 | long flusso perp alto, short flusso basso | mercato delle alt e BTC | alfa al lordo dei costi, 07/2020–11/2026 |

m = 4 (Holm, α 0,05, una coda nel verso scritto qui). Il piano di accumulo (§8) è descrittivo: nessun test, nessun verdetto.

## 2. Che cosa era già noto (dichiarato)
- **Il funding di BTC ed ETH è già stato visto** in molti studi (lezioni 86, 132, 141, 144, 152; `data/funding.csv`): si sa che è stato
  alto nel 2021 e più basso dopo. P1 non è quindi una scoperta su dati vergini, è una misura al netto di costi, margine e liquidità.
  Nessun parametro di P1 è stato provato: finestra 30 giorni, margine 25% e soglia vengono da aritmetica dei costi (§4).
- **Evidenza esterna su P1, letta solo in riassunti di ricerca e NON verificata alla fonte**: BIS Working Paper 1087 «Crypto carry»
  (carry medio oltre il 10% annuo); arXiv 2510.14435 (2025) (Sharpe del carry 6,45 nel 2020–2025, 4,06 dal 2024, **negativo nel
  2025**). Conseguenza: la domanda che decide non è la media storica ma **se il premio esiste ancora**. Per questo il campione
  primario di P1 è 2024–26, con risultati anno per anno.
- **P2 e P3**: i confronti fra monete (funding o flusso) non sono mai stati calcolati in questo repo. Il flusso pf14z è già stato
  usato nel tempo, moneta per moneta, su BTC, ETH e sulle alt dello scanner (lezioni 110, 111, 123, 152: su 94 alt W3.2 rende −2,4% l'anno
  nel 2024–26). La letteratura sul momentum fra monete è contrastata dopo i costi e sulle monete liquide: costi e liquidità
  decidono. Non esiste quindi un campione «mai visto» di prezzi: sviluppo (S, fino al 31/12/2023) e prova (P, dal 01/01/2024)
  servono a vedere se il segno regge nel tempo; nessun parametro si sceglie su S.
- **Guardato in fase 1 sui dati reali** (`conteggio.txt`, `potenza.txt`): numero di monete, rotazione, costi, capienza, correlazione fra i
  punteggi, autocorrelazione del funding, massimi orari del perp, quante settimane-moneta ammesse salgono oltre il 100% (131 su
  51.040; 25 oltre il 200%; massimo +665%), errori standard di portafogli **a caso** e di P1 **centrato a zero**. Nei controlli dei dati contro l'archivio
  del repo è stata stampata anche la somma storica del funding di SOL, XRP e LINK. Nessuna media, alfa, capitale o segno di P1–P3.

## 3. Dati
- **Archivio pubblico data.binance.vision**, fino al 30/11/2026: candele giornaliere e funding di **tutti** i perp USDT-M mai quotati, non la
  classifica di oggi; 957 serie, 604 ammesse almeno una volta, 138 di queste finite prima del 25/11/2026 (delistate, sospese o
  migrate; LUNA e FTT comprese). BTC ed ETH: candele a 1 ora di spot, perp e prezzo di riferimento (mark).
- L'archivio mensile ha buchi (fine febbraio e 1–2 aprile 2022): 319 giorni recuperati dai file giornalieri. Un buco di 2 o più giorni
  senza scambi apre una serie nuova (moneta riquotata, spesso con altra unità).
- Escluse per natura (`escluse.txt`): BTC, ETH, indici, stablecoin, metalli, energia e i perp su azioni/fondi del 2025–26. Controllo
  oggettivo sul rapporto fra volumi del fine settimana e feriali: fra le serie tenute con almeno 60 giorni nessuna è sotto 0,47; i pochi TradFi
  esclusi sopra 0,5 (pre-quotazioni come OpenAI e Anthropic, Oura, Zoom) sono tolti per nome.
- Liquidità: Treasury a 13 settimane (^IRX, ultima chiusura precedente). Accumulo: BTC giornaliero dal 2014 (`f_lungo.csv.gz`).
- **Mancano**: funding delle versioni «SETTLED» (BNX, ICP, TLM 2021–22: escluse), profondità del book, annunci di delisting con data,
  altri exchange, data di pubblicazione del funding previsto. Un solo exchange: i risultati valgono per Binance.

## 4. Regole
**P1 · cash and carry** (`pr_carry.py`). Capitale C: 75% in BTC (o ETH) spot, 25% a margine, short perp della stessa quantità (3x sul margine).
- Attivo se 0,75 × funding medio dei 30 giorni chiusi (annualizzato) ≥ liquidità + 1,5 punti; si esce sotto la liquidità. 1,5 punti = costo di un
  giro (0,5% su 0,75 di capitale) ripartito su 90 giorni. Decisione alle 00:00 UTC di lunedì, esecuzione alle 01:00 su entrambe le gambe.
- Costi per lato: spot 0,10% + 0,05% di slittamento, perp 0,05% + 0,05%. Prezzi orari veri delle due gambe: la base spot-perp è dentro.
- Margine controllato una volta al giorno: sotto il 15% del nozionale si vende spot e si riduce lo short, sopra il 60% si ricompone; si pagano i
  costi. Liquidazione controllata ogni ora sul massimo del mark, mantenimento 1%: si perde tutto il margine e lo spot resta scoperto
  fino al giorno dopo. Il margine non rende nulla; fuori posizione il capitale rende la liquidità.
- Riferimento: versione **sempre attiva** (stessi costi e margini).

**P2 e P3 · confronto fra monete** (`pr_ls.py`). Ogni lunedì, monete con almeno 120 giorni di storia, volume mediano a 30 giorni ≥ 5 M$, funding
presente: tutto misurato fino a sabato. Almeno 20 monete, altrimenti niente posizione.
- Punteggio P2 = meno il funding medio a 7 giorni. Punteggio P3 = media di 3 giorni di pf14z, la stessa definizione di W3.2.
- Long il quinto più alto, short il quinto più basso; pesi inversi alla volatilità a 60 giorni, massimo 2 volte il peso uguale; +50% e −50% del capitale
  (esposizione lorda 1x, neutrale in dollari). Dati fino a sabato, **esecuzione all'apertura di lunedì**, quantità ferme 7 giorni.
- Costi per lato: 0,05% + slittamento 0,05 / 0,10 / 0,20% per volume ≥ 100 / 20–100 / 5–20 M$. Delisting in posizione: chiusura all'ultimo
  prezzo con 1% di slittamento. Funding vero giorno per giorno. Nessun tetto alle perdite degli short: contano per intero.

## 5. Prova principale e vantaggio minimo rilevabile (calcolato prima, `potenza.txt`)
- Statistica: P1 = media settimanale dell'eccesso sulla liquidità; P2/P3 = intercetta della regressione del rendimento settimanale su mercato
  (media semplice dei perp ammessi) e BTC, così l'esposizione residua è misurata e tolta. Punti % l'anno sul capitale.
- Errore standard = il maggiore fra bootstrap stazionario (4.000) e Newey–West; t di Student con tanti gradi di libertà quanti i blocchi.
  Blocchi medi di 8 settimane per P2/P3, di **52** per P1: con 13 settimane, su mercati finti con funding persistente, il test sbagliava
  il 10–18% delle volte invece del 5%; con 52 sbaglia il 7% con la persistenza vista su BTC e il 12% con una più forte di quella di ETH
  (`sintetico.txt`). Resta quindi un po' generoso: un p di P1 fra 0,02 e 0,05 si legge come debole.

| test | ES | minimo rilevabile, potenza 80% (α 0,05 / α 0,0125) | è realistico? |
|---|---|---|---|
| P1a 2024–26 | 0,9 | **3,0 / 4,7** punti sopra la liquidità | solo se il premio è ancora buono; +1–2 punti non si dimostrano |
| P1b 2024–26 | 1,0 | **3,4 / 5,2** | come P1a, e molto legato a P1a: aggiunge poco |
| P2 2020–26 | 5,9 | **15 / 19** punti lordi, Sharpe circa 1,0 / 1,3 | al limite: solo un effetto forte |
| P3 2020–26 | 5,8 | **15 / 19** punti lordi, Sharpe circa 1,0 / 1,3 | al limite: solo un effetto forte |

- Sull'intero 2020–26 P1 avrebbe un minimo di 8,5 (BTC) e 11,9 (ETH) punti, perché il 2021 domina la varianza: altro motivo per il 2024–26.
- P2/P3 costano circa **10 punti l'anno** (rotazione circa 1,0 a settimana). Provare il netto chiederebbe 25–29 punti lordi: **irrealistico**.
  Per questo la prova primaria è sul lordo («c'è informazione?») e il netto è un criterio a parte («è una strategia?»).
- Nessun test è tolto, ma si dice ora: **«respinta» in P2/P3 significa «non dimostrata sopra 15 punti», non «senza effetto»**; si riporta sempre
  l'intervallo al 90%. Se si volesse un test in meno, il candidato è P1b.

## 6. Criteri di verdetto (`giudica` in `pr_run.py`)
**P1**: (1) Holm sulla prova 2024–26; (2) eccesso 2024–26 ≥ +1 punto l'anno; (3) eccesso > 0 sul periodo intero; (4) > 0 nelle ultime 104 settimane; (5) sopra la
liquidità in almeno 2 anni su 3 fra 2024, 2025, 2026; (6) > 0 con costi doppi nel 2024–26; (7) > 0 senza i 3 mesi migliori del 2024–26; (8) almeno
5 vicini su 6 sopra zero nel 2024–26; (9) nessuna liquidazione. Tutti = **passa**.
**P2/P3, informazione**: (1) Holm; (2) alfa > 0 in S e in P; (3) placebo p ≤ 0,05; (4) almeno 5 vicini su 6 sopra zero in S e in P; (5) > 0 senza i 3 mesi migliori; (6) > 0
senza le 3 monete migliori; P3 anche (7) alfa oltre il momentum a 14 e 30 giorni con t ≥ 1,65 (il flusso è correlato +0,35 con il rialzo recente).
**P2/P3, strategia**: (8) rendimento netto sopra la liquidità, periodo intero e P; (9) alfa netta con p ≤ 0,10; (10) alfa > 0 con costi doppi, intero e P. Tutti = **passa**; solo la
prima parte = **informazione sì, strategia no**; Holm e (2) = **resta ipotesi**; altrimenti **respinta (non dimostrata)**.
- **Placebo a pari rotazione** (1.000). P2/P3: punteggi a caso con persistenza tarata finché la rotazione è quella della regola, stesso
  universo, pesi e costi. P1: gli stessi periodi attivi e fermi, con le stesse durate, in ordine casuale (dice se la **scelta dei
  momenti** batte il caso; non entra nel verdetto, che riguarda il premio).
- **Vicini** (6 per test, solo descrittivi salvo il conteggio). P1: finestra 14 e 60 giorni, soglia 0 e +3 punti, margine 20% e 40%. P2/P3: terzili,
  decili, pesi uguali, liquidità 20 M$; P2 funding a 3 e 14 giorni; P3 flusso a 7 giorni e flusso senza z.
- CAGR, calo massimo, conto da 10.000 $ e anni si riportano e servono solo a scegliere fra regole che passano.

## 7. Lettura fissata prima degli esiti
- P1 positivo solo grazie al 2020–23 (eccesso 2024–26 sotto +1 punto, o ultime 104 settimane ≤ 0) = **«premio esaurito», non «passa»**, qualunque sia la media
  di sette anni. Non si propone di aspettare che torni senza un registro sulla carta.
- P1 positivo ma sotto il minimo rilevabile = «resta ipotesi»: si scrive quanto ha reso, non che funziona.
- P1 che passa = alternativa alla liquidità per il capitale fermo, non un concorrente di W3.2: rende pochi punti e porta il rischio di exchange (§9).
- «Sempre attiva» uguale o migliore della regola = il filtro non serve. La regola non si cambia dopo.
- P2: se il guadagno è solo funding e il prezzo lo restituisce, non è un premio incassabile. Si leggono «solo funding» e «solo prezzo».
- P3 respinta = il confronto fra alt non dimostra informazione nel flusso; **non** prova che il flusso sia inutile su BTC nel tempo, dove W3.2 lo usa.
  P3 con informazione = sostegno indiretto, da non presentare come prova di W3.2. P3 che non supera (7) = momentum travestito.
- Segno opposto forte: si riporta, non si ribalta la regola sugli stessi dati.
- **Attesa a priori**: P1a e P1b «premio esaurito» o «resta ipotesi»; P2 funding incassato in parte annullato dal prezzo e netto non dimostrato; P3 respinta.
  Probabilità che almeno uno passi tutti i criteri: circa 10–15%. Zero passaggi è un risultato, non un fallimento.

## 8. Piano di accumulo in BTC (descrittivo)
100 $ ogni lunedì, stesso denaro versato alle stesse date in tutti i piani; il denaro non investito rende la liquidità; costo 0,15% (`pr_dca.py`).
**Semplice**; **doppio sotto la media a 200 settimane**: 75 $ a settimana sopra, 150 $ sotto finché basta la riserva; **fermo sotto la media a 40 settimane**: accumula e investe tutto
alla prima chiusura sopra. Si riportano tasso interno, multiplo, calo sul versato e settimane sotto il versato per tutti gli inizi mensili dal 2018 e dal 2021 fino al 23/11/2026
(almeno 2 anni) e per durate fisse di 3 anni. **Contiene 1–2 cicli e inizi sovrapposti: non dimostra nessuna regola** e dipende dal prezzo finale.

## 9. Rischi che il backtest non vede
- **Exchange**: spot, margine e profitti stanno sullo stesso exchange; un fallimento (FTX, 2022) azzera anni di premio. P1 è la strategia più esposta: tutto il capitale, sempre.
- **Stablecoin**: margine e profitti in USDT; uno sganciamento colpisce il margine e l'uscita. Il confronto con i Treasury non paga questo rischio.
- **Accesso e norme**: disponibilità dei perp per un residente UE, e imposte su guadagni e funding, non considerate: da verificare prima del 2027.
- **Funding**: può cambiare segno in poche ore, fra una decisione settimanale e l'altra; tetti e intervalli li decide l'exchange.
- **Liquidazione e riduzione forzata (ADL)**: nei crolli lo short in profitto può essere chiuso d'ufficio, lasciando lo spot scoperto. Non simulato.
- **Due gambe**: qui eseguite nello stesso istante; dal vivo una può mancare. P2/P3 chiedono circa 60 ordini a settimana: solo con un bot.
- **Delisting e short**: annunci e stop agli ordini possono impedire l'uscita di lunedì; short su monete manipolate (+100% in una settimana: 131 casi).
- **Capienza** (ordine ≤ 1% del volume giornaliero): P2/P3 mediana circa 3 M$, 5° percentile circa 0,9 M$: non è un limite per l'utente. Lo è il minimo
  per ordine: sotto circa 5.000 $ gli ordini diventano troppo piccoli.
- **Futuro**: più capitali fanno lo stesso scambio (fondi, stablecoin sintetiche): il premio tende al tasso privo di rischio.

## 10. Controlli e uscite
- `test_premi.py` (35 test, dati finti o costruiti): funding e costi al centesimo, neutralità al prezzo, liquidazione, delisting, nessuno sguardo al futuro
  (cambiare i dati da domenica in poi non cambia i pesi di lunedì), rotazione del placebo, flusso uguale a `radar/features.py`, cancello della fase 2, verdetti, catena completa.
- `sintetico.txt`: falsi positivi e potenza della catena. Uscite: `prove.csv` (32 righe P1, 66 righe P2/P3), `vicini.csv` (24), `anni.csv` (8), `settimane.csv`, `dca.csv`, `risultati.txt`.
  Decidono 4 p con Holm; tutto il resto sono criteri o descrizione.
- Dati rigenerabili: `pr_scarica.py elenco`, `btceth`, `alt`, `buchi`, poi `pr_pannelli.py`.

## Deviazioni
1. **21/12, prima della fase 2, nessun esito visto:** `cache/` (18 MB) non si versiona, per non appesantire per sempre un repository pubblico. Il cancello la
   verifica con le impronte SHA256 di `MANIFEST.txt`, che è committato; tutto il resto resta controllato con git. Regole e criteri invariati.
