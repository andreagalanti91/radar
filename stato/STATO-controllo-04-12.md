# STATO · Controllo complessivo dei numeri mostrati · 04/12/2026
Stato: COMPLETATO (rapporto finale in stato/controllo/RAPPORTO-FINALE-05-12.md)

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
| C3 G1, G2, M1 (prezzi piccoli, monete senza spot, funding provvisorio) | radar/scanner.py | corretto e pubblicato (0f00f66 + f1bbb1b: versione del calcolo REGOLE = 2, così il risultato del 30/11 si è ricalcolato subito). Verificato sul sito alle 22:52 UTC: SHIB ingresso 0,00000483516 (prima 0,000005), monete non valutabili da 49 a 35, STABLE short entrata nel registro Scommesse (2 aperte), funding tutto d'archivio |
| C1 M1, M2, L1–L5, L7 e rischi (ETH alla chiusura sommato a BTC live; ETH mancante tolto in silenzio; prezzo nullo = +100%) | template | agente UI blocco A al lavoro |
| C2 D4, D5 (riga in Oggi), L1, L3, L4, L5 | template, radar/opzioni_storico.json | agente UI blocco A al lavoro |
| C4 M1, M2, M4, L1, L3, L4 | template | agente UI blocco A al lavoro (voci A8, A9, A10, A12, A13, A17) |
| C3 M2, L1–L3 (righe dello Scanner senza data, BTC/ETH fermi a domenica) | pagina Scanner | agente UI blocco A al lavoro (A11, A16, A23–A26) |
| C6 M1, M2, M3 e lievi (prezzo da una sola fonte, numeri con il punto, aliquota non valida) | radar/pages/wallet.html, profilo.html | agente UI blocco B al lavoro |
| C5 M2 (lato sbagliato nel messaggio di uscita/ingresso) | radar/weekly.py (solo testo) | corretto e pubblicato (2b577b8), deciso con «Procedi come credi sia meglio» |
| C5 M4 («W3.2 ETH non calcolato» taceva fino al giorno dopo) | radar/cli.py | corretto e pubblicato (2b577b8): una volta al giorno, a qualunque ora |
| C5 M5 (avvisi tecnici a ogni giro) e L2 (primo tentativo di pubblicazione) | .github/workflows/daily.yml, liqsnap.yml | corretto e pubblicato (176c05e): un avviso per tipo ogni 6 ore; 10 s di attesa prima della pubblicazione. Giro di verifica 47442327445 |
| C5 L5 (formato dell'allarme delle soglie) | radar/guard.py | corretto (7a8a0b9), sul ramo di lavoro: va in pubblicazione con la pagina |
| C5 L4 (chiavi morte nello stato) | radar/cli.py | corretto (31915b7), sul ramo di lavoro: va in pubblicazione con la pagina |
| C5 L1 (ora nel Profilo) | radar/cli.py (`report.giro`, pubblicato) + profilo.html | lato dati pubblicato; pagina: agente UI blocco B |
| C5 L6 (due giri completi nella stessa ora), L5 parte importi (+$5.597 / +$5.598) | workflow, telegram.py | NON corretti: L6 è una scelta di orari (cron delle :37 di riserva), la differenza di 1 $ è un arrotondamento; da elencare all'utente |

## Da presentare all'utente (aggiornato alle 23:00 UTC del 04/12)
- Decise con «Procedi come credi sia meglio» e applicate: C5 M2 (testo del messaggio, weekly.py), C5 M4 (avviso ETH), ricalcolo
  subito dello Scanner con STABLE nel registro Scommesse.
- Scanner ricalcolato con il funding d'archivio: rispetto al 30/11 XLM da flat a short, BCH, APT e IOTA da short a flat, e 14
  monete prima non valutabili ora hanno un lato (SPX, STABLE, M, KAS, MON short; PIEVERSE long; le altre flat). BTC ed ETH
  della strategia non sono toccati. Da dire all'utente.
- C5 L3 e C1 L6: testi fissi e arrotondamento dell'esposizione in radar/weekly.py: NON toccati (file della strategia, lievi).
- C6: correttezza fiscale (33% sui perp, costo medio) da confermare con un commercialista.
- Non verificabile da qui: la chat Telegram vera, le posizioni reali del Wallet dell'utente, il progetto Supabase; il ramo
  «giro fallito» dell'anti-duplicato (parte solo con un giro fallito: è scritto perché, se la cache non risponde, l'avviso parta).

