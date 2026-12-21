# W3.2 sul TradFi · risultati (21/12/2026)

PREREG e codice: 2edf4ee9 · fase 2 eseguita una volta: f4f36db0 (verdetti, panieri, per asset) · ADDENDUM e3e077d9 e
completamento del solo descrittivo beecc16f · revisione indipendente: verdetti confermati · lezione 153 in RESEARCH.md.

## Verdetto
**0/8 test passano.** Le regole di prezzo di W3.2 (senza il flusso dei perpetual, che sul TradFi non esiste) rendono meno del
compra-e-tieni e meno di una tendenza banale (long sopra la SMA a 40 settimane) in tutte le classi e in entrambi i campioni
(sviluppo 2000–2017, prova 2018–2026). Le azioni singole non sono testate: nessuna fonte di prezzi utilizzabile include i titoli
usciti dall'indice (i 3 test restano nel conto di Holm con p = 1).

| Classe (asset) | W3.2-P | Compra e tieni | T40 | Note |
|---|---|---|---|---|
| Indici USA (3) dal 2021 | 14.533 $ (−14,5%) | 20.670 $ (−22,9%) | 17.365 $ (−16,1%) | positivo solo per 3 trade |
| 12 settori USA dal 2021 | 8.833 $ (−24,5%) | — | — | anche RS (forza relativa) perde |
| Energia spot (2) | perde | — | — | calo −65% in prova |
| Valute BCE (6) | perde | — | — | — |

(10.000 $ per paniere a pesi uguali; dettaglio in `risultati/panieri.csv`, `descrittivo.csv`, `verdetti.csv`.)

## Perché non è un artefatto (revisione)
- Nessun look-ahead; costi, dividendi e prestito uguali per tutti i confronti; scarto 10 volte superiore ai costi.
- Non è la sola chiusura: su XSP con massimi e minimi veri il CAGR/DD cambia di 0,02 (`fedelta.csv`).
- Non è un eccesso di stop: stop iniziali 2–5% delle uscite, trailing 43–65%, EMA21 30–55%, durata mediana 4–8 settimane.
- Non sono solo gli short: la versione solo long (controllo a posteriori del revisore) resta sotto T40 ovunque.
- Sul TradFi il tetto di rischio del 25% non vincola mai: W3.2 diventa una tendenza 1x con uscite peggiori di una SMA40.

## Conseguenze
- **Scanner TradFi con segnali: non si crea** (scelta dell'utente: solo le classi che passano).
- Possibile, se l'utente lo vuole: una tabella descrittiva dei perp TradFi di Hyperliquid (prezzo, volume, open interest,
  funding, leva massima; ~92 mercati con volume ≥ 1 M$) con l'etichetta «nessun segnale: W3.2 non convalidato sul TradFi».
  Solo dati Hyperliquid: Cboe (uso personale) e Fama-French (niente redistribuzione) non possono alimentare il sito.
- Per eventi come ANT/Nasdaq-100 la strada è il calendario degli eventi (radar/eventi_azioni.py), non le regole di tendenza.

## Limiti dichiarati
- `hip3.csv` contiene solo i metadati dei mercati: funding medio per classe e base contro il sottostante (PREREG §9) non sono
  stati calcolati (omissione descrittiva, nessun effetto sui verdetti).
- Energia spot senza rinnovo dei future; valute senza differenziale di tasso (valgono per la regola e per i confronti).
- Deviazioni: solo l'ADDENDUM del passo descrittivo.
