# Wallet seguiti · due anteprime (04/12/2026)

Solo anteprime: niente è in produzione, nessun file del sito è stato toccato. Dati veri del Wallet 1
(`0x2fcb…c4d8`, giro del 04/12/2026 12:46 UTC) e testi veri dell'analisi (`analisi_2fcb.json`, copiato alle 13 circa).

## Come aprirle
```
cd stato/ux-varianti/seguiti && python3 -m http.server 8765
# http://127.0.0.1:8765/variante_A.html   ·   http://127.0.0.1:8765/variante_B.html
# parametri: ?tema=dark|light · &w=1 apre la scheda su telefono · &vista=elenco · &tab=ora|ops|met (solo B)
```
Su telefono si vede prima l'elenco (3 righe: Wallet 1 vero, 2 e 3 "in arrivo") e toccando si entra nella scheda; su desktop
l'elenco sta in alto in tre card e la scheda sotto. Il pulsante A/B e il tema sono solo dell'anteprima.

## File
- `variante_A.html`, `variante_B.html`: pagine autonome (CSS e componenti `k-` presi dal template, dati caricati da `dati/`).
- `sorgenti/seguiti.css` e `sorgenti/seguiti.js`: la sezione vera e propria (prefisso `sg-`), uguale nelle due varianti
  (cambia solo `SG_VAR`); `sorgenti/build.py` rimonta le pagine, `sorgenti/shot.js` rifà gli screenshot e i controlli.
