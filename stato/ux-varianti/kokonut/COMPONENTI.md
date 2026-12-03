# Sistema di componenti `k-` (03/12/2026)

Linguaggio visivo ispirato a KokonutUI (card pulite, bordo sottile, raggio ampio, molta aria, numeri grandi, pillole,
micro-grafici, bento, popup per i dettagli), **ricreato in HTML/CSS/SVG puro** dentro `radar/dashboard_template.html`:
niente React, niente Tailwind, niente librerie. Usa solo i token di `:root` (brand/DESIGN.md), quindi funziona in chiaro e scuro.

- CSS: blocco `SISTEMA DI COMPONENTI k-` in fondo al `<style>` del template.
- JS: funzioni globali (anche su `window`) definite prima di Oggi, sotto il commento `// ---- Sistema di componenti k-`.
  Restituiscono stringhe HTML: si concatenano e si assegnano con `innerHTML`.
- Prova: `tests/test_kokonut.py`.

## Regole d'uso (valgono per tutte le pagine)

1. **Una card = una domanda e una risposta.** In vista: titolo, al massimo una frase-risposta (`.k-ans`, una o due righe),
   un solo grafico (barra, sparkline o anello) e al massimo 4 righe (`.k-list`). Se serve di più, va nel popup.
2. **Cosa va nei Dettagli (popup `kSheet`)**: importi delle singole uscite, condizioni, regole, tabelle complete, note sul
   metodo, fonti, date di aggiornamento, spiegazioni del "perché". Anche lì snelli: prima la frase e una lista breve, il resto
   richiuso in `<details class="k-det">` ("Altri dati", "Regola").
3. **Nessun numero cambia e nessuna informazione sparisce**: si sposta nel popup, non si toglie.
4. **Colori**: verde/rosso solo profitto/perdita, con una sola eccezione: la pillola del verso (`k-side`) è **sempre verde per Long e
   rossa per Short** (sfondo tenue + testo `--green-ink`/`--red-ink`, AA in chiaro e scuro, freccia su/giù), in ogni pagina. Le altre
   pillole di stato (TIENI, flat, carta, nuovo, uscita) restano neutre o indaco/arancio. Semafori: blu `+` a favore, grigio `=` neutro, arancio `−` contro, sempre con il
   simbolo (mai solo colore). Indaco (`--tint`) per azioni, link, fasce di probabilità. `--mint` solo per l'ultimo punto dei grafici.
5. **Testi ≥ 13 px** (`.8125rem`), secondari in `--label2`. **Tocchi ≥ 44 px** (pulsanti, righe toccabili, luci).
6. **Niente gergo in vista**: "stop", "chiusura di domenica", "media a 21 settimane", non "trailing", "EMA", "σ", "W3.2".
   Le sigle restano solo nei popup quando sono il nome del dato.
7. **Telefono prima**: niente scorrimento orizzontale a 360–400 px; etichette dei grafici agli estremi (allineate a inizio/fine)
   o sopra/sotto, mai sovrapposte. Desktop: bento a 2 colonne (`grid-template-areas`), card che si allungano alla riga.
8. **Spaziature a token** (`:root`): `--s1` 4 · `--s2` 8 · `--s3` 12 · `--s4` 16 · `--s5` 20 · `--s6` 24 px. Ritmo verticale unico:
   dentro una `k-card` (padding `--s5`) e nei suoi contenitori di contenuto (`div` senza classe, `.opNow`, `.psBody`) i blocchi
   fratelli stanno a `--s4` (intestazione → pillole/meta → `k-ans` → contenuto → note → piè); dentro un gruppo (`.kXs`, `.k-sec`,
   `.k-detB`, `.kExP`) a `--s3`; fra le sezioni di un popup (`.kSheet`) a `--s5`. La legenda di una barra le sta a `--s2`.
   Sempre `gap` sul contenitore, mai margini caso per caso; nessun blocco fratello a meno di 8 px (prova: `tests/test_spaziature.py`).
9. Riusa il popup unico: `kSheet(titolo, html)` (è `#sheet`, lo stesso di `openSheet`). Non creare altri `<dialog>`.

## Componenti

