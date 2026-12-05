# Avanzamento · gruppi D e C (bot Telegram) · 05/12/2026

Incarico: `stato/DECISIONI-05-12.md`, gruppi D (solo testo in `radar/weekly.py`) e C (`stato/BOT-STATI.md`).
Vincoli: nessun avviso nuovo, orari invariati, W3.2 identica, nessun messaggio inviato, nessun commit.
Riferimento per l'identità di W3.2: commit 3061f39.

| Voce | Stato | Test | Note |
|---|---|---|---|
| Prova d'identità W3.2 | fatta | `tests/test_ritocchi_d.py::TestIdentitaW32` | costanti uguali; evaluate, simulate, metriche, stop orario, esito all'uscita e stato degli avvisi identici al commit 3061f39 (nel test: storia intera + giorni di segnale/ingresso/uscita; a mano: tutti i 2.153 giorni dal 10/01/2021 per BTC ed ETH, 0 differenze) |
| D1 salute «prezzi fino al · metriche fino al» | fatta | `TestD1Salute` | `weekly.format_heartbeat(..., behind=)`, `cli.heartbeat(..., price_until=, behind=)` |
| D2 «chiuso in pari» | fatta | `TestD2Pari` | in pari = 0,00% con l'arrotondamento mostrato; icona ⚪ |
| D3 un solo messaggio il giorno d'ingresso | fatta | `TestD3UnSoloMessaggio` | le marcature dello spostamento passano al messaggio d'ingresso: stato finale uguale a prima |
| D4 riga ETH non calcolato nel riepilogo | fatta | `TestD4EthNelRiepilogo` | `telegram.today_brief` |
| D5 stesso arrotondamento in dollari | fatta | `TestD5StessoArrotondamento` | riepilogo = capitale per la percentuale mostrata, come gli eventi (`telegram._btc_lines`) |
| Riproduzione dei messaggi dal 2021 | fatta | script nello scratchpad | 490 messaggi prima, 472 dopo: 18 «uscita automatica spostata» del giorno d'ingresso in meno (BTC 11, ETH 7); 0 testi diversi negli altri (nessuna uscita a 0,00% nello storico) |
| C1 lista dei 19 stati, allarme unico | fatta | `tests/test_bot_c.py::TestC1MessaggiTolti`, `TestC1AllarmeUnico` | `radar/allarme.py` nuovo; guard e limiti solo calcolo e marcatori (stesse chiavi di stato) |
| C2 VIX senza Buy/Sell | fatta | `TestC2Vix`, `tests/test_vix.py` | soglie, isteresi e orari invariati |
| C3 resoconto del lunedì W3.2 | fatta nel repository | `TestC3ResocontoDelLunedi` | `radar/resoconto.py` + `deploy/RESOCONTO-SETTIMANALE.md`; l'attività pianificata va aggiornata dalla conversazione principale |
| C4 xinbox tolto | fatta | `TestC4XinboxTolto` | resta `data/xinbox/posts.json` |
| Problemi 2, 3, 5, 6, 7 | fatti prima del rinvio chiesto dal coordinatore (restano su disco) | `TestP2…`, `TestP3…`, `TestP5…`, `TestP6…` | 6: il link alla dashboard nei messaggi tecnici NON aggiunto (regola del 25/11: link solo nei messaggi di trading) |
| BOT-STATI.md e PROPOSTA.md | fatti | | sezione nuova in fondo a ciascuno |

File di test eseguiti (tutti verdi): test_bot_c, test_ritocchi_d, test_alerts, test_journal, test_vix, test_guard, test_limiti,
test_coherence, test_live, test_telegram_formato, test_workflows, test_preview_today, test_brief_taker, test_eth, test_scout,
test_wallets, test_weekly, test_w32_testi_sentiment, test_macro, test_uscite, test_capitale, test_dati_provvisori, test_provlog,
test_scommesse. Suite completa non eseguita (la esegue il coordinatore).

## Correzioni dopo la revisione indipendente (05/12/2026)

Tutte applicate, test in `tests/test_bot_c.py` (classi `TestRevisione…`, viste fallire prima):
1. `daily.yml`: ripristino di ripiego della cache dello stato con il percorso di prima, solo se il nuovo non trova nulla (da togliere dopo il 12/12/2026).
2. `journal._reply`: nessun secondo invio su eccezione; testo semplice solo se Telegram rifiuta l'HTML.
3. `tg_pending`: data di creazione e tentativi; voce scartata dopo 24 ore o 3 tentativi falliti.
4. `allarme.update`: livello 2 anche con evento nuovo solo di guard, se i limiti sono già superati.
5. Minori: D5 con il capitale di W3.2; resoconto che avvisa se i dati sono fermi prima della domenica; commenti di `daily.yml` e docstring di `journal.py`; scout che marca i candidati come visti.
Identità di W3.2 rieseguita senza skip: verde.