- `dati/`: copie di `elenco.json`, JSON del wallet, `analisi_2fcb.json`, più `prezzi.json` (prezzi letti una volta da Hyperliquid,
  usati solo se l'analisi non porta il prezzo).
- `img/`: 36 PNG a 2x, nome `<vista>_<400|1280>_<light|dark>.png`. Viste: `elenco`, `A`, `A_operazione_aperta`,
  `A_popup_ordini`, `A_popup_metodo`, `B_ora`, `B_ops`, `B_met`, `B_operazione_aperta`.

## Differenze fra A e B
| | A · scheda unica a blocchi | B · tre viste con selettore |
|---|---|---|
| Struttura | 8 blocchi in fila: testata con grafico, metodo, posizioni, ordini, operazioni, risultato, flussi, limiti | testata fissa (4 numeri) + `.seg` **Ora** (posizioni, andamento, ordini) · **Operazioni** (lista, risultato, flussi) · **Metodo** (metodo, limiti) |
| Telefono (400 px) | circa 5.400 px di scorrimento | 1.900–2.500 px per vista |
| Desktop (1280 px) | bento a 2 colonne, tutto in una pagina (circa 3.500 px) | ogni vista sta in circa 2 schermate (1.100–1.850 px) |
| Punto forte | si legge tutto senza toccare nulla; buona su desktop | su telefono "Ora" risponde subito a "cosa ha e dove venderebbe"; meno scorrimento |
| Punto debole | lunga su telefono: le operazioni sono a metà pagina | il metodo e i limiti sono a un tocco di distanza: chi non cambia vista non li vede |

Contenuti, grafici e popup sono identici: scegliere fra A e B non cambia il lavoro di messa in produzione.

## Scelte fatte
- **Una frase-risposta per card**, poi un grafico e poche righe; tabelle e testi lunghi nei popup "Dettagli" (`kSheet`).
- **Ordini in attesa** = scala per moneta: una riga per moneta, ogni tacca è un ordine messo alla sua distanza sopra il prezzo
  (asse +10% · +100% · +1.000%, logaritmico perché si va da +10% a oltre +2.000%). Ordinate dalla più vicina al prezzo:
  la prima è BTC, 3,87 M$ a +10%. Si dice "aprirebbe uno short" / "aumenterebbe lo short", mai "farà". Toccando una riga si
  aprono i livelli (prezzo, distanza, quantità, valore). In vista 6 monete su 20.
- **Operazioni** ad accordion: riga = moneta, pillola Long verde / Short rossa, date, durata, risultato netto. Aperta: 4 numeri,
  linea del tempo (sopra il prezzo di ogni movimento con forma diversa per apre / aggiunge / riduce / chiude, sotto la dimensione
  della posizione), elenco dei movimenti richiuso. I movimenti sono **in ordine, non in scala di tempo** (altrimenti si
  ammucchiano): le date sono agli estremi e nell'elenco. Filtri: lato, esito; ordine "più recenti / più grandi".
- **Da dove viene il risultato**: barra delle quote (argento · 2ª e 3ª · le altre 102, che sono in perdita) + selettore
  per mese / per moneta / per lato.
- **Metodo**: in vista le prime 3 frasi dell'analisi e 6 numeri; le altre 4 frasi, i 17 comportamenti (con "n su m" e anello),
  le durate e il confronto con la strategia del Radar su BTC ed ETH nel popup. Senza il file dell'analisi la card usa frasi
  calcolate dai dati e segnaposto marcati `[testo dall'analisi]`.
- **Colori**: verde/rosso solo per risultati e per le pillole Long/Short; il resto indaco, arancio (riduzioni, prelievi), grigi.
- Nomi leggibili: `xyz:SILVER` → "Argento", `kPEPE` → "PEPE"; gli importi dei testi dell'analisi ("1,87 M$") sono riscritti
  nel formato del sito ("$1,87 M").
- Avvertenza unica sotto il titolo: "Contesto, non segnale. La storia visibile parte dal 19/11/2025."

## Verifiche
36 render (400 e 1280 px, chiaro e scuro, 9 viste) senza errori JS, senza scorrimento orizzontale e senza elementi fuori dallo
schermo (controllo automatico in `shot.js`), poi guardati a occhio: corretti in corso d'opera la riga della scala su telefono,
l'etichetta "prezzo ora" che si sovrapponeva a "+10%", gli anelli nei popup e la doppia avvertenza su desktop.
Non verificato: tastiera e lettore di schermo (ruoli e `aria-expanded` ci sono, ma non provati), larghezza 360 px, wallet con
posizioni long o ordini di acquisto (i testi li prevedono, i dati per provarli non ci sono).

## Dubbi aperti per l'utente
1. **A o B?** Consiglio B su telefono-prima; A se la sezione si guarda soprattutto da desktop.
2. **Da dove ci si arriva?** La pagina Hyperliquid oggi è in pausa e non ha voce di menu: "Wallet seguiti" la riaccende
   (voce nel menu) oppure entra da un'altra pagina (per esempio dal Wallet)?
3. **Linea del tempo dei movimenti**: va bene "in ordine" (leggibile) o si preferisce la scala di tempo vera (fedele ma con i
   simboli ammucchiati)?
4. **Quanto testo nel metodo**: 3 frasi in vista e 4 nel popup, oppure tutte e 7 in vista? Le frasi dell'analisi sono lunghe
   (2–3 righe su telefono).

## Peso stimato in produzione
- Sezione: CSS 16 KB + JS 43 KB non compressi (circa 18 KB con gzip); riducibili a circa 45 KB togliendo commenti e ripieghi.
- **Attenzione**: `radar/dashboard.py` oggi incolla tutti i file di `radar/pages/` dentro `index.html`. Messa in
  `pages/hyperliquid.html`, la sezione pesa quindi sull'index (+59 KB) anche se è "pagina separata". Per non pesare va caricata a
  richiesta come file a parte (uno script scaricato alla prima apertura): è una modifica a `dashboard.py`, da decidere.
- Dati a richiesta, solo aprendo una scheda: 177 KB per wallet (41 KB con gzip) + 39 KB di analisi. Con 3 wallet l'elenco non
  deve scaricare i tre file: serve un riepilogo dentro `elenco.json` (valore del conto, risultato visibile, numero di posizioni
  e ordini, 30 punti per la mini-linea), circa 1 KB per wallet. Oggi l'anteprima scarica il file intero.
- Prezzi per la distanza degli ordini: l'anteprima usa `prezzo_ora` di `analisi.scala_ordini`. Se l'analisi non gira a ogni
  aggiornamento, serve il prezzo nel JSON del wallet (oggi manca per le monete senza posizione: BTC, argento e altre 10).
- Le immagini in `img/` pesano 23 MB: da non mettere nel repository così come sono.
