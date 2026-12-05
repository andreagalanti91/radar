# Wallet seguiti · criteri fissati prima di guardare i risultati · 04/12/2026

Wallet di riferimento (indicato dall'utente): `0x2fcb6898d5a0623de19c3691904927685014c4d8` (Hyperliquid).
Fonte: API pubblica di Hyperliquid (stessi dati di Hyperdash). Nessuna lettura automatica del sito Hyperdash.

## Parte 1 · ricostruzione e analisi del wallet di riferimento (descrittiva)
- Operazione = da posizione zero a posizione zero sulla stessa moneta (aggiunte e riduzioni dentro l'operazione).
- "Pensiero" = comportamenti ripetuti misurati sui dati; "mosse future" = ordini in attesa e comportamento tipico con la sua
  frequenza storica. Niente previsioni.
- Si riporta sempre: quanto del risultato dipende dalle 3 operazioni migliori, il risultato per mese, per moneta e per lato,
  depositi e prelievi separati dal risultato.

## Parte 2 · ricerca di 2 wallet simili (criteri dell'utente: poco drawdown, buon P&L, poche mosse ma buone)
Universo: classifica pubblica di Hyperliquid più gli indirizzi già noti a `radar/scout.py`.
Filtri (tutti):
1. Valore del conto ≥ 250.000 $.
2. Storia ≥ 180 giorni dalla prima esecuzione disponibile.
3. Risultato totale positivo; risultato degli ultimi 30 giorni non peggiore di −5% del conto.
4. Calo massimo ≤ 25%, misurato sulla storia del risultato rispetto al valore del conto (depositi e prelievi esclusi).
5. Poche mosse: ≤ 30 aperture di operazione al mese negli ultimi 90 giorni e durata mediana ≥ 2 giorni.
6. Non un market maker o un bot: volume mensile ≤ 20 volte il valore del conto.
7. Leva effettiva (esposizione / conto) ≤ 3 al momento della verifica.
8. Non un vault; non un conto collegato al wallet di riferimento.
Classifica: risultato totale / calo massimo in dollari; a parità, storia più lunga. Si scelgono i primi 2 e si elencano 3 riserve.
Preferenza dichiarata (non filtro): operatività anche su BTC ed ETH, long e short.
Avvertenza da riportare: la classifica contiene solo chi ha vinto finora (selezione dei sopravvissuti); un wallet scelto così
non è una prova di metodo. Uso previsto: contesto, mai segnale per W3.2. Nessun avviso Telegram.

## Parte 3 · filtri aggiunti dopo il primo esito · 04/12/2026 (scritti prima di ricalcolare la classifica)
Dichiarazione: questi filtri NON sono pre-registrati rispetto al primo esito (`simili/SIMILI.md`): nascono da due difetti
visti nei primi 5 della classifica (un conto con una sola operazione che conta; tre detentori di spot il cui risultato sui
perp è negativo). Sono scritti e salvati prima di ricalcolare; delle misure usate qui sotto, al momento della scrittura
conosco il valore solo per i 6 conti della tabella di SIMILI.md (risultato dai perp) e per nessuno (operazioni chiuse).
Soglie tonde, scelte senza provarle.
9. Il risultato viene dal trading in perp: risultato dai perp positivo e ≥ 50% del risultato totale (`perp_pnl_all / pnl_all`).
10. Abbastanza operazioni per distinguere il metodo dal caso: almeno 5 operazioni chiuse nei dati disponibili (`n_ops_closed`,
    esecuzioni degli ultimi 90 giorni o le ultime 2.000).
Non aggiunto: un filtro sul capitale medio (conto quasi vuoto fino a poco prima). La storia del valore del conto non è nei
dati salvati e il caso che voleva escludere ha una sola operazione che conta: lo esclude già il filtro 10.
Classifica invariata (risultato totale / calo massimo in dollari; a parità, storia più lunga): i primi 2 fra chi passa gli
8 filtri della Parte 2 più il 9 e il 10; 3 riserve. La preferenza BTC/ETH resta una preferenza: se nessuno dei primi 2 opera
su BTC o ETH, si indica a parte il primo in classifica che lo fa (quota BTC/ETH ≥ 30% del volume, long e short), senza
sostituire i due scelti. Si riporta anche l'esito con la soglia del filtro 10 a 3 e a 10 operazioni, per mostrare quanto
la scelta dipende dalla soglia.
