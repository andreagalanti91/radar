# STATO — Presa di profitto parziale nelle capitolazioni (W3.2)
**Stato:** COMPLETATO (07/12/2026)

## Prompt originale
"Evento di' capitolazione fino quasi ai 40k. Come leggerla nella strategia mon conveniva fare un leggero take profit? In eventi del
genere. Adesso siamo a 48k. Analizziamo e apprendi"

## Fatti (07/12, Binance spot)
- BTC: 59.700 (02/12) → minimo 40.833 il 05/12 13:00 UTC → 48.119 (07/12 07:00). ETH: 1.664 → 1.243 → 1.491.
- W3.2 short BTC dal 16/11 a 65.285,70, trailing 60.631 (blocca ~+7,1% di movimento); al minimo +37,5%, ora +26,3%.
- W3.2 short ETH dal 08/11 a 2.125,33, trailing 2.020,3 (~+4,9%); al minimo +41,5%, ora +29,8%.
- Lezioni già contrarie: 109 (TP fissi in % peggiorano, rientri tardivi), 125 (chiudere lo short in capitolazione MVRV: un solo
  trade, placebo p 0,13), 69/72/108 (la capitolazione non si distingue mentre accade; dopo cascate long nessun rimbalzo medio).

## Piano
1. Agente radar-ricerca scrive research/tp_capitolazione/PREREG.md e si ferma.
2. Commit del PREREG da solo (Errori operativi: prima di eseguire).
3. Esecuzione, revisione critica (radar-review), RISULTATI.md, Lezione in RESEARCH.md.
4. Nessuna modifica a W3.2 senza decisione dell'utente.

## Esito
- PREREG + codice 8943faa; risultati 839e5dd; revisione e Lezione 139 fc20d90. 0/11 varianti: W3.2 invariata.
- Correzione dalla revisione: continuazione dopo l'evento solo nei long; nei short (3 chiusi) il prezzo è rimbalzato e vendere
  metà avrebbe aiutato. Ipotesi «presa parziale solo sugli short» possibile come studio nuovo, ma con 3 casi non è testabile oggi.
