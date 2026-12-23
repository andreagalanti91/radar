# Strategia del wallet 0x99b8… · risultati · 23/12/2026 · **0 regole su 5**

BTC ed ETH, candele orarie Binance. Conto unico, dal 2021. Costi 0,1% per lato.

| | Operazioni/anno | In utile | All'anno | Calo | Accanto a W3.2 + opzioni: rendimento/calo (oggi 2,71) |
|---|---|---|---|---|---|
| **W3.2 + opzioni BTC (in uso)** | | | **+58,9%** | −21,7% | 2,71 |
| V1 come lui ma senza leva, nessuno stop | 97 | 98% | −1,3% | −79,3% | 1,29 |
| V2 con stop −10% | 361 | 96% | −21,2% | −82,2% | 1,22 |
| V3 stop, solo sopra la media a 200 giorni | 195 | 96% | −8,0% | −53,4% | 1,99 |
| V4 stop, solo con W3.2 long | 80 | 97% | +0,5% | −17,1% | 2,47 (2021–23 sale, 2024–26 scende) |
| V5 stop, solo con W3.2 fuori | 224 | 96% | −15,8% | −70,1% | 1,47 |

- **Con la sua leva:** 99 partenze mensili (04/2018–06/2026). A 4 volte il conto si azzera in **99 su 99**, tempo mediano 6 mesi, 83 entro un anno. A 2 volte in 50 su 99.
- **Il 100% di vincite è della regola, non bravura:** senza stop e con uscita solo in utile, ogni finestra di 18 giorni con almeno 5 operazioni chiuse (801) è tutta in utile.
- **Perché perde:** vincita media 0,3% del conto a posizione piena, perdita media 10% con lo stop o 17% (fino a 60%) senza.
- **Contro il caso:** p 0,11–0,69, Holm 0,53–0,92. Entrare dopo un calo del 4% non fa meglio di ore casuali.
- **Costi bassi (0,02% per lato, descrittivo):** V1 +4,7, V3 −0,8, V4 +3,1 punti l'anno in somma semplice; non cambia il verdetto.
- **Nel periodo del wallet** (05–21/12) W3.2 era short su BTC ed ETH, lui solo long; W3.2 + opzioni −2,7%.

**Limiti:** la regola è una traduzione, lui decide a mano. V4 non ha dati prima del 2021 perché lo storico di W3.2 parte da lì; nel 2018–20 V5 coincide con V2. Una sola strada dei prezzi: molte partenze mensili condividono lo stesso crollo (20 date di azzeramento a leva 4).
**Correzioni al programma dopo la prima esecuzione** (regole invariate, verdetti uguali): base del periodo 2024–26 mancante nella misura annua; leva ricalcolata ogni ora invece che all'ingresso. Test `test_motore.py`.
