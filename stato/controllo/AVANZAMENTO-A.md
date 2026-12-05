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

## Ricontrollo 1 e 2 (05/12/2026, dopo il commit 39eb213)

Voci da `stato/controllo/R1.md` e `R2.md`; test nella classe `Ricontrollo` di `tests/test_controllo_a.py`. Stato aggiornato a ogni voce.

| Voce | Esito | Test | Nota |
|---|---|---|---|
| R1 G1 | fatta | Ricontrollo.test_g1_quando_esce_sul_capitale_dell_utente, test_g1_asset_fuori_dal_capitale_niente_importi, test_g1_nessun_importo_dell_esempio_nei_popup | «Quando esce» (popup Dettagli di BTC ed ETH) e «Uscite» della pre-analisi moltiplicati per il capitale dell'utente sull'asset, come la scheda Posizioni; asset fuori dal capitale: solo l'esito («in perdita», «sarebbe in profitto»), nessun importo. Ricerca in tutto il template: gli altri importi passano già da `CapU.k` (piano, segnale, opzioni); restano fuori per scelta i registri sulla carta dello Scanner (capitale proprio) e il diario delle operazioni reali |
| R1 M1 · R2 M4 (template) | fatta | Ricontrollo.test_m1_btc_alla_data_di_w32 | per BTC data e chiusura di `R.weekly` al posto di `R.date`/`R.price`: prezzo di riferimento senza vivo né mappa (45.500 del 04/12, e lo dice), intestazione «segnali sulla chiusura del …», nota «BTC alla chiusura del …», traccia, durata dell'operazione nel Simulatore (uguale alla scheda Posizioni), Simulatore a importo (ultima riga = «Capitale oggi», nota, data massima, obiettivo) |
| R1 M2 (+ L4) | fatta | Revisione.test_l3_btc_assente_dichiarato (corretto: ora controlla la visibilità vera con `visibile()`), Opzioni.test_a21 e Ricontrollo.test_m1 riletti allo stesso modo | senza `R.weekly` la sezione Posizioni resta visibile (scheda ETH e riga «BTC: dati non disponibili»), il bottone Dettagli di ETH apre il popup; titolo «chiusura settimanale del …». Ricerca automatica degli `inner_text` su elementi nascosti in tutto `test_controllo_a.py`: altri due casi (riga Opzioni di Oggi letta dalla pagina Opzioni; sottotitolo visibile solo su desktop), corretti |
| R1 M3 | fatta | Ricontrollo.test_m3_contratti_dal_budget_dell_utente (rosso: «1766 contratti», poi verde) | contratti = intero per difetto di (budget dell'utente / costo per contratto del report); importi, totali e percentuali ne derivano; migliaia con il punto («1.789 contratti»). Senza capitale: i numeri del report. Test esistenti aggiornati perché codificavano il difetto: Revisione.test_m3 (7 → 11 contratti, +$80 → +$76) con il registro di prova reso realistico (ogni riga spende tutto il budget) |
| R1 M4 | fatta | Ricontrollo.test_m4_percentuale_sul_capitale_totale (rosso: +$933 = +18,7% con 10.000 $; verde: +9,3%) | base unica = tutto il capitale in strategia (`CapU.tot()`: quello dell'utente, oppure BTC + ETH dell'esempio, la stessa cifra della riga «Sul tuo capitale / Esempio su …»), uguale con una o due posizioni aperte. Cambia il numero dell'esempio solo quando è aperta una sola posizione (prima era sul capitale di quell'asset) |
| R2 M3 | fatta | Ricontrollo.test_r2_m3_scanner_diverso_da_w32_lo_dice (rosso su tre stati: «moneta di W3.2 · flat», lato opposto, W3.2 chiusa e Scanner short) | riga di BTC/ETH con etichetta «diverso da W3.2» e testo «W3.2 short dal 16/11 · Scanner flat»; nel popup «Diverso da W3.2. … per BTC vale W3.2, nella pagina Posizioni»; avviso anche nell'elenco «Monete in posizione»; senza blocco W3.2: «W3.2 non disponibile» |
| R1 M1 (durata) + voce in più (arrotondamento) | fatta | Ricontrollo.test_m1_durata_e_movimento_uguali_in_scanner_posizioni_simulatore (rosso sul commit 39eb213: «2 sett.») | riga «in uso» dello Scanner con le formule di Posizioni: durata = settimane fra ingresso e data di W3.2 («3 sett.» come «da 3 settimane» e come il Simulatore), movimento dal prezzo pieno (un solo arrotondamento: +33,4% in entrambe); nel popup «3 settimane» al posto di «chiusure settimanali» |
| R1 L8 | fatta | Ricontrollo.test_l8_capitale_salvato_non_valido_ignorato (rosso sul commit: `btc` NaN, `cap` infinito) | `CapU.get` accetta solo numeri finiti; ogni altro valore salvato vale «non impostato» (esempio del report) |
| R1 L9 | fatta | Ricontrollo.test_l9_valori_del_report_senza_marcatura (rosso sul commit in 6 punti) | `regime`, motivo d'uscita non previsto, `n`, `giorni`, `vol_pct` passano da `escS` |
| peso | recuperati 766 byte | — | tolta la tabella `#wkTr` (sempre nascosta, mai mostrata) con il codice che la riempiva e la regola CSS `.sheetOnly` senza usi |
| R1 L5 | fatta | Ricontrollo.test_l5_asset_fuori_dal_capitale_frasi_coerenti | con BTC fuori dal capitale: tessera Risultato «non nel tuo capitale» (non «nessuna posizione aperta»); Opzioni «non nel tuo capitale» al posto di «meno di 1 contratto» e «0 contratti»; niente «– indicativo», «valore –», «aperta –» |
| R1 L7 | fatta | Ricontrollo.test_l7_simulatore_importo_e_periodo_fuori_limiti | nota «Importo non valido (minimo $100): calcolato su …»; data oltre l'ultima chiusura riportata all'ultima; «nessun trade nel periodo» / «periodo troppo breve per un rendimento annuo» al posto di «0,0 anni»; tolto «(RADAR_ETH_CAPITAL)» → «Capitale separato da BTC (nell'esempio $30.000)» |
| R1 L6 | fatta | Ricontrollo.test_l6_vale_ora_parole_coerenti | «Vale ora (non verificabile)» quando il prezzo non è verificabile; «valore $… tolta la commissione» |
| R1 L4 | fatta (con M2) | Revisione.test_l3_btc_assente_dichiarato | «chiusura settimanale del 29 nov 26» |
| R1 L2 | fatta | Ricontrollo.test_l2_l1_l10_testi | ora del dato delle opzioni sempre con «UTC» (`opexHm`) |
| R1 L3 | NON fatta | — | i giorni alla scadenza arrivano dal report anche nel titolo scritto da Python («tenere (7 giorni alla scadenza)»): ricalcolarli solo nell'anello darebbe due numeri diversi nella stessa scheda. Serve la parte Python (titolo senza giorni, o `scadenza_iso` usata da entrambi) |
| R1 L1 | fatta | Ricontrollo.test_l2_l1_l10_testi | nota sotto le barre: «Barre: movimento del prezzo a favore della posizione, non il risultato sul capitale.» |
| R1 L10 | fatta | Ricontrollo.test_l2_l1_l10_testi | il totale è la somma delle righe arrotondate al dollaro |
| R2 L4 | fatta | Ricontrollo.test_r2_l4_l6_l7_testi_dello_scanner | sotto 2x: «a 2x il margine di sicurezza fra stop e liquidazione non è rispettato» se lo stop è a meno del 50% dall'ingresso; «la liquidazione arriva prima dello stop» solo da 50% in su |
| R2 L6 | parziale | stesso test | «prezzo d'ingresso nel prossimo aggiornamento settimanale» al posto di «appena aperta». NON fatta la parte «JST long +50,3% · al 29/11 con stop scattato il 03/12»: la riga dello Scanner non porta l'informazione sullo stop scattato dopo domenica (serve `radar/scanner.py`) |
| R2 L7 | fatta | stesso test | BTC senza «con BTC»; «non operabile» senza «operabile:»; «stop già in guadagno: 25,0% oltre l'ingresso»; durata delle righe in uso = Posizioni |
| peso | recuperati altri 1.767 byte | tests/test_pagina_leggera.py | tolta l'indentazione delle righe HTML del template (solo spazi a inizio riga, fuori da script e style) e gli spazi multipli prima dei commenti in coda; variabile `lab4` mai usata |
| R1 L10 (rifinita) | fatta | Ricontrollo.test_l2_l1_l10_testi | `posTotQ` tiene l'importo esatto (`usd`, base della percentuale) e mostra `sum` = somma delle righe arrotondate; nessun test esistente cambiato |
| R1 M1 (ripiego) | fatta | Ricontrollo.test_m1_blocco_w32_senza_data (rosso: «Invalid time value» trovato da tests/test_kokonut.py) | blocco W3.2 senza `date` (forma vecchia del report): si usa `R.date` |
| R1 M4 (opzioni) | fatta | Ricontrollo.test_m4 (riga Opzioni) | la percentuale dell'opzione è sul solo capitale BTC: ora «del capitale BTC» nella riga di Oggi e nella scheda Opzioni |
| test esistenti cambiati | — | — | test_correzioni_ui (opexHm con «UTC»: L2; letterale di `bv`: R2 L7), test_dashboard_phone (letterale `cagrDD(H, M, W.date || R.date)`: M1), test_scanner_posizioni (moneta di prova con leva 1,5x e stop al 38%: dato incoerente con la formula, portato a 58%: R2 L4), Revisione.test_m3 e Opzioni.test_a21 / Revisione.test_l3 (vedi sopra) |
| esito | 538 test dei file che leggono il template + tests/test_pagina_leggera.py verdi; tests/test_limiti.py verde con `unittest discover -s tests` (importa un modulo vicino per nome) | — | peso finale 848.420 byte, margine 1.580 (ultima corsa: 537 + 11 test verdi); render in stato/ux-varianti/controllo/img/a-r-*.png (79 file, zero errori JS, zero scorrimento orizzontale) |

## Incarico del 05/12 pomeriggio (dopo il commit 19e7b4d): E1, B3, E2
| Voce | Stato | Test | Note |
|---|---|---|---|
| E1 · sezioni spente fuori dalla pagina | fatta | tests/test_pagina_leggera.py `SezioniSpente` (3 test, rossi prima); aggiornati test_dashboard_sezioni.test_render e test_grafico.Navigazione.test_pagina_resta_nel_codice (cercavano le pagine spente dentro index.html) | `radar/dashboard.py`: `INTERRUTTORI` + `pagine_accese(template)`; book.html, liquidazioni.html, hyperliquid.html restano in radar/pages ed entrano solo con `const BOOK_ON / LIQ_ON / HL_ON = true` nel template. Peso: report di prova 848.420 → 622.729 byte; report pubblicato 988.906 → 763.215. Navigazione verificata a 400 e 1280 px: 9 voci di menu, #book → Oggi, #liquidazioni → Grafico, zero errori JS |
| B3 · guadagno protetto | non iniziata | — | — |
| E2 · card Funding e flussi (variante A) | non iniziata (letti LEGGIMI, fs.css, fs.js, anteprima_dati.py) | — | — |
| voce 4 · menu «Wallet seguiti» | saltata su indicazione del coordinatore | — | rimandata alla prossima release |
