# Margini di miglioramento di W3.2 dalle idee della revisione esterna · PREREGISTRAZIONE (09/12/2026)

Scritto PRIMA di eseguire qualsiasi variante sui dati reali. Da committare insieme a `motore.py`, `identita.py`, `identita.txt`,
`esegui.py`, `dati.py` e `dati/` prima di lanciare `esegui.py` (lezione 132). W3.2 e `radar/` restano invariati.

## 1. Domanda
La revisione esterna dell'08/12/2026 (commit revisionato 1122c1a, punti A2, A3, A5, C1, C2) propone correzioni a W3.2. La
"W3.3" (TP long, ETH 12,5%) è già stata verificata e non adottata (lezione 141) e resta fuori. Qui si provano le altre sei
idee, come UNA famiglia di 6 ipotesi (Holm m = 6 sui p-value). Se una variante passa tutti i criteri si propone all'utente;
nessuna modifica al tool in questo ciclo.

## 2. Cosa è già noto (e quindi non è una scoperta di questo studio)
- Numeri dichiarati dalla revisione: soglie di distribuzione dimezzate → BTC dal 2018 299.641 $, MAR 1,38 (W3.2 284.654 $,
  MAR 1,22); raddoppiate "peggiorano il senza-migliore (82.421 $)"; stop ancorato all'ingresso "non cambia lo storico".
- Lezione 141: spostare l'esecuzione di 4–24 ore cambia il capitale finale di W3.2 di ±15% (MAR 1,11–1,49): differenze più
  piccole sono rumore. Eccesso short: 6 eventi su 6 positivi ma tutti dentro il campione d'origine (lezione 139).
- Precedenti contrari nel repo, da tenere come attesa a priori: bloccare ingressi di W3.2 costa (132, vicino a H1 e H4a);
  "non inseguire dopo una settimana > 2 ATR" e uscite su flusso negativo salvano un caso e costano sul resto (88); size
  sull'equity e stop più stretti non funzionano (60, vicino a H5 e H3). Motivo nuovo per riprovarle: sono le correzioni
  indicate da una revisione indipendente, con definizioni diverse e criteri più severi.
- Copertura dei dati vista in fase 1 (solo date, nessun rendimento): nel frame lungo BTC il flusso esiste dal 27/11/2017
  (proxy CVD spot fino al 04/2020), il funding dal 01/01/2020, `funding_z` dal 05/04/2020; ETH parte dal 01/09/2019.
  Conseguenze: prima del 2020 la distribuzione non scatta mai (H2 non può cambiare il 2018–19); la finestra 2018–20 non
  esiste per ETH (ETH si valuta da inizio dati e dal 2021).
- In fase 1 sono stati eseguiti sui dati reali SOLO i controlli a modifiche spente/inerti (stampa identico/diverso).

## 3. Dati
- BTC ed ETH giornalieri e orari: `research/w33_verifica/dati` (taglio 07/12/2026, già committati; non riscaricati).
- H6: `dati/bitstamp_btcusd_1d.csv.gz`, candele giornaliere BTC/USD Bitstamp 18/08/2011 → 31/12/2017 dall'API pubblica
  Bitstamp (`dati.py`, log in `dati/log.txt`): 2.328 giorni, nessun giorno mancante, 33 giorni a volume zero (30 nel 2011, 3 a gennaio 2015 con la borsa ferma: candele piatte), chiusure
  identiche alla parte Bitstamp 2014–2017 del frame lungo del repo. Solo prezzi: flusso e funding non esistono.

## 4. Motore e controllo d'identità
`motore.py` estende per ereditarietà `research/w33_verifica/motore.py` (ritardi, slippage, blocchi, evento short restano
quelli) e riscrive ingresso, ciclo giornaliero, evento e chiusura per aggiungere le modifiche, tutte spente per default.
`identita.py` (output `identita.txt`): 60 controlli su dati reali a modifiche spente o inerti (BTC dal 2018 e dal 2021, ETH da
inizio dati e dal 2021) tutti identici a `radar.weekly.simulate`; 16 prove su dati SINTETICI dei rami attivi (uguaglianza con
il motore di w33_verifica sui rami ereditati; per ogni ramo nuovo una proprietà ricalcolata in modo indipendente). `esegui.py`
è stato provato per intero solo su dati sintetici (NPL = 3, output nella scratchpad). `esegui.py` ripete il controllo come
primo passo e si ferma se fallisce.

