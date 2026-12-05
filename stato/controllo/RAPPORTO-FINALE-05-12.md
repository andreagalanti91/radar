# Rapporto finale · revisione complessiva del 04–05/12/2026

Richiesta dell'utente: «Se è un errore è gravissimo. Fai check complessivo di tutto. Non deve esserci errori.» Seguita da
«procedi con tutte le task», «Tutto consigliato» (decisioni A–H) e «Devi finire tutti i lavori in questa sessione».

## Esito in breve
- **W3.2 non è cambiata.** Regole, stop, segnali e numeri identici, provato con:
  - un test che confronta `evaluate()` vecchio e nuovo su tutta la storia di BTC ed ETH;
  - il ricalcolo dal codice pubblicato, in tre verifiche del sito.
- **Posizioni live:**
  - BTC short da 65.285,70 (16/11), stop 63.052,38, +29,61% alla chiusura del 04/12;
  - ETH short da 2.125,33 (09/11), stop 2.104,95, +27,31%.
- **Tutto il lavoro approvato è pubblicato e verificato sul sito**, tranne quanto elencato sotto «Non fatto».
- **Un errore introdotto oggi e corretto:**
  - un test nuovo falliva solo sul server del giro (libreria `yaml` assente);
  - alle 14:06 UTC è partito un avviso Telegram «test falliti» non dovuto;
  - correzione e controllo anti-ricaduta in 0ea3c08.

## Cosa è stato fatto
### Numeri mostrati (controllo complessivo)
- **Opzioni:**
  - un denaro segnaposto non è più trattato come prezzo: la put 65.000 era valutata 5 $ invece di circa 13.200 $;
  - i prezzi sono verificati sul valore teorico;
  - i contratti si calcolano su quanto il budget compra davvero.
- **Capitale impostabile dal Profilo.** Oggi, Posizioni, Opzioni e i popup delle uscite seguono il tuo capitale:
  - prima con 10.000 $ al 70% mostravano −3.439 $ invece di −802 $;
  - le percentuali sul capitale usano una base unica.
- **Date.** BTC usa la data e il prezzo della chiusura settimanale di W3.2 (prima usava la chiusura giornaliera del giorno prima). Le durate coincidono fra le sezioni.
- **Scanner:**
  - ricalcolato con un motore indipendente: 106 monete su 106 uguali;
  - TON → GRAM con la storia raccordata;
  - prezzi piccoli a cifre significative;
  - etichetta quando BTC/ETH divergono da W3.2.
- **Wallet:**
  - le quotazioni ferme sono riconosciute con l'ora dell'exchange;
  - le schede dubbie restano fuori dal totale;
  - il prezzo a mano resta nel totale, con una nota;
  - «Apri posizione» chiede il prezzo all'exchange scelto.
  - Calcoli verificati a mano: long/short con leva, spot, euro, tasse, prezzo medio.
- **Livelli.** Un supporto già attraversato nella giornata non resta «primo supporto».

### Bot Telegram (decisioni C e D)
- **Ritocchi di solo testo in `weekly.py`:**
  - riga di salute con «prezzi fino al … · metriche fino al …»;
  - «chiuso in pari» per un'uscita a 0,00%;
  - un solo messaggio il giorno d'ingresso;
  - riga esplicita quando ETH non è calcolato;
  - stesso arrotondamento in dollari.
- **Allarme unico** (`radar/allarme.py`) al posto di guard e limiti: stesse condizioni e stesse chiavi, nessun avviso perso o ripetuto (verificato simulando un giro sullo stato reale).
- **Messaggi tolti:** salute «tutto ok», /limit, scelta v2, comandi dei wallet, invii di sentinella e scout, xinbox.
- **VIX** senza «Buy/Sell».
- **Resoconto del lunedì** riscritto nel formato W3.2 (`radar/resoconto.py`).
- **Ritentativi delle risposte del diario:** al massimo 3 tentativi o 24 ore, senza doppio invio.
- **Avvisi tecnici:** al massimo uno per tipo ogni 6 ore; ETH non calcolato una volta al giorno.

