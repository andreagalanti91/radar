# Strategia Dwell al minuto, con parziali e leva 10x · PREREG · 25/12/2026
**Richiesta dell'utente**: «Crea strategia con Dwell». Modo reale: short a 50.600, uscita parziale a 50.100 (+1%), resto aperto; leva 10x, size piccole. Quella operazione è l'origine, non una prova.
**Perché rifare** dopo la lezione 174 (0/216): candele da 15 minuti troppo grezze per un obiettivo a 1%; nessun contesto oltre alla media a 200 giorni; mai provati insieme parziale + stop in pari + resto che corre
e il filtro del VWAP mensile, l'unico che ha aiutato nella lezione 173. Attesa a priori: 15% che una regola passi.

**Dati**: Binance spot 1 minuto, BTC 2018 → 23/12/2026 (decide), ETH (conferma). Livelli: definizione invariata; `oggi` (10 giorni, un ingresso per livello ogni 24 ore) e `ritorno` (memoria 60 giorni, non toccati da 3).
**Ingressi**: `tocco` = limite 0,1% prima del livello, eseguito se superato dello 0,02%, ultimi 60 minuti dalla parte di partenza; `rifiuto` = dopo il tocco, entro 4 ore, prima chiusura a 15 minuti tornata
0,1% indietro (annullato se il prezzo supera il livello dell'1%); `cambio` = livello rotto da una chiusura oraria oltre 0,3% entro 24 ore, ingresso limite al primo ritorno entro 48 ore, nel verso della rottura.
**Contesto** (solo dati noti): 1 VWAP mensile a favore; 2 VWAP mensile contrario; 3 media 200 giorni a favore; 4 short nel quarto alto o sopra il range della settimana scorsa (long l'inverso); 5 corsa di almeno 3% in 24
ore verso il livello; 6 livello entro 0,5% da massimo, metà o minimo della settimana scorsa. Nessuno, uno o due insieme (non 1+2): 21 casi.
**Stop**: 0,5; 1; 1,5; 2,5% oppure 0,2% oltre il livello successivo (0,8–5%; 2,5% se manca). **Uscite**: tutto a 1%, 2%, 3%; tutto al livello successivo (0,8–6%; 2%); metà a 1% poi stop in pari e resto al livello;
metà a 1%, pari, resto con stop mobile 1,5%; un terzo a 1%, pari, un terzo a 2%, resto con stop mobile 2%. Limite 5 giorni. **Lato**: short, long, entrambi. In tutto 3×2×21×5×7×3 = 13.230.
**Costi** da perpetual: 0,02% ordini limite, 0,07% mercato e stop, 0,03% al giorno sui long. Stop prima dell'obiettivo nello stesso minuto; una posizione per volta.
**Conto**: 10.000 $, rischio 1% per operazione (posizione = 1% / (stop + costi), al massimo il capitale: margine 10% a leva 10x). Stop sempre dentro la liquidazione (circa 9,5% a 10x).
**Scelta sul 2018–2022**: ≥100 operazioni, utili/perdite ≥1,10, almeno 4 anni su 5 in utile, calo ≤25%; le 6 con miglior rendimento/calo, al massimo 2 per ingresso.
**Prova unica 2023–2026**: passa chi è in utile, utili/perdite ≥1,15, calo ≤20%, batte 300 serie di livelli spostati di 1–4% (p Holm ≤0,05) ed è in utile su ETH 2018–2026.
La stessa ricerca si ripete su 10 serie di livelli spostati, per sapere che cosa esce per caso. Si riportano anche le regole in utile non promosse.
