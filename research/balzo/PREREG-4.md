# Ciclo 13 (23/12/2026, 07:30 UTC) · confluenze anomale e scanner delle prime 50
Domanda dell'utente: «Non riusciamo ad avere alert quando abbiamo confluenze anomale? Scanner per top 50 crypto».

**Monete.** Prime 50 per capitalizzazione (CoinGecko, 23/12/2026) con perp su OKX, senza stablecoin, metalli e azioni; si usano quelle con perp Binance e almeno 6 mesi prima e 6 dopo il 1° luglio 2024. *Vecchie* = le 12 già studiate (servono a tarare). *Nuove* = tutte le altre, più le 10 di ciclo 4 fuori dalle prime 50: posizioni aperte e spot non sono mai stati guardati. Dati dal 12/2022. Sviluppo fino al 30/06/2024, **prova dopo**. Limite: l'elenco è quello di oggi.

**Nove anomalie**, minuto per minuto, nel verso d (tutte leggibili dal vivo su OKX e spot Binance):
1. prezzo: z a 5 minuti; 2. volume perp a 5 minuti contro la mediana di 7 giorni; 3. volume perp a 60 minuti contro la mediana; 4. volume spot a 5 minuti contro la mediana; 5. flusso spot nel verso: (2q−1)·√volume spot; 6. posizioni aperte: |variazione a 15 minuti| / deviazione a 7 giorni, qualunque segno; 7. rottura del massimo (minimo) delle 24 ore precedenti; 8. compagnia: almeno 3 altre monete con un avviso giallo nello stesso verso negli ultimi 30 minuti; 9. affollamento: funding contrario al verso, nel 5% più estremo (long troppo pagati se si scende, short troppo pagati se si sale).
Soglie di 1–6: il valore superato nello 0,5% dei minuti dello sviluppo delle 12 vecchie, **uguale per tutte le monete**. N = quante sono accese.

**13a · le confluenze rendono l'avviso più affidabile?** Due allarmi tarati sullo sviluppo delle vecchie alla stessa frequenza (2, 1 e 0,5 al mese per moneta e verso; un episodio ogni 4 ore): **P** = punteggio attuale (movimento × √volume); **N** = numero di confluenze, a parità di N decide il punteggio, con movimento almeno 1,5 e volume almeno 2 come oggi. Misura sulle nuove, in prova: avvisi dentro un vero balzo, balzi visti in tempo, prosegue/torna, rendimento a 4 ore nel verso.
**Le confluenze fanno scattare lo scanner** se a 0,5 al mese gli avvisi dentro un vero balzo sono almeno 10 punti in più di P, con intervallo al 95% (ricampionando le settimane) sopra zero e balzi visti non inferiori. Altrimenti lo fa scattare P e le confluenze si contano nel messaggio, con la quota storica solo se cresce con N anche in prova.

**13b · preavviso a prezzo fermo.** Movimento a 15 e 60 minuti sotto 1 (in valore assoluto) e almeno k anomalie fra 2, 3, 4, 5 (in un verso qualsiasi), 6, 9; k = 2, 3, 4. Balzo (1,5 σ, qualunque verso) entro 4 ore, contro minuti della stessa moneta con pari volatilità dell'ultima ora e delle 24 ore. **Si manda** solo se in prova sulle nuove vale almeno 2 volte il confronto, con almeno 50 casi e intervallo sopra 1,5.

**Frequenza.** Gli avvisi nello stesso verso entro 30 minuti fanno un solo messaggio con l'elenco delle monete. Obiettivo: non più di 2 messaggi al giorno in media per tutte e 50. Nessuna strategia: è un avviso, non un ingresso.

**Deviazione dichiarata prima dei risultati (23/12):** LIT esclusa: su Binance il simbolo LITUSDT è appartenuto a Litentry fino al 2025, oggi è un'altra moneta.
