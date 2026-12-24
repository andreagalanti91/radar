# Range swing su BTC: range low / mid / high, VWAP mensile e giornaliero, POC, volumi (24/12/2026)
Richiesta: «Swing (BTC) — Range low, Mid Range, Range High, VWAP (Monthly/Daily), POC, merge con i volumi… backtest dal 2018, vari
timeframe partendo dai 10k… buon winrate con basso drawdown, TP variabile, devi trovare te la soluzione migliore».
Già noto: livelli da soli = mappa, non segnale (lezioni 68, 95, 106, 145, 149, 150, 164); unica pista aperta: rientro nel range a favore
della tendenza a 4 ore (171). Qui la novità è la ricerca completa delle combinazioni con prova separata su anni mai usati per scegliere.

**Dati** spot Binance 15 minuti, BTC ed ETH, 01/10/2017–23/12/2026, volume in $ e acquisti aggressivi. Segnale alla chiusura della candela
del timeframe, ingresso all'apertura dei 15 minuti dopo; stop e obiettivi sui 15 minuti, stop prima se nella stessa candela. Costi 0,07%
per lato (commissione + scivolamento); funding giornaliero reale dal 2020, prima 0,03% al giorno a carico dei soli long.
**Conto** 10.000 $, interessi composti, una posizione per volta, esposizione = min(1, 2% / distanza dello stop). Calo misurato anche dentro
l'operazione (punto peggiore). Stop oltre il 10%: operazione scartata; stop sotto 0,5%: allargato a 0,5%. Obiettivo a meno di 0,7%: scartata.

**Griglia** (tutte le combinazioni)
- Timeframe: 1h, 4h, 12h, 1D (durata massima 14, 30, 60, 90 giorni).
- Range: ultime 20 / 50 / 100 candele, settimana precedente, mese precedente, ultimi massimo e minimo di swing confermati (3 candele per lato).
  POC = fascia (1/60 del range) con più volume a 15 minuti dentro il range.
- Ingressi (long; short speculare): S1 uscita sotto il range low e rientro; S2 riconquista del mid dopo aver toccato il quarto basso;
  S3 rottura del range high e ritest tenuto (10 candele); S4 ritorno sul POC che tiene; S5 ritorno sul VWAP mensile che tiene.
- Filtri: V volume >1,5× media 20; D prevalenza di acquisti aggressivi; M lato del VWAP mensile; Y lato del VWAP giornaliero; P posizione
  del POC (S1–S2 davanti, S3–S5 alle spalle); T chiusura giornaliera sopra/sotto la media 200; L mercato laterale (spostamento ≤0,3 del range).
  Insiemi: nessuno, ciascuno da solo, T con ciascuno, almeno 3 / 4 / 5 conferme su 7.
- Uscite: primo obiettivo, POC, obiettivo pieno, metà e metà con stop in pari, 1R, 2R, 3R, 5%, 10%, 15%, VWAP mensile, stop mobile 3 ATR.
- Stop: strutturale (minimo dell'uscita −0,25 ATR) oppure doppio. Lato: solo long, solo short, entrambi.

**Scelta, solo su 2018–2022 BTC.** Ammesse: 60–250 operazioni, operazioni vinte ≥55%, calo ≤15%, almeno 4 anni su 5 in utile. Voto = media fra il
rendimento annuo/calo della combinazione e la mediana delle vicine (un solo parametro cambiato). Finaliste: la migliore di ogni timeframe e la
migliore di ogni ingresso, senza doppioni (al massimo 9).
**Prova, una volta sola, su 2023–23/12/2026.** Promossa se tutte: utile netto; vinte ≥50%; rapporto utili/perdite ≥1,2; calo ≤15%; almeno 3 anni su 4 in
utile; p corretto Holm <0,05 contro 2.000 ingressi casuali (stesso anno, lato, distanza di stop e obiettivo); ETH con le stesse regole in utile nel 2023–26.
**Controlli** 1) stessa ricerca su BTC con i giorni rimescolati (20 serie): il miglior voto vero deve superare quello del caso; 2) ogni anno dal
2020 scelta della migliore sugli anni prima e uso nell'anno dopo; 3) utile per numero di conferme. Confronto finale con W3.2 e con BTC tenuto.
Nessuna modifica al tool: solo studio.

## Aggiunta 1 (24/12/2026, dopo la prova del 2023–26 e PRIMA dei controlli che seguono)
Esito della prova: 0/7 promosse. La finalista 1 (1h, range della settimana precedente, riconquista del mid, lato del VWAP mensile, obiettivo estremo
opposto, stop doppio, long e short) passa tutto tranne ETH. Controlli sulla SOLA finalista 1, senza cambiare nulla della regola né scegliere varianti:
a) riscrittura indipendente in Python puro: stesse operazioni; b) vicine a un passo: quota in utile e mediana nel 2018–22 e nel 2023–26; c) settimana che
comincia negli altri 6 giorni; d) costi doppi e tripli; ingresso 15, 30, 60 minuti dopo; e) stessa regola su altre 10 monete liquide (BNB, SOL, XRP, ADA, DOGE, LTC,
LINK, BCH, TRX, AVAX; dati dal loro inizio, funding fisso 0,03% al giorno per i long); f) senza le 5 operazioni migliori; g) rischio 1, 2, 3, 5% per
operazione con calo storico e calo al 95° percentile su 5.000 riordini a blocchi di 5; h) unita alla W3.2 (stesso periodo): correlazione dei mesi.
Giudizio: «solida su BTC» se a) identica, b) ≥70% delle vicine in utile in entrambi i periodi, c) ≥5 giorni su 6 in utile in entrambi i periodi, d) in utile con costi
doppi e ritardo di 30 minuti in entrambi i periodi, f) in utile in entrambi i periodi. «Valida anche altrove» se e) ≥7 monete su 10 in utile. Altrimenti si dice cosa manca.
Resta in ogni caso una sola candidata sopravvissuta su 146.880 combinazioni provate: prima di usarla con denaro serve la prova sulla carta.

## Aggiunta 2 (24/12/2026, richiesta dell'utente «se danno profitto dimmelo, fai check anche delle altre»; PRIMA dei controlli che seguono)
Censimento a posteriori di tutte le combinazioni su 2018–26 (altre.py): serve a dire quali guadagnano, NON è una prova fuori campione. Esito dell'aggiunta 1 per
la finalista 1: a, d, f superati; b (63% delle vicine nel 2023–26) e c (1 inizio settimana su 6) non superati.
Quattro regole trovate a posteriori ricevono gli stessi controlli c, d, e: V4 = 4h, settimana prec., riconquista del mid, M, obiettivo pieno, stop strutturale;
V5 = 1h, settimana prec., riconquista del mid, >=4 conferme, 2R, stop strutturale; V12 = 12h, 20 candele, ritorno al VWAP mese, >=3 conferme, POC,
strutturale; V1D = 1D, settimana prec., ritorno al POC, Y, primo obiettivo, doppio. In più: miglior rendimento/calo a posteriori (vinte >=55%, calo <=15%, utile nei
due periodi) su 20 serie con i giorni rimescolati contro quello vero; e scelta anno per anno già fatta (run.py anni). Nessuna di queste può essere «promossa»: solo «da provare sulla carta».
