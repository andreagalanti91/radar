# Libro delle strategie (23/12/2026)
Ricostruisce le operazioni e il conto (10.000 $) di 99 strategie e varianti studiate e di 2 riferimenti (tenere BTC, tenere ETH), e ne fa due file Excel.

- `r_*.py`: ogni programma rifà una famiglia con lo stesso codice dello studio d'origine, controlla il saldo con quello pubblicato e la somma delle operazioni con il profitto, poi salva `$LIBRO/<id>.pkl`. `r_extra.py` va eseguito per ultimo (riscrive con le operazioni quelle che negli studi avevano solo la curva).
- `libro.py <cartella>`: costruisce `Libro_strategie_in_utile.xlsx` (riepilogo e una pagina per strategia) e `Strategie_in_perdita.xlsx`. Le misure sono formule: vanno ricalcolate con LibreOffice prima di leggerle da programma.
- Variabili: `LIBRO` (cartella dei pkl), `TRXC` e `PAL` (cache di TRX e palestra).
- Gli Excel (18 MB) non sono in git.

Correzioni emerse: rotazioni BTC-oro A1–A3, il saldo pubblicato saltava il guadagno del primo giorno (veri: 88.742, 59.110, 42.598 $).