### `k-card` · card
Superficie con bordo 1px, raggio 24, padding `--s5` (20), blocchi a `--s4` (16); intestazione con titolo a sinistra e "Dettagli ›" a destra.
```html
<section class="k-card" aria-labelledby="xH">
  <header><h2 class="k-h" id="xH">Come vanno le posizioni?</h2>
    <button type="button" class="k-more" aria-haspopup="dialog">Dettagli<svg aria-hidden="true"><use href="#i-chev"/></svg></button></header>
  <p class="k-ans">Restano aperte: nessuna uscita è vicina.</p>
</section>
```
`.k-ans` frase-risposta (grande), `.k-ans.sm` nei popup, `.k-note` nota piccola, `.k-sr` testo solo per lettori di schermo.

### `k-stat` · etichetta + numero grande + delta
`kStat(etichetta, valore, delta, clsValore, extra)`; `extra = "xl"` per il numero chiave della card. `.k-stats` = riga-riepilogo
(2 colonne su telefono, 4 da 900 px), ogni stat diventa una tessera.
```js
kStat("Risultato", "+$9.644", "+16,1% sul capitale", "pos")
```
```html
<div class="k-stat"><span class="l">Risultato</span><b class="v pos">+$9.644</b><span class="d">+16,1% sul capitale</span></div>
```

### `k-pill` · pillola / badge
`kPill(testo, cls)`; `cls`: `tint` (indaco), `warn` (arancio), `pos`, `neg`, vuoto (grigio). Gruppo: `<div class="k-pills">`.
```html
<span class="k-pill tint"><svg aria-hidden="true"><use href="#i-cal"/></svg>domenica 06/12</span>
```

### `k-light` · semaforo
`kLight(stato, titolo, deco)`; stato `favore` | `neutro` | `contro`. Con `deco = true` è decorativo (dentro un pulsante che ha già
`aria-label`). Riga di luci toccabili: `<div class="k-lights">` con un `<button>` per luce (6 colonne; 3 sotto 380 px).
```html
<span class="k-light fav" role="img" aria-label="Distribuzione: a favore">+</span>
<div class="k-lights"><button type="button" data-k="vix" aria-haspopup="dialog" aria-label="Paura sulle borse: neutro. Apri il dettaglio">
  <span class="k-light neu" aria-hidden="true">=</span><span>Paura</span></button></div>
```

### `k-spark` · sparkline
`kSpark(valori, { w, h, cls, refs, label })`: SVG con linea, area tenue e ultimo punto in `--mint`. `cls`: `pos`/`neg` (verde/rosso
solo se la serie è un risultato); `refs`: soglie orizzontali tratteggiate. Default 72×28 (in riga); nei popup `{ w: 320, h: 96 }` dentro
`<div class="kCh">` (si allarga alla card). Solo dati veri del report: se la serie non c'è, si usa `k-bar` sul valore di oggi.

### `k-bar` · barra di posizione fra due estremi
`kBar({ lo, hi, bands: [{a, b, cls}], ticks: [{v, cls}], dot, labels: [{v, html, pos: "up"|"dn", al: "s"|"c"|"e"}], label, cls })`.
Fasce `cls`: `pos`, `neg`, `b80`, `b50`, `tint`, `warn`, `soft`; tacche: `pos`, `neg`, `tint`. `cls: "two"` per etichette su due righe
sotto (`<b>valore</b><small>testo</small>`). Etichette agli estremi: `al: "s"` a sinistra, `al: "e"` a destra (mai sovrapposte);
`label` = descrizione completa per i lettori di schermo.
```js
kBar({ lo: 46000, hi: 77000, dot: 58935, cls: "two", label: "BTC: prezzo …, stop a …",
  bands: [{ a: 58935, b: 75764, cls: "neg" }, { a: 58935, b: 47733, cls: "pos" }],
  ticks: [{ v: 75764, cls: "neg" }, { v: 47733, cls: "pos" }],
  labels: [{ v: 75764, html: "<b>75.764</b><small>stop · +29%</small>", al: "e" }, { v: 47733, html: "<b>~47.700</b><small>in utile sotto · −19%</small>", al: "s" }] })
```
Legenda sotto: `<div class="k-legend"><span><i class="b80"></i>8 su 10</span>…</div>`.
Geometria (03/12/2026): binario a 26 px, tacche e pallino 22–38 px, etichette sopra fino a ~16 px e sotto da 44 px: ≥ 5 px fra
etichetta e tacca, ≥ 10 px fra etichetta e binario. Altezza 62 px (`two` 78, `cone` 66).

