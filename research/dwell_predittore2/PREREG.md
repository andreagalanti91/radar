# Predittore Dwell, seconda versione (29/12/2026, scritto prima dei risultati)
Richiesta: «Migliora algoritmo di predizione setup dwell». Livelli e verso non cambiano (regola dell'utente: da sotto short, da sopra long).
Già respinti (lezione 186): altri modelli sugli stessi tocchi, dati dei futures, filtro sui forti. Qui cambiano **la domanda** e **la quantità di storia**.
Online oggi: probabilità di arrivo entro 24 e 72 ore da una tabella (distanza / volatilità a 30 giorni); grado calcolato «come se toccasse adesso»; quote fisse per +1, +1,5, +2, +3%; previsione R addestrata su sei monete.

**A. Quando arriva.** Ogni 4 ore, fino a 3 livelli per lato (0,3-12% di distanza, giorno e memoria): il prezzo lo tocca entro 24 ore? entro 72? Modello: alberi con distanza, volatilità a 1 ora, 4 ore, 24 ore, 7 e 30 giorni, ora, giorno, corsa, posto nel range; probabilità obbligata a scendere con la distanza. Confronto: la tabella online (tarata su tutta la storia: vantaggio al confronto).
**B. Sarà forte.** Stessi istanti: entro 72 ore ci sarà un tocco **forte** (livello del giorno e corsa ≥3% in 24 ore verso il livello al momento del tocco)? Confronto: logistica con tabella a 72 ore, grado di adesso e corsa di adesso.
**C. Fin dove arriva.** Per ogni tocco: raggiunge +1, +1,5, +2, +3, +5% prima dello stop (1,5% oltre il livello, 10 giorni)? Alberi sui 73 dati online, addestrati su dodici monete. Decisione: obiettivo col guadagno atteso più alto fra i cinque. Confronti: quote fisse per grado (Brier) e piano attuale (R).
**D. Più storia.** La previsione R di oggi, stesso modello, addestrata su dodici monete invece di sei. Confronto: sei monete.
Addestramento sempre e solo sul passato chiuso: A e B ogni anno su sei monete, C e D ogni trimestre. Giudizio **BTC 2021 - 24/12/2026**, errore per settimana, Holm su 4.
- A passa se il Brier (media di 24 e 72 ore) è migliore con p ≤0,05 e in entrambi i periodi 2021-23 e 2024-26. B idem.
- C passa se nei tocchi forti di BTC l'obiettivo scelto rende più del piano attuale (R, differenza a coppie) con p ≤0,05, in entrambi i periodi, e più anche sulle altre undici monete.
- D passa se nei forti di BTC i favorevoli battono i contrari con p ≤0,05, la separazione è maggiore di quella a sei monete e c'è in entrambi i periodi; poi serve la prova unica su sei monete mai usate (DOT, UNI, ATOM, ETC, XLM, FIL).
Ciò che passa si propone in anteprima; ciò che non passa non si propone. Nessun filtro sui tocchi forti in ogni caso.

## Addendum 1 (29/12/2026, prima della pubblicazione, scritto prima di vedere i numeri)
Per pubblicare A e B servono due controlli tecnici, stesso schema (BTC 2021-26, riaddestramento annuale):
1. **Modello leggero** (un seme, 100 alberi da 8 foglie, passo 0,1) da riaddestrare ogni giorno: si usa se perde meno di un quarto del vantaggio di A e di B.
2. **Livelli oltre il terzo** per lato (dal quarto in poi, fino al 15%), previsti con lo stesso modello e ordine fermo a 3: si mostrano col modello se il Brier 24+72 ore non è peggiore della tabella in entrambi i periodi; altrimenti lì resta la tabella.
