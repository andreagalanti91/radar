# PREREG · Uscite ideali per proteggere il profitto di W3.2 · 21/12/2026

Scritto PRIMA di qualsiasi rendimento di variante. Va committato insieme al codice (`ui_dati.py`, `ui_engine.py`, `ui_stat.py`,
`ui_varianti.py`, `ui_sintetico.py`, `ui_run.py`, `test_ui.py`; lezione 132) prima della fase 2, che si lancia una sola volta con
`python3 -I research/uscite_ideali/ui_run.py --fase2` (il comando rifiuta di partire se uno di questi file non è committato o è
modificato, e se `risultati.txt` esiste già). Regole, parametri, vicini, criteri e statistiche non si cambiano dopo: ogni
correzione va in un ADDENDUM committato prima di rilanciare. W3.2 (`radar/weekly.py`) non si tocca; una regola che passa si
presenta all'utente e al più entra nel registro sulla carta. Gli short aperti (BTC dal 16/11 a 65.286 $, ETH dal 09/11 a
2.125 $) non sono toccati dallo studio: i dati si fermano al 24/11/2026 e lo studio non produce indicazioni su quelle posizioni.

## 1. Richiesta dell'utente (21/12/2026)
«Fare un check su questa strategia dove non prende profitto e non esce praticamente mai… approfondire un'uscita ideale o più
uscite ideali per proteggere il take profit. Prova tutte le varianti. Cerca nuove varianti. Backtesta, apprendi e decreta un
risultato.» Obiettivo «via di mezzo»: proteggere il guadagno accettando al più il 10% di capitale in meno.

## 2. Cosa è già noto e attesa a priori
- Già respinte su BTC/ETH: TP fissi totali o a metà e trailing 1,5 ATRw dopo +10% (lezione 109, 0/8); uscite parziali a livelli
  fissi (73, 135); stop a scalini, limite di restituzione, uscite dai dati (135, 0/14: FLOW non batte «metà 30 giorni dopo +15%»
  né un giorno a caso sulle stesse operazioni); prese su eccesso di velocità o distanza dalla EMA21 (139, 0/11); TP long 50% a
  +2,5R (141); cascata a favore (116). «Eccesso short» resta ipotesi (141: 6 eventi, 4 episodi). Registro sulla carta in corso:
  F3-M50, META-30G, F4-FLOW (`radar/uscite_carta.py`).
- Motivi nuovi per riaprire: (1) **potenza**: le alt dello scanner con gli stessi segnali e lo stesso motore danno 1.733
  operazioni di W3.2 (955 finestre con guadagno massimo ≥ 10%) contro 38 di BTC+ETH; ogni regola già vista si rifà su un
  campione mai usato; (2) famiglie mai provate: tetto alla restituzione dopo soglie alte, uscita veloce in profitto (EMA10,
  incrocio MACD), trailing che si stringe o accelera, protezione con opzioni, uscita a tempo, prese in multipli R, combinazioni;
  (3) un confronto principale non meccanico (§7: la riduzione di DD e restituzione è automatica per qualunque uscita).
- **Attesa a priori (dichiarata):** nessuna variante batte W3.2 sul capitale su BTC/ETH; alcune riducono restituzione e calo
  massimo con un costo; è probabile che nessuna superi tutti i criteri (Holm sul confronto principale ha poca potenza per
  effetti moderati, §9). Un esito «nessuna passa» è un risultato, non un fallimento.

## 3. Dati, universo e campioni
- **Principali** (frame congelati al 24/11/2026, gli stessi delle lezioni 132–142 e di research/uscite): BTC dal 01/01/2018
  (`research/w32_ufficiale/f_lungo.csv.gz`, «BTC18»), BTC dal 01/01/2021 (`f_tool.csv.gz`, «BTC21»), ETH dal 11/01/2021
  (`research/w32_asset2`, «ETH21»). Riproduzione di W3.2 (`verifica.txt`): 242.755 / 84.820 / 39.572 $ = riferimento
  ufficiale, scarto 0,00 $ su ogni giorno dell'equity.
