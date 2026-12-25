# Dwell con copertura (hedge): regole fissate prima dei risultati (25/12/2026)
Richiesta: «Fai backtest utilizzando i dwell level. Hedgando le posizioni». Dati BTC ed ETH al minuto (Binance spot, 2018-2026), livelli e ingressi di
`research/dwell_strategia2` (tocco con ordine limite: short sulla resistenza, long sul supporto). Costi per lato: 0,02% limite, 0,07% mercato; funding 0,03% al giorno sui long.

**Modi** (S = distanza a cui scatta la difesa, x = rendimento della posizione iniziale):
0. **stop**: a −S si chiude (confronto, nessuna copertura).
1. **blocco, si toglie al rientro**: a −S si apre l'opposto pari al 100%; si toglie quando il prezzo torna a −S/2; può riaprirsi, al massimo 3 volte, poi stop a −S.
2. **blocco, si incassa al livello dopo**: a −S opposto 100%; al livello Dwell dopo si incassa la copertura e la posizione resta, con stop 1% oltre; poi si esce appena il totale
   torna a +0,1%. Se prima del livello il prezzo torna all'ingresso, la copertura si toglie in perdita e la posizione prosegue verso l'obiettivo (una sola copertura; poi stop a −S).
3. **mezza copertura**: a −S opposto 50%, tolto quando il prezzo torna all'ingresso; tutto chiuso a −2S.
4. **rovescio doppio**: a −S opposto 200% (netto dall'altra parte); tutto chiuso quando il totale fa +obiettivo oppure quando il prezzo torna all'ingresso.
Obiettivo della posizione: 1%, 2% o livello dopo. S: 1%, 1,5%, 2,5%. Durata massima 10 giorni. Dentro il minuto si conta prima il movimento contrario.
**Ingressi**: livelli di oggi o ritorno su livelli in memoria; filtri: nessuno, corsa 3% in 24 ore, VWAP del mese contrario, entrambi; lato short, long, entrambi; più «doppio libro»
(long e short aperti insieme, ognuno con metà capitale). In tutto 5×3×3×2×4×4 = 1.440 combinazioni.
**Conto**: 10.000 $, perdita prevista 1% a operazione sulla perdita massima del modo (0: S; 1: 2S; 2: livello dopo + 1%; 3: 1,5S; 4: 2S), posizione ≤ capitale (a leva 10x = 10% di margine).
**Scelta 2018-22**: ≥100 operazioni, PF ≥1,10, ≥4 anni su 5 in utile, calo ≤25%; migliori 6 per annuo/calo, al massimo 2 per modo. **Prova unica 2023-26**: in utile, PF ≥1,15, calo ≤20%,
300 serie di livelli spostati a caso (Holm ≤0,05), ETH 2018-26 in utile. **Confronto dichiarato**: a parità di ingressi, S e obiettivo, quante volte ogni copertura batte lo stop.
**Coperto da spot**: chi tiene 1 BTC e apre short sulle resistenze con le stesse regole (solo modo 0), contro chi tiene e basta: rendimento e calo massimo a chiusura giornaliera.

## Aggiunta (25/12/2026, dopo i risultati su BTC ed ETH, prima di guardare altre monete)
Regola unica scelta dopo aver visto BTC ed ETH: tocco di un livello Dwell di oggi, short da sotto e long da sopra, solo dopo una corsa ≥3% in 24 ore verso il livello; stop 1,5%, obiettivo 2%,
nessuna copertura, durata massima 10 giorni. Prova su dati mai usati al minuto: BNB, SOL, XRP, LTC (tutta la storia disponibile), stessi costi. Regge se la media per operazione è positiva in
almeno 3 monete su 4 e se la media complessiva batte i livelli spostati a caso (p ≤ 0,05, 60 serie per moneta). Le opere su altcoin restano escluse: servono solo da verifica.