## 5. Ipotesi, regole meccaniche e varianti (8 varianti + 1 studio di eventi; non se ne aggiungono altre)
Oggi W3.2 usa il flusso (media di 3 giorni di pf14z, ritardata di un giorno, letta la domenica) in due punti: ingresso (long
se > 0, short se < 0) e uscita per distribuzione (long: funding medio 7 g > +0,0009 e flusso < 0; short: funding < −0,0003 e
flusso > 0). Il flusso da solo non fa mai uscire.

| | Regola (tutto il resto come W3.2) | Vicini (C3) | Informativi (non decidono) |
|---|---|---|---|
| **H1** | Banda h = 0,2 sul flusso: ingresso long solo con flusso > +h (short < −h); la distribuzione richiede flusso < −h (long) / > +h (short) | h 0,1 · 0,3 | solo ingresso; solo uscita |
| **H2a** | Soglie di distribuzione dimezzate: +0,00045 / −0,00015 | ×0,4 · ×0,6 | ×0,25 · ×0,75 · ×2 |
| **H2b** | Distribuzione su z-score: long se `funding_z` ≥ +2, short se ≤ −2 (z-score 180 g del funding medio 7 g, colonna di `radar/features.py`, ultimo valore della settimana); condizione sul flusso invariata | z 1,5 · 2,5 | – |
| **H3a** | Trailing = miglior chiusura − 2,5 × ATRw noto nel momento in cui la miglior chiusura si aggiorna (se si aggiorna di domenica vale l'ATRw della settimana appena chiusa); cricchetto invariato | moltiplicatore 2,0 · 3,0 con la stessa regola | W3.2 con moltiplicatore 2,0 · 3,0 |
| **H3b** | Trailing = miglior chiusura − 2,5 × ATRw della settimana del segnale, per tutto il trade; cricchetto invariato | come H3a | – |
| **H4a** | All'esecuzione l'ingresso salta se \|prezzo di esecuzione grezzo − chiusura del segnale\| > 0,5 ATRw (del segnale), in entrambe le direzioni; la domenica dopo la regola decide di nuovo | 0,25 · 1,0 ATRw | solo se il prezzo si è mosso nella direzione del trade |
| **H4b** | Stop iniziale = prezzo d'ingresso eseguito (con slippage) − lato × 2,5 ATRw, invece che dalla chiusura del segnale; esposizione invariata | nessuno (C3 non applicabile) | anche l'esposizione calcolata sul prezzo eseguito |
| **H5** | Dopo 2 stop consecutivi in perdita il rischio allo stop dei nuovi ingressi passa da 25% a 12,5%, finché un trade chiude in utile | dopo 1 stop · dopo 3 | – |
| **H6** | Eccesso short (A1,5 \| B3 delle lezioni 139/141, 50% all'apertura successiva) su campione fuori da quello d'origine | – | solo A1,5; solo B3; test S |

Definizioni e ambiguità risolte ORA:
- **H1.** "Mantenimento finché > −h" è applicato dove il segno del flusso decide oggi un'uscita, cioè nella distribuzione. NON
  si aggiunge un'uscita nuova sul solo flusso (già esclusa, lezione 88) e NON si usa uno stato a memoria (flusso "positivo"
  finché non scende sotto −h): l'ingresso richiede il valore corrente oltre la banda.
- **H2.** Stessa convenzione di W3.2 sul dato della domenica. `funding_z` è NaN prima del 05/04/2020: nessuna distribuzione.
- **H3.** Il moltiplicatore dello stop iniziale resta 2,5 anche nei vicini; lo stop non si allenta mai (cricchetto di W3).
- **H4.** A ritardo 0 il lunedì apre ≈ alla chiusura della domenica: le due varianti sono quasi inerti per costruzione. Si
  valutano perciò al **ritardo primario di 8 ore** (lunedì 08:00 UTC, mattina italiana), contro W3.2 eseguita con lo stesso
  ritardo; C4 le controlla su tutti i ritardi. Prezzo di esecuzione = apertura dell'ora (orarie spot Binance riscalate
  sull'apertura giornaliera, come in w33_verifica). Approssimazione ereditata: nel giorno d'ingresso ritardato lo stop si
  controlla sull'intera giornata.
- **H5.** "Stop" = trade chiuso per stop iniziale o trailing con P&L del trade < 0 (definizione di `radar/guard.py`); un trade
  chiuso in altro modo azzera il conteggio; il rischio torna al 25% solo dopo un trade con P&L > 0. Vale per long e short.
- **H6.** Prima del 27/11/2017 il flusso non esiste: gli short "tipo W3.2" si generano con **W3.2 senza filtro di flusso e
  senza distribuzione** (test primario P: regime + EMA21w + F1 per i long, regime + EMA21w per gli short; i long si simulano
  perché occupano la posizione, ma si valutano solo gli short) sul frame Bitstamp dal 18/08/2011 al 31/12/2017, costi di
  W3.2 (perp 0,05%, slippage 0,1%, funding 0; il perp allora non esisteva). È un test DIVERSO da W3.2 vera (senza flusso
  W3.2 fa più trade e peggiori) e va letto così. Test secondario S, solo informativo: nessun long, short a ogni chiusura
  settimanale sotto la EMA21w, stesse uscite. Evento, per trade short chiuso: Δlog = log(1 + P&L con la vendita del 50%) −
  log(1 + P&L senza). Lo short eventualmente aperto a fine campione è escluso. Episodi distinti = eventi a più di 30 giorni
  l'uno dall'altro.

## 6. Criteri (fissati ora)
Metriche: 10.000 $, costi di W3.2 (spot 0,1%/lato, perp 0,05%/lato + funding reale, slippage 0,1%), capitale finale, CAGR, DD
giornaliero, MAR = CAGR/|DD|, trade, WR; posizione aperta chiusa all'ultima chiusura con commissione. BTC: curva continua dal
01/01/2018 (primaria) e da flat dal 01/01/2021; ETH: da inizio dati (01/09/2019) e dal 01/01/2021; buy & hold di confronto.
"W3.2" di confronto = W3.2 con lo stesso ritardo e lo stesso slippage della variante.

Per **H1–H5** una variante PASSA solo se supera tutti i criteri applicabili, su BTC dal 2018 salvo dove indicato:
- **C1 finestre** 2018–20, 2021–23, 2024→07/12/2026 (curva continua rinormalizzata; confrontate SEMPRE, anche senza eventi):
  "migliora" = MAR ≥ +0,02 oppure DD meno profondo di ≥ 1,0 punto con capitale ≥ 97% di W3.2; "peggiora" = non migliora e
  (MAR ≤ −0,02 oppure DD più profondo di ≥ 1,0 punto); altrimenti "uguale". Servono ≥ 2 "migliora" e 0 "peggiora".
- **C2 senza il migliore**: togliendo (nessun ingresso fra segnale e uscita, in entrambe) (i) il trade migliore di W3.2 e (ii)
  l'episodio che contribuisce di più alla variante (episodio = unione degli intervalli segnale→uscita sovrapposti dei trade di
  W3.2 e della variante; contributo = variazione di log equity variante − W3.2), MAR variante ≥ MAR W3.2 in entrambe. Se non
  esiste un episodio favorevole alla variante C2 non passa.
