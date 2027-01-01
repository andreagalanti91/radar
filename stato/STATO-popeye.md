# STATO: Popeye (@SailorManCrypto)
**Stato: IN CORSO** · aggiornato il 01/01/2027

## Richiesta originale (utente)
> Quello che ti chiedo è: Apprendi tutto il suo materiale. Fare una sezione nel tool in "altro" con nome Popeye, li inseriamo il suo diario e i suoi trading con i suoi movimenti anche in corso futuri e passati. Realizza te un algoritmo migliorativo da confrontare con le sue operazioni future. Hai domande?

Risposte dell'utente: pagina pubblica; le operazioni le manda in chat; «algoritmo funzionante come sua strategia, avvisi su Telegram "Strategia Popeye"»; «Procedi puoi pubblicare tutto».
Seconda richiesta (29/12/2026): «Devo farti analizzare tutti i messaggi per gli abbonati» (pagina subs del profilo). «Come facciamo?»

## Fatto
- Materiale pubblico letto (4 post) e tradotto in regole: `research/popeye/PREREG.md`, `radar/popeye_motore.py`.
- Test 2018 → 11/2026 su BTC ed ETH: **sei varianti, tutte respinte** (`research/popeye/RISULTATI.md`). Nessuna «versione migliorata» promossa.
- Dal vivo sulla carta: `radar/popeye.py` → `data/popeye_carta.json`, passo «Strategia Popeye sulla carta» in `daily.yml`, avvisi Telegram.
- Pagina «Popeye» in Altro: `radar/pages/popeye.js` e `.css`, `pubblica_popeye` in `radar/dashboard.py`, prove `tests/test_popeye*.py`.
- Sue operazioni: `radar/popeye_dati/operazioni.json` (15 dal diario pubblico del 13/09/2026).

## Regole decise
- Repository e sito sono pubblici. Dei post per abbonati non si scrivono qui testi, immagini, livelli o operazioni ancora aperte: solo mercato, lato e R, a operazione chiusa (`riservata: true`). Il modello Excel non si ridistribuisce.
- `dal_vivo: true` solo se l'operazione è stata registrata prima dell'esito; solo quelle entrano nel confronto. Nessun giudizio prima di 30 chiuse per parte.
- La regola dal vivo (V5) non si cambia durante il confronto. Nessun effetto su W3.2.

## Come si aggiunge un'operazione
Una riga in `radar/popeye_dati/operazioni.json` (campi come le altre; `pubblicata` = giorno del post, `dal`/`al` = periodo noto), poi `python -m unittest tests.test_popeye` e pubblicazione.

## Prossima azione
1. L'utente sta salvando in locale i messaggi riservati (consigliata una registrazione dello schermo mentre scorre; vanno bene anche i `.mhtml`). All'arrivo: estrarre i fotogrammi con contenuto nuovo (prova riuscita su un video finto di 60 post), leggere tutto, aggiornare regole e operazioni rispettando le regole sui post riservati.
2. Capire dai post se dà ingressi e stop in anticipo: solo così il confronto è possibile.
3. Idea per dati futuri, criterio da scrivere prima: V5 solo a 4h (buona nel test, ma scelta dopo aver visto i numeri).

4. **Limite scoperto il 29/12/2026**: i range del nostro motore non coincidono con quelli di Popeye (0 su 4 esempi del suo strumento riservato, 23/12/2026 07:00 UTC). Lui ammette piccoli sforamenti del bordo, noi prendiamo l'estremo assoluto. Il test respinge la nostra traduzione, non i suoi range. Una versione 2 va preregistrata da capo; il periodo 2018–2026 non è più vergine. I suoi parametri vengono da un post riservato: non scriverli qui.
5. Le operazioni in tempo reale potrebbero stare nella stanza Telegram degli abbonati: chiesto all'utente di verificare ed esportare la chat.

