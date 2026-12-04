# STATO · Controllo complessivo dei numeri mostrati · 04/12/2026
Stato: IN CORSO

## Prompt originale (per intero)
(dopo la scoperta dell'errore di valutazione dell'opzione: put 65.000 mostrata a −1.478 $ invece di circa +5.500 $)
"Se è un errore è gravissimo. Fai check complessivo di tutto. Non deve esserci errori."

## Errore di partenza (già corretto e pubblicato, commit 6fb8252)
radar/opzioni.py prendeva alla lettera il "denaro" del contratto lineare: su un contratto molto dentro al denaro era un
segnaposto di 5 $ (valore vero ≈ 13.200 $). Ora: denaro valido solo se ≥ 80% del gemello inverso e dell'intrinseco;
altrimenti gemello, poi intrinseco, dichiarati indicativi. Test: tests/test_opzioni.py::test_denaro_segnaposto_non_e_un_prezzo.

## Metodo
Sei controlli indipendenti in parallelo, in sola lettura sul codice: ogni numero mostrato all'utente (sito e Telegram) si
confronta con un ricalcolo indipendente o con una fonte indipendente; in più caccia alla stessa classe di errore (una sola
quotazione presa alla lettera, dati vecchi, valori mancanti sostituiti in silenzio, strumento sbagliato).
Esiti in stato/controllo/C1…C6.md con gravità (grave = numero o decisione sbagliati mostrati all'utente; medio; lieve),
prova (mostrato contro corretto), punto del codice, correzione proposta e test che lo riproduce.
Le correzioni si applicano dopo, una alla volta, con test che riproduce, suite verde, render, deploy e verifica; quelle che
cambiano dati o decisioni di W3.2 si presentano all'utente prima.

## Controlli
- C1 W3.2 dal vivo, Oggi e Posizioni. [ ]
- C2 Opzioni (registro sulla carta, scadenze, analisi). [ ]
- C3 Scanner, monete in posizione, registri sulla carta (short emergenti, TRX, scommesse). [ ]
- C4 Semafori del mercato, cono a 30 giorni, notizie e calendario, Grafico, Simulatore. [ ]
- C5 Bot Telegram, workflow, stato e freschezza dei dati. [ ]
- C6 Wallet (posizioni reali), tasse in euro, Profilo. [ ]

Prossima azione: attendere i sei rapporti, ordinare i difetti per gravità, correggere.
In parallelo (altro lavoro): capitale impostabile in Oggi/Posizioni (agente UI), ricerca wallet simili (agente B).
