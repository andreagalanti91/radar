# Migliorare Infraday: idee e prove (scritto il 25/12/2026, prima dei risultati)
Base: la regola online (`../dwell_infraday/REGOLA.md`): livelli di oggi, corsa ≥3% in 24 ore, limite al livello, stop 1,5%, obiettivo livello dopo, 10 giorni. La versione online non cambia durante lo studio.
Punti deboli noti: guadagna su BTC ma perde su ETH; poche operazioni negli ultimi anni; niente ordini quando sopra o sotto non ci sono livelli recenti; soglie fisse mentre la volatilità cambia.

**Tredici modifiche, una alla volta**
1. memoria: anche i livelli degli ultimi 60 giorni; 2. corsa relativa: ≥1 volta la volatilità giornaliera di 30 giorni (minimo 1,5%) al posto del 3%; 3. stop relativo: metà della volatilità giornaliera, fra 0,8% e 3%;
4. stop in pari dopo +1,5%; 5. metà chiusa a +1% e stop in pari sul resto (il modo dell'utente); 6. conferma: si aspetta una chiusura a 15 minuti che rifiuta il livello, ingresso a mercato; 7. uscita dopo 24 ore;
8. solo se l'obiettivo è ≥1,5%; 9. volume dell'ultima ora ≥2 volte l'ora media di 7 giorni; 10. prezzo dal lato teso del VWAP del mese (short sopra, long sotto); 11. solo nel verso della media a 200 giorni; 12. corsa ≥4%; 13. dopo uno stop, pausa di 24 ore.

**Dati**: candele da 1 minuto Binance spot, BTC ETH BNB SOL XRP LTC. Costi e motore come lo studio. Rischio 0,5% a operazione.
**Scelta (2018-22)**: per ogni modifica media per operazione delle sei monete insieme, con t raggruppato per settimana. Finaliste: le tre con t più alto, media sopra zero e sopra la base, più le loro combinazioni a due e a tre (al massimo 7).
**Verifica (2023-26)**, promossa se tutte vere: media delle sei monete sopra zero e sopra la base; p contro livelli spostati a caso (stessa regola, 200 serie) < 0,05 con Holm sulle finaliste; almeno 4 monete su 6 in utile; BTC in utile con calo ≤10%.
Dichiarato: il periodo 2023-26 di BTC era già stato visto per la base; le modifiche 5, 6 e 10 erano comparse in studi precedenti. Una promossa va sulla carta accanto alla base, non al suo posto, e solo dopo il sì dell'utente.

**Nota (25/12, dopo la scelta e prima della verifica)**: nella combinazione «corsa relativa + corsa ≥4%» il codice ignorava il 4%; ora valgono entrambe le soglie. Le singole modifiche e le finaliste non cambiano.
