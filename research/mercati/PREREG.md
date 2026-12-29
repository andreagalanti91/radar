# Mercati: le misure dello screener dicono dove andrà un prezzo? · PREREGISTRAZIONE (29/12/2026)
Scritta prima di vedere qualunque esito. Richiesta dell'utente: uno screener come quello di Popeye, migliorato, con le nostre regole e che impara da solo. Regole nostre (`radar/mercati.py`): i parametri riservati agli
abbonati non sono stati usati. Dopo questo commit le regole non si ritoccano per migliorare l'esito.

## Dati
- Binance spot, candele orarie e giornaliere, 01/2022 → 29/12/2026. Ogni lunedì le 45 crypto con più scambi nei 30 giorni prima, almeno 200 giorni di storia, senza monete stabili, token a leva e azioni:
  343 monete in tutto, comprese quelle poi tolte dalla quotazione. Limite: contano solo le coppie che la fonte conserva ancora.
- Ogni mezzanotte UTC si fotografano le misure e si salvano le frequenze note in quel momento. Il 2022 serve solo a imparare; i voti contano dal 2023.

## Ipotesi (10)
Cinque misure (tendenza di fondo, fase, posizione nel range, ritracciamento, forza contro BTC a 7 giorni) per due orizzonti (1 e 7 giorni). Per ognuna: la frequenza di salita della classe, tirata verso la media con 1.000 casi e
con peso dimezzato ogni anno, prevede meglio della sola frequenza media?
- Misura: errore di Brier della media meno errore della misura, medio al giorno su tutte le monete (così 45 monete che si muovono insieme non contano 45 volte).
- Valore p a una coda: 10.000 ricampionamenti a blocchi di 28 giorni; Holm su 10.
- **Aiuta**: Holm < 0,05 e guadagno positivo nel 2023–24 e nel 2025–26. **Ipotesi**: positivo nei due periodi. **Non aiuta**: il resto.
- Attesa dichiarata: quasi tutte «non aiuta». Lezioni 115 e 148: la direzione non era prevedibile, l'ampiezza sì.

## Fascia probabile
Fascia dell'80% a 7 e 30 giorni: quantili 10 e 90 dei movimenti passati di tutte le crypto in volte la volatilità, per la volatilità di oggi. **Regge** se dal 2023 contiene il prezzo fra il 75% e l'85% delle volte.

## Dal vivo
Stesso codice. Una misura si mostra come utile solo se negli ultimi 365 giorni il guadagno è positivo nel 99% dei ricampionamenti; se no la pagina scrive che non aiuta. Nessun segnale, nessun avviso, W3.2 e Infraday non cambiano.

## Impronte SHA-256
    98ac76ea919e2896a72648cf35d6e852076b54be676e941a563bb1e55f774f53  radar/mercati.py (parte pura)
    5f9f7021a7bd04ecc7dc9fc074f8b6dd67d1643e7c299fc5ff27e2ceb4dff422  research/mercati/prova.py
