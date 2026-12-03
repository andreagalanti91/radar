# Piano UX/UI per OPZIONI, SCANNER e POSIZIONI (sola lettura, nessun file scritto)

Ho letto tutto il codice di render delle tre pagine, cioè il markup delle viste (righe 1494–1575) e le funzioni JS. Ho preso in conto anche `stato/STATO-ui-pulizia-03-12.md`, `brand/DESIGN.md` e i test che fissano la struttura.

Tutti i percorsi sono relativi a `/home/user/radar/`. Il file principale è `/home/user/radar/radar/dashboard_template.html`.

## Regole comuni alle tre pagine (valgono per l'agente che implementa)

- **Schema di ogni blocco:**
  - titolo-domanda in `.qH`;
  - un dato grande (`.kpi` o `.wkBig`);
  - un indicatore: pill, semaforo con icona, barra, anello o sparkline;
  - al massimo 1 riga di testo, cioè 90–110 caratteri;
  - in fondo il link "Dettagli ›", che riusa `.qF` e `.qMore` come in Oggi (righe 1475–1490) e apre `openSheet(title, html)` (riga 1793).
- **Componenti da riusare, se l'onda 1 (agente A) li ha già creati.** Altrimenti si creano una volta sola e servono a tutte e tre le pagine:
  - `kStat` (numero grande con etichetta);
  - `kPill` (stato: long/short/flat/carta/nuovo);
  - `kLight` (semaforo con icona ✓ / ! / ✕ / – e una parola);
  - `kRing` (anello di avanzamento, per esempio "3/20 chiuse");
  - `kBar` (barra orizzontale con tacche);
  - `kRow` (riga di lista toccabile con chevron che apre il popup).
- **Popup "snello".** Massimo 4 sezioni `<section class="ocSec"><h3>`, tabelle lunghe dentro `<details>`, nessun paragrafo di metodo oltre 2 righe. Le spiegazioni di come funziona una regola vanno tolte: se servono, la frase di rimando è "Regole complete →" verso `#metodo`.
- **Le avvertenze legali e operative non vanno mai nel popup** (vedi i rischi di ogni pagina). Si mostrano come una pill o una riga `.pzOnesta` / `.opPaper` sempre visibile.

---

## 1. OPZIONI (`#v-opzioni`)

### 1.1 Cosa c'è oggi in vista (dall'alto)

**A. `#sxSec` "Scadenze maggiori"** (`renderScadenze`, righe 2818–2862)
- Sottotitolo `#sxSub`: fonte · ≥ 1 mld $ entro 120 giorni · solo contesto.
- `#sxList` (`.sxGrid`): una card `.sxC` per ogni scadenza grande. Ogni card contiene:
  - data, "tra N giorni", pill del tipo, pill "la più vicina";
  - nozionale e put/call;
  - barra call/put dell'open interest, con 2 etichette;
  - 4 tessere: movimento atteso, massimo dolore, muro put, muro call;
  - 1–2 frasi (intervallo dei 2/3, skew).
- `#sxNote`: 3 paragrafi di definizioni (movimento atteso, massimo dolore, muri), la fonte e il pulsante `#sxMore`, che apre `openOpexPanel()`.

**B. `#anSec` "La nostra analisi · studio dal 2021 · solo contesto"** (`renderAnalisi`, righe 2761–2811)
- 4 card `.anC`, ognuna con domanda, risposta, sottotitolo, grafico o tessere, riga "Oggi" e `<details>Dettagli` di 2 paragrafi:
  - `#anDir`: barre W3.2 contro regole sulle opzioni;
  - `#anPain`: 2 tessere;
  - `#anAmp`: 4 tessere e la riga "Oggi ±x%";
  - `#anUse`: chip long→call / short→put, 4 tessere e la riga "Oggi".
- Nota `.anNote`: "Studio preregistrato… Non è consulenza."

**C. `#opSec` "Opzioni · W3.2 a rischio definito"** (`renderOpzioni`, righe 2684–2755)
- `#opSub` e `#opPaper`, l'avviso "Operatività sulla carta: nessun ordine viene inviato…".
- Dentro `#opBody`, card 1:
  - `.opAct`: tag COMPRA/TIENI/VENDI/FUORI/ATTESA, titolo e testo;
  - se c'è una posizione (`P`): 6 tessere (contratto, scadenza, comprata a, vale ora, risultato, spesa = perdita massima) più l'eventuale nota;
  - se c'è una proposta (`Q`): 8 tessere più la tabella "Cosa succede alla scadenza" (5 colonne);
  - nota "Ultima opzione…";
  - tabella "Per riferimento: cosa si comprerebbe oggi" (6 colonne);
  - nota su capitale, quota, prezzi OKX e ritardo dei dati.
- Card 2 "Registro su carta": tabella di 10 colonne e nota su come si registrano acquisti e vendite.
- Card 3 `<details>` "Storico dal 2018 con i prezzi veri": riepilogo e tabella di 9 colonne.
- Card 4 "Regole": 7 regole in `<ol>` e una nota sul backtest con "Sulla carta: Radar non invia ordini".

**Problemi.**
- Ci sono 3 sezioni, circa 25 tessere e 5 tabelle.
- Quello che serve davvero (cosa fare ora) sta in fondo.
- Le definizioni compaiono due volte: in `#sxNote` e nel pannello OPEX.
- Le scadenze maggiori sono 2–4 card quasi identiche.

### 1.2 Classificazione di ogni elemento

