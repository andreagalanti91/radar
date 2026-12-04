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