6. **Raccolta dei post riservati ricevuta il 29/12/2026** (145 post, 16/11–27/12, riassunti dell'utente): contenuto a pagamento, NON è nel repo; in una sessione nuova va riallegata. Verifica fatta sui prezzi a 1 minuto (Binance; HYPE a 15 minuti da Hyperliquid), con l'orario ricavato dall'id del post (`(id >> 22) + 1288834974657` ms):
   - gli esiti dichiarati controllabili sono compatibili con i prezzi;
   - conta QUANDO è uscito il post: tenere separate le operazioni pubblicate prima dell'esito da quelle pubblicate dopo, e segnare quelle senza chiusura;
   - operazioni tradizionali (S&P 500, Brent, oro, ANT) non controllate.
7. **Secondo giro fatto il 29/12/2026: 0 varianti su 9** (apertura di New York ×5, range versione 2 ×4), Lezione 159, `research/popeye/PREREG2.md` e `RISULTATI2.md`. Codice e regole consegnati all'utente in `popeye-secondo-giro-prereg.tgz` (impronte in PREREG2), non nel repo. V5 resta sulla carta.
8. Pagina aggiornata: 11 operazioni riservate chiuse (solo mercato, lato, R), sezione «Quando le ha pubblicate», spiegazione di 1R, secondo giro di prove.
9. **Prossima azione**: registrare le operazioni nuove appena pubblicate, prima dell'esito (`dal_vivo: true`); chiesto all'utente se i post del 19, 24 e 25 novembre erano annunci o aggiornamenti e se Telegram li anticipa. Nessun altro test di regole finché non c'è materiale nuovo.

10. **Decisione dell'utente (29/12/2026): Popeye resta in monitoraggio**, nessun nuovo lavoro finché non arrivano sue operazioni. Si prosegue con W3.2, sempre operativa, e con Infraday (`radar/infraday.py`) così com'è: sulla carta, con gli avvisi.

11. **Screener di Popeye (29/12/2026)**: l'utente ha dato il suo link personale. Il link NON va nel repo né nel codice; il radar non lo legge. Provate le sue misure come filtro per Infraday: 0 utili su 5
   (`research/popeye/PREREG3.md`, `RISULTATI3.md`, Lezione 160). Infraday e W3.2 non cambiano. Analisi dello strumento finita: i calcoli tecnici tornano, la sua regola dei range NON è quella del secondo giro
   (R1–R4 respingono la nostra approssimazione). Difetti: frasi sui flussi scritte anche senza dati, «24h» calcolate fra chiusure giornaliere, strumenti in errore non dichiarati, calendario fermo.
   Unica domanda aperta: la regola esatta come strategia a sé (preregistrare prima; attesa bassa). Si fa solo se l'utente la chiede.

12. **Articolo pubblico «229 Trades. 190R+. Nothing Removed.» (29/12/2026, https://x.com/SailorManCrypto/status/2137968988587999590)**, mandato dall'utente. Dichiara 229 chiuse, +193R, 63% vinte (pari esclusi), calo massimo
   −2,5R, 12 mesi su 12 positivi, 118 operazioni di range (+105,1R) e 26 all'apertura di New York (+36,6R). Controllo: i totali per mese, setup, moneta e lato tornano fra loro; calo e serie negative sono fortunati ma possibili.
   Non dimostrato: nessun elenco delle operazioni, nessun costo citato. Annunciate prima dell'esito ne conosciamo 8, per +0,10R. Mancano nei nostri dati 13 operazioni di novembre (+8,2R) e 12 di dicembre (+12,3R):
   da chiedere dove le ha pubblicate. Nessuna regola nuova da provare. Pagina non ancora aggiornata: proposto all'utente un riquadro «Il suo 2026, dichiarato».

13. **Scheda «Value Area» (01/01/2027)**, mandata dall'utente («Apprendi, analisi»): quarto giro, `research/popeye/PREREG4.md` e `RISULTATI4.md`, Lezione 163. Operazioni 0/4; il prezzo più scambiato attira ma meno dei costi; il rientro veloce
   non va verso l'interno. Nessuna modifica a radar, V5, Infraday o W3.2. Regole complete e codice consegnati all'utente in `popeye-quarto-giro-volumi.tgz` (impronte in PREREG4), non nel repo: non sappiamo se la scheda è pubblica.

## Pubblicazione
29/12/2026, commit ef995d6 sul ramo pubblicato. Suite 2.215 test verde.
