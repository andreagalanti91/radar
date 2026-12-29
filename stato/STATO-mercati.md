# STATO: Mercati (screener)
**Stato: IN CORSO** · aggiornato il 29/12/2026

## Richiesta originale (utente, 29/12/2026)
> Allora, quello che ti chiedo adesso è di ricreare lo screener migliorandolo, quindi analisi e autoapprendi su un nuovo screener e lo inserisci nel menu e metti online.

> Quello che farei è uno screener del mercato, quindi facciamo una nuova sezione che può essere utile per determinare dove andranno, no? Gli asset, quindi copierei quello di questo trader, però ci applicherei anche delle regole nostre che abbiamo visto negli studi.

> Va bene, crea mercati nel menu e poi ti darò un nuovo albero di navigazione, ma devo pensarci, quindi te lo mando tra poco.

## Decisioni
- Aree come lo screener preso a modello, regole e parametri nostri: i suoi sono riservati agli abbonati e il repository è pubblico.
- Voce in Altro finché non arriva il nuovo albero di navigazione. Nessun avviso Telegram. W3.2 e Infraday non cambiano.
- Una misura si dichiara utile solo con il voto degli ultimi 365 giorni (99% dei ricampionamenti). Le azioni hanno poca storia: niente fascia né frequenze.
- A 30 giorni su BTC la pagina mostra il cono già in uso su Oggi, non un secondo numero.

## Fatto
- Studio: `research/mercati/PREREG.md`, `RISULTATI.md`, Lezione 161. Aiuta solo la forza contro BTC a un giorno, di meno di 2 casi su 100; la fascia regge a 7 e 30 giorni.
- Motore: `radar/mercati.py`, passo «Mercati» in `daily.yml` (ogni ora, pochi secondi). Stato in `data/mercati.json` (una volta al giorno, seme `radar/mercati_seme.json`); fotografia oraria `data/mercati_ora.json`, fuori dal repository.
- Pagina: `radar/pages/mercati.js` e `.css`, `pubblica_mercati` in `radar/dashboard.py`. Prove: `tests/test_mercati.py`.

- Pubblicata il 29/12/2026 (commit d8b5c49, giro 52579164747): 58 mercati letti su 58, pagina pubblicata verificata a 400 e 1280 px, chiaro e scuro.

## Prossima azione
0. Dal 30/12/2026: verificare che `data/mercati.json` sia nato dopo la mezzanotte UTC e che «Dal vivo ha imparato» sia salito a 1.
1. Quando l'utente manda il nuovo albero di navigazione: riordinare il menu.
2. Fra qualche settimana: ricontrollare la fascia a 30 giorni (75,7% nello studio, 73,8% nell'ultimo anno: vicina al limite del 75%).

**29/12/2026:** la voce «Mercati» è confluita nello Scanner (scheda «Mercati», `#scanner/mercati`): vedi `stato/STATO-menu-scanner.md`. Apprendimento e regole invariati.
