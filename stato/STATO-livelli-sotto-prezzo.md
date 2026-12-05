# STATO · Supporti e resistenze sotto il prezzo
Stato: COMPLETATO (pubblicazione 05/12, commit 787175f)

## Richiesta originale (05/12/2026)
«Sul grafico vedo resistenze fino a 38 btc, più in basso non è presnte più niente. In base al prezzo calcola supporti e
resistenze. Questa è una parte fondamentale del tool»

## Diagnosi (main, 05/12 ~14:55 UTC)
- Il grafico (`radar/dashboard_template.html` ~1646, `srLevels(px)`) usa `R.livelli.livelli` (`radar/livelli.py`).
- Nel report pubblicato `R.livelli` ha un solo «supporto» (38.555) e nessuna resistenza di struttura; il 42.000 è finito in
  `toccati` (toccato oggi) ed è uscito dalla mappa.
- Il vecchio `R.levels` (`radar/levels.py`) ha supporti 44.490 / 37.024 / 29.364 e resistenze 51.646 / 60.045 / 67.197 / 71.997.
- Con il prezzo vivo ~41–43 k il 44.490 diventa resistenza: sotto il prezzo non resta nulla oltre 38,5 k.

## Esecuzione
- Agente radar-dati: causa nel codice, correzione (≥3 per lato quando la storia li ha, max 5–6, toccati oggi visibili,
  fonte unica per grafico e card), test `tests/test_livelli_struttura.py`, render 400/1280.
- Poi: suite completa su copia pulita, commit, pubblicazione, verifica sul sito.

## Consegna dell'agente (05/12 ~15:10 UTC)
Causa in `radar/livelli.py`: swing validi solo 3 anni (LIFE), livelli eliminati alla prima rottura senza cambio di ruolo
(dopo il crollo restava solo 38.555), finestra K=5 stretta, livelli toccati in giornata esclusi dal grafico. Correzione:
`struttura(d, px)` su tutta la storia dal 2019, fasce ≤3,2%, ruolo dal prezzo, ±40% con minimo 3 e massimo 6 per lato,
toccati oggi visibili. Con 41.300: resistenze 42.000 (toccato), 45.821 (toccato), 49.000, 53.486, 57.800, 60.000;
supporti 38.555, 32.917, 31.804, 30.000, 28.805. Test `tests/test_livelli_struttura.py` (11, rossi prima).
Aperto: la «tenuta storica» della pre-analisi (`preview.sr_rows`) era misurata su un'altra costruzione dei livelli →
chiesto all'agente di rimisurarla sui livelli nuovi o di non mostrarla (nessun numero non misurato).

## Prossima azione
Attendere la consegna dell'agente; rivederla (numeri dei livelli con prezzo 45.500 e 41.300); suite; pubblicazione.
W3.2 non è toccata: i livelli sono solo contesto.

## Verifica sul sito (05/12 15:16 UTC, run 47534961117): 6/6 OK
Livelli su entrambi i lati, «già toccato» in tabella, tenuta 62% vs casuale 62% (misurata), Profilo con «Scarica i miei dati»,
W3.2 invariata, index 784 KB. Ritocchi minori da fare DOPO la consegna dell'agente Wallet seguiti (stesso template):
1) frase «Contesto, non segnale: decide W3.2.» ripetuta due volte nella pre-analisi (TD.note già la contiene);
2) distanza dei livelli in pre-analisi calcolata sul prezzo dell'aggiornamento (45.500) e non sul prezzo vivo;
3) a 400 px etichette dei livelli sopra quelle dell'asse; 4) nota di radar/livelli.py:49 (rottura supporto, 15 casi) misurata
sui livelli dello studio precedente: dichiararlo o rimisurarla sui livelli di struttura.

## Ritocchi dopo la verifica (05/12, agente interfaccia; NON committati)
1) Frase «Contesto, non segnale: decide W3.2.» una volta sola (tdNote: si accoda solo se TD.note non la contiene).
2) Distanza dei livelli in pre-analisi dal prezzo di riferimento del Grafico (REF.px: live, altrimenti chiusura 1h), calcolata
   all'apertura del popup (ctxD() funzione); senza REF il prezzo dell'aggiornamento, dichiarato nella nota. Colonna «Prezzo» (lo = hi).
3) Grafico: etichette dei livelli fuori dall'asse, a sinistra dentro il grafico (#gxLabs), su tutte le larghezze; posto per priorità
   (S/R e trailing entro 20 px dalla linea o in seconda colonna: nessuno senza etichetta; liquidazioni/medie/Fibonacci entro 6 px o
   solo linea). Linee nella fascia dei volumi (VOLT = 0,84) o sopra il grafico non disegnate: riquadro «▼ S 32.917 · altri 3».
4) Nota di radar/livelli.py rimisurata sui supporti di struttura: research/preview/rotture_struttura.py → rotture_struttura.json.
   63 casi dal 2020 (un caso per giorno, finestre di 14 giorni non sovrapposte), calo ulteriore mediano nei 14 giorni −7,0%
   (riferimento: giorni con calo oltre −6% senza rottura, 43 casi, −8,9%), rientro sopra il livello entro 5 giorni 33 su 63.
Test: tests/test_ritocchi_livelli.py (6), tests/test_livelli.py test_nota_fissa (riscritto). Render: scratchpad rit/*.png.
