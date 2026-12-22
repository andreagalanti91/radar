# Balzi improvvisi (BTC, ZEC e altre 10) · regole fissate prima dei risultati (22/12/2026, 22:45 UTC)
Richiesta: studiare il balzo di BTC del 22/12/2026 (45.500 → 49.300 in due ore), capirne il motivo, ricavarne una strategia, e seguire volumi, perp e order book per vedere movimenti così. Anche ZEC.

**Già visto prima di scrivere:** solo il giorno 22/12 (cronaca al minuto) e gli studi vecchi: cavalcare gli squeeze su BTC/ETH respinto (lez. 144: sviluppo +15%, prova +1%), delta volume al minuto respinto, liquidazioni e book senza vantaggio (72, 81, 92, 93, 105, 108). Attesa a priori: la maggior parte delle regole non passerà.

## Dati
12 perp Binance: BTC ETH SOL ZEC XRP DOGE BNB LINK LTC ADA AVAX DASH. Perp e spot al minuto (2020 → 21/12/2026), open interest ogni 5 minuti (dove c'è, da fine 2021), funding, profondità del book ±1–5% (dal 2023: BTC, ETH, SOL, ZEC). Le monete sono scelte oggi: per le regole sulle alt c'è un vantaggio di selezione, dichiarato.
**Sviluppo** 01/01/2021 → 30/06/2024 · **Prova** 01/07/2024 → 21/12/2026. Il 22/12/2026 è fuori da entrambi.

## Evento «accensione» (griglia di 5 minuti, solo dati già chiusi)
σ = deviazione standard dei rendimenti a 5 minuti dei 7 giorni fino a 15 minuti prima. z = ln(P(t)/P(t−15m)) / (σ√3). Accensione su: z ≥ 6, volume perp dei 15 minuti ≥ 5 volte la mediana dei 7 giorni, quota di acquisti a mercato ≥ 55%. Accensione giù: speculare. Conta la prima per moneta e verso in 24 ore.

## A · Descrizione
Rendimento dopo 15m, 1h, 4h, 24h, 72h contro momenti a caso della stessa moneta. Nessuna decisione.

## B · Regole (famiglia di 7, Holm)
Ingresso alla chiusura del minuto dopo il segnale (ritardo 1 minuto, cioè t+1m; controllo a 5 minuti). Stop dentro 0,5–10%, obiettivo ≤15%. Toccati entrambi nello stesso minuto = stop. Uscita a tempo 24 ore salvo dove scritto.
- **B1 cavalca:** long all'accensione su; stop = ampiezza della spinta dei 15 minuti; obiettivo 3 volte lo stop.
- **B2 cavalca con spot in testa:** B1 se la quota di acquisti a mercato dello spot è ≥ quella del perp.
- **B3 cavalca con ricoperture:** B1 se l'open interest scende nei 15 minuti (chi era short chiude).
- **B4 ritracciamento:** ordine a metà della spinta, valido 4 ore; stop all'inizio della spinta, meno un quarto della spinta; obiettivo 3 volte lo stop.
- **B5 contagio:** si accende un'altra moneta e BTC non si è ancora mosso (|z| < 2): long BTC, stop 1,5%, obiettivo 4,5%, 8 ore. Una volta ogni 24 ore. È lo schema del 22/12 (ZEC 35 minuti prima).
- **B6 larghezza:** almeno 3 monete accese in 30 minuti: long BTC, stop 2%, obiettivo 6%, 24 ore.
- **B7 contro:** short dopo l'accensione su, stesse misure di B1 (controllo dell'idea opposta).
Le accensioni giù con short (specchio di B1) si riportano fuori famiglia.

Costi per lato (commissione + scivolamento): 0,08% BTC, ETH, SOL, BNB, XRP; 0,12% le altre; prova col doppio. Funding vero. Rischio 1% del conto a operazione, freno morbido (max(0,25; 1 − calo/10%)), massimo 3 posizioni insieme, 10.000 $.

**Passa** se: media netta > 0 in sviluppo e in prova; PF ≥ 1,2 in prova; Holm < 0,05 (ricampionamento per settimane, su tutto il periodo); media > 0 coi costi doppi e col ritardo di 5 minuti; ≥ 50 operazioni in prova; almeno 6 vicini su 8 positivi (z 5, 7; volume 3, 8; quota 52, 58%; uscita 12, 48 ore); calo ≤ 10%. «Sulla carta» se mancano al massimo due criteri e la prova è positiva.

## C · Si può prevedere prima? (volumi, perp, book)
Ogni 15 minuti, a mercato non ancora mosso (|z| < 2): prevedere un'accensione su (z ≥ 6) nei 60 minuti dopo. Ingressi: volume, acquisti a mercato perp e spot, differenza perp-spot, variazione dell'open interest a 1 e 24 ore, funding, volatilità compressa, distanza dal minimo e massimo di 24 ore, ora del giorno; dal 2023 squilibrio e profondità del book. Logistica e alberi, addestrati su tutto il passato, provati anno per anno. Misure: AUC e quante volte più del caso nell'1% più alto. **Utile** se nell'1% più alto la frequenza è ≥ 5 volte la media in ogni anno di prova **e** comprare lì rende dopo i costi.
Il book aggiunge qualcosa se alza l'AUC di almeno 0,02 in prova.

## D · Monitor
Qualunque sia l'esito: definire l'allarme che avrebbe visto il 22/12 e misurarne ritardo, quanti al mese e quanti falsi. Il monitor informa; opera solo una regola che passa B.