### `k-side` · pillola del verso
`kSide("long" | "short", testo)`: freccia su/giù + testo; **Long verde, Short rosso** (sfondo `--green-bg`/`--red-bg`, testo
`--green-ink`/`--red-ink`: 4,9:1 e 5,0:1 in chiaro, ≥ 5:1 in scuro). Stessi colori per `.scTag.long/.short` (Scanner), `.status.long/.short`
(testata), `.waTag.k-side` (Wallet), `.chip.on.long/.short` (Opzioni) e i chip degli ingressi dello Scanner.
```html
<span class="k-side short">Short</span>
```

### `k-ring` · anello percentuale
`kRing(percentuale, testo, etichetta)`, 52×52, testo al centro.
```js
kRing(100, "4/4", "4 su 4 in utile")
```

### `k-pbar` · mini-barra di probabilità
`kPbar(p)` accanto al numero, che resta sempre scritto: `<span class="k-prob"><b>74%</b>${kPbar(74)}</span>`.

### `.seg` · selettore a schede (componente unico; ex `k-seg`, `.seg.flat`, `.scPills`)
Dal 03/12/2026 (proposta A di `stato/ux-varianti/tab/`, ispirata al segmented control di Apple iOS) un solo componente per tutti i
selettori "uno fra N" del sito: binario `--fill` con filetto `--line`, voce attiva "sollevata" (`--card` + ombra `--lift`, testo `--label`),
le altre in `--label2`; hover `--hover`, focus anello `--tint` 2 px. Tocco ≥ 44 px (min-width 56 px), testo .875rem.
- Markup: `<div class="seg" role="radiogroup" aria-label="…"><button type="button" role="radio" aria-checked="true">…</button>…</div>`;
  lo stato è `aria-checked` (o `aria-selected` nelle `role="tablist"` con `role="tab"`). Niente `aria-pressed`: quello resta agli
  interruttori on/off (livelli del Grafico, Espandi, stella delle preferite).
- Script comune (template, "selettore a schede"): completa ruoli e `aria-checked`, un solo tab stop (voce attiva), frecce ←→↑↓,
  Home e Fine scelgono la voce, anche quando il gruppo viene ridisegnato.
- `.seg.scroll`: per molte voci (filtri dello Scanner, 6 voci con conteggio in `<small>`): scorre dentro il binario, la voce attiva
  viene portata in vista e i bordi sfumano (`.fl`/`.fr`) solo dove c'è altro da scorrere.
- Varianti locali solo di larghezza: Profilo (colonne uguali, a tutta riga sotto 440 px), moduli del Wallet (a tutta larghezza, voci
  strette), Leva e "Quanto chiudi" del Wallet (binario + campo libero).
```js
html += kSeg([["BTC", "BTC · short"], ["ETH", "ETH · short"]], "BTC", "Posizione");
kSegBind(contenitore, (chiave, gruppo) => { /* mostra il pannello di chiave */ });
```
Dove: Simulatore (BTC | ETH), Grafico (4h | 1D | 1W | 1M), Scanner (filtri di "Monete in posizione" e del popup "Tutte le monete"),
popup Pre-analisi (BTC | ETH), popup Ciclo on-chain (Capitolazione | Euforia), Wallet (Inserisci l'importo come, Mercato, Exchange,
Strategia, Tipo, Leva, Quanto chiudi), Profilo (Tema, Pagina iniziale); pagine spente o in pausa (Liquidazioni, Book, Hyperliquid).
Eccezioni: Long/Short grandi del Wallet (restano verde/rosso, sono la scelta del verso), monete del Wallet (chip con icona, molte voci
che vanno a capo), interruttori dei livelli del Grafico (on/off), barra di navigazione in basso, sorgenti del Book (`.bkSrc`).

