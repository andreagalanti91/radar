# Palestra, secondo giro: la regola R3 è vera? · fissato prima dei risultati (22/12/2026)

**Dal primo giro** (`risultati.txt`): 0/6 per i modelli; fra 18 regole passa solo R3 sulle crypto (compressione poi rottura: +0,239 unità di rischio, 164 operazioni, Holm 0,027). Difetto del conto trovato: con il pavimento
rigido, arrivati a −10% il rischio è zero e il conto resta fermo per sempre (quasi tutti i conti finiscono così). R3 è stata scelta guardando questi dati: serve una conferma su dati non usati.

**R3 non cambia:** ampiezza delle bande 20/2 nel 20% più basso di 120 giorni il giorno prima, chiusura oltre la banda, ingresso all'apertura dopo, SL/TP/20 giorni del PREREG.

## Conferme (Holm m = 2, una coda)
- **V1 altre altcoin:** le 50 più scambiate in quel momento (volume mediano a 30 giorni, almeno 120 giorni di storia, delistate comprese), senza BTC, ETH, SOL, TRX, stablecoin e azioni; 01/01/2022 → 30/11/2026; costo 0,20% per lato;
  funding vero dall'archivio.
- **V2 anni prima:** BTC ed ETH spot dal 2017 e SOL, TRX dal 2020, segnali fino al 31/12/2021 (mai giudicati nel primo giro).
- p = il maggiore fra: (a) date a sorte sulla stessa moneta e verso; (b) ricampionamento dei mesi interi (le monete si muovono insieme) per media > 0.
**CONFERMATA** se V1 e V2 hanno media > 0 e Holm < 0,05; **IN PARTE** se tutte e due > 0 e almeno una passa; altrimenti **SMENTITA**.

## Robustezza (descrittiva, primo giro 2022–26)
Per moneta, verso e anno; vicini (compressione 10/30%, finestra 90/180, banda 1,5/2,5 σ, SL 1/2 ATR, tempo 10/30); ingresso alla chiusura del giorno dopo; costi doppi; senza le 5 operazioni migliori.

## Conto corretto
Freno morbido: rischio × max(0,25; 1 − calo/10%). R3 sulle 4 monete con rischio 1%, 1,5%, 2% e 3%; W3.2 ridotta; metà e metà (ciascuna a metà della misura che la porta a −10%). Obiettivo dell'utente: calo ≥ −10%.
