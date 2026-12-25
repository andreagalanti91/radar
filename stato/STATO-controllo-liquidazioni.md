# STATO · Controllo dei dati delle liquidazioni

**Stato:** COMPLETATO · correzioni online dal 25/12/2026, ore 09:23 UTC
**Avviato:** 25/12/2026

## Prompt originale
> Fai un controllo dei dati delle liquidazioni. Sono giusti? Ogni quanto si ricaricano? Da dove li prendi?

## Esito (sito del 25/12/2026, giro delle 08:04 UTC)
- Mappa stimata (radar/liqmap.py): ricalcolata dalle fonti in diretta, 16 livelli su 16 agli stessi prezzi, importi entro lo 0,5%. Resta una stima (leve ipotizzate).
- On-chain (radar/liqsnap.py): 336 ore su 336 negli ultimi 14 giorni, nessuna lettura fallita. 21 posizioni richieste a Hyperliquid: 18 uguali, 3 con variazioni piccole, nessuna chiusa. Copertura circa 30% dell'open interest BTC di Hyperliquid.
- Avvenute (radar/liqsources.py): 363 giri in 14 giorni, OKX e Gate senza errori; 3 eventi OKX su 400 mancanti (circa 580 $).

## Correzioni (25/12/2026, W3.2 non toccata)
1. Ora vera: il Grafico mostra l'ora italiana della lettura on-chain più vecchia che forma i livelli ("letto_da"), non quella del giro.
2. Rilettura in diretta: a ogni giro si rileggono i conti con liquidazioni entro ±20% dal prezzo (liqsnap.view, circa 4 secondi); chi non risponde e ha una lettura oltre 2 ore non forma livelli. Il solo scrittore di data/liqsnap resta la catena.
3. Open interest di Binance per le ore di oggi: letto da Coinalyze (liqmap.complete_oi) invece che ricostruito da OKX. Con la ricostruzione coincideva il 70% dei livelli dopo 8 ore e il 52% dopo 20 ore (9 giorni di prova). Si usa solo se coincide con l'archivio ufficiale (check_cz); altrimenti resta la ricostruzione, dichiarata sul sito.
4. Eventi OKX: l'API salta eventi in ogni pagina (archivio al 98,4% dei dollari); ogni giro rilegge anche le 2 ore precedenti.

Test: tests/test_liquidazioni_vere.py.

## Verifica online (giro 51762156794)
Binance: 9 ore vere da Coinalyze, controllo ok, 0 ricostruite. On-chain: riletti 23 conti su 23 (Hyperliquid) e 2 su 2 (Lighter). Sito a 400 e 1280 px senza errori.
Suite: 144 moduli verdi, 64 test saltati qui, soprattutto quelli nel browser (manca playwright per Python); 12 sezioni riprovate con Node.