- **C3 vicini**: tutti i vicini con MAR ≥ W3.2 e MAR variante − mediana dei vicini ≤ 0,10.
- **C4 esecuzione**: MAR variante > MAR W3.2 in TUTTE le 15 celle ritardo 0/4/8/12/24 h × slippage 0,1/0,3/0,5% (per H4a e H4b
  a ritardo 0 basta ≥).
- **C5 ETH** da inizio dati: MAR non inferiore di oltre 0,02 e DD non peggiore di oltre 1,0 punto.
- **C6 placebo** (1000 ripetizioni, seme 20261209 + indice; statistica = MAR BTC dal 2018; p = (1 + n. placebo con MAR ≥
  variante) / 1001): serve p grezzo ≤ 0,05 E p dell'ipotesi ≤ 0,05 dopo Holm (m = 6).
  H1: nella banda la GRANDEZZA del flusso è presa dalla serie ruotata circolarmente di un numero casuale di giorni (≥ 90), il
  segno resta vero. H2a/H2b: la serie di funding (media 7 g / `funding_z`) è ruotata allo stesso modo, soglie e flusso veri.
  H4a: si salta lo stesso numero di ingressi, scelti a caso fra i segnali eseguiti da W3.2 a 8 ore. H5: si dimezza lo stesso
  numero di ingressi, scelti a caso. H3a, H3b, H4b: nessun placebo sensato costruibile → C6 non applicabile (dichiarato come
  limite nel verdetto). Variante identica a W3.2 → nessun placebo.
