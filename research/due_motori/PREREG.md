# PREREG · Due motori: W3.2 più un secondo libro sul capitale fermo · 22/12/2026

Stessa richiesta dell'utente di `research/coro` (respinto). È la **seconda idea** della stessa richiesta: soglia p **0,025**. Committato con motore e test prima dei rendimenti.

## Idea, da ciò che si è imparato
- Mescolare varianti di W3.2 la diluisce (`coro`): serve una fonte di guadagno diversa. W3.2 tiene fermo circa metà del capitale.
- Il flusso (pf14z) confrontato **fra monete** contiene informazione (P3, `research/premi`): lordo +16,6 punti l'anno in media sui 7 giorni, t 2,5. Come strategia non regge:
  costi 9,5 punti, 82 posizioni, 94–118 ordini a settimana, lunedì fortunato, guadagno netto concentrato nel 2021.
- Qui si attaccano quei difetti, non il segnale.

## Regola
**Secondo libro** (`dm.py`): perpetui ammessi come in P3 (storia ≥ 120 giorni, funding presente, delistate comprese) ma con volume mediano ≥ **50 M$**. Punteggio identico a P3.
**8 long e 8 short**, +50% e −50% del capitale, pesi inversi alla volatilità. Chi è dentro **resta finché è nel miglior (peggior) 40%**; posizione ribilanciata solo se vale meno di metà
o più del doppio dell'obiettivo. Dati fino a due giorni prima, ordine all'apertura. **7 tranche**, una per giorno della settimana. Costi, funding, delisting di P3.
**Insieme:** W3.2 invariata; sul capitale che lascia fermo, giorno per giorno, lavora il secondo libro in proporzione. Ogni variazione costa 0,10% dell'importo.

## Già visto (dichiarato)
I dati sono gli stessi di P3 (22 vicini compresi, fra cui «liquidità ≥ 20 M$», più forte): **non è un campione vergine**. Guardati prima di scrivere, senza rendimenti: monete ammesse per anno
(50 M$: mediana 33–61) e ordini (9,5 a settimana per tranche, rotazione 0,59 contro 0,99). Nessuna alternativa di n, soglia o permanenza è stata valutata sui rendimenti.

## Criteri (tutti necessari; dal primo giorno del 2021 al 30/11/2026)
1. Alfa netta del libro (media delle 7 tranche, meno la liquidità, su mercato delle alt e BTC) > 0 con p ≤ 0,025 (`pr_stat.alfa`, blocchi di 8 settimane).
2. Alfa netta meno liquidità > 0 in 2021–23, in 2024–26 e **senza il 2021**.
3. Almeno 6 tranche su 7 con alfa netta sopra la liquidità.
4. Alfa netta meno liquidità > 0 con costi doppi, senza i 3 mesi migliori, senza le 3 monete migliori.
5. **Insieme:** Sharpe di W3.2 + libro maggiore di W3.2 con il capitale fermo in titoli di stato per almeno 6 dei 7 giorni di chiusura di W3.2, e calo massimo medio non peggiore.
**PASSA → solo carta, da presentare all'utente.** Se passano 1–4 meno la significatività: «ipotesi». Altrimenti RESPINTA.

## Attesa e limiti
Errore standard atteso 7–9 punti: con α 0,025 e potenza 80% si vede solo un'alfa sopra ~20–25 punti. L'attesa realistica è 3–10. **Probabilità di PASSA ~10%**: il valore dello studio
è sapere se togliere costi e fortuna basta a dare un netto positivo dopo il 2021. Il margine per il libro si assume disponibile sul capitale fermo e senza rendita;
W3.2 sul mercato spot e il libro sui perpetui richiederebbero trasferimenti; 16 posizioni per tranche non sono gestibili a mano (con 7 tranche ~65 ordini a settimana).
