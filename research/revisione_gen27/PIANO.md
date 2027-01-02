# PIANO · Revisione di W3.2, punti critici per il capitale reale · 02/01/2027
Scritto e committato prima di calcolare. Richiesta dell'utente: «Ri analizza e scova punti critici» e, sul capitale: «60k capitale iniziale
2027. Perdita capiamo insieme, conviene SL quando conviene». Solo diagnosi: **nessuna variante di questo studio viene adottata**;
`radar/weekly.py` non si tocca. Capitale 60.000 $ = 30.000 $ su BTC + 30.000 $ su ETH, conti separati. Dati fino all'ultimo giorno chiuso.
L'esame statistico sta a parte (`research/esame_w32`, dati al 24/11/2026).

## A. Aggiornamento
`research/revisione_dic22/revisione.py` rifatto con i dati di oggi (uscita qui, non si sovrascrive quella del 22/12): che cosa è cambiato.

## B. Domande (tutte descrittive: poche operazioni, nessun test che decide)
- **B1 Guadagno restituito.** Per ogni operazione chiusa (BTC dal 2018, ETH dal 2021) e per le due aperte: massimo guadagno raggiunto sulle
  chiusure, guadagno finale, parte restituita, per lato e motivo d'uscita. Per le aperte: risultato se scatta lo stop di oggi.
- **B2 Quando conviene lo stop.** (a) Per ogni operazione: massima perdita aperta toccata (minimi/massimi del giorno) e come è finita. Quante
  delle operazioni scese a −3, −5, −8, −10, −15, −20, −25% della quota sono poi finite in guadagno, e quanto avrebbe cambiato uscire lì.
  (b) Stessa W3.2 senza stop iniziale; senza trailing; senza nessuno dei due; con stop fissi a −5, −8, −10, −15, −20% della quota. Ogni riga con
  finale, calo massimo, perdita peggiore per operazione, per BTC18, BTC21, ETH21. Si riporta TUTTA la griglia; già noto: gli stop fissi più
  stretti sono stati respinti in passato. Uscire per stop e rientrare solo con un segnale nuovo, come W3.2.
- **B3 Quanta perdita scegliere.** Rischio allo stop iniziale 5, 7,5, 10, 15, 20, 25% della quota (R_LONG = R_SHORT): finale, CAGR, calo massimo,
  CAGR/calo, calo su 60.000 $ in dollari per BTC+ETH, perdita in dollari se scattano insieme i due stop iniziali, serie peggiore di
  operazioni perse. Due letture: storia piena e storia senza uscita per distribuzione (che non scatta da marzo 2024).
- **B4 Esecuzione a mano.** Ingresso e uscita programmati in ritardo di 6, 12, 24, 48 ore, 7 giorni; stop gestito dall'ordine in exchange contro avviso
  letto 1, 8, 24 ore dopo. Costi e scivolamento raddoppiati e quadruplicati. Funding vero pagato dagli short e dai long su perp.
- **B5 Dipendenza dai dati.** Flusso perp mancante per 3/7/30 giorni, una sola borsa al posto dell'insieme, funding mancante, prezzo di un'altra fonte:
  quante decisioni settimanali cambiano. Leggere nel codice che cosa succede davvero (silenzio, avviso, segnale falso).
- **B6 Quanto manca al bordo.** A ogni segnale d'ingresso: distanza di ogni condizione dalla sua soglia. Quante operazioni, e quanto guadagno, dipendono da una
  condizione superata per poco (entro il 10% della sua deviazione tipica).
- **B7 BTC ed ETH insieme.** Giorni con lo stesso verso, perdita congiunta allo stop, quanto ETH aggiunge o toglie a rendimento e calo del conto unico.
- **B8 Partenza nel 2027.** Per ogni possibile giorno d'avvio dal 2021: risultato a 6 e 12 mesi con 60.000 $ entrando solo su segnali nuovi; quota di avvii in
  perdita, peggiore, attesa mediana prima del primo ingresso. Finestre sovrapposte: dichiarare quante sono indipendenti.
- **B9 Libera.** Lettura critica di `radar/weekly.py`, avvisi, conferme e diario: difetti riproducibili che con soldi veri farebbero perdere denaro.

## C. Regole
Motore = `radar.weekly.simulate` con i parametri cambiati in memoria, mai nel file; prima la riproduzione esatta di W3.2. Errori e limiti dichiarati. Un
risultato migliore di W3.2 in questa griglia NON è una proposta: con così poche operazioni sarebbe scelta sul passato.