- **Alt (conferma per potenza):** le 127 monete di `radar/scanner_universo.json` diverse da BTC/ETH, file seme di
  `research/w32_asset2/crypto/data` (Binance spot/perp/funding, storia dal 01/09/2019, fine = ultimo giorno del perp ≤ 24/11/2026),
  test dal giorno `completa_da` di `universe.csv` (o dal campo `da` dello scanner se più tardi). Filtri fissati ora: almeno 365
  giorni di test; liquidità = mediana del volume giornaliero del perp in dollari sul periodo di test ≥ 5 M$ (filtro di universo,
  non nel tempo: stesso per variante e W3.2). Esito del filtro (`conteggio.txt`): **94 alt incluse** (escluse 18 per test < 365
  giorni, 13 per liquidità, 2 senza inizio), inizio dal 01/06/2020 al 03/11/2025 (mediana 19/07/2021), 1.954 giorni mediani.
  Sensibilità finale: universo «tutte» (valutabili e brevi di `universe.csv`, anche delistate; 108 incluse con gli stessi filtri).
- **Motore per le alt:** identico a W3.2 (stessi segnali con il pf14z del perp Binance, stesso rischio 25%, trailing 2,5 ATRw,
  costi di W3.2: long come spot 0,1% per lato anche dove lo spot non c'è, short in perp 0,05% per lato con il funding Binance del
  file — buchi riempiti al più 3 giorni, poi zero — e slittamento 0,1%). Riproduzione: scarto 0,00 $ su tutte le 94 alt (1.733
  operazioni incluse le aperte; 1.785 con BTC/ETH). Sensibilità finale: slittamento 0,5% sulle alt (anche per W3.2).
- **Fonti delle uscite:** flusso perp come la definizione F4-FLOW (aggregato Binance+Bybit+OKX `research/uscite/regole.flusso_aggregato`
  per BTC/ETH, pf14z del frame dove manca e per le alt; giorni-segnale identici a `regole.segnali`, `verifica.txt`); funding del
  frame; DVOL Deribit giornaliero `research/opzioni_direzione/dati/dvol_{BTC,ETH}_1D.csv` dal 24/03/2021 (già nel repo, nessun
  download; prima di quella data e sulle alt le varianti con opzioni non agiscono); ATR giornaliero di Wilder a 14 giorni.
- **Campioni.** Principali: BTC21, ETH21, BE21 (BTC21 + ETH21, due conti da 10.000 $ sommati), ALT (indice equipesato delle alt
  ribilanciato ogni giorno: rendimento del giorno = media delle alt attive). Sviluppo S = fino al 31/12/2023, prova P = dal
  01/01/2024 al 24/11/2026 (fette della corsa continua, ribasate al giorno prima: mai ripartire da flat, lezione 135), per
  BTC21, ETH21, BE21 e ALT. Anni non visti: BTC 2018–2020 (fetta della corsa dal 2018, «BTC18-NV») e BTC18 intero. Nessun
  parametro si sceglie su S: «sviluppo/prova» serve solo a vedere la stabilità nel tempo.
