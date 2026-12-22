# Modello che impara a quali strategie dare fiducia · regole fissate prima dei risultati (22/12/2026)

Richiesta dell'utente: «Studia modello di apprendimento delle strategie di trading». I modelli che prevedono il prezzo sono già falliti (lezioni 45, 60, 112, 113): qui il modello
non prevede BTC, **impara dai risultati delle strategie** e ogni domenica (chiusura UTC) assegna il capitale della settimana dopo. Fonti: aggregazione di esperti (Remlinger e altri, arXiv
2111.15365), strategie in parti uguali come confronto difficile da battere, rischio di adattamento negli agenti addestrati (Gort e altri, arXiv 2209.05559).

## Strategie da cui imparare
- **G1 · classiche:** 11 regole standard di `research/alt50/a50.py` (A3–A13) su BTC ed ETH = 22 strategie, mai ritoccate da noi. Dal 2020; giudizio 04/01/2021 → 30/11/2026.
- **G2 · archivio:** le nostre curve già pubblicate nei file, comprese quelle bocciate: W3.2 BTC, W3.2 ETH, solo opzioni, rotazioni A1–A3, opzioni vendute B1–B4, sblocchi C1–C4, le 11 di alt50 a
portafoglio, libro di Due motori, swing. Dal 2021; giudizio 03/01/2022 → 30/11/2026. Ha il senno di poi: W3.2 e altre sono state scelte sapendo com'è andata.

## Modelli (4 × 2 gruppi = 8, Holm m = 8). z = rendimento settimanale / volatilità delle 52 settimane precedenti
- L1 **Fiducia progressiva**: peso × exp(η z) ogni settimana, η = √(8 ln N / 104) / 6, 2% ridistribuito a tutte.
- L2 **Le migliori tre**: Sharpe delle ultime 52 settimane, prime 3 se positive, un terzo ciascuna, il resto fermo.
- L3 **Fiducia prudente**: media storica di z su tutto il passato, tirata verso zero come se ci fossero 52 settimane nulle in più; peso ∝ parte positiva / volatilità, massimo 40%.
- L4 **Modello con contesto**: regressione ridge unica per tutte (penalità 100) su z medio a 4, 13 e 52 settimane, gli stessi per il segno di BTC a 13 settimane e per la volatilità alta/bassa di BTC;
bersaglio z della settimana dopo; riaddestrata ogni 4 settimane su tutto il passato; peso ∝ previsione positiva / volatilità, massimo 40%.
Costi: quelli delle strategie più 0,15% del capitale spostato. Minimo 52 settimane di storia prima di decidere.

## Criteri (tutti = valido; uno mancato = ipotesi; altrimenti no)
1. Sharpe e CAGR/calo sopra le parti uguali dello stesso gruppo. 2. CAGR sopra W3.2 50/50 nello stesso periodo, calo entro −30%. 3. Sharpe sopra le parti uguali in entrambe le metà.
4. Caso: 1.000 volte gli stessi pesi assegnati a strategie scambiate a sorte; p sullo Sharpe con Holm < 0,05. 5. Almeno metà dei vicini passa il criterio 1 (L1 η ×0,5 e ×2; L2 26 e 78 settimane;
L3 26 e 104 settimane nulle; L4 penalità 30 e 300). 6. Passa il criterio 1 anche togliendo dal gruppo la strategia che ha guadagnato di più.
**Quanto serve per imparare** (descrittivo): dati finti con una strategia buona (Sharpe 1,3) fra 21 senza vantaggio; in quanti casi ogni modello le dà il peso più alto dopo 1, 2, 3, 5 e 10 anni.
