# Blocco A · avanzamento (04/12/2026)

File toccati: `radar/dashboard_template.html`, `tests/test_controllo_a.py` (nuovo, 30 test), `tests/test_capitale.py`, `tests/test_posizioni_opzioni.py`, `tests/test_uscite.py`, `tests/test_oggi_schede.py`.
Peso di partenza della pagina (tests/test_pagina_leggera.py): 849.518 byte, soglia 850.000.
Render di lavoro: report pubblicato del 04/12 18:06 UTC (riga `const R = ` + file a parte), scratchpad `A/`.

Test esistenti cambiati: `tests/test_capitale.py::test_10000_con_70_30` (A21: importi a contratti interi, 12 × importo per contratto, non più × 7/30);
`tests/test_posizioni_opzioni.py::Struttura.test_opzioni` (la stringa del sorgente ora è `px(am(P.spesa, P))`).
`tests/test_uscite.py::test_riquadro_quando_esce` (due stringhe del sorgente: `body("ETH", E, REFE.px)` per A2, `openQ(px)` per A4);
`tests/test_oggi_schede.py` (A2/A3: il totale dichiara "ETH alla chiusura del 25/11" e "ETH non compreso"; data aggiunta al report di prova; marcatore del blocco CSS k- accorciato).
Peso finale: template 458.198 byte (partenza 458.140); pagina di prova 849.382 byte, margine 618 sulla soglia di 850.000 (non alzata).
Spazio liberato: doppioni (attributi delle icone, formattatori di date, elenco delle operazioni, mappa KN) e commenti lunghi accorciati; nessuna funzione tolta.
Chiusura del 05/12: suite completa 889 test, tutti verdi (`python3 -m unittest discover -s tests -q`); `tests/test_pagina_leggera.py` verde, pagina di prova 849.382 byte.
Render finali: `stato/ux-varianti/controllo/img/a-<sezione>[-capitale]-{400,1280}-{chiaro,scuro}.png` (100 immagini: oggi, preanalisi-dettagli, posizioni, opzioni, scanner, grafico, notizie
con capitale non impostato e impostato a 10.000 $ con 70% BTC, più i popup toccati e il Simulatore); report pubblicato del 04/12 18:06 UTC; zero errori JS, zero scorrimento orizzontale.
Capitale non impostato: importi dell'esempio su 60.000 $ identici a prima (confronto fra il template di HEAD e quello modificato sullo stesso report: BTC +$5.598 al prezzo del report,
ETH +$5.892, totale +$12.690 / +21,2%, uscite, piano e opzioni invariati). Cambiano solo etichette e date, la % in guadagno sulle chiuse (A12), la riga "Valore alla chiusura" nel popup di ETH,
e l'etichetta "ingresso" sulla traccia, che senza prezzo dal vivo non si scrive più (resta la tacca e "Dall'ingresso a $…").
Trovati guardando i render e corretti con il loro test: popup dello storico delle opzioni largo 742 px a 400 px (A6), "ora 50.166" nella pagina Opzioni per una chiusura (A14), etichetta "toccato" tagliata a 400 px (A20), etichette della traccia sovrapposte con "chiusura gg/mm" (A14).

