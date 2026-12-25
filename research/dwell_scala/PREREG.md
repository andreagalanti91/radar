# Dwell a scala: short al livello, secondo short più in alto · PREREG · 25/12/2026
**Origine.** Operazione dell'utente del 25/12/2026: livelli 46.362 / 47.860 / 50.647 / 52.411, ordine short a 50.600 toccato alle 10:30 UTC, massimo 50.705, prezzo a 50.111 in meno di un'ora;
altri short previsti più in alto. Quell'operazione ha ispirato lo studio: non conta come prova.
**Che cosa è nuovo** rispetto alle 37 regole di permanenza già respinte (lezioni 140, 149, 150, 164): (1) **primo ritorno** su un livello non toccato da giorni; (2) **scala** di 2 o 3 ingressi
con prezzo medio; (3) prese di profitto brevi (1%, 2%, metà e pareggio). Attesa a priori: probabile rifiuto; la scala alza le vincite e ingrandisce le perdite.

**Dati**: Binance spot 15 minuti, 2018 → 23/12/2026. BTC decide; ETH, BNB, SOL, XRP, ADA, DOGE, LTC, LINK, BCH, TRX, AVAX solo come conferma.
**Livelli**: definizione di research/dwell_levels/dl_levels.py senza modifiche (10 giorni, tempo + volume), calcolati a mezzanotte UTC con soli dati passati.
Fonti: `oggi` = lista del giorno (un ingresso per livello ogni 24 ore); `ritorno3` / `ritorno7` = livelli in lista negli ultimi 60 giorni, uniti entro 0,6% (vince il più recente), non toccati da almeno 3 / 7 giorni.
**Ingresso**: ordine limite 0,1% prima del livello (50.600 per 50.647), quattro chiusure precedenti dalla parte di partenza; eseguito solo se il prezzo lo supera dello 0,05%.
**Gestione**: `uno` = un ingresso, stop 0,2% oltre il livello successivo (fra 1% e 5%; 3% se manca). `due` / `tre` = quote uguali sui livelli successivi distanti almeno 0,8% (+3% se mancano), stop 2% oltre l'ultimo.
**Obiettivo**: `livello` = livello precedente (fra 0,8% e 6%; 2% se manca), `1%` e `2%` dal prezzo medio, `metà` = metà a 1%, resto al livello con stop al prezzo medio. Uscita dopo 10 giorni.
**Lato**: short, long, entrambi. **Filtro**: nessuno, oppure solo nel verso della media a 200 giorni. In tutto 3×3×4×3×2 = 216 varianti.
**Conto**: 10.000 $, perdita massima 2% a scala piena, esposizione ≤ 1x; 0,07% per lato, 0,03% al giorno sui long. Stop prima dell'obiettivo; nessun obiettivo nella candela d'ingresso.
**Domanda A (il livello respinge?)**: al primo tocco, quante volte il prezzo torna indietro di x% prima di proseguire di x% (x = 0,5; 1; 2; 3), contro 200 serie di livelli spostati di 1–4% (stesso spostamento per settimana).
**Domanda B (si guadagna?)**: scelta su 2018–2022 fra le varianti con ≥60 operazioni, utile e calo ≤25%: le 5 con miglior rendimento annuo / calo, al massimo 2 per obiettivo; prova unica su 2023–2026.
Passa chi è in utile, utili/perdite ≥1,2, calo ≤20%, batte i livelli spostati (p Holm ≤0,05) ed è in utile su almeno 7 delle altre 11 monete. Si riportano comunque tutte quelle in utile, dicendo se scelte prima o dopo.
