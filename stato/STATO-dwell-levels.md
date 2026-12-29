# STATO — Dwell Levels (Chento): studio, registro, Grafico; eliminazione di Breve

**Stato:** COMPLETATO
**Avvio:** 14/12/2026

## Prompt originale
Screenshot di Chento (BTCUSDT perp 15m, linee verde acqua 50.626,8 · 49.568,2 · 47.859,7 · 47.858,2 · 47.840,8 · 46.361,8 ·
44.274,8 · 44.260,7; short in perdita −1,31% dal box 47,8k). "Riesci a capire che indicatore è? Il trader parlava dwell.
Ricostruisci in base alle linee la strategia che sta adottando" → mia analisi (linee = picchi di tempo/volume al prezzo a ~10
giorni, più livelli di liquidazione reali; strategia «da livello a livello»: ritorno al livello e rifiuto, stop oltre il livello
successivo, target i livelli successivi, ~2R). "Si avvia. Vorrei poi eliminare "breve". Su "Grafico" inserire questa strategia,
denominata "Dwell Levels" con un selettore on off, così vedo i livelli tracciati orizzontali linee."

## Lavori
1. research/dwell_levels/: PREREG + backtest della regola «da livello a livello» su livelli TPO/VP (BTC/ETH dal 2020) contro
   livelli casuali (lezioni 140, 145 come attesa). — agente radar-ricerca
2. Registro delle indicazioni di Chento (previsioni esterne): C3 short dal 47.860 del 14/12, stop 49.568, target 46.362 / 44.275.
3. Grafico: famiglia "Dwell Levels" con selettore on/off (linee orizzontali), nota lezione 140. Vista Breve eliminata; il
   «Registro e diario» delle operazioni brevi spostato in Posizioni; moduli breve non più usati tolti dal giro orario.

## Prossima azione
Attendere gli agenti; PREREG da committare prima del via.

## Chiusura (14/12/2026)
Pubblicato con run 49253631640 (commit a499280b sul ramo di deploy); suite 1679 OK; sito verificato a 400/1280 px chiaro/scuro: Breve rimossa dal menu, scanner solo %, registro segnali, operazioni brevi in Posizioni, selettore Dwell Levels nel Grafico. Lezione 149 in RESEARCH.md. Nota minore aperta: a grafico 1 etichetta Dwell su 5 nascosta per sovrapposizione.

## Avvisi (29/12/2026)
Richiesta dell'utente: «togli le notifiche che non sono necessarie», non era chiaro quando entrare. `radar/dwell_vivi.py` ora avvisa solo i tocchi FORTI; deboli e medi (in perdita dal 2018) non mandano
più nulla e restano sulla pagina Infraday. Rigioco degli ultimi 14 giorni: 135 avvisi, 106 deboli, 24 medi, 5 forti. Gli avvisi di `radar/infraday.py` («prepara», prova su carta) non cambiano.
La sentinella gira dentro `liqsnap.yml`, un giro di circa 5 ore: la modifica vale dal giro che parte dopo la pubblicazione.
