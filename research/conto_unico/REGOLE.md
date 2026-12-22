# Conto unico sulla carta · regole fissate il 22/12/2026, da non cambiare
Richiesta dell'utente: «Prepara conto unico» (W3.2 + opzioni + un sesto a TRX). Codice `radar/conto_unico.py`, registro `data/conto_unico.json`. Nessun ordine, nessun capitale, nessun avviso. W3.2 dal vivo non cambia.

1. **Avvio:** 10.000 $ alla chiusura del 21/12/2026. BTC 4.166,67 $, ETH 4.166,67 $, TRX 1.666,67 $ (5/12, 5/12, 1/6). Nessun ribilanciamento fra i tre conti.
2. **BTC ed ETH:** rendimento giornaliero del motore di W3.2 (`radar.weekly.simulate`, invariato). Le posizioni già aperte all'avvio entrano al prezzo di chiusura del 21/12.
3. **Opzioni:** solo BTC, le operazioni del registro `data/opzioni_carta.json` (7 regole invariate). Il 5% del conto BTC è riservato al premio, W3.2 su BTC lavora con il 95%. La quota di W3.2 si fissa ai suoi ingressi:
   utili e perdite dell'opzione entrano nella posizione successiva, non in quella in corso. L'opzione scaduta l'11/12/2026 (+8.338,62 $ nel registro) **non conta**: è finita prima dell'avvio.
4. **TRX:** il registro `data/trx_carta.json` con il filtro di BTC (`w32_asset2/OSSERVAZIONE-TRX.md`), riproporzionato dal valore del 21/12/2026 (10.064,00 $).
5. **Una riga per giorno chiuso, mai riscritta.** Si scrive quando i tre conti hanno lo stesso giorno chiuso; se un dato manca il conto resta fermo e lo dice. I giorni saltati entrano nel primo giorno completo.
6. **Confronto:** W3.2 com'è oggi, metà BTC e metà ETH, stessi giorni, 10.000 $.

**Verifiche:** 31/05/2027 e 30/11/2027. Con due o tre opzioni e circa due operazioni TRX l'anno non può diventare una prova statistica: serve a vedere se si comporta come nel test.
**Da rivedere subito** se il calo dal massimo supera il 30% (nel test 21–22%, stress del revisore 33%). A 12 mesi, se sta oltre 10 punti sotto W3.2, la proposta si ritira. Passare a soldi veri resta una decisione dell'utente.
