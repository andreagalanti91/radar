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

## Controlli (tutti consegnati il 04/12 alle 17:40–17:50 UTC, rapporti in stato/controllo/)
- C1 W3.2 dal vivo, Oggi e Posizioni. [x] 0 gravi · 2 medi · 8 lievi · 4 rischi. Numeri di oggi di BTC ed ETH tutti confermati.
- C2 Opzioni. [x] 0 gravi · 5 medi · 7 lievi · 4 rischi.
- C3 Scanner e registri sulla carta. [x] 2 gravi · 2 medi · 4 lievi.
- C4 Semafori, cono, notizie, Grafico, Simulatore. [x] 1 grave · 4 medi · 5 lievi.
- C5 Telegram, workflow, stato. [x] 0 gravi · 5 medi · 6 lievi.
- C6 Wallet, tasse, Profilo. [x] 0 gravi · 3 medi · 7 lievi.

## Correzioni (aggiornare a ogni passo)
| Difetto | Dove | Stato |
|---|---|---|
| C2 D1, D3, R1, R2, R3, R4, L7; D5 (parte archivio); D2 e L2 (lato dati) | radar/opzioni.py, radar/opex.py | corretto e pubblicato (6f2bb68), verificato sul sito alle 17:49 UTC |
| C4 G1 (VIX/Treasury in punti scritti come %) | semaforo: radar/mercato.py (6f2bb68); tabella "Chiusura di ieri": template, usa il campo nuovo `unita` | semaforo corretto; tabella DA FARE nel template |
| C5 M1 (giro accodato sullo stato vecchio) | .github/workflows/daily.yml | corretto e pubblicato (dc1ba07); giro delle 17:53 riuscito con il workflow nuovo |
| C5 M3 (riepilogo Telegram: valori di giorni diversi) | radar/macro.py, radar/telegram.py | corretto e pubblicato (12a9b86) |
| C4 L2 (funding senza unità) | radar/mercato.py | corretto e pubblicato (12a9b86), verificato sul sito |
| C4 M3 (supporto già rotto in giornata) | radar/livelli.py, radar/cli.py | corretto e pubblicato (2f0fd42); la nota in pagina è la voce A20 |
| C3 G1, G2, M1 (prezzi piccoli, monete senza spot, funding provvisorio) | radar/scanner.py | corretto, commit 0f00f66 sul ramo di lavoro (suite 827 verde); NON ancora sul ramo di pubblicazione: ci va con la prossima unione (nessun effetto visibile fino al ricalcolo di lunedì 07/12 00:06 UTC, o prima se l'utente chiede di rigenerare); la pagina: voci A23–A26 e B4 |
| C1 M1, M2, L1–L5, L7 e rischi (ETH alla chiusura sommato a BTC live; ETH mancante tolto in silenzio; prezzo nullo = +100%) | template | agente UI blocco A al lavoro |
| C2 D4, D5 (riga in Oggi), L1, L3, L4, L5 | template, radar/opzioni_storico.json | agente UI blocco A al lavoro |
| C4 M1, M2, M3, M4, L1, L3, L4 | template, radar/livelli.py | DA FARE |
| C3 M2, L1–L3 (righe dello Scanner senza data, BTC/ETH fermi a domenica) | pagina Scanner | DA FARE |
| C6 M1, M2, M3 e lievi (prezzo da una sola fonte, numeri con il punto, aliquota non valida) | radar/pages/wallet.html, profilo.html | agente UI blocco B al lavoro |
| C5 M5, L1, L2, L4, L5, L6 | workflow, radar/cli.py, radar/guard.py, profilo.html | DA FARE |

## Da presentare all'utente prima di toccare (file della strategia, avvisi Telegram, registri)
- C5 M2: nel messaggio di uscita/ingresso vince il lato della posizione corrente (radar/weekly.py:656): solo testo, ma il file è weekly.py.
- C5 L3 e C1 L6: testi fissi e arrotondamento dell'esposizione in radar/weekly.py.
- C5 M4: avviso "W3.2 ETH non calcolato" anche dopo le 07:00 UTC (è un avviso Telegram in più).
- C3 G2: la riga STABLE short del 30/11 mancata nel registro Scommesse: con la correzione dello Scanner entra da sola al primo
  ricalcolo (regola del registro: accetta le settimane saltate), cioè lunedì 07/12 o prima se si rigenera lo Scanner. Chiesto all'utente.
- Scanner: il funding provvisorio ora si legge per intero (prima una pagina sola): cambia gli ingressi di W3.2 applicata alle altre
  monete (POL da short a flat, SPX short dal 18/10 e non ingresso nuovo). BTC ed ETH della strategia non sono toccati. Da dire all'utente.
- C6: correttezza fiscale (33% sui perp, costo medio) da confermare con un commercialista.

Prossima azione: attendere i tre agenti (Scanner, blocco A, blocco B); per ciascuno leggere il diff, suite completa in copia
pulita (scratchpad/deploy), commit; poi pubblicazione unica della pagina (con il capitale impostabile), verifica sul sito a
400/1280; poi le voci operative di C5 (M5, L2, L4, L5, L6); rilancio di un controllo sulle aree corrette; elenco finale all'utente.