- **C7 numerosità**: trade che cambiano su BTC dal 2018 = trade di W3.2 senza un trade identico nella variante (stesso
  segnale, ingresso, uscita, motivo, P&L) + trade nuovi della variante che non si sovrappongono a quelli (un rientro la
  settimana dopo un ingresso saltato non si riconta). Se < 6 la variante è al massimo "IPOTESI"; 0 = "INERTE". Elenco
  completo in `trade_cambiati.csv`; ETH contato a parte.
- **C8 pari drawdown** (solo se il DD della variante è meno profondo di ≥ 1,0 punto): CAGR variante > CAGR di W3.2 con
  rischio uniforme (griglia 10–25%) interpolato allo stesso DD; fuori griglia = non passa.
Verdetti: PASSA (tutti i criteri applicabili e ≥ 6 trade cambiati) · IPOTESI (tutti i criteri ma < 6 trade) · RESPINTA
(almeno un criterio fallito) · INERTE.

**Holm (m = 6).** p dell'ipotesi = min(1, k × p minimo delle sue k sotto-varianti) (H2, H3, H4: k = 2; senza placebo p = 1);
i sei p (H1…H6) si ordinano e si correggono con Holm a m = 6 fisso.

**Riproduzione (H2a).** "Riprodotto" se BTC dal 2018 con soglie dimezzate dà capitale entro ±3% di 299.641 $ e MAR entro ±0,05
di 1,38. Se non si riproduce, la causa si cerca solo come ipotesi dichiarata.

**H6** (test primario P; il test S non decide): CONFERMATA fuori campione solo se eventi chiusi ≥ 6 in ≥ 6 episodi distinti,
Δlog > 0 in ≥ 2/3 degli eventi, media > 0 e p ≤ 0,05 (grezzo e dopo Holm) contro la vendita del 50% all'apertura dopo un
giorno casuale dello stesso trade (uniforme fra il giorno dopo l'ingresso e il giorno prima dell'uscita; 1000 ripetizioni;
statistica = media dei Δlog; il placebo usa la durata nota del trade: in parte meccanico, come nelle lezioni 139 e 141). Con
meno di 6 eventi/episodi: "campione insufficiente, resta ipotesi". Anche se confermata, la prova riguarda segnali senza
flusso su un mercato del 2012–2017: la decisione resta all'utente e alla raccolta dal vivo prevista dalla lezione 141.

## 7. Cosa conta come deviazione
Qualsiasi modifica dopo il commit a: definizioni e parametri della sez. 5, criteri e soglie della sez. 6, ritardo primario,
semi, elenco dei vicini, dati, codice del motore o di `esegui.py` (anche correzioni di errori). Ogni deviazione si scrive in
`RISULTATI.md` sotto "Deviazioni" e si committa PRIMA di rilanciare. Analisi aggiunte dopo aver visto i risultati sono
"diagnostica non preregistrata" e non possono cambiare un verdetto in positivo.

## 8. Esecuzione (fase 2, dopo il commit)
`python3 research/margini_w32/esegui.py` (ordine fisso: identità → riferimento → riproduzione H2a → H1 … H5 → H6 → Holm e
verdetti; stima: 10–20 minuti). Output: `risultati.txt`, `tabella.csv`, `finestre.csv`, `trade_cambiati.csv`, `vicini.csv`,
`griglia.csv`, `placebo.csv`, `h6_eventi.csv`, `verdetti.csv`; poi `RISULTATI.md` (tabelle, deviazioni, verdetti, lezione
proposta) e `README.md`.
