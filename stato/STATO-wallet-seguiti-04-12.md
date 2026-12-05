# STATO · Wallet seguiti (Hyperliquid) · 04/12/2026
Stato: IN CORSO (fase 5 pronta, da pubblicare)

## Prompt originale (per intero)
"Voglio aggiungere una sezione dove controllo dei wallet di hyperdash.
Questo è il primo https://hyperdash.com/address/0x2fcb6898d5a0623de19c3691904927685014c4d8
Ricostruzione delle sue operazioni
Analisi delle sue operazioni
Voglio avere l'idea di completa del suo pensiero, delle mosse passate e delle future"

Seguito: "Procedi su tutto. Per altri indirizzi non li ho, ma puoi in parallelo fare una ricerca te di altri 2 wallet similari.
Poco drawdown, buon p&l. La mia strategia la conosci. Poche mosse ma buone. Avvia un ciclo"

## Scelte
- Modello Fable 5.2, effort medio. Tutto A (scelte di default).
- Posizione: voce "Wallet seguiti" nella pagina Hyperliquid esistente (pagina separata: index al limite di peso).
- Aggiornamento ogni ora, nessun avviso Telegram.
- Prima ricostruzione e analisi all'utente, poi anteprima; pubblicazione solo dopo la scelta dell'utente.
- Criteri fissati prima dei risultati: research/wallet_seguiti/CRITERI.md.

## Fasi
1. Raccolta e ricostruzione del wallet di riferimento (agente A). [x] radar/seguiti.py, data/seguiti/, research/wallet_seguiti/RICOSTRUZIONE.md (26.682 esecuzioni dal 19/11/2025, 126 operazioni)
2. Ricerca di 2 wallet simili secondo CRITERI.md (agente B). [x] commit e253e9d · 30 conti superano gli 8 filtri; i primi 5 della
   classifica scritta sono in gran parte non-trader (posizione unica, spot HYPE con copertura); più vicini allo stile dell'utente:
   n.4 0x1271bf… (short su monete minori, 16/17 in utile) e il 13° 0x21eaae… (BTC/ETH 67% del volume, long e short, 6 aperture/mese).
   Deciso con «Procedi come credi sia meglio» (04/12): filtri 9 e 10 scritti in CRITERI.md Parte 3 prima del ricalcolo (commit
   d5c2454: risultato dai perp ≥ 50% del totale; almeno 5 operazioni chiuse) e classifica rifatta sugli stessi dati (834e90f,
   simili/SIMILI.md, sezione "Aggiornamento"): passano in 6; SCELTI 0x1271bf72a18549ee6d2ea3ab7e5dd4ae1c4eb05f e
   0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352; riserve 0xc822d3…, 0x5643fd…, 0xce5084…. Scelta stabile con soglia fra 4 e 13 operazioni.
