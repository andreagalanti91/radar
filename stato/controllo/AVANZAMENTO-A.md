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

## Ritocchi dalla revisione indipendente (05/12/2026)

Ogni voce: test rosso in `tests/test_controllo_a.py` (classe `Revisione`, più `Notizie.test_a9` ed `Eth.test_a4` aggiornati), poi la correzione in `radar/dashboard_template.html`.

| Voce | Esito | Test | Nota |
|---|---|---|---|
| M2 | fatta | Revisione.test_m2_medio_e_vinte_dichiarano_la_base | nota del popup Dettagli: "N chiuse + 1 aperta, X% delle chiuse in guadagno; con l'aperta N l'anno e medio Y%"; "Medio per trade (con l'aperta)" nella tabella; Simulatore a importo: riquadro "Trade · vinti" con "13 + 1 aperta" e "92,3% delle chiuse" (stesso dato e stessa precisione dello Storico), nota con "(con l'aperta)". Nessuna metrica nuova calcolata in pagina |
| M3 | fatta | Revisione.test_m3_operazione_sotto_un_contratto_esclusa, test_m3_l7_capitale_sotto_un_contratto | importi riga per riga sui contratti interi della riga (`z0`): sotto 1 contratto "meno di 1 contratto con il tuo capitale", nessun importo; totale e curva sulle sole chiuse calcolabili e "N esclusa/e: meno di 1 contratto" accanto al totale; "Ultima" uguale |
| L1 | fatta | Revisione.test_l1_origine_accanto_al_risultato | "indicativo" / "non verificabile" accanto al risultato nella riga di Oggi e nella scheda Opzioni; niente con il denaro |
| L2 | fatta | Revisione.test_l2_in_uso_solo_con_posizione_aperta_e_stesso_lato | "in uso, con capitale" solo con W3.2 aperta, stesso lato e prezzo; in uscita "in uso, esce lunedì"; altrimenti la riga dello Scanner con la sua data e l'etichetta neutra "W3.2 senza posizione" (o "moneta di W3.2" se W3.2 è aperta ma di lato diverso o senza prezzo) |
| L3 | fatta | Revisione.test_l3_btc_assente_dichiarato | senza `R.weekly`: riga "Bitcoin · dati non disponibili · non compreso nel totale", "BTC non compreso" sul totale, "senza BTC" nel riepilogo, scheda in Posizioni; ETH segue il prezzo dal vivo anche senza BTC |
| L4 | fatta | Revisione.test_l4_prezzo_assente_stessa_frase_in_oggi_e_posizioni, Eth.test_a4 aggiornato | Posizioni senza prezzo: `move_pct` del report con "alla chiusura del gg/mm · prezzo dal vivo non disponibile", come la riga in Oggi |
| L5 | fatta | Revisione.test_l5_valori_dello_scanner_mai_come_html | `e(FN(r.ff))`, `e(FN(r.ris))`, chiavi di `D.riserva` |
| L6 | fatta | Revisione.test_l6_regola_delle_icone_senza_effetto | tolta la regola `symbol>.i` (perdeva per specificità) e la classe `i` delle 7 icone: stile calcolato invariato (round) |
| L7 | fatta | Revisione.test_l7_testi, test_l7_nessuna_operazione_chiusa, test_l7_chiusura_oraria_con_delle_e_il_giorno, M3 | "1 contratto"; niente "–%" (né "di $50" né "delle chiuse"): "nessuna operazione chiusa"; "Valore alla chiusura del 03/12"; "chiusura delle 19:00" con "del gg/mm" se non è oggi; "Uscita provvisoria, decisa con …: può cambiare …" |
| L8 | fatta | Notizie.test_a9_giorni_di_calendario (parte sulla chiusura settimanale riscritta) | ore vere all'istante della chiusura (lunedì 00:00 UTC): "fra N ore" sotto 48 ore, poi giorni interi |
| Test mancanti | fatti | L2 (Scanner con W3.2 chiusa, in uscita, di lato diverso), M3 (registro con righe a 0 contratti), L3 (BTC assente), Revisione.test_eth_dal_vivo_con_btc_fermo_alla_chiusura | l'ultimo ha mostrato il caso opposto ad A2 non dichiarato: ora il totale scrive "BTC alla chiusura del gg/mm" quando ETH è dal vivo e BTC no |
| Barra delle uscite | fatta (fuori elenco) | Revisione.test_barra_delle_uscite_con_estremi_vicini | trovata nei render con il report pubblicato del 05/12: in Oggi le etichette di ETH "2.105 stop in utile" e "2.159 uscita" erano una sull'altra (già così prima del Blocco A). Con due estremi vicini dallo stesso lato quello più vicino al prezzo va sopra la barra |
| M1 peso | fatta | tests/test_pagina_leggera.py (soglia invariata) | CSS senza più elementi (.trade, .trades, .lvRow, .dots, .cn, .scale, .sr, .zone; variabili --glow-*), due funzioni doppie unite (`beyond`, `rgbaQ`), commenti accorciati, spazi fra regole CSS |

Test esistenti modificati: `tests/test_correzioni_ui.py::Oggi.test_riepilogo_corto` (cercava nel sorgente la sostituzione che produceva "chiusura 19:00", cioè il testo segnalato in L7).
Numeri con il capitale non impostato: identici al template di HEAD sul report pubblicato del 05/12 (BTC, ETH, totale, righe di Oggi, Posizioni, Opzioni, popup Dettagli); cambiano solo i testi delle voci qui sopra.
Render (400 e 1280 px, chiaro e scuro, report pubblicato del 05/12 04:03 UTC, zero errori JS, zero scorrimento orizzontale): `stato/ux-varianti/controllo/img/a-opzioni-riga-esclusa-capitale-*`, `a-opzioni-registro-riga-esclusa-capitale-*`, `a-opzioni-riga-esclusa-esempio-*`, `a-scanner-w32-chiusa-*`, `a-scanner-w32-chiusa-monete-*`, `a-posizioni-dettagli-eth-*`, `a-posizioni-dettagli-eth-nota-*`, `a-oggi-opzione-indicativa-*`, `a-oggi-preanalisi-barre-*`, `a-opzioni-indicativa-*`, `a-posizioni-chiusura-oraria-*`, `a-simulatore-a-importo-*`, `a-notizie-chiusura-in-ore-*`.
