# Correzioni della pagina dopo il controllo del 04/12/2026

Elenco unico delle correzioni che toccano `radar/dashboard_template.html` e `radar/pages/*`. Per ogni voce: prova, righe e
correzione proposta sono nel rapporto indicato (`stato/controllo/C<n>.md`). I numeri di riga dei rapporti sono quelli del commit
b8388d8: cercare per testo, non per riga. Ogni voce vuole il suo test che riproduce (tests/), poi la correzione.
Regole: niente modifiche a `radar/weekly.py`; nessun numero nuovo calcolato nella pagina se un modulo Python lo dà già;
pagina generata sotto 850.000 byte (tests/test_pagina_leggera.py, soglia da non alzare); render a 400 e 1280 px, chiaro e scuro.

## Blocco A · template principale (Oggi, Posizioni, Opzioni, Scanner, Pre-analisi, Notizie)

Gravi
- A1 (C4 · G1) Tabella "Chiusura di ieri" (Pre-analisi → Dettagli): le variazioni di VIX e Treasury 10 anni sono PUNTI, non
  percentuali. I dati ora portano `unita` ("punti" oppure "%") su ogni riga di `R.macro.assets`: con "punti" scrivere il numero
  con il segno e senza "%" (es. "+1,8"), con un'intestazione o una nota che lo dica. Il semaforo è già corretto in mercato.py.

Medi
- A2 (C1 · M1) ETH è valutato all'ultima chiusura giornaliera e sommato a BTC dal vivo senza dirlo. Scelta: prezzo dal vivo anche
  per ETH con la stessa catena di fonti di BTC (stessa funzione, simbolo ETH); se il prezzo dal vivo di ETH manca, la cifra ETH e
  il totale dichiarano "ETH alla chiusura del gg/mm". L'aria-label non deve dire "prezzo di oggi" per una chiusura.
- A3 (C1 · M2) Se il blocco ETH manca, il totale non può dimezzarsi in silenzio: riga "ETH: dati non disponibili, non compreso
  nel totale" in Oggi e in Posizioni.
- A4 (C1 · rischio) Prezzo nullo o assente: mai "+100,0%" né "varrebbe +$…": controllo `px > 0` e trattino.
- A5 (C2 · D5) Riga dell'opzione in Oggi: quando `R.opzioni.dati.ritardo` è vero, dichiarare "dato del gg/mm" (o trattino)
  come fa già la pagina Opzioni.
- A6 (C2 · D4) Storico delle 23 operazioni: la riga 23 è la stessa operazione del registro, ferma al 24/11 e su un altro
  contratto. Datarla ("al 24/11/2026, dallo studio") e toglierla dai totali finché è aperta, oppure non mostrarla nello storico
  e rimandare al registro.
- A7 (C2 · L1) Etichetta del prezzo indicativo: usare `posizione.prezzo_origine` ("denaro" = nessuna etichetta; "gemello" =
  "prezzo indicativo dal contratto inverso"; "teorico" = "prezzo indicativo: valore teorico"; "intrinseco" = "prezzo
  indicativo: valore intrinseco"; "non verificato" = "prezzo non verificabile"). In modalità indicativa il "valore" totale
  non deve sparire. Stessa cosa per la proposta: `contratto.lettera_origine` quando presente, e per il registro
  (`prezzo_in_origine`, `prezzo_out_origine`, `regolamento_indicativo`).
- A8 (C4 · M1) VIX: il semaforo e il popup dicono "18,4 oggi" per una chiusura di due giorni prima. Mostrare la data del dato
  (`data` nel semaforo, già presente) e non scrivere "oggi" se la data non è quella di oggi.
- A9 (C4 · M2) Notizie: giorni alle riunioni con `Math.ceil` su frazioni di giorno ("tra 6 g" contro "tra 5 giorni" del
  semaforo; il giorno stesso dice "domani"). Contare i giorni di calendario, come il semaforo.
- A10 (C4 · M4) "Chiusura di ieri": i dati sono di giorni diversi (S&P, Nasdaq, VIX, Treasury del 02/12; dollaro Fed del 27/11).
  Ogni riga ha `date`: mostrare la data quando non è quella della maggioranza, e non titolare "di ieri" se non lo è.
- A11 (C3 · M2) Scanner: BTC ed ETH hanno l'etichetta "in uso, con capitale" ma mostrano i numeri della domenica (+8,1%, stop
  75.764) mentre la pagina principale dà +19,0% e 70.406: per BTC ed ETH leggere risultato e stop da `R.weekly` / `R.weekly_eth`
  (o dichiarare "al 29/11" sulla riga). Per tutte le righe: data del dato sulla riga ("al gg/mm").

Lievi (se il peso della pagina lo consente, altrimenti elencare ciò che resta)
- A12 (C1 · L1, C4 · L4) Conteggi delle operazioni e percentuale in profitto coerenti fra popup Dettagli, Simulatore e pannello
  a importo (chiuse + 1 aperta; percentuale sulle chiuse).
- A13 (C1 · L2, C4 · L3) "flusso perp" in Oggi e nel popup di Posizioni sono due misure diverse con la stessa etichetta: nomi
  diversi o la stessa misura.
- A14 (C1 · L4, L5) "$… ora" per una chiusura oraria senza rete; "+19,0% ora" alla chiusura di ieri: togliere "ora" o datare.
- A15 (C2 · L4, L5) "+17,2%" in Oggi → "del capitale"; "2.062 settimane" → "2.062 finestre di 7 giorni".
- A16 (C3 · L1, L2, L3) Titolo "Scanner · 200 crypto" con 142 monete; leva riferita all'ingresso senza dirlo; giorni dall'apertura
  contati fino a ora accanto a un risultato fermo a domenica.
- A17 (C4 · L1) Dollaro "in indebolimento" contro "dollaro in salita" nella Pre-analisi: dichiarare i due indici.
- A18 (C1 · rischio) Date con il fuso del dispositivo: le date di ingresso e di chiusura vanno formattate in UTC.
- A19 (C5 · L1, profilo) "Dati aggiornati al … alle ore 12:00" è la chiusura di una candela a 4 ore in UTC letta come ora
  locale: mostrare l'ora dell'ultimo giro (`last_run`) convertita in ora locale.

## Blocco B · Wallet e Profilo (radar/pages/wallet.html, radar/pages/profilo.html) · rapporto C6
- B1 (M1) Prezzo "attuale" da una sola fonte preso alla lettera (stessa classe dell'errore delle opzioni): scartare i prezzi con
  `closeTime` vecchio o senza scambi, chiedere prima all'exchange e al mercato della posizione, confrontare due fonti e
  dichiarare quando non concordano; mostrare l'ora del prezzo.
- B2 (M2) Numeri scritti con il punto e tre decimali letti come migliaia ("2.805" → 2805; "10,000.00" → 10): lettura unica e
  prevedibile dei numeri, con conferma esplicita quando è ambigua; blocco, non avviso, per valori fuori scala.
- B3 (M3) Aliquota non valida accettata in silenzio ("26%", "abc"): errore visibile e nessuna cancellazione del valore salvato;
  stessa radice per commissione e margine.
- Lievi di C6 (liquidazione già superata senza avviso, prezzo a mano senza ora, arrotondamenti diversi dello stesso importo).