- **Già visto prima del congelamento (dichiarato):** (1) `verifica.txt`: solo scarti del motore contro radar.weekly, research/uscite
  (F1-G1, F2, F3-M50, F3-T50, F4-FLOW, F0) e research/tp_capitolazione (eccesso) sui frame reali: tutti 0 (eccesso ≤ 1e-10 $);
  (2) `conteggio.txt`: universo, operazioni e finestre di W3.2, quante finestre tocca ogni variante (nessun capitale, DD o
  restituzione di variante), deviazione standard della restituzione di W3.2 per finestra, ICC per trimestre, errore standard del
  ΔDD di W3.2 a rischio 0,225 contro 0,25 (calibratore del rumore, non è una variante d'uscita); (3) prove su mercati sintetici
  (`--sintetico`, `--prova-pipeline`). I numeri di W3.2 e delle 14 regole di research/uscite erano già pubblici.

## 4. Motore ed esecuzione (`ui_engine.py`)
- Ciclo giornaliero di `radar.weekly.simulate` con costanti e funzioni importate (weekly_bars, exposure, _decide): con la regola
  vuota coincide al centesimo (test su mercati sintetici e `verifica.txt` sui frame reali). Percentuali sul prezzo d'ingresso
  eseguito; quote della quantità iniziale; long e short a specchio; «guadagno in chiusura» G = miglior chiusura dall'apertura
  d'ingresso (come il trailing di W3.2).
- Ordine nel giorno: (1) apertura: ordine settimanale di W3.2 (uscita o ingresso), poi ordini della regola decisi alla chiusura
  precedente, poi uscite forzate del placebo, poi acquisto dell'opzione; (2) nella candela: stop al tocco dal più protettivo
  (W3.2, stop −20%, scalini, tetto, trailing aggiuntivo) al livello o all'apertura se il prezzo apre oltre, poi prese a limite
  al livello o all'apertura se migliore (mai nel giorno di uno stop); (3) chiusura: funding, G, livelli e attivazioni validi da
  domani, scadenza dell'opzione, equity; (4) domenica: ATR ed EMA dell'ultima settimana chiusa, decisione di W3.2, regole
  settimanali; (5) regole giornaliere su chiusura (calendario, dati, eccesso, opzione) se non c'è un'uscita settimanale in sospeso.
  Slittamento 0,1% e commissioni del mercato della posizione su ogni uscita.
- Nessun look-ahead: prezzi fino alla chiusura del giorno, flusso e funding ritardati di un giorno, DVOL della chiusura
  precedente all'acquisto. Test: cambiare i dati da T in poi non cambia nulla prima di T per tutte le 38 varianti e i 76 vicini;
  cambiare massimo, minimo e chiusura di T non cambia gli ordini eseguiti all'apertura di T; il premio dell'opzione non cambia
  se cambia il DVOL del giorno d'acquisto.
- Rientro dopo un'uscita totale aggiunta: «A» = logica di W3.2 invariata dalla domenica successiva (primario, come research/uscite);
  «C» (uscite veloci B05–B08) = come A ma un nuovo ingresso nello stesso verso aspetta una domenica in cui la condizione d'uscita
  si è invertita (chiusura di nuovo oltre la EMA10 dal lato giusto / MACD di nuovo dal lato giusto del segnale; lezione 130:
  un'uscita aggiunta senza il filtro d'ingresso corrispondente crea operazioni di una settimana); «N» = nessun ingresso fino alla
  fine dell'operazione originale di W3.2 (sensibilità).
- Opzioni (B13, B14; solo BTC/ETH): europee, Black-Scholes con tasso 0; volatilità d'acquisto = DVOL della chiusura precedente ×
  1,15 (spread e skew, prudente), di vendita e di valutazione giornaliera = DVOL × 0,95; commissione Deribit 0,03% del sottostante
  (massimo 12,5% del premio) per lato, consegna 0,015%; quantità = quantità della posizione all'acquisto; put per i long, call
  per gli short; rinnovo alla scadenza finché la posizione è aperta (strike ricalcolato); vendita all'uscita totale di W3.2
  (DVOL della chiusura precedente); a scadenza valore intrinseco sulla chiusura.

## 5. Varianti primarie (m = 38; `ui_varianti.py`) — fissate ora
Attivazione del placebo (colonna «att»): le uscite casuali cadono dopo il primo giorno in cui la miglior chiusura dell'operazione
di W3.2 raggiunge quella soglia. Vicini: descrittivi per il criterio f, non nel conteggio di Holm.

| id | Regola | Vicini | att |
|---|---|---|---|
| **A · già provate, rifatte sul nuovo universo** | | | |
| A01 | metà a +15% (limite) — **base da battere** | +10%, +20% | 15% |
| A02 | metà a +30% (C della lezione 73) | +25%, +40% | 30% |
| A03 | 1/3 a +10% e 1/3 a +20% (F1-G1, senza stop −20%) | livelli ×0,75 e ×1,25 | 10% |
| A04 | tutto a +15%, rientro A (lezione 109) | +12,5%, +20% | 15% |
| A05 | scalini A 30% d 10% s 10% (F2 scelto in IS nel ciclo uscite) | (30, 15), (20, 10) | 30% |
| A06 | scalini A 20% d 15% s 10% (esempio dell'incarico 04/12) | (20, 10), (30, 15) | 20% |
| A07 | F3-M50 del registro: stop −20% + metà se restituisce il 50% di G dopo +15% | conserva 60%, 40% | 15% |
| A08 | META-30G del registro: metà all'apertura del 31° giorno dopo la prima chiusura a +15% | 14, 45 giorni | 15% |
| A09 | F4-FLOW del registro: stop −20% + metà dopo 14 giorni di flusso contro (dopo +15%) | 7, 21 giorni | 15% |
| A10 | metà quando il funding medio 7 g (ritardato 1 g) del proprio lato supera il 90° percentile dei 365 g precedenti (short: sotto il 10°), dopo +15% | 80°, 95° | 15% |
| A11 | eccesso short A1,5 \| B3 (lezione 141), metà all'apertura successiva | A2\|B4, A1,25\|B2,5 | — |
| A12 | eccesso A2 \| B4 long e short, metà | A1,5\|B3, A2,5\|B5 | — |
| **B · nuove** | | | |
| B01 | tetto: da G ≥ 20% stop che conserva il 50% di G, tutto, rientro A | att 15%, 30% | 20% |
| B02 | tetto: da G ≥ 30% conserva il 50%, tutto | conserva 40%, 60% | 30% |
| B03 | tetto: da G ≥ 30% conserva il 50%, metà (una volta) | att 20%, 40% | 30% |
| B04 | tetto progressivo: conserva 25% da +20%, 50% da +40%, 75% da +80%, tutto | soglie ×0,75 e ×1,25 | 20% |
| B05 | chiusura settimanale oltre la EMA10 con guadagno in chiusura settimanale ≥ +20%, tutto, rientro C | ≥ 15%, ≥ 30% | 20% |
| B06 | come B05 con ≥ +40% | ≥ 30%, ≥ 50% | 40% |
| B07 | incrocio del MACD settimanale 12/26/9 contro la posizione nella settimana chiusa, con ≥ +20%, tutto, rientro C | MACD 8/21/5; ≥ 30% | 20% |
| B08 | come B07 con ≥ +40% | ≥ 30%, ≥ 50% | 40% |
| B09 | trailing 1,5 ATRw dalla miglior chiusura dopo G ≥ 30% (vale il più stretto, a cricchetto) | k 1,25, 1,75 | 30% |
| B10 | trailing 1,5 ATRw dopo G ≥ 50% | att 40%, 60% | 50% |
| B11 | trailing 3 ATR giornalieri dopo G ≥ 30% | k 2,5, 3,5 | 30% |
| B12 | trailing 3 ATR giornalieri dopo G ≥ 50% | att 40%, 60% | 50% |
| B13 | opzione 10% fuori dal denaro (put long / call short), 30 giorni, da G ≥ 20%, rinnovo | 5%, 15% | 20% |
| B14 | opzione con strike al livello che conserva il 50% di G, 45 giorni, da G ≥ 30%, rinnovo | 30, 60 giorni | 30% |
| B15 | trailing 1,5 ATRw dopo G ≥ 30% sulla sola metà (una volta) | k 1,25, 1,75 | 30% |
| B16 | tetto su chiusura settimanale: G ≥ 30% e chiusura della domenica sotto il 50% di G → tutto al lunedì | conserva 40%, 60% | 30% |
| **C · altre motivate** | | | |
| C01 | metà alla prima domenica dalla 13ª settimana con guadagno in chiusura ≥ +15% (uscita a tempo in profitto) | 9, 17 settimane | 15% |
| C02 | come C01 dalla 26ª settimana | 20, 32 settimane | 15% |
| C03 | metà a +2R (R = distanza dello stop iniziale in % del prezzo d'ingresso) | 1,5R, 2,5R | 2R |
| C04 | metà a +3R | 2,5R, 3,5R | 3R |
| C05 | A01 + B02 sul resto (metà a +15%, poi tetto 30/50 tutto) | metà a +10%, +20% | 15% |
| C06 | A01 + B09 sul resto | k 1,25, 1,75 | 15% |
| C07 | metà alla chiusura oltre EMA10 con ≥ +20% (versione parziale di B05, nessun rientro necessario) | ≥ 15%, ≥ 30% | 20% |
| C08 | metà sull'incrocio MACD 12/26/9 contro con ≥ +20% | MACD 8/21/5; ≥ 30% | 20% |
| C09 | trailing che accelera (Parabolic SAR di Wilder adattato): da G ≥ 20%, −0,2 ATRw a ogni nuova miglior chiusura settimanale, minimo 1,5 | passo 0,1, 0,3 | 20% |
| C10 | trailing 1,5 ATRw dopo un'espansione di volatilità (ATR giornaliero > 2× la mediana dei 90 g precedenti) con G ≥ 20% | 1,5×, 2,5× | 20% |

Motivazioni delle C: uscita a tempo (le operazioni che durano restituiscono di più dal 2023, lezione 135); R multipli (gestione
classica in multipli del rischio iniziale; il W3.3 della lezione 141 usava 2,5R solo long); combinazioni metà-uscita + tetto o
trailing (richiesta esplicita); versioni parziali delle uscite veloci (evitano il problema del rientro); accelerazione tipo SAR
(trailing che si stringe con il tempo e i nuovi massimi, Wilder 1978); espansione di volatilità (climax di fine trend: i
massimi e i minimi di ciclo arrivano spesso con l'ATR che esplode).
Sensibilità descrittive (non giudicate, non in Holm): rientro N per le 19 varianti con uscite totali (A04–A06, B01, B02, B04–B12,
B16, C05, C06, C09, C10); A07 e A09 senza stop −20%; per le varianti «passa» o «resta ipotesi» con le alt: slittamento 0,5% sulle
alt e universo «tutte».

## 6. Metriche (per campione; `ui_stat.py`)
Capitale finale da 10.000 $, rendimento, CAGR, calo massimo giornaliero (mark-to-market), MAR (rendimento/|DD|, come radar.weekly),
CAGR/DD, operazioni, win rate, peggiore operazione (sul capitale dell'operazione), rendimento per anno solare; W3.2 e buy & hold
a fianco; rapporto di capitale con W3.2 e ΔDD = DD variante − DD W3.2 (positivo = calo minore).
**Guadagno restituito** (MFE − risultato), su ciascuna finestra di un'operazione CHIUSA di W3.2 con G ≥ 10% (operazioni aperte
escluse): punti restituiti X = 100 · (picco − fine)/inizio dell'equity di X nella finestra; quota restituita X = punti
restituiti X / guadagno massimo di W3.2 nella stessa finestra (per W3.2 è la quota classica; una variante uscita prima restituisce
0). Si riportano mediana e media; Δrestituzione = mediana W3.2 − mediana variante (positivo = restituisce meno). A fianco la
restituzione per operazione di research/uscite ((MFE al tocco − movimento realizzato)/MFE, mediana e media).

## 7. Criterio «via di mezzo» e verdetti (funzione `giudica`)
Protezione = ΔDD ≥ +3 punti oppure Δrestituzione ≥ +15 punti. «Non peggiore» = ΔDD ≥ −1 e Δrestituzione ≥ −5.
- a. Capitale ≥ 90% di W3.2 su BTC21, ETH21, BE21 e ALT.
- b. Protezione su ALT; su BE21, BTC21 ed ETH21 dove la regola agisce (dove non agisce mai il campione è neutro).
- c. Sviluppo e prova separati (BE21-S, BE21-P, ALT-S, ALT-P): capitale ≥ 90% e protezione non peggiore in ciascuno.
- d. Anni non visti: BTC18-NV e BTC18 intero, dove la regola agisce: capitale ≥ 90% e ΔDD ≥ −1.
- e. Alt per moneta: fra le alt dove la regola agisce (con almeno un'operazione), almeno il 60% con protezione dello stesso segno
  nella misura con cui passa b su ALT (ΔDD se ΔDD ALT ≥ 3, altrimenti restituzione, alt con finestre valide).
- f. Vicini (entrambi): capitale ≥ 90%, ΔDD ≥ −1 e protezione di segno positivo (ΔDD > 0 o Δrestituzione > 0) su BE21-S,
  BE21-P, ALT-S, ALT-P e BE21 (rendimento e protezione in entrambi i campioni, lezione 145).
- g. Senza i 3 migliori: tolte le 3 finestre di W3.2 con il Δlog più alto a favore della variante (aperte incluse) e, per
  BTC/ETH, la finestra che contiene o precede il minimo del calo massimo di W3.2 (lezione 142), rendimenti azzerati in entrambe
  le corse: su ALT e BE21 capitale ≥ 90%, ΔDD ≥ −1, protezione di segno positivo.
- h. Placebo, base casuale nello stesso periodo (lezione 151): stesse azioni (numero e quote per finestra; per le opzioni i primi
  acquisti) in giorni casuali delle stesse finestre di W3.2 dopo la stessa attivazione, stessa gestione del rientro; due modi:
  «indipendente» (giorno uniforme per azione) e «a blocchi» (un numero casuale per settimana solare condiviso da tutte le monete:
  le uscite simultanee restano simultanee). Statistica CAGR/DD di ALT (opzioni: BE21); 200 estrazioni per modo su ALT, 1.000 su
  BE21; p = (1 + #{placebo ≥ variante})/(n + 1); passa se max(p_indip, p_blocchi) ≤ 0,05. È una condizione necessaria in
  congiunzione con le altre (intersezione), non corretta per molteplicità.
- i. Migliore o uguale a A01 «metà a +15%»: CAGR/DD ≥ quello di A01 su ALT e BE21.
- j. Lezione 101: dove ΔDD > 0 (BTC21, ETH21, BE21, ALT), capitale maggiore di W3.2 a rischio ridotto (griglia 0,25 → 0,05 a passi
  di 0,01, stesso rischio su tutte le monete, interpolato) con lo stesso calo massimo.
- k. **Confronto principale e Holm:** Δ(CAGR/|DD|) variante − W3.2 su ALT (opzioni: BE21), bootstrap stazionario appaiato dei
  rendimenti giornalieri (blocchi di lunghezza media 91 giorni, 2.000 ricampionamenti, seme 20261221), p a una coda =
  (1 + #{Δ* ≤ 0})/(B + 1); Holm a passi decrescenti su m = 38, α 0,05; in più Δ(CAGR/DD) > 0 sia in sviluppo sia in prova
  (ALT-S e ALT-P; opzioni BE21-S e BE21-P). Holm anche in sviluppo e in prova (lezione 144): stessi p calcolati su S e su P con
  Holm m = 38, riportati in `verdetti.csv` (descrittivi: nessun parametro si sceglie su S).
  Perché non DD o restituzione: qualunque uscita le riduce meccanicamente. Su 10 universi sintetici senza alcuna struttura
  sfruttabile il test sulla restituzione è «significativo» nel 100% dei casi per A01, B02 e B09, quello sul calo massimo fino al
  30%, mentre Δ(CAGR/DD) non lo è mai (0%) (`ui_run.py --sintetico`). Δ(CAGR/DD) misura se la protezione costa meno di una
  semplice riduzione del rischio (il CAGR/DD non cambia riducendo la dimensione, lezione 101) ed è coerente con j.
- Verdetti: **passa** = a–k tutti veri, regola che agisce su BTC o ETH dal 2021 e non solo con opzioni; **resta ipotesi** = a, b,
  c veri (anche per le opzioni, che non hanno la conferma sulle alt, e per regole che non agiscono mai su BTC/ETH); **respinta**
  = altrimenti. Se più varianti passano si propone quella con il CAGR/DD più alto su ALT; una variante che passa va rifatta su
  candele a 4 ore prima della proposta (lezione 13; addendum separato) e al più entra nel registro sulla carta.

## 8. Robustezza riportata (oltre ai criteri)
Errore standard e IC 95% per blocchi: ΔDD e Δ(CAGR/DD) dal bootstrap stazionario; Δrestituzione media con bootstrap a grappoli
per trimestre d'ingresso (2.000); Δlog del capitale per trimestre solare ricampionando i trimestri; Δlog medio per finestra con
errore standard. Per moneta: rapporto, ΔDD, Δrestituzione, azioni. Rendimento per anno. Sensibilità del §5.

## 9. Potenza (stimata prima; `conteggio.txt`, `--sintetico`)
- Operazioni di W3.2: BTC21 14, ETH21 15, BTC18 23, ALT 1.733 (S 663, P 1.070; 856 long, 877 short); finestre chiuse con G ≥ 10%:
  BE21 25, ALT 955 (≥ 30%: 512; ≥ 50%: 279).
- Restituzione: la quota restituita di W3.2 per finestra ha deviazione standard 105 punti (finestre in perdita) con ICC per
  trimestre 0,05 ed effetto di disegno 2,8. Per vedere 10 punti di differenza media (ρ 0,5, potenza 80%) servono circa 1.900
  finestre a α 0,05 e 4.650 a α 0,05/38; per 15 punti 860 e 2.070. Con ρ 0,75 la metà. BE21 da solo (25 finestre) non basta
  per nessuna; le alt (955) bastano per 15 punti a α 0,05 e per 10 punti solo con correlazione alta. Per questo la restituzione
  entra nel criterio come mediana (effetto), non come test.
- Calo massimo: l'errore standard del ΔDD di W3.2 a rischio 0,225 contro 0,25 è 0,5 punti su ALT e BE21 → effetto minimo
  rilevabile circa 2 punti con α 0,05/38: 3 punti di DD sono misurabili sull'indice.
- Confronto principale Δ(CAGR/DD) (10 universi sintetici × 60 alt, B 2.000): senza effetto 0% di falsi positivi (anche a α 0,05);
  con un effetto forte (A01 quando gli eccessi rientrano: capitale ×1,48, ΔDD +18) 100% a α 0,05/38; con un effetto moderato
  (B02/B09: capitale ×1,07–1,08, ΔDD +2,6/+2,7) 50% a α 0,05 e 0–10% a α 0,05/38. Holm su 38 vede solo effetti forti: un «resta
  ipotesi» con Holm mancato e il resto vero è l'esito atteso per un effetto moderato vero.
- Azioni per variante (finestre di W3.2 toccate): da 18 (A11, eccesso short) a 1.194 (A07) su ALT; su BTC21/ETH21 da 0 (B05, B06,
  C07: non agiscono mai su BTC/ETH dal 2021) a 14. A11 ha 18 azioni sulle alt: poca potenza anche lì.

## 10. Esiti stampati (conteggio anticipato)
- `righe.csv`: (38 varianti + 76 vicini + W3.2 + buy & hold) × 14 campioni (BTC18, BTC18-NV, BTC21/-S/-P, ETH21/-S/-P, BE21/-S/-P,
  ALT/-S/-P) = 1.624 righe; sensibilità 21 regole × 5 campioni = 105 righe; sensibilità finali ≤ 4 righe per variante candidata.
- `prove.csv`: 36 × 4 (ALT principale, BE21, ALT-S, ALT-P) + 2 × 3 (opzioni: BE21, BE21-S, BE21-P) = 150 righe; `per_moneta.csv`: 36 × 94 = 3.384;
  `verdetti.csv`: 38; `anni.csv`: 4 + 36 × 4 + 2 × 3 = 154; `griglia_rischio.csv`: 5 × 21.
- Prove che decidono: 38 test principali (Holm m = 38) con il segno di Δ(CAGR/DD) in S e P; 38 placebo (2 modi, il peggiore);
  criteri a–j sono soglie d'effetto. I p di S e P con Holm (2 × 38) sono descrittivi; quelli di ΔDD e restituzione anche
  (meccanici, §7).

## 11. Comando, file e tempi
- Fase 2: `python3 -I research/uscite_ideali/ui_run.py --fase2` (4 processi; `UI_PROC` per cambiarli). Scrive in
  research/uscite_ideali: `fase2.log` (commit e orari), `righe.csv`, `prove.csv`, `per_moneta.csv`, `verdetti.csv`, `anni.csv`,
  `griglia_rischio.csv`, `risultati.txt`. Poi: README.md con tabella e verdetto, revisione indipendente, lezione 152.
- Altri comandi: `--verifica` (→ `verifica.txt`), `--conteggio` (→ `conteggio.txt`), `--sintetico`, `--prova-pipeline`
  (`UI_PIPE_PIENA=1` per la scala piena); test: `python3 -I research/uscite_ideali/test_ui.py` (26 test, unittest).
- File di fase 1 da committare con questo PREREG: codice (`ui_*.py`, `test_ui.py`), `verifica.txt`, `conteggio.txt`,
  `sintetico.txt`, `prova_pipeline.txt`. Tempi: §13.

## 12. Rischi e limiti dichiarati
- Dati fermi al 24/11/2026 (come i cicli precedenti): gli short aperti entrano nell'equity al valore di quel giorno e sono esclusi
  dalla restituzione; nessuna indicazione operativa su di loro.
- Alt: universo di oggi (sopravvivenza; la sensibilità «tutte» include le delistate), filtro di liquidità sul periodo intero, costi
  di BTC (lo spot può mancare), un solo exchange per flusso e funding. Il vantaggio di W3.2 non si trasferisce alle alt (lezioni
  110–111, 123): qui le alt servono solo a giudicare le USCITE a parità di ingressi, non come strategia.
- Candele giornaliere: ordine nella candela risolto in modo prudente; dal vivo il controllo è orario. Una variante che passa va
  ricontrollata a 4 ore (§7).
- Opzioni: DVOL (volatilità a 30 giorni alla pari) usato per ogni strike e scadenza con un margine fisso (×1,15 / ×0,95): niente
  superficie, niente skew per strike, europee, nessun costo di margine; solo dal 24/03/2021.
- A07 e A09 includono lo stop −20% come nel registro (definizione del codice); A10 usa il solo funding Binance.
- Gli eventi di eccesso (A11) sono pochi anche sulle alt (18 azioni): «resta ipotesi» è il massimo plausibile.
- Holm su 38 con effetti moderati ha potenza bassa (§9).

## 13. Prova della pipeline e tempi (`prova_pipeline.txt`, `sintetico.txt`)
- Test: `test_ui.py`, 26 test unittest su dati sintetici o costruiti a mano, tutti verdi: motore vuoto = radar.weekly al
  centesimo e 19 regole degeneri inerti; stesse definizioni di research/uscite (F1-G1, G2, F2, F3-M50, F3-T33, F0, F4 con segnale
  dato) e di research/tp_capitolazione (eccesso A e B); nessun look-ahead per le 38 varianti e i 76 vicini (dati futuri, massimo/
  minimo/chiusura del giorno d'esecuzione, DVOL del giorno d'acquisto); esecuzione di prese e stop; quote che sommano a 1; rientro
  C e N; placebo con gli stessi giorni = variante (anche per le opzioni); placebo a blocchi; Black-Scholes (parità put-call);
  metriche, indice, Holm, bootstrap, potenza; rifiuto di `--fase2` con file non committati o modificati.
- Pipeline completa a scala piena su un universo sintetico senza effetto (3 principali + 94 alt, parametri della fase 2):
  38 respinte, nessun «passa» o «resta ipotesi»; 58 minuti con 4 processi (prove e placebo 56 minuti, circa 95 s per variante
  con le alt, 25 s per le opzioni). Prova rapida con il codice finale (20 alt): tutti i file attesi e i conteggi del §10.
- **Tempo atteso della fase 2 sui dati reali: 60–75 minuti** con 4 processi (stesse dimensioni: 97 corse, BTC dal 2018 più lungo
  del sintetico; più le prove S/P e le sensibilità finali, pochi minuti). Memoria sotto 2 GB.

## 14. Nota del coordinatore prima della fase 2 (21/12/2026)
Nella prova rapida a 20 alt su dati senza effetto A11 è risultata «resta ipotesi» (richiede solo a, b, c). Per questo, in
RISULTATI e nella lezione, ogni «resta ipotesi» sarà riportato insieme all'esito del placebo (h) e di Holm (k): se h non passa
si scrive «resta ipotesi (debole, non distinta dal caso)». L'etichetta non ha in nessun caso conseguenze operative: solo
«passa» può portare una regola nel registro sulla carta. Nessun codice cambia.
