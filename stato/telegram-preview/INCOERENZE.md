# Messaggi Telegram · incoerenze trovate · 06/12/2026

Testi letti dalla galleria generata dal codice (`index.html`, `genera.py`). Esito delle correzioni del 07/12 in fondo. Ogni voce ha una
proposta da approvare. Ordine: prima quello che può confondere una decisione, poi la forma.

## A · Possono confondere (priorità alta)

1. **Il diario suggerisce la parola «w2»** (`journal.handle`, /entrato senza lato né segnale attivo):
   «Nessun segnale W3.2 BTC attivo: specifica il lato, es. /entrato 89310 btc **w2** long». Il nome di una strategia
   vecchia arriva all'utente come esempio da copiare.
   Proposta: esempio senza strategia: «es. /entrato 89310 btc long».

2. **Il riepilogo e il resoconto del lunedì dicono «lunedì» quando è già lunedì.** Con lo stato «uscita» o «segnale» calcolato
   sulla chiusura di domenica, il riepilogo delle 00:07 UTC di lunedì scrive «Oggi 07/12 · chiudi BTC lunedì; entra short su
   ETH lunedì» e «Chiusura lunedì all'apertura»; il resoconto delle 08:41 (ora italiana) fa lo stesso, a uscita già eseguita.
   Proposta: se il giorno del messaggio è lunedì, «oggi all'apertura (00:00 UTC)» oppure «eseguito alle 00:00 UTC» quando
   l'operazione risulta già fatta. Da verificare su un lunedì vero con uscita.

3. **Allarme livello 2: lo stesso calo detto due volte, con due nomi.** «• Calo del conto del modello dal massimo del 02/11/2026:
   −23,2% (peggiore storico −21,1%)» e subito sotto «• Equity −23,2% dal massimo del 02/11/2026 (soglia −15%)».
   Proposta: una riga sola per fatto, con le due soglie: «Calo del conto del modello −23,2% dal massimo del 02/11 (attenzione
   −15%, peggiore storico −21,1%)»; «equity» → «conto».

