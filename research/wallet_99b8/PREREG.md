# PREREG · Strategia del wallet 0x99b8… su BTC ed ETH · 23/12/2026

**Richiesta dell'utente:** «Si seguiamo e confrontiamo se può essere utile la strategia per noi.»

## Che cosa fa il wallet (30 operazioni, 5–23/12/2026, dati Hyperliquid)
Solo long. All'apertura il prezzo è sempre sotto il massimo delle 24 ore (mediana −4,3%). Di solito 4 acquisti (mediana), il primo circa un terzo; nella perdita più lunga (BTC dal 10/12) ha comprato da 48.213 a 43.236 (−10%). Vende con guadagni piccoli (mediana per ordine +0,7%). Nessuno stop. Esposizione mediana 4 volte il conto, massima 10.
Le regole qui sotto sono una **traduzione**: lui decide a mano. **Nessun rendimento storico calcolato prima di questo file.**

## Regola base
Candele orarie Binance spot, BTC ed ETH, dal 08/2017 al 22/12/2026. Una posizione per moneta.
- **Entra** all'apertura dopo una chiusura almeno 4% sotto il massimo delle 24 ore precedenti: un quarto della posizione.
- **Aggiunge** un quarto ogni 2,5% sotto l'ultimo acquisto (ordini limite), al massimo 4 acquisti.
- **Esce** tutto a +1% sul prezzo medio (ordine limite). Se nella stessa candela si toccano acquisto e uscita, vale prima l'acquisto e l'uscita aspetta la candela dopo.
- Costi 0,1% per lato, funding 0,01% ogni 8 ore.

| | Leva a posizione piena (somma delle due monete) | Stop | Quando può entrare |
|---|---|---|---|
| **L** | 4 volte | nessuno (come lui) | sempre; solo per vedere quando sarebbe stato liquidato |
| **V1** | 1 | nessuno | sempre |
| **V2** | 1 | −10% dal medio | sempre |
| **V3** | 1 | −10% | solo sopra la media a 200 giorni |
| **V4** | 1 | −10% | solo quando W3.2 è long su quella moneta |
| **V5** | 1 | −10% | solo quando W3.2 è fuori (soldi fermi) |

Con stop: dopo lo stop nessun ingresso per 24 ore. Liquidazione per L: conto ≤ 1,25% dell'esposizione.

## Giudizio (dal 2021; 2018–20 come controllo)
1. Rendimento medio per operazione positivo dopo i costi su BTC e ETH e nei periodi 2018–20, 2021–23, 2024–26.
2. Vicini tutti positivi all'anno: ingresso 3% e 6%, passo 1,5% e 4%, uscita 0,5%, 2% e 3%.
3. Meglio del caso: stesse regole di uscita, ingressi a ore casuali dello stesso anno e nello stesso stato (filtro), stesso numero; 300 estrazioni, **Holm m = 5** (V1–V5), p ≤ 0,05.
4. Limiti dell'utente: calo del conto ≤ 10%, stop ≤ 10%.
5. Utile a noi: aggiunta a W3.2 + opzioni BTC con metà del conto a posizione piena, il rapporto rendimento/calo sale in entrambi i periodi (2021–23, 2024–26).
**Passa** solo con tutti e cinque. Il numero di operazioni l'anno (tetto dell'utente: 50) si riporta accanto.

Descrittivo, fuori giudizio: in quante finestre di 18 giorni la regola base senza stop chiude solo operazioni in utile (quanto dice davvero il suo 100%).