Prossima azione: attendere i due agenti UI (blocco A `a083a78721545e058`, blocco B `a671088a3e94356fc`; se interrotti si
riprendono con SendMessage, avanzamento in stato/controllo/AVANZAMENTO-A.md e -B.md); per ciascuno leggere il diff, suite
completa in copia pulita (scratchpad/pubb = ramo pubblicato + ciliegie), commit; poi unione completa del ramo di lavoro nel
ramo pubblicato (porta il capitale impostabile c325b2f, guard 7a8a0b9, stato 31915b7), render 400/1280, verifica sul sito con
capitale non impostato e impostato; rilancio di un controllo sulle aree corrette; elenco finale all'utente; disattivare il
controllo orario trig_018Xec4nXQ3MSkJkvgqFRdX4.
Nota sul ramo pubblicato: le correzioni 0f00f66, 2b577b8, f1bbb1b, 176c05e ci sono arrivate come copie (cherry-pick -x) per
non pubblicare il capitale prima delle correzioni A21 e A22: all'unione completa git le riconosce uguali.

## Chiusura a orchestratore (05/12, 03:40 UTC · richiesta dell'utente: "Quali task sono mancanti? Stima i tempi. Utilizza orchestratore")
La sessione principale coordina e fa solo commit, unioni e pubblicazione; il lavoro pesante (suite, render, revisioni, verifica
del sito) va agli agenti. Blocco B consegnato alle 23:30 UTC del 04/12; blocco A: tutte le voci fatte, fermato dal limite d'uso
durante la verifica finale e ripreso alle 03:37 UTC.
| Passo | Chi | Stato |
|---|---|---|
| 1. Chiusura blocco A (suite verde, peso, render, capitale non impostato = numeri di prima) | radar-ui `a083a78721545e058` | fatto (commit 20c88a6) |
| 2. Revisione critica delle modifiche a Wallet e Profilo | radar-review `aed32771ca923d7bf` | fatto: «regge con correzioni», 6 correzioni applicate (commit 930b756, suite 900 verde) |
| 3. Revisione critica delle modifiche al template (dopo 1) | radar-review `a3e1c2889756a7b66` | fatto: «regge con correzioni» (M1 peso, M2 media e percentuale su basi diverse, M3 opzioni a 0 contratti con capitale, L1–L8, test mancanti) |
| 4. Correzioni dalle revisioni (se servono) | radar-ui `a083a78721545e058` | fatto: template M2, M3, L1–L8, test mancanti, peso 848.061 byte, barra delle uscite in Oggi (commit 39eb213, suite 914 verde); Wallet e Profilo 930b756 |
| 5. Commit, unione completa nel ramo pubblicato, giro, verifica sul sito | sessione principale + radar-verifica | unione fe08241 sul ramo pubblicato (suite 914 verde nella copia unita), giro `daily.yml` 47482359725 riuscito alle 05:11 UTC del 05/12; verifica del sito in corso (radar-verifica `a186abc00adcc9ae8`) |
| 6. Nuovo controllo sulle aree corrette (2–3 controllori in parallelo) | radar-review | in corso dalle 05:15 UTC: pagina con capitale `a4a75cc6f3934a5bd`, Scanner/Wallet/Profilo `a52601bf62e684c33`, Telegram/stato/workflow `abaef799a1e43052b` |
| 7. Elenco finale all'utente, file di stato, disattivare il controllo orario | sessione principale | – |

### Ripresa del 05/12 alle 08:32 UTC (dopo il limite d'uso delle 05:50 circa, azzerato alle 08:30)
- Ricontrolli consegnati: R3 (Telegram, stato, workflow) e R2 (Scanner, Wallet, Profilo): «regge con correzioni», 0 gravi; voci in `stato/controllo/R3.md` e `R2.md`.
- Fermati dal limite e ripresi con SendMessage: correzioni Python e workflow (radar-dati `af107d2b988c6b980`, nessuna modifica su disco al momento della ripresa), verifica del sito (`a186abc00adcc9ae8`), ricontrollo della pagina con capitale (`a4a75cc6f3934a5bd`).
- Prossima azione: alla consegna del ricontrollo della pagina lanciare le correzioni di pagina (radar-ui: Wallet quotazione ferma con fonte unica, data di chiusura nel Profilo e nell'intestazione = `R.weekly.date`, riga dello Scanner che diverge da W3.2, lievi di R2 e ciò che emerge dal ricontrollo 1); poi suite, commit, unione nel ramo pubblicato, giro, verifica; infine elenco finale all'utente e disattivazione del controllo orario.
- Richiesta dell'utente delle 09:30 (ora italiana): rapporto sulle attività da concludere con tempi ed effort (dato in chat).