### `k-list` / `k-row` · righe compatte
`kRow(icona, titolo, sottotitolo, valoreHtml, cls)`: icona (SVG o `kLight`) · titolo e sottotitolo · valore a destra (testo, `<b>`+`<small>`,
sparkline). Altezza ≥ 52 px; anche `<a class="k-row">` per righe-link. Intestazione di colonna: `<div class="k-lh"><span>…</span><span>…</span></div>`.
```html
<div class="k-list">
  <div class="k-row"><span class="ic"><svg aria-hidden="true"><use href="#i-btc"/></svg></span>
    <div class="t"><b>Bitcoin · short</b><small>dal 16/11 · ingresso $65.286</small></div>
    <div class="rv"><span><b class="pos">+$4.130</b><small class="pos">+13,8%</small></span></div></div>
</div>
```

### Popup "Dettagli" · `kSheet(titolo, html, onClose)`
Un solo popup per tutto il tool (`#sheet`, lo stesso di `openSheet`): bottom sheet con maniglia su telefono (≤ 700 px), modale centrato
su desktop. Chiusura con la X rotonda (`#sheetX`, `aria-label="Chiudi"`), Esc, tocco fuori. `aria-modal="true"`, focus sulla X
all'apertura, Tab e Maiusc+Tab restano dentro, alla chiusura il focus torna a chi l'ha aperto. Restituisce il corpo (per agganciare
eventi). Struttura consigliata del contenuto:
```html
<div class="kSheet">
  <section class="k-sec"><p class="k-ans sm">Frase che risponde.</p></section>
  <section class="k-sec"><h3>Uscite</h3><div class="k-list">…</div></section>
  <details class="k-det"><summary>Altri dati</summary><div class="k-detB">…</div></details>
  <p class="k-note">Nota breve sul metodo.</p>
</div>
```
Per i rimandi a un'altra pagina o pannello: `<button class="wkMore">` (riga con titolo, sottotitolo e ›).

## Dove sono usati (Oggi)
- Riepilogo: `.k-stats` con 4 `k-stat` (prezzo, risultato, prossima decisione + esito, mercato).
- Posizioni: `k-stat xl` + `k-list` con `k-spark` (ultime chiusure settimanali + prezzo) per BTC ed ETH, riga Opzioni.
- Pre-analisi · prossima decisione: `k-pill` con la data, frase, `k-bar` stop ↔ prezzo ↔ uscita in utile per posizione, 2–3 righe con `k-light`.
  Popup: frase, `.seg` BTC | ETH con le uscite in `k-list`, short simili con `k-ring`, "Altri dati" richiuso.
- 30 giorni: `k-bar` con fasce 8/10 e 5/10, prezzo e stop; 4 livelli con `k-pbar`. Popup: intervalli in cifre e tutti i livelli.
- Mercato: verdetto, `k-pills` con il conteggio, `k-lights` (6 luci). Popup per luce: stato, frase, grafico (`k-spark` per MVRV e
  dollaro; `k-bar` per opzioni, VIX, Fed, flusso), "Per la posizione", regola richiusa.
- Oggi: `k-pill` + `k-list` (prossimo evento, una notizia).

## Dove sono usati (Posizioni e Opzioni, 03/12/2026)
- Riga-pulsante: `<button class="k-row">` (stessa riga di `kRow`, toccabile, apre un popup; CSS `button.k-row` nel blocco
  "POSIZIONI/OPZIONI pulite").
- Posizioni: card BTC ed ETH con lo stesso schema (`k-pills` di stato, `k-stat xl`, `k-bar` stop · ingresso · ora, `k-list` con 2 righe
  `kLight` sulle uscite); card "Il contesto aiuta la posizione?" con 3 pulsanti in `.k-lights.ctxL` (`ctxTap`) che aprono i pannelli di
  Ciclo on-chain, Dollaro e OPEX; popup `#wkDlg` in 4 `k-sec`.
- Opzioni: 5 `k-card` (cosa fare con pillola "sulla carta" · opzione con `k-stat xl`, 3 `k-stat` e `k-ring` dei giorni · scadenza con `k-bar`
  basso · oggi · alto · 4 righe domanda → risposta · registro con `k-stat xl`); tabelle, regole e definizioni nei popup `kSheet`.
