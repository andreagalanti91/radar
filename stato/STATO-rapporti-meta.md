# STATO — Rapporti esterni RadarBTC del 09/12/2026
**Stato:** COMPLETATO

## Prompt originale
"Rapporti creati da agente ai meta muse. Analizza, apprendi e fammi riassunto. Se c'è qualcosa di veramente utile bisogna
approfondire nella nostra strategia" (allegato radarbtc-rapporti-2026-12-09.zip; estratto in scratchpad/meta_zip/).

## Sintesi dei rapporti
- Revisione W3.2 (commit 1122c1a) + candidata W3.3: TP long 50% a +2,5R, TP short 50% su eccesso, ETH R12,5 + tetto 25%.
  Dichiarato BTC 2018: 284.654 -> 364.878 $, MAR 1,22 -> 1,63. Codice non disponibile (branch locale altrui).
- Intraday S/R+volume: 6 varianti, nessuna promuovibile (coerente con Lezioni 138-140).
- Revisione operativa: verificati da me -> repo pubblico con data/state.json e data/journal.json; json.dumps(report)
  senza escape di "</" (dashboard.py:96, XSS); radar/intraday.py una sola fonte senza riserva; telegram.send senza retry.

## In corso
- radar-ricerca: research/w33_verifica, fase 1 (PREREG + codice). Poi commit PREREG, poi esecuzione.

## Decisioni utente (09/12)
- "Procedi": correzione XSS (radar-ui) e retry Telegram + riserva del controllo stop (radar-dati) avviate.
- Riservatezza: "Lascia così per ora" (repo pubblico, state/journal invariati).

## Verifica W3.3 (research/w33_verifica, PREREG 6a775ca, risultati f0c3600)
- Numeri principali riprodotti (BTC 2018: W3.2 284.575, W3.3 364.828). TP long +2,5R respinto; ETH 12,5%+tetto respinto;
  eccesso short: criterio formale ok ma 0 eventi chiusi fuori campione L139 -> resta ipotesi. Revisione indipendente: confermato,
  correzione su (c) applicata. Lezione 141 in RESEARCH.md. W3.2 invariata.

## Correzioni operative pubblicate
- d3b6c29 (Telegram con nuovi tentativi, controllo stop con riserva Coinbase) e a07ed8b (XSS) pubblicati: run 48253536520,
  verificato sul sito 400/1280 chiaro/scuro: OK. Riserva: il log non stampa nulla quando il controllo orario dello stop va
  a buon fine (evidenza solo indiretta). CSP non aggiunta (rischio di rompere prezzi live/Wallet).
- Seguito: stato/STATO-margini-w32.md (idee di Muse su W3.2).

## Prossima azione (storico)
Committare PREREG quando arriva; decisioni utente sulle correzioni operative.
