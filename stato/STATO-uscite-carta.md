# STATO · Registro sulla carta di F3-M50, F4-FLOW, «metà dopo 30 giorni oltre +15%» · 05/12/2026
Stato: COMPLETATO (1c75e43, pubblicato 05/12; nel report come uscite_carta, nessuna card in pagina: pagina al limite di peso)

Prompt: «Registro sulla carta di F3-M50, F4-FLOW, “metà dopo 30 giorni oltre +15%”». B2 approvato dall'utente il 05/12
(stato/DECISIONI-05-12.md, «Tutto consigliato»). Nessuna regola applicata: W3.2 non cambia, nessun avviso Telegram.

## Fasi
1. Lettura: STATO-uscite-04-12, research/uscite/README e PREREG, regole.py, revisione/r2 (mio.py, p3b.py, p5.py). [x]
2. radar/uscite_carta.py: percorso per posizione, registro data/uscite_carta.json solo in aggiunta, build(). [x]
3. Verifica contro il motore dello studio (regole.simula) su tutte le operazioni storiche. [x] 156 confronti, 0 diversi
   (89 con uscite: M50 28, FLOW 33, calendario 28); script in scratchpad, non nel repository.
4. radar/cli.py: una riga, report["uscite_carta"] = _soft(...) dopo funding_ctx. [x]
5. tests/test_uscite_carta.py (15 test) + tests/dati_uscite_carta/ (copia ridotta di data/ dal 01/09/2025 al 02/12/2026). [x]
6. Suite completa: 1098 test, 3 fallimenti tutti in file in modifica da un altro agente (template, menu «Wallet seguiti»,
   daily.yml); al secondo giro test_workflows passa. [x]

## Definizioni usate (riprese, non reinventate)
- F3-M50 = regole.F3(0.50, 0.5) con F0; F4-FLOW = regole.F4("FLOW") con F0; META-30G = p3b `ritardo` N 30, senza F0.
- Flusso di FLOW nel giro: pf14z Binance (weekly.live_flow), riserva prevista dalla definizione; lo studio usava l'aggregato
  dei 3 exchange (file di ricerca congelato). Dichiarato nel campo `fonte_flusso`.
- Registro dal 01/11/2026: posizioni aperte e future, anche chiuse fra due giri. Eventi: attivazione, uscita_meta, stop_20,
  chiusura W3.2. Un evento scritto non cambia; ricalcolo diverso → `controlli`. `ricostruito` = calcolato a posteriori.

## Esempio (dati locali fino al 02/12)
- BTC short 16/11 da 65.285,70: miglior chiusura +9,7% → le tre regole «non attiva». Stop W3.2 75.764, stop −20% 78.343.
- ETH short 09/11 da 2.125,33: attivazione 14/11 (+16,8%); M50 attiva, livello della metà 1.874,21 (+11,8%); FLOW: flusso
  contro da 4 giorni su 14; calendario: metà prevista all'apertura del 15/12. Esito sulla carta = W3.2 (+22,5%).

## Limiti
- Esiti in punti di movimento del prezzo, senza commissioni né funding; dopo uno stop −20% il rientro non si simula.
- Candele giornaliere chiuse: oltre 3 giorni di ritardo → «non disponibile». Posizione diversa dal giro → «non disponibile».
- I dati di data/ nel repository al 05/12 arrivano al 02/12: l'attivazione BTC del 03/12 (README) comparirà al primo giro
  con la candela del 03/12, marcata `ricostruito`.

## Da fare (altri)
- Card in Oggi/Posizioni (agente UI): leggere report["uscite_carta"]; testo informativo, non consulenza finanziaria.
