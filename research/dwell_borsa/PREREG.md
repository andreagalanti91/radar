# Stessi setup, borsa diversa: Binance spot (dove si calcolano) contro Bitget perpetual (dove si opera)
30/12/2026, scritto prima dei risultati. Spunto: un post sulle ombre diverse fra borse nel crollo del 4-5/12/2026 e sui modelli A-book/B-book.
Dati: Binance spot 1 minuto (dwell_strategia2), Bitget BTCUSDT perpetual 1 minuto «ultimo prezzo» e «mark» (API pubblica, dal 11/07/2019), candele orarie di OKX perpetual, Coinbase e Binance perpetual.
Operazioni: i tocchi «forti» di Infraday, ordine unico, stop 1,5% oltre il livello, obiettivo 0,1% prima del livello dopo (gradi_nuovi), una posizione alla volta, 60.000 $, rischio 0,5%, stessi costi.
1. **Ombre**: scarto fra minimi e massimi orari Bitget e Binance spot, in tutte le ore e in quelle con escursione di almeno 3%.
2. **Stesso ordine su Bitget** (prezzi identici a quelli dell'avviso, in attesa dal minuto dell'avviso, 0,8% prima e al massimo 12 ore, fino a 12 ore dopo): ordini non presi, stop scattati solo su una borsa, conto finale. PRINCIPALE.
   Contati a parte gli ingressi presi solo su Bitget (Binance arriva a meno dello 0,3% ma non tocca), perché l'elenco delle operazioni nasce dai tocchi su Binance.
3. **Stop sul mark invece che sull'ultimo prezzo** (uscita al prezzo ultimo di chiusura di quel minuto, prudente): consigliato solo se il conto è migliore sia nel 2019-22 sia nel 2023-26.
4. **Prezzi corretti con lo scarto fra le due borse** al minuto dell'avviso (livello x Bitget / Binance): nell'avviso solo se il conto è migliore in entrambi i periodi.
5. **Bitget fa ombre che gli altri non fanno?** Nelle 60 ore con più escursione dal 2020 (una al giorno): ombra Bitget contro la mediana di OKX, Coinbase e Binance perpetual, segno e scarto mediano; test dei segni, soglia 0,05.
Nessuna modifica a livelli, avvisi, W3.2. Quattro varianti in tutto: nessuna ricerca di parametri.
