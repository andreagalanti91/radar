# STATO · Controllo dei dati delle liquidazioni

**Stato:** COMPLETATO (solo verifica, nessuna modifica a codice o dati)
**Avviato:** 25/12/2026

## Prompt originale
> Fai un controllo dei dati delle liquidazioni. Sono giusti? Ogni quanto si ricaricano? Da dove li prendi?

## Esito (sito del 25/12/2026, giro delle 08:04 UTC)
- Mappa stimata (radar/liqmap.py): ricalcolata dalle fonti in diretta, 16 livelli su 16 agli stessi prezzi, importi entro lo 0,5%. Resta una stima (leve ipotizzate).
- On-chain (radar/liqsnap.py): 336 ore su 336 negli ultimi 14 giorni, nessuna lettura fallita. 21 posizioni richieste a Hyperliquid: 18 uguali, 3 con variazioni piccole, nessuna chiusa. Copertura circa 30% dell'open interest BTC di Hyperliquid.
- Avvenute (radar/liqsources.py): 363 giri in 14 giorni, OKX e Gate senza errori; 3 eventi OKX su 400 mancanti (circa 580 $).

## Difetti trovati, da correggere solo se l'utente conferma
1. Le fonti nel Grafico scrivono per l'on-chain l'ora del giro (08:04) e non quella della fotografia (07:20).
2. La fotografia on-chain (:20) arriva sul sito solo col giro dopo (:04): dato vecchio fino a circa 1 ora e 45 minuti.

## Prossima azione
Nessuna finché l'utente non risponde.