3. Analisi del wallet (dopo 1). [x] research/wallet_seguiti/ANALISI.md, analisi_2fcb.json; revisione critica fatta (regge con correzioni, tutte applicate)
4. Anteprima della sezione a 400/1280 (dopo 1). [x] stato/ux-varianti/seguiti/ (variante A a blocchi, B con selettore Ora/Operazioni/Metodo); in attesa della scelta dell'utente
5. Revisione, test, aggiornamento automatico, pubblicazione dopo la scelta dell'utente. [~] Messa in produzione preparata il 05/12
   (agente radar-wallet; decisioni A1-A4 «Tutto consigliato»: variante B, voce «Wallet seguiti», movimenti in sequenza, 3 frasi).
   NON committata, NON pubblicata: restano commit, push, deploy e verifica sul sito (sessione principale).
   - Sezione in file a parte: radar/pages/seguiti.js + seguiti.css → site/seguiti.js (CSS incluso, ~65 KB) e site/seguiti/*.json,
     scaricati solo aprendo #seguiti (sgLoad nel template). Pagina di test 637.342 → 638.225 byte (< 640.000; soglia 850.000 invariata).
   - Template (modifica minima): SEG_ON, voce «Wallet seguiti» dopo Wallet (menu e barra), vista vuota #v-seguiti, icona i-seg,
     caricatore con Riprova. dashboard.py: pubblica_seguiti() (errore non bloccante), R._seguiti = "seguiti.js?v=impronta".
   - Tre wallet in data/seguiti/elenco.json (Wallet 1 = 0x2fcb… riferimento, Wallet 2 = 0x1271bf…, Wallet 3 = 0x21eaae…), dati
     raccolti dall'API pubblica il 05/12 (Wallet 2: 9.316 esecuzioni dal 19/12/2025; Wallet 3: 9.201 dal 05/11/2025; quadratura ok).
   - Analisi scritta solo per Wallet 1 (campo "analisi" di elenco.json → research/wallet_seguiti/analisi_2fcb.json, ferma al 04/12;
     la scheda lo dice). Wallet 2 e 3: frasi e numeri calcolati nel browser dai loro dati, nessun testo inventato; confronto con W3.2
     e limiti dettagliati non disponibili per loro. analisi.py non generalizzato (128 KB, testi pensati per 0x2fcb).
   - JS adattato alle chiavi attuali: prezzi/prezzo_ora/distanza_pct (niente più analisi.scala_ordini né prezzi.json), ordini di
     acquisto e stop (tacca vuota, testi al condizionale per lato), flussi separati per sottoclasse, chiusura_forzata, polvere esclusa
     da elenco e conteggi, elenco dal riepilogo (non scarica i tre file), selettore fra i tre wallet.
   - Workflow orario daily.yml: passo «Wallet seguiti (Hyperliquid)» prima del giro, continue-on-error, timeout 4 min (un giro
     incrementale ≈ 1 minuto, ~31 richieste per wallet); job 20 → 24 minuti. radar/seguiti.py: scritture atomiche e file delle
     esecuzioni scritto in coda (nuovo membro gzip) invece di riscritto: il repository cresce solo delle righe nuove.
   - Test: tests/test_seguiti_pagina.py (16, fallisce sul codice precedente); aggiornate le attese di menu e timeout in
     test_dashboard_sezioni, test_profilo, test_workflows, test_alerts. Suite completa: 1114 test OK.
   - Render: 85 immagini stato/ux-varianti/seguiti/img/prod_*.png (400/1280 chiaro e scuro, 360 px; tre viste per i tre wallet,
     operazione aperta, risultato per moneta/per lato, popup posizioni/ordini/risultato/flussi/metodo/limiti): nessun errore JS,
     nessuno scorrimento orizzontale, nessun elemento fuori schermo.

Prossima azione: sessione principale: rivedere il diff (file elencati sopra; i file data/seguiti/ dei due wallet nuovi vanno
aggiunti), commit, push, deploy e verifica di #seguiti sul sito a 400/1280 px. Poi decidere se scrivere un'analisi descrittiva
anche per Wallet 2 e 3 e se aggiornare quella di Wallet 1 (oggi ferma al 04/12: le frasi «oggi» del popup sono di quel giorno).

## Note per la messa in produzione
- Le anteprime in stato/ux-varianti/seguiti/dati/ usano la PRIMA versione di analisi_2fcb.json: dopo la revisione sono cambiate/tolte chiavi
  (scala_ordini[].liv ora ha 6 elementi; tolte osservazioni, esposizione_per_mese, flussi.voci; nuove in numeri: rialzo_prima_short_monete_minori,
  dopo_short_monete_minori, short_passivo, funding_short_monete_minori…). Il JS va adattato.
- JSON del wallet: nuove chiavi prezzi, ordini[].prezzo_ora/distanza_pct, flussi separati, chiusura_forzata, polvere; elenco.json ha riepilogo.
- dashboard.py incolla radar/pages/* nell'index (≈ +59 KB): la sezione va caricata come file a parte (index al limite di 850 KB).
- Workflow orario: python3 -m radar.seguiti (≈ 30 richieste a giro); il file delle esecuzioni (741 KB) viene riscritto a ogni esecuzione nuova.
- Controlli mancanti sulle anteprime: popup posizioni/risultato/flussi/limiti, vista "Per moneta / Per lato", larghezza 360 px.
