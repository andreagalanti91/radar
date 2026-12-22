# PREREG · Prime 50 altcoin × 13 strategie, più una che «impara» · 22/12/2026

**Richiesta:** analizzare, imparare e comparare le prime 50 altcoin con varie strategie: la stessa di BTC/ETH, flussi e deflussi, vari indicatori, altre trovate fuori. Committato con motore e test prima dei
risultati. Solo ricerca: W3.2 dal vivo non cambia, nessun ordine.

## Dati e monete
Perpetui Binance giornalieri con le delistate, 2020 → 30/11/2026 (`research/premi`). **Per giudicare:** le 50 altcoin più scambiate *in quel momento* (volume mediano a 30 giorni, almeno 120 giorni di storia), senza
BTC, ETH, stablecoin e azioni; le classifiche storiche per capitalizzazione non ci sono. **Per la tabella moneta per moneta:** le prime 50 di oggi per capitalizzazione con dati (sono le sopravvissute: ottimistica).
Flussi e deflussi: acquisti meno vendite a mercato sui perp. I flussi on-chain verso gli exchange (CoinMetrics) sono gratuiti solo per BTC ed ETH; il flusso spot è già stato respinto (lezione 157).

## Strategie (long e short; parametri standard, nessuno ottimizzato)
| | Long (short è lo specchio) | Uscita |
|---|---|---|
| A1 W3.2 | identica a BTC/ETH | sue |
| A2 W3.2 + BTC | solo se W3.2 su BTC è nello stesso verso | sue |
| A3 Trend 28 giorni | domenica: rendimento a 28 giorni > 0 | segno opposto |
| A4 Donchian | chiusura sopra il massimo di 50 giorni | sotto il minimo di 25 |
| A5 EMA 20/100 | EMA20 > EMA100 giornaliere | incrocio opposto |
| A6 MACD settimanale 12/26/9 | sopra il segnale e > 0 | sotto il segnale |
| A7 Bollinger 20/2 | chiusura sopra la banda alta | media a 20 |
| A8 RSI 14 contrario | RSI < 30 | RSI > 50 |
| A9 Flusso perp | flusso z > +1 | z < 0 |
| A10 Flusso + trend + BTC | sopra EMA50, flusso > 0, BTC sopra EMA50 | sotto EMA50 |
| A11 Accumulo/distribuzione | flusso z < −1 ma prezzo a 14 giorni > 0 | dopo 14 giorni |
| A12 Funding estremo | funding 7 g ≤ 0 e prezzo sopra EMA50 (short: > 0,05% e sotto) | incrocio EMA50 |
| A13 Forza su BTC | moneta/BTC e moneta sopra EMA50, BTC sopra EMA50 | moneta/BTC sotto EMA50 |

Regole comuni: segnale a chiusura, ordine all'apertura dopo; dimensione e stop iniziale di W3.2 (2,5 ATR settimanali, rischio 25%); dopo uno stop si rientra solo su un segnale nuovo; 1/50 del conto per moneta; costi 0,15%
per lato, 0,25% sotto 100 M$ al giorno, funding reale anche sui long.

**M · la strategia che impara:** ogni 1° gennaio dal 2022, solo con il passato, sceglie le 10 coppie moneta × strategia migliori (media/errore dei risultati per operazione, almeno 5 operazioni e un anno di storia, utile > 0,
una per moneta, fra le 50 del momento) e le usa per un anno, 1/10 del conto ciascuna.

## Criteri (Holm m = 14) · dal 2021 al 30/11/2026, M dal 2022
1. Alfa settimanale > 0 oltre BTC e la media delle 50 altcoin, p Holm ≤ 0,05 (`pr_stat.alfa`). Per M in più: meglio di 10 coppie a caso (1.000 estrazioni, p ≤ 0,05).
2. In guadagno sia nel 2021–23 (M 2022–23) sia nel 2024–26.
3. In guadagno senza le 5 operazioni migliori, con costi doppi e con un giorno di ritardo.
4. 85% W3.2 + 15% strategia: Sharpe e CAGR/calo migliori di W3.2 da sola.
**PASSA** = tutti: poi revisione indipendente e 7 giorni di chiusura prima di proporla per la carta. Si riportano anche operazioni e % vinte (preferenza dell'utente: poche operazioni, ≥ 50% vinte).
Descrittivo: le coppie buone nel 2021–23 lo restano nel 2024–26? (Spearman; coppie positive in entrambi i periodi contro quante se ne attendono per caso). Con 50 × 13 = 650 coppie molte andranno bene per fortuna:
**una moneta non si promuove dalla tabella**, serve la persistenza.

## Già noto e attesa
Lezioni 110, 111, 117, 119, 123, 131, 155–157, 162: quasi tutto negativo sulle altcoin; TRX con cancello BTC è l'unica in osservazione. Fuori dal progetto: il trend sulla singola moneta regge meglio della classifica fra
monete (Han, Kang, Ryu; Gbadebo 2025), i costi e la liquidità contano, molte regole tecniche smettono di funzionare fuori campione. Attesa: 10% che ne passi almeno una; A3–A5 le più probabili.
