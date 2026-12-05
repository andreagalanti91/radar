# Funding e flussi dei futures · due anteprime (05/12/2026, decisione E2)

Solo anteprime, nessun file del sito toccato. Card SOLO informativa: nessun effetto su segnali, stop, uscite o Telegram.
Dati veri del repository (ultimo dato: 03/12/2026 08:03 UTC, posizione W3.2 short), generati da
`research/funding_flussi/anteprima_dati.py` in `dati.json`. Verifica storica: `research/funding_flussi/README.md`.

## Come aprirle
Si aprono anche da file: `variante_A.html`, `variante_B.html` (`?tema=dark|light`). `sorgenti/build.py` rimonta le pagine
(CSS base e componenti `k-` copiati dal template in sola lettura + `fs.css`/`fs.js`); `node sorgenti/shot.js` rifà i 16 PNG in
`img/` (`<A|B>[_dettagli]_<400|1280>_<light|dark>.png`) e controlla errori JS e scorrimento orizzontale (tutti puliti).

## Cosa mostrano (uguale nelle due)
Frase-risposta ("lontana / vicina / si avvicina / si allontana / scatterebbe"), cosa servirebbe per la regola del lato aperto,
stima del funding medio 7 giorni e del flusso che la regola leggerà domenica, variazione delle ultime 24 ore, due dettagli
chiusi: "Cos'è il funding (non è il volume)" e "Serve guardarlo ora per ora?" con i numeri della verifica dal 2021.

## Differenze
| | A · barre sulla soglia | B · grafico orario |
|---|---|---|
| Vista | due `k-bar`: funding 7g e flusso, zona della regola, valore di oggi, stima di domenica; 2 numeri (ultimi 3 pagamenti, acquisti/vendite di oggi) | 2 numeri + grafico a due pannelli: funding ogni 8 ore (pagati + previsti dal vivo, soglia, media fino a domenica) e flusso perp ora per ora |
| Telefono 400 px | ~920 px di altezza | ~1.000 px |
| Punto forte | risponde in 3 secondi "quanto manca alla soglia"; leggera; non dipende dai dati orari | risponde alla domanda dell'utente "cosa succede ora per ora"; mostra perché il valore orario oscilla |
| Punto debole | non fa vedere l'andamento orario | più pesante; le ore perp arrivano con ~1 giorno di ritardo (zona tratteggiata) finché non si usa Coinalyze orario; a 400 px il grafico è denso |
| Peso stimato in pagina | ~6 KB codice + ~0,5 KB dati (~2,5 KB gzip) | ~15 KB codice + ~3–4 KB dati compatti (~6 KB gzip) |

**Consiglio: A**, con il grafico di B dentro il dettaglio "Serve guardarlo ora per ora?" solo se il margine di peso lo permette.
La verifica dice che la lettura oraria non anticipa la decisione: la cosa utile è la distanza dalla soglia, che A mostra meglio.