| Voce | Esito | Test (tests/test_controllo_a.py) | Nota |
|---|---|---|---|
| A1 | fatta | Mercati.test_a1_vix_e_treasury_in_punti | VIX e Treasury: variazione in punti con il segno, senza "%", e nota in fondo alla tabella |
| A2 | fatta | Eth.test_a2_eth_dal_vivo_stessa_catena_di_btc, Eth.test_a2_senza_prezzo_vivo_si_dichiara_la_chiusura | ETH con la stessa funzione di BTC (startLive: Binance, poi Coinbase); senza prezzo vivo "alla chiusura del gg/mm" su riga, totale e aria-label |
| A3 | fatta | Eth.test_a3_eth_mancante_si_dice | senza `weekly_eth`: "ETH: dati non disponibili, non compreso nel totale" in Oggi e Posizioni |
| A4 | fatta | Eth.test_a4_prezzo_nullo_niente_cento_per_cento | prezzo nullo: trattino, "prezzo non disponibile", mai +100% né "varrebbe" |
| A5 | fatta | Opzioni.test_a5_riga_di_oggi_con_dato_in_ritardo | riga Opzioni di Oggi: "dato del gg/mm" quando `dati.ritardo` |
| A6 | fatta | Opzioni.test_a6_storico_solo_operazioni_chiuse | storico: solo le operazioni chiuse, totali senza l'aperta, rimando al registro |
| A7 | fatta | Opzioni.test_a7_origine_del_prezzo, Opzioni.test_a7_proposta_e_registro | etichetta da `prezzo_origine`; il valore resta anche con prezzo indicativo; proposta e registro |
| A8 | fatta | Mercati.test_a8_vix_con_la_data | VIX: "chiusura del gg/mm" quando `data` non è oggi |
| A9 | fatta | Notizie.test_a9_giorni_di_calendario | giorni di calendario (Roma) verso le riunioni e verso la chiusura settimanale |
| A10 | fatta | Mercati.test_a10_date_delle_chiusure | titolo "Ultime chiusure · gg/mm" e data sulle righe che ne hanno un'altra |
| A11 | fatta | ScannerInUso.test_a11_btc_ed_eth_come_la_pagina_principale | BTC ed ETH: risultato, stop, prezzo e ingresso da `R.weekly` / `R.weekly_eth` con "al gg/mm"; le altre righe "al" domenica; la leva dello scanner (riferita allo stop di domenica) non si mostra su queste due righe |
| A12 | fatta | Lievi.test_a12_conteggi_delle_operazioni | popup Dettagli, Simulatore, pannello a importo ed elenco: "N chiuse + 1 aperta", % sulle chiuse |
| A13 | fatta | Lievi.test_a13_flusso_perp_due_misure | "media 3 g" sulla barra, "ultimo giorno" nell'anteprima |
| A14 | fatta | Eth.test_a14_niente_ora_su_una_chiusura, Lievi.test_a14_simili | "ora" solo con prezzo dal vivo; altrimenti "chiusura gg/mm" |
| A15 | fatta | Opzioni.test_a15_testi | "% del capitale" nella riga di Oggi; "2.062 finestre di 7 giorni" |
| A16 | fatta | Lievi.test_a16_scanner_titolo_leva_giorni | titolo "Scanner · N monete della top 200"; "calcolata sul prezzo d'ingresso" sotto la leva; giorni contati fino alla data del dato |
| A17 | fatta | Mercati.test_a17_due_indici_del_dollaro | nota: indice ampio della Fed, diverso dal DXY del semaforo |
| A18 | fatta | Lievi.test_a18_date_in_utc | date del report formattate in UTC |
| A19 | non mia | – | – |
| A20 | fatta | Livelli.test_a20_livelli_gia_toccati, Livelli.test_a20_senza_toccati_il_popup_resta_com_era | `nota_intraday` primo paragrafo delle note del Grafico; nel popup di Oggi solo con livelli toccati o `intraday.stato` diverso da ok; righe "toccato" senza probabilità in "Tutti i livelli" |
| A21 | fatta | Opzioni.test_a21_contratti_interi_sul_capitale; tests/test_capitale.py test_10000_con_70_30 aggiornato | importi = contratti interi × importo per contratto; % sul capitale dell'utente |
| A22 | fatta | Opzioni.test_a22_nota_ricostruita | prefisso "Nota (nell'esempio su $30.000)" con capitale impostato |
| A23 | fatta | ScannerFonti.test_a23_fonte_del_funding | accanto al funding: "funding da OKX dal gg/mm, provvisorio", "N giorni validi su 7", "N giorni senza funding dopo l'archivio"; con `ffg` 0 o `fund7` nullo "Funding n.d.: nessun dato negli ultimi 7 giorni · distribuzione non valutabile" |
| A24 | fatta | ScannerFonti.test_a24_uscita_per_distribuzione_provvisoria | "provvisoria" su pillola, popup delle uscite, riga flat dell'elenco e popup della moneta che la porta, con la riga di spiegazione |
| A25 | fatta | ScannerFonti.test_a25_chiusura_di_domenica_da_fonte_di_riserva | "chiusura di domenica da OKX, provvisoria" sulla moneta (`ris`) e nelle Fonti (`dati.riserva`); la pillola con `dati.nota` va a capo senza uscire a 400 px |
| A26 | fatta | ScannerFonti.test_a26_prezzi_minuscoli_a_tre_cifre_significative | `p5`: sotto 1e-6 i decimali che servono per 3 cifre significative |
