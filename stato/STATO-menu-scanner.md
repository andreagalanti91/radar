# STATO: nuovo menu e unione di Mercati dentro Scanner

**Stato: COMPLETATO** · avviato il 29/12/2026 · classe: medio

## Richiesta originale (testuale)
> Nuova architettura menù
> Oggi -> Mantenere così
> Posizioni -> Mantenere così
> Scanner: Ti chiedo di fare un merge tra "Mercati" e "Scanner". Prima di farlo analizza bene la situazione.
> Opzioni: ok così ma inserire dentro Altro
> Grafico: ok così
> Notizie ok così inserire dentro altro<
> Altro: Notizie, Opzioni, Wallet, Copytrading, Simulatore, Infraday, Confronto strategie, Popeye
> da mobile fai card a 2col

## Analisi (dati pubblicati il 29/12/2026)
- Scanner: 140 monete della top 200, stato di W3.2, una volta a settimana (domenica). Mercati: 46 crypto e 12 fra azioni, indici e oro, ogni ora.
- 39 monete stanno in entrambe, 101 solo in Scanner, 7 crypto e 12 azioni solo in Mercati. Nessuna moneta con le due tendenze opposte (18 short al ribasso, 3 long al rialzo).
- Si ripetono: l'elenco delle monete (due elenchi, due schede), il riepilogo del mercato crypto, lo stato di W3.2 su BTC ed ETH. Non si ripetono: movimenti, registro, flussi, esposizione (Scanner); prezzo di adesso, range, fascia, voto delle misure (Mercati).
- La lettura oraria di 58 mercati dura 2 secondi: si può estendere alle monete dello Scanner con coppia su Binance.

## Decisioni
- Menu: Oggi, Posizioni, Scanner, Grafico, Altro. In Altro: Notizie, Opzioni, Wallet, CopyTrading, Simulatore, Infraday, Confronto strategie, Popeye. Schede a 2 colonne su telefono.
- Scanner, cinque schede: **Movimenti** (com'era) · **Mercati** (un solo elenco, due viste: «Adesso» e «W3.2»; una sola scheda per moneta) · **Quadro** (BTC ed ETH, mercato crypto, flussi, esposizione) · **Risultati** (registri + voto delle misure) · **Guida**.
- `#mercati` porta a `#scanner/mercati`; `#scanner/monete` resta valido e apre la vista «W3.2».
- Le monete in più si leggono e si descrivono, ma NON entrano nell'elenco su cui Mercati impara (regole preregistrate invariate). W3.2, Scanner settimanale e avvisi: invariati.

## Avanzamento
- [x] Analisi
- [x] radar/mercati.py: 47 monete dello Scanner lette ogni ora (105 mercati con prezzo di adesso, 54 con il solo prezzo di domenica). Fascia verificata prima di mostrarla: 78,5 su 100 a 7 giorni, 78,9 a 30 (`research/mercati/scanner_fascia.py`)
- [x] Scanner unito (`renderScanner` nel template, pezzi in `radar/pages/mercati.js`)
- [x] Menu e Altro
- [x] Test: suite di 2.249, 1 saltato; 4 file aggiornati e rieseguiti verdi. Render 360, 400, 1280, chiaro e scuro: nessuno sforo né errori
- [x] Pubblicato (commit c5fe067, giro 52584615770) e verificato sui file del sito: 105 mercati, nessun errore, 400 e 1280 px

## Prossima azione
Nessuna.
