# STATO · Predittore dei setup Dwell (27/12/2026)
Studio: `research/dwell_predittore/` (PREREG.md, RISULTATI.md, `Dwell_predittore.xlsx`). Lezione 186 in RESEARCH.md.
- **Esito**: nessuna regola batte i forti presi tutti; conferma su sei monete nuove non passata. Online come informazione in prova, con i numeri veri accanto.
- **Sul sito** (ramo del sito): `radar/predittore.py`, archivio `radar/predittore_base.npz`, `data/predittore/` (stato, 8-9 modelli, tocchi nuovi), passo quotidiano in `.github/workflows/daily.yml`, riga «Previsione in prova» sui tocchi forti, «Prossimo sopra / sotto», avviso «Prezzo già oltre il livello», tabella in «Storico e dati», riga nei dettagli degli avvisi Telegram.
- **Dal vivo**: si contano i tocchi forti di BTC dal 28/12/2026 (`stato.json`, chiave `dal_vivo`). Giudizio con almeno 30 tocchi chiusi.
- Verso, livelli, ordini, stop e obiettivi del pannello non cambiano; W3.2 non si tocca. I nuovi avvisi si attivano al riavvio della sentinella (circa 5 ore).
