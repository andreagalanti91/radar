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