### Pagina
- **Sezioni spente fuori dalla pagina** (E1): da 989 a 776 KB.
- **«Guadagno protetto / Perdita massima allo stop»** in Oggi e Posizioni (B3): BTC +3,4%, ETH +1,0%, lo stesso importo della riga «Stop automatico».
- **Scheda «Funding e flussi dei futures»** in Posizioni (E2, variante A): dice quanto è lontana domenica la regola di distribuzione. Solo contesto, nessun effetto su W3.2. Oggi: «lontana» per BTC ed ETH.

### Workflow e affidabilità
- **Scritture atomiche dei file.**
- **Ripristino dopo un giro fallito.** Un CSV che ha perso righe torna alla versione precedente.
- **Limiti di tempo** sui passi del workflow.
- **Cache dello stato con ripiego** sul percorso vecchio, fino al 12/12.
- **Ogni giro estrae la testa del ramo.**
- **Test che girano anche senza PyYAML.**

### Ricerca (nessuna modifica a W3.2)
- **Strategia di uscita:**
  - 14 varianti preregistrate, nessuna passa;
  - lezione 135.
- **Wallet seguiti su Hyperliquid:**
  - analisi del wallet di riferimento;
  - due wallet simili scelti con criteri fissati prima dei risultati;
  - due anteprime.
- **Funding e flussi orari:**
  - verificata la stima del funding di domenica;
  - variante A scelta.

### Backup (richiesta del 05/12)
- **Copia giornaliera completa dal tuo computer** nella cartella Drive «Radar backup» (`deploy/backup.sh` per Mac, `deploy/backup.ps1` per Windows), con l'ultima 7 copie conservate.
- **Guida `BACKUP.md`**: ripristino da zero e elenco dei segreti.
- **Prova di ripristino** da un bundle reale.
- **Pulsante «Scarica i miei dati»** nel Profilo, per il database.
- **Guida e script caricati su Drive.**

## Verifiche
- **Suite completa verde a ogni pubblicazione:** 1024, 1058 e 1059 test, su copia pulita e sul ramo di pubblicazione.
- **Ogni correzione ha un test che fallisce senza la correzione.**
- **Tre verifiche indipendenti del sito** (V1, verifica 2, verifica 3):
  - le 9 sezioni a 400 e 1280 px, chiaro e scuro: 0 errori JS e 0 scorrimento orizzontale;
  - confronti a mano con e senza capitale.
- **Revisione indipendente delle modifiche al bot:** pubblicabile; le correzioni minori indicate sono state applicate.

## Non verificabile da qui
- l'accesso vero al sito, con il capitale e il Wallet salvati nell'account Supabase;
- il contenuto ricevuto su Telegram (dal registro risulta solo l'esito dell'invio);
- `api.binance.com` (risponde 451 dal contenitore);
- il ripristino reale della cache dello stato: non c'era nessuna cache da ripristinare.

## Non fatto (rimandato alla prossima release, scelta dell'utente)
- **A** Wallet seguiti in produzione (variante B, voce di menu propria).
- **B2** Registro sulla carta delle tre uscite.

## Azioni tue
1. **Attività del lunedì 08:41.** Ha ancora il testo W2 + MACD.
   - Il testo nuovo da incollare nella sua conversazione è in `stato/RESOCONTO-LUNEDI-NUOVO-PROMPT.md`.
   - In alternativa, mettila in pausa. Da qui la pausa non mi è stata consentita.
2. **Backup.** Installa Google Drive per desktop e Git, poi pianifica lo script come indicato in `BACKUP.md`. Una volta a settimana scarica i dati dal Profilo.
3. **H1.** Rigenera la chiave Coinalyze e salvala solo nei segreti di GitHub.
4. **H2.** Fai confermare a un commercialista il calcolo fiscale del Wallet (non è consulenza fiscale).
5. **Link nei messaggi tecnici del bot.** Resta fuori, come da regola del 25/11, salvo tua diversa indicazione.

Non è consulenza finanziaria né fiscale.
