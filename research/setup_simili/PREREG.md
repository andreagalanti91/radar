# Setup predittivi dal passato (momenti simili) · PREREG · 25/12/2026
**Richiesta dell'utente**: «Crea setup di trading predittivi confrontando anche il passato. Apprendi per il futuro». Mai provato così: le lezioni 112-113 e 148 prevedono la direzione con modelli lineari; qui si cercano i momenti passati più simili e si
guarda se un setup completo (ingresso, stop, obiettivo) avrebbe guadagnato. Attesa a priori: 10% che una regola passi.

**Dati**: Binance spot 1 minuto BTC ed ETH, 2018 → 23/12/2026. Un istante ogni 4 ore (00, 04, … UTC); l'archivio dei simili unisce le due monete.
**Fotografia del momento** (12 numeri noti alla chiusura del minuto prima): rendimento a 1 ora, 4 ore, 1, 3, 7 e 30 giorni diviso per la volatilità a 30 giorni sull'orizzonte; volatilità di 1 giorno su 30 giorni; volatilità a 30 giorni (log); posizione nel
range a 7 e a 30 giorni; distanza dalla media a 200 giorni e dal VWAP del mese (in volatilità giornaliere). Normalizzati con media e scarto degli anni precedenti, tagliati a ±3.
**Simili**: i 100 momenti più vicini (distanza euclidea), ad almeno 24 ore l'uno dall'altro nella stessa moneta, solo se l'esito era già chiuso prima dell'istante di decisione. L'archivio cresce col tempo: è così che impara.
**Setup** (3, long e short): breve stop 1,5% obiettivo 3% limite 3 giorni; medio 3% / 6% / 10 giorni; ampio 6% / 12% / 30 giorni. Ingresso a mercato al minuto dell'istante.
**Decisione**: lato con la media netta più alta fra i simili; si entra se media / errore standard ≥ soglia. **Soglie** (2): 1,5 e 2,5. In tutto 6 regole.
**Costi**: 0,07% mercato e stop, 0,02% obiettivo, 0,03% al giorno sui long. Stop prima dell'obiettivo nello stesso minuto.
**Prova**: decisioni 2021-2026, tutte fuori campione. Conto unico, rischio 1% per operazione, una posizione per moneta.
**Passa** chi: utile; utili/perdite ≥1,15; calo ≤10%; utile su BTC e su ETH; ≥4 anni su 6; ≤50 operazioni l'anno; p ≤0,05 dopo Holm su 6 contro 300 archivi in cui gli esiti sono spostati nel tempo di un tratto a caso (≥60 giorni).
**Taratura**: probabilità di obiettivo detta dai simili contro quella avvenuta, a cinque fasce.
**Fotografia di adesso**: descrittiva, sulla posizione dell'utente (short da 50.600): fra i 100 simili quante volte il prezzo raggiunge prima un livello sotto o uno sopra, contro la media di tutti i momenti.
**Aggiunta, dopo la prova su BTC ed ETH e prima di quella sulle altre monete**: regola congelata «ampio, soglia 2,5». Archivio dei simili: solo BTC ed ETH. Decisioni 2021-26 su BNB, SOL, XRP e LTC (dal 201° giorno di dati di ciascuna).
Conferma se la media per operazione è positiva su almeno 3 monete su 4, l'insieme è positivo e batte 300 archivi con esiti spostati (p ≤0,05). Si riporta anche «medio, soglia 2,5», senza valore di conferma.
