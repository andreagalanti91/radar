# Registro di fiducia · regole (22/12/2026, fissate prima di calcolare i valori)

Richiesta dell'utente: «Prepara registro» (dopo la lezione 166). Solo dati: nessun ordine, nessun capitale spostato, nessun Telegram, W3.2 non cambia.

**Che cosa misura.** Per ogni strategia dal vivo o sulla carta, la probabilità che il suo vantaggio sia vero, cioè che il rapporto rendimento/rischio annuo (Sharpe) sia sopra zero.

1. **Partenza scettica.** Vantaggio atteso = metà dello Sharpe settimanale del test sul passato, che si ferma al giorno d'avvio dal vivo. Un quarto se la moneta è stata scelta fra molte (TRX). Zero se
non c'è un test proprio (scanner, emergenti). Incertezza = √(1/anni di test + 0,5²); senza test 0,5.
2. **Aggiornamento.** Una riga per settimana chiusa la domenica, mai riscritta. Con Y anni dal vivo e X = somma dei rendimenti / volatilità annua: precisione = 1/incertezza² + Y; vantaggio = (atteso/incertezza² + X) / precisione;
fiducia = Φ(vantaggio × √precisione). Volatilità = media fra quella del test (vale 26 settimane) e quella dal vivo; senza test 40%.
3. **Peso dei dati dal vivo** = Y / precisione. Serve a non leggere come «imparato» un numero che viene ancora dal passato.
4. **Stato.** Fuori dai limiti: lo dice già `radar/apprendimento.py`, in qualunque momento. Meno di 26 settimane: in raccolta. Poi, con z = (X − atteso × Y)/√Y: sotto le attese se z ≤ −soglia, sopra se z ≥ soglia, altrimenti in linea.
La soglia è quella che, guardando ogni settimana dalla 26ª alla 156ª, dà un falso allarme nel 5% dei casi (simulazione in `riferimento.py`).
5. **Controllo del metodo** (descrittivo, non cambia le regole 1–4): sulle 22 regole classiche e sulle curve d'archivio, primi anni come test e ultimi tre come «dal vivo»: la fiducia di partenza deve somigliare alla quota di strategie poi in guadagno.

## Aggiunte dopo i calcoli (22/12/2026; le regole 1–5 non sono cambiate)
- **Mostrato fra 1% e 99%**: solo nella pagina, perché la certezza non c'è mai.
- **TRX ed emergenti** pubblicano solo il valore di oggi: l'indice riparte dall'ultimo registrato, non dall'avvio (errore trovato e corretto prima della pubblicazione: il guadagno sarebbe stato contato due volte).
- **Partenza** (`riferimento.txt`): Sharpe del test conto unico 1,57, W3.2 BTC 1,28, W3.2 ETH 0,87, TRX 0,97 → fiducia 89%, 84%, 75%, 65%.
- **Controllo del metodo** (48 strategie d'archivio, giudicate al 30/11/2023, poi tre anni veri): chi stava fra 50% e 70% ha guadagnato nel 76% dei casi, chi stava sopra 70% sempre (17 su 17), chi stava sotto 50% nel 40%.
  L'ordine è giusto, ma la partenza scettica è stata troppo prudente: la fiducia senza sconto sbagliava meno (Brier 0,139 contro 0,153 e 0,088 contro 0,136). Lo sconto resta: strategie simili fra loro e un solo periodo, in gran parte favorevole.
- **Limite della segnalazione**: una strategia da cui si attende 0,65 e che in realtà non vale nulla è segnalata entro 3 anni solo nel 22% dei casi; una che perde davvero (Sharpe −1) nel 78%. Nessuna segnalazione non vuol dire strategia buona.
