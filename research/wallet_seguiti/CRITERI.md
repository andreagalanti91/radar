# Wallet seguiti · criteri fissati prima di guardare i risultati · 04/12/2026

Wallet di riferimento (indicato dall'utente): `0x2fcb6898d5a0623de19c3691904927685014c4d8` (Hyperliquid).
Fonte: API pubblica di Hyperliquid (stessi dati di Hyperdash). Nessuna lettura automatica del sito Hyperdash.

## Parte 1 · ricostruzione e analisi del wallet di riferimento (descrittiva)
- Operazione = da posizione zero a posizione zero sulla stessa moneta (aggiunte e riduzioni dentro l'operazione).
- "Pensiero" = comportamenti ripetuti misurati sui dati; "mosse future" = ordini in attesa e comportamento tipico con la sua
  frequenza storica. Niente previsioni.
- Si riporta sempre: quanto del risultato dipende dalle 3 operazioni migliori, il risultato per mese, per moneta e per lato,
  depositi e prelievi separati dal risultato.

## Parte 2 · ricerca di 2 wallet simili (criteri dell'utente: poco drawdown, buon P&L, poche mosse ma buone)
Universo: classifica pubblica di Hyperliquid più gli indirizzi già noti a `radar/scout.py`.
Filtri (tutti):
1. Valore del conto ≥ 250.000 $.
2. Storia ≥ 180 giorni dalla prima esecuzione disponibile.
3. Risultato totale positivo; risultato degli ultimi 30 giorni non peggiore di −5% del conto.
4. Calo massimo ≤ 25%, misurato sulla storia del risultato rispetto al valore del conto (depositi e prelievi esclusi).
5. Poche mosse: ≤ 30 aperture di operazione al mese negli ultimi 90 giorni e durata mediana ≥ 2 giorni.
6. Non un market maker o un bot: volume mensile ≤ 20 volte il valore del conto.
7. Leva effettiva (esposizione / conto) ≤ 3 al momento della verifica.
8. Non un vault; non un conto collegato al wallet di riferimento.
Classifica: risultato totale / calo massimo in dollari; a parità, storia più lunga. Si scelgono i primi 2 e si elencano 3 riserve.
Preferenza dichiarata (non filtro): operatività anche su BTC ed ETH, long e short.
Avvertenza da riportare: la classifica contiene solo chi ha vinto finora (selezione dei sopravvissuti); un wallet scelto così
non è una prova di metodo. Uso previsto: contesto, mai segnale per W3.2. Nessun avviso Telegram.

## Parte 3 · filtri aggiunti dopo il primo esito · 04/12/2026 (scritti prima di ricalcolare la classifica)
Dichiarazione: questi filtri NON sono pre-registrati rispetto al primo esito (`simili/SIMILI.md`): nascono da due difetti
visti nei primi 5 della classifica (un conto con una sola operazione che conta; tre detentori di spot il cui risultato sui
perp è negativo). Sono scritti e salvati prima di ricalcolare; delle misure usate qui sotto, al momento della scrittura
conosco il valore solo per i 6 conti della tabella di SIMILI.md (risultato dai perp) e per nessuno (operazioni chiuse).
Soglie tonde, scelte senza provarle.
9. Il risultato viene dal trading in perp: risultato dai perp positivo e ≥ 50% del risultato totale (`perp_pnl_all / pnl_all`).
10. Abbastanza operazioni per distinguere il metodo dal caso: almeno 5 operazioni chiuse nei dati disponibili (`n_ops_closed`,
    esecuzioni degli ultimi 90 giorni o le ultime 2.000).
Non aggiunto: un filtro sul capitale medio (conto quasi vuoto fino a poco prima). La storia del valore del conto non è nei
dati salvati e il caso che voleva escludere ha una sola operazione che conta: lo esclude già il filtro 10.
Classifica invariata (risultato totale / calo massimo in dollari; a parità, storia più lunga): i primi 2 fra chi passa gli
8 filtri della Parte 2 più il 9 e il 10; 3 riserve. La preferenza BTC/ETH resta una preferenza: se nessuno dei primi 2 opera
su BTC o ETH, si indica a parte il primo in classifica che lo fa (quota BTC/ETH ≥ 30% del volume, long e short), senza
sostituire i due scelti. Si riporta anche l'esito con la soglia del filtro 10 a 3 e a 10 operazioni, per mostrare quanto
la scelta dipende dalla soglia.

## Parte 4 · validità giornaliera dei wallet seguiti e sostituzione · 09/12/2026 (fissata prima di calcolare l'esito di oggi)
Dichiarazione: soglie tonde, scritte prima di eseguire il controllo sui dati reali e senza provarle. Al momento della
scrittura conosco solo il riepilogo del 05/12 in `data/seguiti/elenco.json` (valore, leva e serie del conto dei tre
wallet) e il fatto segnalato che il conto del Wallet 1 è passato da 3,63 a 2,51 M$ fra il 02/12 e il 05/12; nessuna delle
misure qui sotto (rendimenti, cali, ritmo, quota BTC/ETH) è stata calcolata. Codice: `radar/seguiti_check.py`;
esito: `data/seguiti/validita.json`. Uso: contesto, mai segnale per W3.2.

### 4.1 Fonte e misure (una per giorno, Europe/Rome)
Fonte: i file di `radar/seguiti.py` (`data/seguiti/<indirizzo>.json` ed esecuzioni `_fills.csv.gz`). Se il file ha più di
36 ore si legge una sola volta `portfolio` per quel wallet; se anche così mancano i dati, il giorno è «dati non
aggiornati»: lo stato resta quello di prima e il giorno non conta per l'isteresi.
- **M1 Rendimento time-weighted a 30 e 90 giorni**: indice Modified Dietz sulla serie giornaliera del conto intero
  (`serie.conto`: valore e risultato cumulato), come `radar/scout.py` (`md_return`, `index_of`). Il flusso di ogni
  intervallo è Δvalore − Δrisultato: depositi, prelievi e invii verso HyperEVM sono neutralizzati. Prima dell'inizio
  del monitoraggio i punti sono radi (settimanali): i cali dentro la settimana non si vedono (come A4 della Parte 2).
- **M2 Calo massimo time-weighted a 90 giorni** sullo stesso indice, confrontato con il **calo di riferimento** del
  profilo di scelta (4.2).
- **M3 Variazione del conto a 7 giorni scomposta**: Δvalore = risultato + flussi esterni (somma delle voci
  `flussi.voci` con classe «esterno» nei 7 giorni; se il registro non c'è, Δvalore − Δrisultato). Così un calo del
  conto si legge come perdita o come prelievo.
- **M4 Inattività**: giorni dall'ultima esecuzione perp; posizione aperta = esposizione ≥ 1% del conto.
- **M5 Stile, sugli ultimi 90 giorni**: leva effettiva = esposizione / valore del conto intero (mediana dei controlli
  degli ultimi 7 giorni, una misura istantanea è rumorosa); aperture al mese = aperture visibili (non polvere) / 3;
  durata mediana delle operazioni chiuse (non polvere); quota BTC/ETH = volume perp su BTC ed ETH / volume perp.
- **M6 Liquidazioni** negli ultimi 7 giorni: valore delle esecuzioni con `liq` = 1 rispetto al conto.

### 4.2 Profilo di scelta (dalla ricerca del 04/12, `simili/profili.csv`)
| Wallet | Scelto per | Calo di riferimento | Aperture/mese | Durata mediana | Leva sul conto intero | Quota BTC/ETH |
|---|---|---|---|---|---|---|
| 1 `0x2fcb…` | scelta dell'utente | 15,2% (ultimi 365 g: la storia intera, 67,9%, non descrive il profilo scelto) | 2,3 | ≥ 98 g | 0,04 | 35% |
| 2 `0x1271…` | Parte 2, il più simile al riferimento | 24,5% | 5,7 | 3,9 g | 0,16 | 0% |
| 3 `0x21ea…` | Parte 2, preferenza BTC/ETH | 24,9% | 6,0 | 11,1 g | 1,54 | 67% |
Un wallet aggiunto in futuro porta il suo profilo in `elenco.json` (`profilo_scelta`), misurato con cerca.py.

### 4.3 Condizioni (livelli: osservare < invalida < grave)
| Misura | da osservare | invalida (vale con l'isteresi) | grave (subito) |
|---|---|---|---|
| M1 rendimento | 30 g < −5% (filtro 3) oppure 90 g < 0 | 90 g ≤ −10% oppure 30 g ≤ −15% | — |
| M2 calo 90 g | ≥ calo di riferimento | ≥ max(1,5 × riferimento; 25%) | ≥ max(2 × riferimento; 40%) |
| M3 conto | prelievi netti a 7 g ≥ 50% del conto di 7 giorni prima | conto < 250.000 $ (filtro 1) per perdite | conto < 250.000 $ e i prelievi a 7 g bastano a spiegarlo (valore + prelievi ≥ 250.000 $) |
| M4 inattività | nessuna esecuzione da ≥ 30 giorni | nessuna esecuzione da ≥ 60 giorni e nessuna posizione aperta | — |
| M5 stile | una sola dimensione fuori profilo | due o più dimensioni fuori profilo | — |
| M6 liquidazioni | liquidato < 10% del conto | — | liquidato ≥ 10% del conto |
Dimensioni di stile fuori profilo (M5): leva > max(3 × profilo; profilo + 1) oppure > 3 (filtro 7); aperture al mese >
max(3 × profilo; profilo + 5) oppure > 30 (filtro 5); durata mediana < max(2 giorni; profilo / 4) (filtro 5), con almeno
3 operazioni chiuse nei 90 giorni; quota BTC/ETH che si scosta dal profilo di ≥ 40 punti, oppure < 15% per un wallet con
profilo ≥ 30%. Una dimensione senza dati (es. nessuna esecuzione in 90 giorni) non conta: la copre M4.
Un prelievo sotto le soglie di M3 non cambia la validità: si riporta soltanto (M3 scompone la variazione).

### 4.4 Stati e isteresi
- Livello del giorno = il più alto fra le condizioni. Stati pubblicati: **valido**, **da osservare**, **non più valido**.
- Si passa a «non più valido» subito con una condizione grave, oppure con livello «invalida» in 3 giorni misurati
  consecutivi (i giorni senza dati non contano e non interrompono la serie).
- Da «non più valido» si esce solo dopo 3 giorni misurati consecutivi senza condizioni invalida o grave.
- Da «valido» a «da osservare» subito; da «da osservare» a «valido» dopo 3 giorni misurati consecutivi senza condizioni.
- Ogni stato porta il motivo (le condizioni del giorno in parole) e la data da cui vale.

### 4.5 Proposte (nessuna sostituzione automatica: decide l'utente)
- Quando un wallet è «non più valido» si cercano candidati con i 10 filtri delle Parti 2 e 3, con dati del giorno, sui
  conti arrivati alla fase 2 della ricerca più recente (`simili/dati/fase2.json`): chi passava tutti i filtri o ne
  mancava uno solo fra 3, 5 e 7; al massimo 40 conti in ordine di classifica per stare nel limite di tempo del passo. L'universo intero si rinnova a
  mano con `cerca.py`.
- Esclusi: i wallet già seguiti, i vault e i conti collegati (filtro 8), i candidati già proposti e non scelti negli
  ultimi 30 giorni.
- Ordine: la classifica della Parte 2 (risultato totale / calo massimo in dollari; a parità, storia più lunga). Se il
  wallet da sostituire era stato scelto anche per BTC/ETH (quota del profilo ≥ 30%), prima i candidati con quota BTC/ETH
  ≥ 30% e operazioni long e short, poi gli altri, segnati come tali.
- Si propongono i primi 3, ciascuno con il confronto con il wallet da sostituire sulle stesse misure (conto, rendimento
  30/90 g, calo, aperture al mese, durata mediana, leva, quota BTC/ETH). Una proposta resta attiva 7 giorni o finché
  l'utente cambia `elenco.json`; dopo 7 giorni, se il wallet è ancora «non più valido», se ne calcola una nuova.
- Un candidato proposto e non scelto non si ripropone per 30 giorni dalla proposta.
- Avvertenza invariata: selezione dei sopravvissuti; un candidato non è una prova di metodo.

### 4.6 Avviso Telegram
- Solo se lo stato pubblicato di almeno un wallet è diverso dall'ultimo avvisato, oppure c'è una proposta nuova. Un
  messaggio unico per tutti i wallet, al massimo uno per giorno (Europe/Rome).
- Notte 23:00–07:00 Europe/Rome: nessun invio; l'avviso resta in attesa e parte al primo giro dopo le 07:00, ricalcolato
  (se lo stato è tornato quello avvisato, non parte).
- Primo avvio (nessun `validita.json`): stati registrati in silenzio, nessun messaggio.
- Formato comune di `radar/telegram.py` (head, details, foot, esc, usd).