| Elemento | Decisione |
|---|---|
| `.opAct` (tag, titolo, testo) | **In vista**, diventa il blocco 1 della pagina |
| `#opPaper` ("sulla carta, nessun ordine") | **In vista**: si accorcia in una pill/banner di una riga sotto il blocco 1, ma resta visibile |
| Tessere di P (posizione) | **In vista** solo 3 dati: Risultato (grande), Perdita massima (= spesa), Scadenza (anello dei giorni). Contratto, ID, prezzo d'ingresso, contratti, BTC e "vale ora" vanno **nei Dettagli** |
| Tessere di Q (proposta) | **In vista** solo 3 dati: "Da comprare" (Call/Put + strike), Spesa = perdita massima, Pareggio a scadenza. Lettera/denaro, spread, commissioni, volatilità implicita, ora UTC e controvalore vanno **nei Dettagli** |
| Tabella scenari "Cosa succede alla scadenza" | **Nei Dettagli** del blocco 2; in vista resta al più una mini-barra perdita/guadagno a 3 punti (−, pareggio, +) |
| "Ultima opzione di questa operazione" | **Da unire** al blocco 5 (registro) |
| Tabella "Per riferimento: cosa si comprerebbe oggi" (`O.esempio`) | **Nei Dettagli** del blocco 2, solo in stato ATTESA |
| Nota su capitale, quota e prezzi OKX | **Nei Dettagli**. **Eccezione:** se `D.ritardo` è vero, la riga rossa "prezzi non aggiornati" resta **in vista** |
| Registro su carta (tabella 10 colonne) | **Da unire** nel blocco 5: in vista n. operazioni e risultato totale, la tabella va nel popup |
| Storico dal 2018 (tabella 9 colonne) | **Nei Dettagli** del blocco 5, dentro `<details>` (l'assert del test va mantenuto) |
| Regole (7) e nota sul backtest | **Nei Dettagli** del blocco 5. La frase "si può perdere tutto il premio" sale **in vista** come pill del blocco 2 ("Puoi perdere tutto il premio") |
| `#sxSec`, card multiple | **Da togliere dalla vista** tranne la più vicina, che diventa il blocco 3; l'elenco completo va nel popup |
| `#sxNote` (3 paragrafi di definizioni e fonte) | **Da togliere dalla vista**: diventa la prima sezione del popup del blocco 3, ridotta a 3 righe |
| Barra call/put e 4 tessere della scadenza | In vista: solo il movimento atteso ±x% con una barra-intervallo (prezzo basso, prezzo, prezzo alto). Massimo dolore e muri vanno **nei Dettagli** |
| `#anSec`, 4 card | **Da unire** in una sola card "Le opzioni prevedono BTC?" con 4 righe `kRow` domanda → risposta-semaforo; i numeri dello studio vanno nei Dettagli di ogni riga |
| Riga "Oggi" di `#anUse` (posizione attuale) | **Ridondante** con il blocco 1: si toglie dalla card. Resta come chip evidenziata "W3.2 short → put" dentro il popup della riga 4 |
| Riga "Oggi" di `#anAmp` (±x%) | **Ridondante** con il blocco 3: si toglie |
| Nota `.anNote` ("Non è consulenza") | **In vista** come piè di pagina unico, una riga |

### 1.3 Nuova struttura proposta (5 blocchi più il piè di pagina)

**Blocco 1: `#opNow` "Cosa fare con le opzioni?"** (sostituisce la testa di `#opSec`)
- Dato principale: pill grande con il tag (COMPRA / TIENI / VENDI / FUORI / ATTESA) e `O.titolo` accorciato a una riga.
- Indicatore: icona di stato e pill "Sulla carta · nessun ordine", che è l'`#opPaper` compattato.
- Testo: `O.testo`, massimo 1 riga.
- Popup "Dettagli": "Come funziona", cioè le 7 regole, a cui si aggiunge la nota del backtest.

**Blocco 2: `#opPos`, titolo variabile**
- Il titolo dipende dallo stato:
  - "Com'è andata la tua opzione?" se c'è P;
  - "Cosa si comprerebbe?" se c'è Q;
  - nascosto in ATTESA/FUORI senza P: al suo posto una riga "Nessuna opzione fino al prossimo segnale".
- Con P:
  - dato: Risultato $ (grande, verde/rosso) e % del capitale;
  - indicatori: 3 `kStat` (Perdita massima $ · Scadenza in un `kRing` "18 giorni" · Contratto "Put 65.000");
  - testo: nessuno.
- Con Q:
  - dato: "Put 65.000 · scadenza 11/12";
  - indicatori: 3 `kStat` (Spesa = perdita massima · Pareggio · Contratti), più la pill "Puoi perdere tutto il premio".
- Popup "Dettagli": tutte le tessere attuali, la tabella scenari, "cosa si comprerebbe oggi" (`esempio`), la nota su capitale e prezzi.

**Blocco 3: `#sxSec` ridotto, "Quanto può muoversi BTC alla prossima scadenza?"**
- Dato: ±x% (grande) entro gg/mm, più la pill "tra N giorni · trimestrale".
- Indicatore: barra-intervallo (basso – prezzo – alto, in $), colore neutro.
- Testo: "Circa 2 volte su 3 BTC resta fra A e B $. Dice quanto, non dove."
- Popup "Dettagli": 3 sezioni.
  - "Tutte le scadenze grandi": le `.sxC` attuali compattate in righe.
  - "Massimo dolore e muri": tessere e 2 righe di definizione.
  - "Pannello completo": pulsante verso `openOpexPanel()`.
- Fonte: una riga in fondo al popup.

**Blocco 4: `#anSec` ridotto, "Le opzioni prevedono BTC?"**
- Dato: nessun numero grande. È una lista di 4 righe `kRow`, ognuna con semaforo-icona e una risposta di 2–6 parole:
  - "Dicono dove va?" → ✕ No
  - "Il prezzo va verso il massimo dolore?" → ✕ No
  - "Misurano quanto si muove?" → ✓ Sì
  - "Quando comprarle?" → ! Solo con il segnale di W3.2
- Testo: nessuno oltre le righe.
- Popup: ogni riga apre il suo popup con 1 grafico o le tessere attuali e 1 paragrafo. I due paragrafi di oggi diventano uno solo.

**Blocco 5: `#opReg` "Come è andata finora?"**
- Dato: N operazioni sulla carta e risultato totale $. Con registro vuoto: "Il registro parte al prossimo segnale".
- Indicatore: sparkline o barre degli esiti del registro (se ci sono almeno 2 righe), altrimenti una pill.
- Testo: "Ultima: … +$x" (preso da `O.ultima`).
- Popup "Dettagli": tabella del registro, poi `<details>` "Storico dal 2018" e la frase "non rende più di W3.2".

**Piè di pagina** `.anNote`: "Sulla carta · solo contesto · non è consulenza", una riga.

**Telefono:** una colonna; blocchi 1 e 2 come card "glow" in alto.

**Desktop (≥ 1100 px, regola dentro il blocco A):**
- Riga 1: blocco 1 (7/12) e blocco 3 (5/12).
- Riga 2: blocco 2 (7/12) e blocco 4 (5/12).
- Riga 3: blocco 5 a piena larghezza.
- La regola `.sxGrid>.sxC:last-child…` di test_desktop_a si sposta nel popup oppure si toglie, aggiornando il test.

**Ordine in markup:** `#opSec`/`#opNow` → `#sxSec` → `#anSec` → `#opReg`. Si inverte quindi l'ordine attuale sx < an < op: vanno aggiornati i test.

### 1.4 Rischi (cose che devono restare visibili)

- "Sulla carta · nessun ordine viene inviato": pill nel blocco 1 e piè di pagina.
- "Perdita massima = spesa" e "puoi perdere tutto il premio": blocco 2.
- Riga rossa "prezzi non aggiornati" quando `D.ritardo` è vero.
- "Solo contesto · non è consulenza".
- Il tag d'azione COMPRA/VENDI deve restare legato a "sulla carta": nessun testo che sembri un ordine.
- `openOpexPanel` viene definito da `renderOpex` (Posizioni). Se Posizioni cambia (vedi §3), la funzione deve continuare a esistere anche senza `#oxCard` visibile.
- `#opLine` in Oggi non va toccato.

### 1.5 Test da aggiornare

- `tests/test_opzioni.py::test_pagina_e_riga_in_oggi`: vincola le stringhe "Operatività sulla carta: nessun ordine viene inviato.", `<details class="opMore"><summary>Storico dal 2018 con i prezzi veri`, "non rende più di W3.2", "si può perdere tutto il premio" e i tag. Le stringhe possono sopravvivere nel codice del popup; va aggiornata la stringa dell'avviso se viene accorciata.
- `tests/test_opzioni_analisi.py`:
  - `test_sezione_fra_scadenze_e_carta`: ordine sx < an < op e testo della nota;
  - `test_numeri_dello_studio`: i numeri restano nel JS dei popup;
  - `test_quattro_domande`: 4 `class="card q anC"` e 4 `<summary>Dettagli</summary>` diventano 4 righe e 4 popup;
  - `test_put_aperta`, `test_segnale_long_da_comprare`, `test_senza_segnale`, `test_fuori_e_volatilita_mancante`: cercano la riga "<b>Oggi</b> · …" nell'HTML di `#anGrid`;
  - `test_nel_browser_2x2`: layout 2×2.
- `tests/test_opzioni_scadenze.py`:
  - `test_opzioni_attiva`: sxSec < opSec, stringhe "la più vicina", "non una calamita", "openOpexPanel";
  - `test_sezione_nel_browser`: taglia il markup da `<div class="section" id="sxSec" hidden>` a `<div class="section" id="opSec">`, quindi va rifatto il taglio.
- `tests/test_desktop_a.py::test_media_query_1100`: regola `.sxGrid>.sxC:last-child:nth-child(odd)`.
- `tests/test_dashboard_sezioni.py::test_opzioni_attiva`: cambia solo se si tocca il markup della vista; di norma resta.

---

## 2. SCANNER (`#v-scanner`, `renderScanner`, righe 2873–3181)

### 2.1 Cosa c'è oggi in vista (dall'alto, dentro `#scSec`)

1. Titolo "Scanner · top 200 crypto", `#scSub` ("informativa · settimana chiusa il …") e `#lzScan` (caricamento).
2. `#scWarn`: "Solo informativa: … non è un segnale per mettere capitale."
3. `#scLeg`: legenda di 6 voci (long, short, flat, BTC ✓, Sett., Uscita).
4. `#scEvid` "In evidenza": righe per BTC ed ETH (pill "in uso, con capitale"), TRX (pill "osservazione sulla carta") e le preferite con la ★. Suggerimento "Nessuna preferita…".
5. `#trxBody`: `<details>` "Dettaglio TRX sulla carta". Contiene la nota `T.nota`, la spiegazione del cancello, 4 tessere, i chip delle condizioni, la tabella delle operazioni, il riferimento storico, le valutazioni, le regole e la nota sui dati.
6. `#scIng` "Ingressi della settimana": lista con BTC ✓ e operabilità, la nota dello studio (12.386 $ contro 10.381 $, −39% contro −56%) e le uscite della settimana.
7. `#scPos` "Monete in posizione":
   - 4 tessere (Long aperti, Short aperti, Con BTC, Non verificati);
   - avviso `.pzOnesta`;
   - due segmenti `#pzF` (verso) e `#pzO` (ordine);
   - intestazione di 7 colonne e righe `<details class="pzRow">`. Ogni riga aperta contiene: avvisi, barra stop/ingresso/ora, 6 kv, leva compatibile, "Perché è long/short" con 5 semafori, stop, didascalia e "Dettagli" annidato;
   - "Mostra tutte" e la legenda dei semafori.
8. `#scEmc` "Short emergenti sulla carta": pill e titolo, 4 tessere, aperte, chiuse in `<details>`, soglie in `<details>`, "Solo carta, nessun ordine".
9. `#scBet` "Scommesse sulla carta": pill, 4 tessere, nota "meno di 20", operazioni in `<details>`, riferimento senza filtro, nota dello studio, regole in `<details>`, nota sui dati.
10. `#scBody` "Tutte le monete": 6 pillole di filtro, ricerca, tabella di 7 colonne con riga espandibile `tr.det`, "Mostra tutte", 2 note lunghe (ordine; universo, fonti, richieste, secondi, errori).

**Problemi.**
- Le stesse monete compaiono fino a 4 volte: evidenza, ingressi, posizioni, tabella.
- Ci sono 3 registri sulla carta separati, ognuno con 4 tessere.
- La legenda è sempre aperta.
- Ci sono 3 livelli di "Dettagli" annidati.

### 2.2 Classificazione di ogni elemento

| Elemento | Decisione |
|---|---|
| `#scWarn` | **In vista**: una riga, testo invariato (il test vincola `SC.AVVISO`) |
| `#scLeg` | **Da togliere dalla vista**: diventa il popup "Come leggere" (icona ⓘ nel titolo). Il markup resta dentro la vista, in un `<template>` o in un `<dialog>`, così il test sulle parole della legenda passa |
| Conteggi long/short/flat (`S.conteggi`, oggi nel sottotitolo di `#scBody`) e le tessere di `#scPos` | **Da unire** in un blocco riepilogo con barra impilata |
| `#scEvid` | **In vista**, compatto: "Le monete che segui" |
| `#trxBody` (details TRX) | **Da togliere dalla vista**: popup della riga TRX nel blocco "Registri sulla carta" |
| `#scIng` | **In vista** come "Novità della settimana". La nota dello studio va **nei Dettagli** (popup), le uscite si uniscono come chip grigi |
| `#scPos` tessere | **Da unire** al riepilogo (blocco 2). "Non verificati" resta come numero visibile |
| `.pzOnesta` | **In vista**, accorciato: "Stato di W3.2, non un segnale provato sulle altcoin." (il resto va nel popup) |
| `#scPos` lista | **In vista**: è la lista principale. Riga: ticker, pill lato, risultato %, mini-barra distanza dallo stop, badge "!" se non verificato, badge "leva ≤ 2x" se `lev_max < 2` |
| Righe espandibili `.pzOpen` (barra, kv, leva, semafori, scheda studio) | **Nei Dettagli**: popup della riga invece di `<details>` inline. Dentro: barra, 4 kv (via 2: Operabile e #rank si uniscono, "Aperta da" si unisce ad Apertura), **leva compatibile in testa**, 5 semafori. "Dettagli" annidato (`dettaglio(r)`) diventa sezione finale "Dati tecnici" chiusa |
| Segmenti `#pzF` e `#pzO` | **In vista** solo `#pzF` come pillole (Tutte, Long, Short, Nuovi, Con BTC, ★). `#pzO` (ordine) passa in un piccolo menu "Ordina" oppure resta un `.seg` compatto solo su desktop |
| Legenda dei semafori | **Nei Dettagli**, nel popup della riga |
| `#scEmc`, `#scBet`, registro TRX | **Da unire** in un'unica card "Registri sulla carta" con 3 righe; il contenuto attuale va nei 3 popup |
| `#scBody` tabella delle 200 | **Da togliere dalla vista**: pulsante "Cerca fra tutte le 200 monete ›" che apre un popup a schermo intero con le pillole e la ricerca attuali. Le 2 note lunghe vanno in fondo al popup, come sezione "Fonti" chiusa |
| Note su universo, fonti, richieste e secondi | **Nei Dettagli** (popup Tutte, sezione Fonti). **Eccezione:** `D.ritardo`/`S.provvisorio` ("risultato provvisorio") resta **in vista** come pill rossa nel titolo |

### 2.3 Nuova struttura proposta (6 blocchi)

**Blocco 0: testata**
- "Scanner · 200 crypto", data della settimana come pill, icona ⓘ che apre "Come leggere" (`#scLeg`).
- Sotto, `#scWarn` su una riga.
- Pill rossa "dati provvisori" solo quando serve.

**Blocco 1: `#scSum` "Com'è messo il mercato crypto?"** (nuovo; nel markup prima di `#scEvid`)
- Dato: 3 `kStat` (Long N · Short N · Flat N).
- Indicatore: barra impilata verde/rosso/grigio sulle 200.
- Righe piccole: "Con BTC x/y" e "Non verificati z", come pill.
- Testo: nessuno.
- Popup: nessuno, oppure "Come leggere".

**Blocco 2: `#scEvid` "Le monete che segui"**
- Righe `kRow`: ★ e ticker · pill lato · risultato % (oppure "nessuna posizione"). BTC ed ETH con pill "in uso", TRX con pill "carta".
- Testo: nessuno. Il suggerimento "tocca ☆…" compare solo se non ci sono preferite.
- Popup: tocco sulla riga → stesso popup-moneta del blocco 4 (TRX → popup del registro TRX).

**Blocco 3: `#scIng` "Cosa è cambiato questa settimana?"**
- Dato: "N ingressi · M uscite".
- Indicatore: chip per moneta (pill lato e ✓ se nel verso di BTC); uscite come chip grigi; al massimo 8 chip, poi "+k".
- Testo: "Nel verso di BTC hanno fatto meglio nello studio", 1 riga.
- Popup "Dettagli": lista completa con operabilità, poi la nota dello studio con i numeri.

**Blocco 4: `#scPos` "Monete in posizione"** (lista principale)
- Pillole di filtro (6) e campo di ricerca piccolo. Il filtro "Nuovi" assorbe la funzione delle pillole di `#scBody`.
- Riga: pill lato · ticker (badge "!" se non verificato o long emergente) · risultato % grande a destra · sotto, una mini-barra "distanza dallo stop".
- Massimo 15 righe e "Mostra tutte".
- Avviso fisso `.pzOnesta` in una riga sopra la lista.
- Popup della riga "TICKER · long", 4 sezioni:
  - "Leva massima compatibile", con avviso;
  - "Dove è" (barra e 4 kv);
  - "Perché è long/short" (5 semafori, 1 frase);
  - "Dati tecnici" (`dettaglio(r)` e scheda dello studio, chiusi).
- In fondo alla lista: link "Cerca fra tutte le 200 monete ›" che apre il popup `#scBody`.

**Blocco 5: `#scReg` "Registri sulla carta"** (unisce TRX, `#scEmc`, `#scBet`)
- Una card con pill "Solo carta · nessun ordine" nel titolo.
- 3 `kRow`:
  - TRX: lato e capitale sulla carta $;
  - Scommesse: risultato $ e anello "chiuse n/20";
  - Short emergenti: valore del budget e anello "n/20".
- Popup: ognuna apre il contenuto attuale, ridotto a tessere, tabella in `<details>` e regole/soglie in `<details>`.

**Telefono:** una colonna in ordine 0 → 5.

**Desktop:**
- Blocchi 1 e 2 affiancati (righe 1144–1147 della regola `#scSec` attuale da rifare).
- Blocco 3 a destra del blocco 4 (che oggi occupa la colonna di `#scIng`), oppure 3 a piena larghezza sopra 4.
- Blocco 5 a piena larghezza.

### 2.4 Rischi (cose che devono restare visibili)

- `#scWarn` con `SC.AVVISO` (lezione 123).
- `.pzOnesta`: "non un segnale provato sulle altcoin".
- Badge "!" "segnale non verificato" e avviso "long su moneta emergente (29%)" sulla riga, non solo nel popup.
- **Leva compatibile.** Oggi è dentro la riga aperta. Con il popup va messa come prima sezione, e nella riga chiusa serve un badge ⚠ quando `lev_max < 2` ("a 2x la liquidazione arriva prima dello stop").
- "Sulla carta / nessun capitale, nessun ordine" (`T.nota`, `B.nota`, "Solo carta, nessun ordine; studio non operabile (lezione 131)"): pill in vista nel blocco 5.
- "Meno di 20/3 operazioni chiuse: il registro non basta per giudicare": visibile come anello n/20 con l'etichetta "non basta per giudicare".
- Note di ritardo dei dati (`T.dati.ritardo`, `B.dati.ritardo`, `X.dati.ritardo`, `D.ritardo`): in vista come pill rossa.
- Nessuna classifica per rendimento passato: l'ordine "Risultato" mostra solo il movimento corrente, va bene; non aggiungere "CAGR/DD".
- La stella ★ deve funzionare ovunque: oggi il listener è su `#v-scanner`. Con i popup dentro `#sheet`, che sta fuori dalla vista, serve un listener anche lì.

### 2.5 Test da aggiornare

- `tests/test_scanner.py`:
  - `test_pagina_e_avviso`: avviso nel markup e `trxBody` prima di `scBody`. Con TRX nel popup, `trxBody` può restare come contenitore nascosto o sparire: va aggiornato;
  - `test_struttura_pagina`: ordine scWarn < scLeg < scEvid < trxBody < scIng < scPos < scBet < scBody, parole della legenda, stringhe JS ("In evidenza", "Ingressi della settimana", "Scommesse sulla carta", "Tutte le monete", "Dettaglio TRX sulla carta", "in uso, con capitale", "osservazione sulla carta", i numeri dello studio), filtri a pillole, colonne `<th>`, `tr class="det"`, "Registro vuoto.";
  - `test_preferite_di_default`: resta.
- `tests/test_scanner_posizioni.py`:
  - `test_blocco_e_codice`;
  - `test_riepilogo_semafori_avviso`: legge `#scPos .pzTiles`, `.pzRow .pzDot`, `.pzRow[data-t=…] .pzOpen`, `.pzSem li`;
  - `test_leva_emergente_btc_al_segnale`: `.pzOpen`, `.pzLev .pzWarn`, `.pzKv div:nth-child(5) dd` (quest'ultimo cambia se i kv passano da 6 a 4);
  - `test_distribuzione_rossa`: taglio JS "// ---- Monete in posizione" … "// ---- Scommesse sulla carta";
  - `test_filtro_e_ordinamento`: `#pzF` e `#pzO`.

  Per tutti questi bisogna aprire il popup invece di `details.open`.
- `tests/test_emergenti_carta_ui.py`: tutti i test. Vincolano l'ordine scPos < scEmc < scBet, i commenti-sentinella usati per tagliare il JS ("// ---- Short emergenti sulla carta", "// ---- Scommesse sulla carta") e `wait_for_selector("#scEmc .card")`. Da riscrivere per il popup del blocco 5, oppure tenere `#scEmc` come contenitore del popup.
- `tests/test_scommesse.py::test_cli_e_pagina`: da verificare, perché vincola stringhe della sezione scommesse.
- `tests/test_desktop_a.py::test_media_query_1100`: regola `#scSec>#scIng{grid-column:2;grid-row:span 2}`.
- `tests/test_pagina_leggera.py`: lazyView "scanner" con `lzScan`. Resta, purché `renderScanner` e `#lzScan` restino.

---

## 3. POSIZIONI (`#v-posizioni`)

### 3.1 Cosa c'è oggi in vista

**`#wkSec`**
- Titolo "Posizione · W3.2" e `#wkSub` (chiusura del … · regime …).

**`#wkHero`, BTC** (`renderWeekly`, righe 1932–2123). Con la posizione aperta:
- `.wkTop`: badge lato/stato/mercato (per esempio "Short aperto · perp 0,80x") e "dal … · N settimane". Su telefono è nascosto: CSS riga 900.
- `#wkPos` (`posHtml`, ridisegnato ogni 5 s con il prezzo live):
  - `.wkBig`: % dall'ingresso con riga piccola (ingresso, nozionale, valore oggi ±$);
  - traccia `.track` con 4 punti: Trailing, Ingresso, Massimo/Minimo, Ora (3 su telefono);
  - `.wkCush`: cuscinetto fino al trailing, "a quel livello resti in guadagno di/perdi $", "Prossima decisione: domenica";
  - `expoRow`: esposizione parziale;
  - `qxHtml`: "Quando esce · ingresso $": due colonne "In perdita se…" / "In profitto se…" con 2–4 righe ciascuna (trailing, EMA 21, soglie di pareggio, distribuzione).
- `#ocBox` Ciclo on-chain, `#dxBox` Dollaro, `#oxBox` OPEX: 3 schede-termometro con "Dettagli ›" che aprono i popup (`renderOnchain`, `renderDollaro`, `renderOpex`).
- `#wkMore`: "Perché è aperta e quando si chiude", apre `#wkDlg`.
- Stato "segnale": prezzo e 3 `wkFacts`. Stato "flat": prezzo e frase.

**`#ethCard`** (`renderEth`, righe 2126–2170)
- Badge ETH, `.wkBig` (P&L sul capitale ETH, $, movimento del prezzo), 3 `wkFacts` (Stop/trailing, Esposizione, Chiusura ETH), `qxHtml(E.uscite)`.
- Nota "Stesse regole di BTC… Dal 2021: n trade, WR, DD", `#ethMore`.

**`#pvCard`**
- Pulsante "Pre-analisi della prossima chiusura → è in Oggi…" (`renderPreview`, riga 3292).

**`#wkDlg`** (popup)
- `#wkWhy` (3 paragrafi), `#wkQxD`, condizioni d'ingresso (5 righe ✓/✕), uscite con misuratori (3), `#wkPlan`, `#wkKv`, `#wkNote`, tabella di tutti i trade, link alle regole.

**Da flat:** `#ocSec`, `#dxSec`, `#oxSec`, tre card "solo contesto" separate in fondo.

**Problemi.**
- La card BTC contiene 8 sottoblocchi: badge, numero, traccia, cuscinetto, esposizione, Quando esce, 3 contesti, pulsante.
- La stessa informazione compare 3 volte: trailing nella traccia, nel cuscinetto e in "Quando esce".
- I contesti cambiano posto secondo lo stato (dentro la card oppure in fondo).
- `#pvCard` è solo un rimando.

### 3.2 Classificazione di ogni elemento

| Elemento | Decisione |
|---|---|
| `#wkSub` regime | Il regime va **nei Dettagli** (`#wkDlg`); il sottotitolo resta "chiusura del …" |
| Badge `.wkTop` (lato, stato, mercato) | **In vista**, anche su telefono: oggi è nascosto lì, mentre "Short aperto" e "uscita lunedì" sono essenziali. "perp 0,80x" resta nella pill |
| `.wkBig` % | **In vista** (dato principale) e ±$ in piccolo. Nozionale e "su $X oggi $Y" vanno **nei Dettagli** |
| Traccia `.track` | **In vista** semplificata: 3 punti (Stop, Ingresso, Ora). "Massimo" va nel popup |
| `.wkCush` cuscinetto | **Da unire** con la riga trailing di "Quando esce" in una sola riga-semaforo: "Uscita automatica a $X (−y%) · resti in guadagno di $Z". "Prossima decisione domenica gg" diventa una pill nella testata |
| `expoRow` (esposizione parziale) | **In vista** come pill "50% del capitale" vicino al badge; la spiegazione del tetto del 25% va nei Dettagli |
| `qxHtml` "Quando esce" (2 colonne) | In vista restano **2 righe-semaforo**: Trailing (ogni ora) e "Chiusura di domenica oltre la EMA 21" (con distanza %). Soglie di pareggio, distribuzione, colonne perdita/profitto vanno **nei Dettagli** (`#wkQxD`, già presente nel popup) |
| `#ocBox`, `#dxBox`, `#oxBox` / `#ocSec`, `#dxSec`, `#oxSec` | **Da unire** in un'unica card fissa "Il contesto aiuta?" con 3 semafori `kLight` (Ciclo, Dollaro, Scadenze). Ognuno apre il popup che esiste già (`ocOpen`, `dxOpen`, `oxOpen`); termometri e cifre restano nei popup. Stessa posizione da aperta e da flat |
| `#wkMore` | **In vista** come "Dettagli ›" (`.qMore`) in fondo alla card |
| `#ethCard` | **In vista** con **lo stesso componente** della card BTC: badge, %, mini traccia, 2 righe d'uscita. `wkFacts` vanno nei Dettagli. La nota "Stesse regole… WR, DD" va nei Dettagli; in vista resta solo "capitale ETH separato" nella pill |
| `#pvCard` | **Da togliere dalla vista** (ridondante con Oggi), oppure un link di una riga "Cosa succede domenica? → Oggi" sotto le card. Da coordinare con l'unione di qExit e qPre dell'onda 1: il target `#qPre` potrebbe cambiare |
| `#wkDlg` | Resta il popup, **snellito** in 4 sezioni: "Perché è aperta" (1 paragrafo, non 3) · "Quando esce" (`#wkQxD` e i 3 misuratori) · "Condizioni" (semafori ✓/✕) · "Storico" (ultimi 5 trade e `<details>` per tutti, `#wkNote` in una riga). Il paragrafo "Quanto capitale" si riduce a una riga in testa |

### 3.3 Nuova struttura proposta (4 blocchi)

**Blocco 0: testata `#wkSec`**
- "Posizioni", "chiusura del gg/mm" e pill "Prossima decisione dom gg/mm".

**Blocco 1: `#wkHero` "Come va BTC?"** (card glow)
- Riga 1, pill: "Short aperto · perp 0,80x" (o "uscita lunedì"), "da 6 settimane", eventualmente "50% del capitale".
- Dato: +x,x% grande e "+$1.234".
- Indicatore: traccia a 3 punti, con la zona di rischio colorata.
- 2 righe-semaforo, al massimo 1 riga ciascuna:
  - ● "Uscita automatica $X · −y% · resti in guadagno di $Z";
  - ● "Esce se domenica chiude sopra $E · +z%" (arancio se è già oltre).
- Popup "Dettagli": `#wkDlg` snellito.
- Varianti di stato:
  - **segnale:** dato = prezzo d'ingresso stimato; righe "Stop $ · rischio −x% · $"; pill "ingresso lunedì";
  - **flat:** dato = "Nessuna posizione"; riga "Condizioni verdi: k su 5" con 5 puntini-semaforo. Il dato è già calcolabile da `condsHtml` / `preview.conditions`.

**Blocco 2: `#ethCard` "Come va ETH?"**
- Stesso template del blocco 1, con pill "capitale ETH $X".
- Popup: `wkDlgOpen(E,"ETH")`.

**Blocco 3: `#ctxCard` "Il contesto aiuta la posizione?"** (sostituisce ocBox, dxBox, oxBox, ocSec, dxSec, oxSec)
- 3 semafori in riga, oppure una griglia di 3 su telefono:
  - Ciclo on-chain: "Normale";
  - Dollaro: "Forte";
  - Scadenze: "ven 27/11 · tra 3 g".
- Ogni semaforo ha icona e colore (favorevole / neutro / contro rispetto al lato, dato dal campo `frase` o dalla logica di `O.side`) e la parola di stato.
- Pill "solo contesto: W3.2 non cambia".
- Popup: tocco su un semaforo → `openSheet` attuale (Ciclo, Dollaro, OPEX), che resta com'è ma si consiglia di tagliare le sezioni studio/fonte a 2 righe.

**(Facoltativo) Blocco 4:** link "Cosa succede domenica? → Oggi", oppure niente.

**Telefono:** 0 → 1 → 2 → 3.

**Desktop (≥ 1100 px):**
- BTC e ETH affiancati (6/12 + 6/12).
- Contesto a piena larghezza con 3 colonne.
- Sostituisce la regola `#wkHero{grid-template-columns:repeat(3,…)}` e `#wkHero>:not(.oc)` (righe 1139–1140).
- La soglia `TH = box && matchMedia("(min-width:1100px)") ? 50 : 34` di `renderOpex` perde senso se il termometro OPEX non è più nella card: il termometro va solo nel popup.

### 3.4 Rischi (cose che devono restare visibili)

- Badge "uscita lunedì" quando `status === "uscita"`.
- Esposizione parziale ("x% del capitale") e mercato (spot/perp, leva effettiva).
- Livello dello stop/trailing in $ e distanza %.
- Distinzione fra controllo orario (trailing) e decisione di domenica (EMA 21).
- "Solo contesto: W3.2 non cambia" sui semafori di contesto: non devono sembrare segnali.
- Capitale ETH separato.
- Ridisegno live (`window.onRef`) della card BTC: va mantenuto, compresa la variante telefono di `posHtml`.
- `openOpexPanel` (usato da Opzioni `#sxMore`) va definito anche se `#oxCard` e `#oxBox` scompaiono: tenere un contenitore nascosto o slegare la funzione dal rendering della scheda.
- `wkDlgOpen` serve anche a Oggi (`qExitM`, riga 2669): non va rinominato.

### 3.5 Test da aggiornare

- `tests/test_dashboard_sezioni.py`:
  - `test_posizioni_grafico_movimenti` vuole `wkHero`, `ethCard`, `pvCard`, `wkDlg` in Posizioni (`pvCard` va tolto se si elimina);
  - `test_oggi` vuole che `wkHero` e `pvCard` non siano in Oggi.
- `tests/test_oggi_schede.py`:
  - `test_pre_analisi_spostata_in_oggi`: `pvCard` in Posizioni e stringa `id="pvGo"` e `$("qPre").scrollIntoView`;
  - `test_dettagli_in_ogni_scheda`: `qxHtml(X.uscite, px)` in `qExitM`, condiviso con l'onda 1.
- `tests/test_uscite.py::test_riquadro_quando_esce`: vuole "Quando esce", `${qxHtml(W.uscite, px)}` (card BTC) e `${qxHtml(E.uscite, E.price)}` (card ETH). Con le 2 righe in vista e qxHtml nel popup, queste stringhe cambiano. Anche `test_pannello_short_senza_regole_long` e `test_condizioni_short_nel_pannello` vanno verificati, perché toccano `#wkDlg`.
- `tests/test_onchain.py`:
  - `test_scheda_nel_template`: `<div class="oc" id="ocBox" hidden></div>`, `id="ocSec" hidden` dopo `v-posizioni`;
  - `test_scheda_chiusa_e_pannello`: `class="ocTap" id="ocOpen"`, `class="ocTh"`, "Dettagli ›", sezioni del popup;
  - `test_apre_e_chiude_nel_browser`: `#ocOpen` alto ≥ 40 px, `.ocTh .dot`, 5 `.ocSec`.
- `tests/test_dollaro.py`:
  - `test_nel_giro_e_nel_template`: markup `ocBox`+`dxBox` adiacenti, ocSec < dxSec, termometro `ocTh dxTh` nella scheda chiusa;
  - `test_apre_nel_browser_senza_overflow`.
- `tests/test_opex.py`:
  - `test_nel_giro_e_nel_template`: `dxBox`+`oxBox` adiacenti, dxSec < oxSec, "OPEX · solo contesto", `class="oxTh"` nella scheda;
  - `test_apre_nel_browser_senza_overflow`.
- `tests/test_desktop_a.py`:
  - `test_media_query_1100`: regola `#wkHero{grid-template-columns:repeat(3,minmax(0,1fr))`;
  - `test_etichette_opex_colonna_stretta`: costante `TH`.
- `tests/test_weekly.py::test_dashboard` (`id="wkSec"`, "renderWeekly") e `tests/test_eth.py`: da verificare, probabilmente invariati.

---

## Sequenza consigliata per l'implementazione

1. Verificare i componenti prodotti dall'onda 1 (agente A) in Oggi e usarli. Non duplicare `.q`/`.qH`/`.qMore`.
2. **Posizioni per prima**, perché è la più piccola. Durante questo lavoro bisogna slegare `openOpexPanel` dal rendering di `#oxBox`/`#oxCard`, che serve a Opzioni.
3. **Scanner.** Si passa dalle righe `<details>` al popup e si uniscono i 3 registri. Prima di toccare il codice conviene preparare l'adattamento dei selettori Playwright (`.pzOpen` dentro `#sheetB`).
4. **Opzioni.** Si riordinano le sezioni e si condensano le 4 card dell'analisi.
5. Per ogni pagina: suite completa e render a 400 e 1280 px senza overflow orizzontale (i test lo controllano già con `scrollWidth`). **Nessun deploy** prima dell'ok dell'utente sulle anteprime, come dice il file di stato.

### File principali per l'implementazione
- /home/user/radar/radar/dashboard_template.html (markup delle viste alle righe 1494–1575; `renderWeekly` 1932, `renderEth` 2126, `renderOnchain`/`renderDollaro`/`renderOpex` 2221–2500, `renderOpzioni` 2684, `renderAnalisi` 2761, `renderScadenze` 2818, `renderScanner` 2873, `renderPreview` 3185; CSS desktop 1139–1147)
- /home/user/radar/tests/test_scanner_posizioni.py e /home/user/radar/tests/test_scanner.py
- /home/user/radar/tests/test_opzioni_analisi.py, /home/user/radar/tests/test_opzioni_scadenze.py, /home/user/radar/tests/test_opzioni.py
- /home/user/radar/tests/test_onchain.py, /home/user/radar/tests/test_dollaro.py, /home/user/radar/tests/test_opex.py, /home/user/radar/tests/test_uscite.py, /home/user/radar/tests/test_desktop_a.py, /home/user/radar/tests/test_dashboard_sezioni.py, /home/user/radar/tests/test_oggi_schede.py, /home/user/radar/tests/test_emergenti_carta_ui.py
- /home/user/radar/brand/DESIGN.md (token e componenti) e /home/user/radar/stato/STATO-ui-pulizia-03-12.md (stato del lavoro e vincolo di nessun deploy)