# Stato: Grafico, Dwell Levels con poche linee (30/12/2026)
Richiesta: «Su grafico dwell levels inserisci solo quelle importanti. Ho troppe linee orizzontali».
- PUBBLICATO il 30/12/2026 (1e11ed0), verificato sul sito a 400/1280 px chiaro e scuro: da 40 linee a 6 = le 4 dell'utente + il primo livello degli ultimi 10 giorni sopra e sotto il prezzo (`dwImp`). Zone storiche, memoria e giorni passati solo con «Mostra tutti». Con Dwell acceso si spengono le altre linee tranne il trailing di W3.2 (`gxSolo`), spegnendolo tornano com'erano.
- Non nostri, falliscono anche senza la modifica: test_scanner_ux.test_barra_fissa_e_avviso_sempre_in_vista, test_notizie_azioni.test_card_con_i_dati.
