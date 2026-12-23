# Libro delle strategie (23/12/2026)
Ricostruisce le operazioni e il conto (10.000 $) di 99 strategie e varianti studiate e di 2 riferimenti (tenere BTC, tenere ETH), e ne fa due file Excel e una pagina del sito.

- `r_*.py`: ogni programma rifà una famiglia con lo stesso codice dello studio d'origine, controlla il saldo con quello pubblicato e la somma delle operazioni con il profitto, poi salva `$LIBRO/<id>.pkl`. `r_extra.py` va eseguito per ultimo (riscrive con le operazioni quelle che negli studi avevano solo la curva).
- `dati.py`: parte comune a Excel e sito (testi, giudizi, famiglie, curva giornaliera, misure), così i due mostrano gli stessi numeri e le stesse parole.
- `sito.py`: scrive `radar/confronto/` per la pagina «Confronto strategie» (menu «Altro»). Dati fissi: vanno rifatti quando si aggiunge una strategia.
- `excel.py <cartella> [1|2|12]`: `Confronto_strategie.xlsx` (A confronto, Classifica, Anno per anno, una pagina per strategia) e `Operazioni_complete.xlsx` (elenchi oltre 600 righe). Misure in formula: ricalcolare con LibreOffice. I riferimenti ad altri fogli sono assoluti: ordinare una tabella non sposta i numeri. Attenzione ai nomi delle tabelle: «Tab3» è una cella per Excel e la tabella non viene creata.
- Variabili: `LIBRO` (cartella dei pkl), `TRXC` e `PAL` (cache di TRX e palestra).
- Gli Excel (17 MB) non sono in git.

Correzioni emerse: rotazioni BTC-oro A1–A3, il saldo pubblicato saltava il guadagno del primo giorno (veri: 88.742, 59.110, 42.598 $).
