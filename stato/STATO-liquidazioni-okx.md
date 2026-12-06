# STATO — liquidazioni OKX (data/liquidations.csv incompleto)
**Stato:** COMPLETATO
**Prompt:** "Correggi e migliora. Procedi in autonomia per come ti sembra giusto" (riferito a: data/liquidations.csv ha ~26% dei dollari rispetto a data/liq_events).
## Causa
radar/liquidations.py scarica una sola pagina da 100 eventi per giro orario: nelle ore attive gli eventi oltre i 100 si perdono.
radar/liqsources.py pagina OKX (fino a 20 pagine dall'ultimo ts) in data/liq_events/YYYY-MM.csv.
## Piano
1. Test che riproduce (fixture: liquidations.csv parziale + liq_events completo) → fallisce prima.
2. liquidations.collect: unisce file esistente + righe OKX di liq_events + pagina REST, senza doppioni (chiave ts, lato, prezzo, btc arrotondato), scrittura atomica.
3. Ricostruzione una tantum del file; suite completa; commit; deploy; verifica run.
Nessun effetto su W3.2 (consumatore: liqmap.feed_summary → pagina Liquidazioni spenta).
## Fatto
- liquidations.collect unisce file + OKX di liq_events + pagina REST (test tests/test_liquidations_okx.py, fallisce prima).
- Prova su copia dei dati locali: 34.968 → 88.429 righe, 311 → 883 M$; da 10/11 il file ha 844 M$ contro 849 M$ di liq_events:
  la differenza sono 904 righe OKX ripetute in liq_events/2026-11.csv (+220 Gate), nate da merge di git (22/11, 23/11, 27/11), non dal raccoglitore.
- liqsources.load scarta i doppioni exchange+id (test LoadSenzaDoppioni). Nessun lettore attuale cambia (finestre 30 min/24h, doppioni solo a novembre).
- Suite completa verde (1163). Dati non committati: li ricostruisce il giro orario sul ramo di deploy.
## Pubblicato
- Commit f55e391, deploy b0cf437, run 47646173734 verde (test e pubblicazione ok); sito 200.
- Commit dati 15d4c28 del run: data/liquidations.csv 147.115 righe, 1.309,5 M$ dal 30/10, 0 doppioni;
  nel periodo comune 1.270,5 M$ contro 1.270,0 M$ di liq_events senza doppioni (100%). Ore 04 del 05/12: 531 eventi (prima 5).
- Nessuna modifica visibile: la pagina Liquidazioni è spenta (E1). W3.2 invariata.