4. **🛑 accanto a «Uscita automatica» anche quando l'uscita è in profitto** (segnale in ritardo, in corso, uscita annullata,
   distribuzione, ripristino). 🛑 è anche «stop toccato», «uscita in perdita» e «chiuso in perdita»: chi legge solo le icone vede
   un allarme. Il messaggio dell'uscita spostata invece sceglie già 🎯/🛑 in base all'esito.
   Proposta: icona dell'uscita automatica secondo l'esito (🎯 se oltre l'ingresso, 🛑 se sotto), come `_if_hit`, oppure nessuna
   icona sulla riga del livello.

5. **Due avvisi per lo stesso guasto (aperto dal 05/12).** «Radar · giro interrotto» (codice, `cli.run_stopped_alert`) e
   «Radar · giro non completato (run · passo Python)» (daily.yml) partono entrambi, una volta ogni 6 ore ciascuno.
   Proposta: tenere solo quello del workflow quando il passo Python fallisce (il codice scrive il motivo nel log) oppure far
   saltare l'avviso del workflow se il marcatore `run_stopped_alert` della fascia è già scritto.

6. **Errore di calcolo del segnale: due strade diverse per BTC ed ETH.** BTC ha un messaggio suo («⚠️ BTC · Segnale non
   calcolato in questo giro» con l'eccezione in `<code>`); ETH finisce dentro il messaggio di salute («W3.2 ETH non calcolato:
   stop di ETH non sorvegliato finché dura»), che per ETH dice anche la conseguenza (stop non sorvegliato) mentre quello di BTC
   dice «posizione e livelli comunicati restano validi» senza ricordare che lo stop orario non gira.
   Proposta: stesso messaggio per i due asset (`format_w3_error(err, asset)` esiste già) con la stessa frase sulla
   sorveglianza dello stop.

## B · Testi superati o morti nel codice

7. **Docstring e workflow dei wallet dicono ancora «alert Telegram»** (`radar/wallets.py` in testa, `.github/workflows/wallets.yml`
   «alert Telegram sui cambi», commento «Per riprendere: … RADAR_WALLET_ALERTS=1»), ma dal 05/12 la sentinella scrive solo nel
   log. Riaccendere le variabili oggi non manda nulla.
   Proposta: aggiornare i due testi («solo log, messaggio tolto il 05/12/2026») o togliere il workflow.

8. **Testi wallet irraggiungibili ancora nel modulo**: `wallets.command` (con `PAUSED`, `HELP_W`) non è più chiamato da nessuno;
   `candidate_text` si usa solo per il log dello scout e ha ancora il prefisso vecchio «RADAR · WALLET · nuovo candidato» e il link
   alla «pagina Wallet» (`#wallet`), sezione nascosta.
   Proposta: togliere `command`, `PAUSED`, `HELP_W` e il link; se il testo del candidato resta per il log, togliere l'HTML.

9. **Resti di v2 nel diario**: `warn = "" if sd or strat == "v2"`, il ramo «Segnale ingresso / Confronto col segnale» di
   `_cmp_text` per le strategie diverse da W3.2, `W_V2`, il prefisso `label()` in maiuscolo per strategie non W3.2. Nessuno li vede
   oggi, ma tengono vivo il caso «v2».
   Proposta: togliere i rami v2 (i trade v2 già nel registro restano leggibili con `label`).

10. **Docstring di `radar/coherence.py`**: «I problemi in corso entrano anche nel messaggio di salute quotidiano» — non è più vero
    dal 05/12 (problema 3 di BOT-STATI). Proposta: correggere la riga.

11. **Nome del job nel messaggio del workflow**: «giro non completato (run · passo Python)» e «(liqsnap snap)»: «run» e «snap»
    sono i nomi tecnici dei job, non dicono nulla all'utente.
    Proposta: «Radar · giro orario non completato (passo Python)» e «Radar · fotografia on-chain non completata».

## C · Formati diversi fra messaggi

12. **Dollari scritti in tre modi**: «$30.000» (quasi ovunque), «10.000 $ → 81.278 $» (resoconto, storico) e «20.000 $» (/aiuto);
    «+$1,62» con i centesimi (resoconto, Scommesse) e «$13,40» (commissioni del diario).
    Proposta: sempre «$30.000»; centesimi solo sotto i 100 $.

13. **LONG/SHORT maiuscolo negli eventi, minuscolo nel riepilogo, nel resoconto, nella salute e nel diario** («Nuovo LONG»,
    «BTC long», «Registrato ingresso long»).
    Proposta: una regola sola (maiuscolo nei titoli e nelle righe di posizione, come gli eventi).

14. **Stesso stato, parole diverse**: «nessuna posizione» (riepilogo), «⚪ BTC fuori» (salute), «fuori dal mercato» (riga 1 del
    riepilogo), «Ora nessuna posizione» (uscita eseguita). Nella salute «ETH non calcolato» è l'unico stato senza icona.
    Proposta: «nessuna posizione» ovunque; «⚪ ETH non calcolato».

15. **Nome della fonte dei futures**: «fonte perp non disponibile» e «dati perp: 2 giorni mancanti» (salute, coerenza: nome
    tecnico della cache), «futures fino al …» (riga di salute con fonte indietro), «flusso dei futures» (eventi), «Flussi: perp …»
    (riepilogo).
    Proposta: usare `cli.NOMI_FONTI` anche in `source_lines` e in `coherence` («futures», «prezzi», «metriche»).

16. **Date con e senza anno**: allarme («02/11/2026», «31/10/2026») e coerenza dello storico («09/03/2025») con l'anno; tutto il
    resto «gg/mm». Per lo storico l'anno serve; per l'allarme (date recenti) no.
    Proposta: anno solo per date di un altro anno.

17. **VIX con due decimali nel suo avviso («VIX 16,80») e uno nel riepilogo («VIX 16,8»)**; «S&amp;P 500» nel VIX, «S&amp;P» nel
    riepilogo.
    Proposta: un decimale e «S&amp;P 500» in entrambi.

18. **Percorsi interni nei messaggi**: il VIX chiude i dettagli con «dati storici: research/vix_alert»; la salute con «ultimo giro
    06/12 07:07 UTC» in coda a «Dati fino al …» ripete la data già detta da «Segnali calcolati sui dati fino al 05/12» due righe
    sopra.
    Proposta: togliere il percorso; nella salute una sola riga sulla data dei dati.

19. **Diario: italiano e inglese mescolati e un plurale sbagliato** in /registro: «slittamento ingresso» e «slippage» nella stessa
    risposta, «Medie su 1 trade», «(W3.2, 1 operazioni)».
    Proposta: «slittamento» ovunque; singolare/plurale con `_n` come nel resoconto.

20. **Risposte del diario senza la riga 1 in grassetto** (formato comune del 25/11): «✅ Registrato ingresso long W3.2 BTC a
    $89.310 · 0,3 BTC = $26.793 · commissioni $13,40 (bybit) · id 2026-12-07-1» in un'unica riga lunga; il resto del bot ha
    titolo + righe «etichetta: valore».
    Proposta: «✅ <b>BTC · ingresso LONG registrato a $89.310</b>», poi quantità/importo, commissioni, confronto col modello.

21. **Link in fondo**: «Apri la dashboard» nei messaggi di trading e nel riepilogo, «Dettagli del giro» nei workflow, nessun link
    in salute, coerenza, VIX, errori (scelta del 25/11, in attesa di decisione dell'utente da BOT-STATI). Il «Test di
    connessione» è l'unico messaggio di una riga sola.
    Proposta: decidere la regola (link anche in salute e coerenza, utili per controllare).

22. **Due icone per «riepilogo»**: 📋 per «Oggi» e per il resoconto del lunedì, 📒 per il diario; ⚠️ sia per i problemi tecnici sia
    per «Avvisi ripristinati» (che è un messaggio della strategia, senza guasto da risolvere).
    Proposta: ⚠️ solo per i guasti; «Avvisi ripristinati» con ℹ️ o ⚪.

## D · Da decidere (non errori)

23. **Strategie su carta nel resoconto del lunedì** («Sulla carta: Scommesse · Short emergenti · TRX»): approvato il 05/12 (C3),
    ma la regola dell'interfaccia dice che ciò che è solo testato non va nel tool. Il dettaglio lo dichiara «solo informativi,
    nessun capitale». Da confermare con l'utente.

24. **Nessuna priorità reale**: tutti i messaggi partono con la stessa notifica sonora, dallo stop toccato al «VIX sotto 15» e
    alle risposte del diario. La colonna «Priorità» della galleria è una lettura proposta (🔴/🟠/⚪), base per l'idea 5
    (anti-rumore) di STATO-avvisi-telegram.md: `disable_notification` per i ⚪ e notte silenziosa.

---

## Esito delle correzioni · 07/12/2026 (agente dati, solo testo e forma)

Vincolo rispettato: nessun cambio a quando o come partono i messaggi, a marcatori e stato, né a prezzi, stop, decisioni e logica
di W3.2. Nessun avviso nuovo. Test: `tests/test_incoerenze_telegram.py` (30 test, uno o più per voce) più i test esistenti
riallineati ai testi nuovi. Galleria rigenerata con `genera.py` (nessun invio).

**Regole scritte** (in testa a `radar/telegram.py`):
- dollari: «$30.000», «+$2.250», «−$4.745»; centesimi solo sotto i 100 $ (`usd_c`); milioni «$38,2M» (`musd`). Eccezione
  dichiarata: i prezzi eseguiti del diario sotto $10.000 (ETH) restano con i centesimi, sono la precisione dell'eseguito;
- date: «gg/mm»; «gg/mm/aaaa» solo se la data dista più di 6 mesi dal giorno del messaggio (`data_breve`, `anni_brevi`).
  Applicata dove servono date vecchie (allarme, coerenza); `dm()` resta per le date della settimana e della posizione;
- LONG/SHORT maiuscolo per il lato di posizioni, segnali, scenari (W3.2, diario, registri sulla carta); minuscolo solo come
  categoria di dati di mercato (liquidazioni long/short, conteggi dello scanner);
- fonti: «prezzi», «futures», «funding», «metriche» (`telegram.NOMI_FONTI`, `cli.NOMI_FONTI` è lo stesso oggetto);
  lo strumento degli short è «futures perpetui»;
- stato senza posizione: «nessuna posizione»;
- di lunedì: «oggi all'apertura (00:00 UTC)» al posto di «lunedì all'apertura».

| Voce | Esito | Cosa |
|---|---|---|
| 1, 3, 4, 10 | risolte il 06/12 | (lavoro precedente) |
| 2 | **risolta** | riepilogo e resoconto di lunedì: «chiudi BTC; entra LONG su ETH all'apertura di oggi», «Chiusura oggi all'apertura (00:00 UTC)»; test su lunedì 07/12/2026 e su domenica 06/12 (resta «lunedì») |
| 5 | **lasciata** | vedi sotto |
| 6 | **risolta** | `format_w3_error(err, asset, stop_scoperto)` aggiunge «Stop di BTC non sorvegliato finché dura…» se dallo stato risulta posizione aperta o ingresso in arrivo; la riga di salute di BTC è ora «W3.2 BTC non calcolato[: stop di BTC non sorvegliato finché dura]», stessa forma di ETH (`cli.w3_ko_line`). Quando parte e marcatore `w3_error_alert` invariati (test nel giro finto) |
| 7 | **risolta** | commenti di `wallets.yml`: «i cambi vanno solo nel log», RADAR_WALLET_ALERTS oggi non manda nulla (variabile lasciata nel passo, il test la richiede) |
| 8 | **lasciata** | `wallets.command`, `PAUSED`, `HELP_W` sono chiamati da `tests/test_watch.py` e la galleria mostra `PAUSED`; `candidate_text` serve allo scout (log) e a `command`. Non è codice certamente morto: da togliere insieme ai test se l'utente decide di chiudere la sezione wallet |
| 9 | **parziale** | tolti i due rami certamente morti in `journal.handle` (`strat == "v2"`, `a["strategy"] == "v2"`: `parse` non restituisce mai «v2»). Lasciati `W_V2`, i rami v2 di `_avg`, `compare`, `link` e `_cmp_text` («Segnale ingresso»): servono a leggere le operazioni v2 già registrate e sono provati da `tests/test_journal.py::test_link_col_segnale` |
| 11 | **risolta** | «Radar · giro orario non completato» + «Passo fallito: calcolo del giro (dati, segnali, avvisi).» o «…un altro passo (preparazione, salvataggio o pubblicazione).»; liqsnap «Radar · catena oraria non completata» + «Passo fallito: fotografia delle liquidazioni on-chain o avvio del giro orario.». Tolta solo la variabile JOB (non più usata); chiavi della cache e condizioni invariate |
| 12 | **risolta** | «$10.000 → $81.278» nello storico del resoconto, «≥ $20.000» in /aiuto, Scommesse con centesimi solo sotto 100 $, liquidazioni «$48,6M» |
| 13 | **risolta** | LONG/SHORT maiuscolo in riepilogo, resoconto (anche TRX), salute, diario, scenari della domenica, «Ingresso W3.2 probabile», ripristino, coerenza dello storico. Le frasi citate dal registro provvisori/definitivi («tieni il long») restano come sono scritte nel registro |
| 14 | **risolta** | «nessuna posizione» in riga 1 del riepilogo e nella salute («⚪ BTC nessuna posizione»), «⚪ ETH non calcolato» con l'icona |
| 15 | **risolta** | «fonte futures non disponibile», «fonte ETH prezzi ferma al 03/12», «fonte futures: 2 giorni mancanti…», «Flussi: futures +0,62σ», «flusso dei futures» in distribuzione e segnale annullato, «Mercato: futures perpetui» |
| 16 | **risolta** | allarme e coerenza con la regola dei 6 mesi riferita al giorno dei dati: «dal massimo del 02/11», «decisione del 29/11», storico del 2025 con l'anno. Senza giorno di riferimento (chiamate dirette) l'anno resta, come prima |
| 17 | **risolta** | VIX con un decimale in tutti e tre i messaggi («VIX 31,4», «+2,5 punti»); «S&amp;P 500» anche nella riga Mercati |
| 18 | **risolta** | tolto «dati storici: research/vix_alert»; nella salute con la nota «Segnali calcolati sui dati fino al …» la riga sotto dice solo «Ultimo giro …» (con fonti indietro resta «Prezzi fino al … · metriche fino al …», che dice altro) |
| 19 | **risolta** | /registro: «slittamento» ovunque, «Medie su 1 operazione (1 chiusa)», «(W3.2, 1 operazione)», «slittamento positivo = peggio del modello» |
| 20 | **risolta** | tutte le risposte del diario con riga 1 in grassetto: «✅ <b>BTC · Ingresso LONG registrato a $89.310</b>», poi Quantità, Commissioni, confronto col modello, «W3.2 · id …»; errori con «❔ <b>…</b>» e una riga d'esempio; articolo giusto («dallo SHORT») |
| 21 | **lasciata** | regola dei link in attesa di decisione dell'utente (BOT-STATI) |
| 22 | **parziale** | «Avvisi ripristinati» con ℹ️ (⚠️ resta solo ai guasti). 📒 del diario lasciata: è il diario, non un riepilogo |
| 23, 24 | **decisioni** | non toccate (vedi sotto) |

**Voce 5, perché resta.** I due avvisi nascono da due canali indipendenti: il codice («giro interrotto», con la causa, marcatore
in `data/state.json`) e il workflow («giro orario non completato», con il link, marcatore nella cache di Actions). Per evitarne
uno bisognerebbe far leggere al workflow il marcatore del codice o viceversa, cioè cambiare quando parte un avviso e intrecciare
due marcatori: è escluso dal vincolo. Non è nemmeno sicuro al 100%: il marcatore del codice può essere di un giro precedente
della stessa fascia (guasto diverso), lo stato può non arrivare al passo del workflow (file ripristinato da «File integri»),
Telegram può confermare uno solo dei due; in ognuno di questi casi togliere un avviso farebbe perdere l'unico rimasto. Il
doppione resta, al massimo uno per canale ogni 6 ore; ora i due testi si distinguono a colpo d'occhio (causa contro passo).

**Voci 23 e 24 (decisioni per l'utente).** 23: il resoconto del lunedì mostra «Sulla carta: Scommesse · Short emergenti · TRX»
(approvato il 05/12, C3) ma la regola dell'interfaccia dice che ciò che è solo testato non va nel tool: tenere la riga, spostarla
nei dettagli o toglierla. 24: tutti i messaggi suonano allo stesso modo, tranne gli avvisi informativi ⚪ del 06/12 già
silenziosi: decidere se estendere `disable_notification` ad altri messaggi ⚪ (VIX, riepilogo, risposte del diario) e la notte
silenziosa anche per loro.
