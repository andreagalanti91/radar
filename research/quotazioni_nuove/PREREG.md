# PREREG · Short sui perp appena quotati, coperto con BTC (N1, N2) · 22/12/2026

Scritto prima di qualunque rendimento della regola sui dati reali. Fase 2 una volta sola: `python3 research/quotazioni_nuove/qn_run.py --fase2`
(rifiuta se questi file non sono committati, se un risultato esiste già o se l'impronta dei dati è diversa). W3.2 non si tocca; una
regola che passa si presenta all'utente e al più va sulla carta.

## 1. Domanda e ragione economica
Un perp nuovo quota spesso un token giovane: poco flottante, valutazione alta, sblocchi e premi agli investitori iniziali nei mesi dopo, entusiasmo
iniziale. Chi ha i token vende, chi compra è al dettaglio. Se è vero, nei primi sei mesi la moneta rende **meno delle monete mature**. Non è un premio
di mercato né un indicatore: è un flusso di offerta noto in anticipo (la data di quotazione).
**Mai studiato qui**: «quotazioni» era in coda con 0 menzioni (stato/STATO-premi.md); lo studio premi escludeva apposta le monete con meno di 120 giorni.

## 2. Che cosa era già noto (dichiarato)
- Fonti esterne, lette solo in estratti: FMZ Quant su dati Binance 2023 (i contratti nuovi scendono, senza rimbalzo nei sei mesi); The Block, 06/02/2025
  (due casi); BitMEX Research, 1° trimestre 2025 (circa metà delle monete tocca il massimo il primo giorno). Metodi non verificabili.
- Quindi il 2023–inizio 2025 **non è vergine**: l'idea nasce anche da lì. Il campione che decide è **D, dal 10/02/2025**, dopo le pubblicazioni.
- Chi scrive conosce il racconto generale «i token del 2024 sono scesi». Nessun numero di questa regola è stato calcolato.

## 3. Dati
Pannello di research/premi (tutti i perp USDT-M di Binance, delistati compresi, 01/2020 → 30/11/2026), rigenerato oggi: impronta identica. Data di quotazione = primo
giorno con scambi. Escluse: riquotazioni (#n), serie SETTLED, TradFi, indici, stablecoin, monete già presenti nei primi 7 giorni dell'archivio.
Limite: un token migrato con nome nuovo conta come nuovo; va contro la regola, non a favore.

## 4. Regole (parametri fissati a priori, nessuno provato)
- Decisione con i dati fino a sabato, esecuzione all'apertura di lunedì, quantità ferme 7 giorni; media dei 7 giorni d'inizio settimana (lezione 156).
- **N1**: short su ogni perp con età 15–180 giorni, volume mediano ≥ 5 M$, funding presente. Peso min(50% / n, 5%); almeno 5 monete. Long su BTC perp
  dello stesso importo. Le prime due settimane si saltano (scoperta del prezzo, spremute); 180 giorni = finestra degli sblocchi iniziali.
- **N2**: come N1, solo se la chiusura di sabato è sotto la chiusura del primo giorno (chi ha comprato è in perdita, il rimbalzo trova venditori).
- N3 (età 3–14 giorni) **tolta prima degli esiti**: in media 1–8 monete, 261 settimane ferme, non dimostrerebbe nulla.
- Costi per lato 0,05% + slittamento 0,05/0,10/0,20% per fascia di volume; delisting 1%; funding vero giorno per giorno.

## 5. Prova primaria
Alfa **netta** settimanale (dopo costi e funding) sopra il mercato delle monete mature (> 180 giorni, pesi uguali) e BTC, 2020–2026. ES = massimo fra bootstrap
a blocchi di 8 settimane e Newey–West; una coda; Holm m = 2. Vantaggio minimo rilevabile (`potenza.txt`): circa 9–12 punti l'anno sul periodo intero, cioè
monete nuove che rendono circa 20–24 punti l'anno meno delle mature. Le monete nuove sono più volatili di quelle del calcolo: il minimo vero può essere più alto.

## 6. Criteri (tutti = PASSA)
1. Holm ≤ 0,05. 2. Alfa netta > 0 in S (2020–23), P (2024–26) e D (dal 10/02/2025), con t ≥ 1 in D. 3. Placebo p ≤ 0,05: ogni moneta nuova sostituita da una matura
a caso, stesse date e pesi, 400 copie. 4. Almeno 5 vicini su 6 positivi in S e in P (età 15–90, 30–180, 15–365; volume 20 M$; pesi inversi alla volatilità; copertura
con le monete mature invece di BTC). 5. Positiva senza i 3 mesi migliori, senza le 3 monete migliori, con costi doppi. 6. Netto meno liquidità > 0 in P e
t ≥ 1,65 sul periodo intero. 7. Calo massimo non oltre −30%.
Solo 1–5 = «informazione sì, strategia no»; solo 1–2 = «resta ipotesi»; altrimenti «respinta (non dimostrata)».
- N2 ⊂ N1: se passano entrambe vale N1, salvo che N2 abbia CAGR/DD più alto sia in S sia in P.
- Copertura con BTC: se le alt scendono contro BTC la regola guadagna anche senza effetto «nuove». L'alfa lo toglie, il conto da 10.000 $ no: si dice.
- Segno opposto: si riporta, non si ribalta.
- Attesa a priori: effetto vero ma più piccolo del racconto; probabilità che almeno una passi tutti i criteri circa 25%.

## 7. Rischi che il backtest non vede
Spremute con liquidazione prima del lunedì, riduzione forzata (ADL), limiti di posizione e margini alti sui contratti nuovi, slittamento reale nei crolli, circa 30–40 ordini
a settimana (serve un bot), disponibilità dei perp per un residente UE. Un solo exchange.

## 8. Descrittivo, dopo il verdetto
Correlazione e unione con W3.2; versione con sole 20 monete. Non cambiano il verdetto.

## Deviazioni
1. 22/12, prima degli esiti: il primo lancio (d56b448) si è fermato con un errore numerico, senza stampare alcun risultato. Nelle prime settimane del 2020
   non ci sono monete mature e il mercato di confronto è vuoto; `pr_stat.alfa` salta già quelle settimane, il calcolo del placebo no. Ora le salta anche lui.
   Regole, criteri e dati invariati.
