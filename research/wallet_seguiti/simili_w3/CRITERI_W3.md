# Conti con la strategia di Wallet 3 · criteri fissati prima di guardare i candidati · 21/12/2026

Riferimento: Wallet 3 `0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352`. Scritto e salvato prima di scaricare la classifica:
al momento della scrittura conosco solo i dati di Wallet 3 (firma del 21/12 e file del 05/12 in `data/seguiti/`) e gli
esiti della ricerca del 04/12 (`../simili/SIMILI.md`). Soglie tonde, non provate sui candidati. Se Wallet 3 stesso non
superasse una soglia lo riporto, non la cambio.

Fonte: solo API pubblica di Hyperliquid (`POST api.hyperliquid.xyz/info`) e la classifica pubblica
(`stats-data.hyperliquid.xyz/Mainnet/leaderboard`, la stessa di `../simili/cerca.py`). Budget 600 di peso al minuto, attesa
sui 429. Nessuno scraping di siti terzi, nessun avviso. Uso previsto: contesto, mai segnale per W3.2.

## Esclusi in partenza
Wallet 1 `0x2fcb6898…`, Wallet 2 `0x1271bf72…`, Wallet 3 `0x21eaaee2…` e gli indirizzi dell'elenco pubblico dei vault.

## Fase A · pre-filtro sulla classifica (dati della classifica, nessuna chiamata per conto)
- P1 valore del conto ≥ 300.000 $.
- P2 risultato totale > 0 e ≥ 20% del valore del conto.
- P3 attività: volume del mese fra 0,3 e 20 volte il valore del conto (attivo ma non market maker).
- P4 risultato del mese ≥ −10% del valore del conto.
- Budget: se restano più di 150 conti, si tengono i 150 con risultato totale / valore del conto più alto. È una scorciatoia
  che favorisce chi ha guadagnato molto rispetto al conto: chi resta fuori è "fuori budget", non bocciato.

## Fase B · `portfolio` (conto intero, punti `allTime`)
Rendimento ponderato nel tempo (TWR): per ogni intervallo fra due punti `allTime` r = Δrisultato / valore del punto
precedente; intervalli con valore precedente < 10.000 $ contano 0 (conto vuoto o quasi). Indice = prodotto di (1 + r).
- B1 valore del conto ≥ 300.000 $ (ultimo punto).
- B2 storia ≥ 270 giorni (9 mesi) dal primo punto con valore ≥ 10.000 $.
- B3 TWR positivo sia nella prima sia nella seconda metà della storia (divisa a metà per tempo).
- B4 calo massimo dell'indice ≤ 35%: il massimo fra l'indice `allTime` e quelli delle finestre fitte `month` e `week`
  (i punti `allTime` sono radi: i cali dentro l'intervallo non si vedono).
Rendimento annuo = (1 + TWR totale)^(365 / giorni di storia) − 1.

## Fase C0 · pre-esame sulle ultime 2.000 esecuzioni (`userFills`, approssimazione di budget)
Le 12 mensilità di esecuzioni costano fino a ~720 di peso per conto: si scaricano solo per chi passa un pre-esame largo
sulle ultime 2.000 esecuzioni perp, con soglie più basse di quelle vere:
- E1 quota BTC+ETH del volume perp ≥ 30%;  E2 quota maker (crossed = falso) del volume perp ≥ 40%.
Chi cade qui è contato a parte ("pre-esame").

## Fase C · esecuzioni di 12 mesi, posizioni e ordini
Esecuzioni: `userFillsByTime` in avanti da 365 giorni fa, al massimo 6 pagine (l'API dà comunque solo le ~10.000 più
recenti): se non coprono 365 giorni, le misure valgono sul tratto coperto (riportato). Operazioni ricostruite con
`radar/seguiti.py` (`normalizza`, `ricostruisci`, `marca_polvere`; importato, non modificato). Operazione contata =
chiusa negli ultimi 365 giorni, non polvere (esposizione massima ≥ 100 $). Risultato dell'operazione = realizzato −
commissioni (funding escluso). Aggiunte = eventi "+" di `ricostruisci` (esecuzioni dello stesso ordine raggruppate).
- S1 operazioni chiuse fra 30 e 600 in 12 mesi.
- S2 quota BTC+ETH del volume perp ≥ 50%.
- S3 sia long sia short: short ≥ 40% e long ≥ 15% delle operazioni chiuse.
- S4 quota maker (crossed = falso) del volume perp ≥ 60%.
- S5 aggiunte medie per operazione chiusa ≥ 2.
- S6 durata mediana delle operazioni chiuse fra 6 ore e 10 giorni.
- S7 leva effettiva oggi (esposizione su tutti i DEX / valore del conto intero) ≤ 5.

## Classifica
Fra chi supera tutti i filtri: rendimento annuo / calo massimo; a parità, storia più lunga. La somiglianza è un requisito
(S1–S7), non un punteggio. Si presentano i primi 5. Se chi passa tutto è meno di 5, si completano fino a 3 riserve con chi
manca un solo filtro di stile (S1–S7), segnato come tale, nello stesso ordine.

## Copie e sub-account di Wallet 3 (controllo, non classifica)
Per i finalisti e per chiunque arrivi alla fase C: quota delle esecuzioni di Wallet 3 (moneta, lato, stesso minuto UTC)
negli ultimi 365 giorni che hanno un'esecuzione corrispondente nel candidato. ≥ 30% = probabile copia o conto della stessa
persona: escluso dalla classifica e riportato a parte. Per i finalisti anche `userRole` (sub-account e master) e controparti
comuni nel registro dei movimenti (`userNonFundingLedgerUpdates`), escluse quelle di infrastruttura (indirizzi di sistema).

## Misure delle schede (descrittive)
Mesi positivi/negativi = variazione dell'indice fra fine mese e fine mese precedente (ultimo punto ≤ data). Quota dei 3
migliori = somma del risultato delle 3 migliori operazioni / somma del risultato di tutte le chiuse. Profit factor = somma
dei guadagni / somma delle perdite delle chiuse. Correlazione settimanale con Wallet 3 = Pearson dei rendimenti settimanali
dei due indici (griglia: domenica 00:00 UTC, valore all'ultimo punto ≤ griglia), sulle settimane comuni (minimo 12).
Perdenti aperte = posizioni oggi con non realizzato negativo.

## Avvertenza da riportare
Selezione dei sopravvissuti: la classifica contiene solo chi è ancora in piedi; chi ha perso con lo stesso metodo (scale
di ordini, aggiunte in perdita, perdenti tenuti aperti) non c'è. Una buona storia non è una prova di metodo.

## Aggiunta dopo la fase B sui primi 150 · 21/12/2026 (soglie invariate)
Dei 775 conti che superano la fase A, il budget di 150 ne ha lasciati fuori 625; sui 150 letti solo 6 superano la fase B
(142 cadono sul calo massimo B4: la scelta per risultato / conto pesca i conti più volatili). Per non far dipendere l'esito
dalla scorciatoia del budget, la fase B (una chiamata `portfolio` a testa) è estesa a tutti i 775, come A0-bis in
`../simili/cerca.py`. Nessuna soglia cambiata; il tetto di tempo per la fase C resta e chi non ci arriva è "fuori tempo".
