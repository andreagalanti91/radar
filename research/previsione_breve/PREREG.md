# PREREG · Previsione di breve termine per la vista Breve (research/previsione_breve)

Data: 12/12/2026. Stato: **FASE 1** (lezione 132). Ci sono preregistrazione, codice e test. Sui dati reali ho fatto solo la
costruzione delle candele orarie e i conteggi del par. 3, senza nessun esito. Questo file va committato insieme al codice
**prima** di qualunque esecuzione su dati reali. Ogni deviazione si scrive in fondo e si committa prima di rilanciare.

Richiesta dell'utente (stato/STATO-previsione-breve.md): «Su breve dobbiamo migliorare la previsione… da registrare se la
previsione funziona ed è giusta». Servono due prodotti distinti, preregistrati separatamente: **A) direzione a 1 h e 4 h**,
**B) cono di prezzo a 1 h, 4 h e 24 h**.

**Attesa a priori: nessun vantaggio direzionale netto.**
- Il bias dell'ALC indovina il 47,5–49,2%, mentre il momentum ingenuo a 12 candele da 5 minuti indovina il 46% in sviluppo e il
  48,3% in prova (lezione 147). Il contrarian a 1 h può quindi superare il 50% in sviluppo, ma in prova è atteso vicino al 51–52%.
- Le lezioni 78, 82 e 144–146 dicono che nessun segnale intraday regge ai costi. Il conto descrittivo è atteso negativo.
- Il cono è atteso calibrato a 4 h e 24 h, come il cono a 30 giorni della lezione 115. A 1 h le code grasse possono dare
  problemi.

## 1. Oggetto

- Asset: BTCUSDT ed ETHUSDT perp Binance. Si usano gli stessi parametri e le stesse regole per i due asset, con un risultato
  separato per asset.
- Decisioni alla chiusura di **ogni ora UTC**, usando solo candele chiuse. L'orizzonte è H ore, l'esito è la chiusura dell'ora
  i + H.
- Il modello si stima **solo sul passato**, con un walk-forward ristimato ogni 7 giorni a partire dal 01/01/2021 00:00 UTC. Il
  modello stimato all'istante T serve le decisioni con tdec in [T, T + 7 giorni). Una riga entra nell'addestramento solo quando
  il suo esito è noto (tdec + H ore ≤ T). Il riscaldamento parte dal 2020: σ chiede 30 giorni, quindi le prime righe
  addestrabili sono di fine gennaio 2020.

## 2. Definizioni

### 2.1 Ingressi (7, fissati ora; `pb_core.features`)

Valori alla chiusura dell'ora i, con C = chiusura, H/L = massimo/minimo e griglia oraria completa.

| Nome | Definizione |
| --- | --- |
| σ1h (scala) | Deviazione standard (ddof 1) dei rendimenti log orari delle ore che iniziano nei 30 giorni UTC prima del giorno UTC d'inizio dell'ora i. Servono almeno 600 rendimenti. È la stessa definizione di `radar/breve.spinta` e della lezione 144. |
| r1z | ln(C_i / C_i−1) / σ1h |
| r4z | ln(C_i / C_i−4) / (σ1h·2) |
| r24z | ln(C_i / C_i−24) / (σ1h·√24) |
| pos24 | (C_i − min L) / (max H − min L) sulle ultime 24 ore, compresa la i; vale 0,5 se il range è nullo |
| dtk4 | Delta taker delle ultime 4 ore: (2·Σ taker_buy_quote − Σ quote_volume) / Σ quote_volume, perp Binance |
| doi4 | ln(OI_i / OI_i−4), con OI perp Binance in moneta alla fine dell'ora (l'OI dell'ultima candela 5m dell'ora) |
| fund | Ultimo funding Binance pagato con istante di pagamento ≤ fine dell'ora, in punti base |

- r1z, r4z, r24z, pos24 e σ1h sono **obbligatori**: se ne manca uno, in quell'ora non c'è decisione.
- dtk4, doi4 e fund, se mancano, valgono 0 dopo la standardizzazione, cioè la media.
- Standardizzazione: media e deviazione standard delle righe di addestramento (ignorando i mancanti), poi taglio a ±5.
- Regime di volatilità ρ = √(media dei rendimenti log orari al quadrato delle ultime 24 ore) / σ1h. Si usa solo nel cono.

### 2.2 Prodotto A: direzione a H = 1 e 4 ore (4 regole + 2 basi)

Esito: y = 1 se C_i+H > C_i, 0 se è minore; gli esiti pari sono esclusi.

| Codice | Regola |
| --- | --- |
| **M1** | Regressione logistica sui 7 ingressi standardizzati, L2 α = 10⁻³ sui coefficienti (intercetta libera), Newton. Finestra **espandente**. «Su» se p ≥ 0,5. |
| **M2** | M1 con finestra **mobile di 365 giorni**. |
| **M3** | M1, ma solo nelle ore in cui \|p − 0,5\| ≥ τ. τ è il 70° percentile di \|p − 0,5\| sulle righe di addestramento, stimato con il modello: circa il 30% delle ore. |
| **C** | Contrarian ingenuo: direzione opposta al segno di C_i − C_i−H. |
| MOM (base) | Momentum ingenuo: il segno di C_i − C_i−H. È l'opposto di C e non è un'ipotesi. |
| Caso (base) | 50%. Bias ALC (base, non ricalcolato): 47,5–49,2% a 1 h e 3 h (research/alc/RISULTATI.md). Per i 4 h non esiste una misura dell'ALC. |

- Le basi si valutano sulle stesse ore in cui M1 ha una previsione.
- Le regressioni si addestrano su tutti gli esiti non pari, senza filtro.

### 2.3 Prodotto B: cono a H = 1, 4 e 24 ore (2 metodi)

z = ln(C_i+H / C_i) / (σ1h·√H). Ogni 7 giorni, con gli esiti noti fino a quel momento (finestra espandente), si stimano i
quantili 10, 50 e 90 di z (interpolazione lineare):
- **B1** usa tutte le ore;
- **B2** usa le ore del **terzile di ρ** della decisione. Le soglie dei terzili si stimano nella stessa finestra. Se un terzile
  ha meno di 50 righe, si usano i quantili di tutte le ore.

Il cono in prezzo è C_i · exp(q · σ1h · √H).

## 3. Dati e conteggi (solo conteggi, nessun esito)

- Candele 5m del perp Binance da `SQ_CACHE/alc_build/{SYM}_5m.npz`, costruite da `research/alc/alc_data.py` sui klines 1m letti
  per posizione e verificati con sha256 (0 minuti mancanti). L'OI di fine candela è già pulito: OI ≤ 0 conta come mancante.
- Funding da `SQ_CACHE/build/{SYM}_funding.npz`: 7.578 pagamenti per asset, tutti sulla griglia 00/08/16 UTC, 0 intervalli
  diversi da 8 ore.
- `pb_data.py build` crea la griglia oraria 01/01/2020 → 30/11/2026: **60.624 ore per asset, tutte complete** (12 candele 5m).
  Un'ora incompleta resterebbe nan.
- OI presente in 54.715 ore per BTC (dal 09/2020) e 43.802 per ETH (dal 12/2021). Funding presente in tutte le ore.
- Ore con gli ingressi di prezzo validi:

| Asset | Sviluppo 2021–24 | Prova 01/2025–11/2026 | doi4 mancante (sviluppo / prova) |
| --- | --- | --- | --- |
| BTC | 35.064 | 16.776 | 85 / 4 |
| ETH | 35.064 | 16.776 | 8.050 / 4 (ETH non ha OI nel 2021) |

- Le altre colonne hanno 0 mancanti.
- Decisioni orarie con esito, prova: 16.776 a 1 h, 16.773 a 4 h e 16.753 a 24 h, cioè circa **16.776 / 4.193 / 698
  indipendenti**. In sviluppo sono 35.064, cioè 35.064 / 8.766 / 1.461 indipendenti.

## 4. Campioni, misure, molteplicità e criteri

- **Sviluppo**: decisioni con tdec in [01/01/2021, 01/01/2025). **Prova**: tdec in [01/01/2025, 01/12/2026), con l'esito entro
  la fine dei dati.
- Il walk-forward attraversa il confine fra i due campioni, perché il modello della prova usa anche lo sviluppo.
- Robustezza descrittiva: 2021–23 contro 2024–oggi.

### 4.1 Precisione (A)

- Si misura sulle decisioni con direzione ≠ 0, esito non pari e **|C_i+H − C_i| ≥ 0,25·ATR_H(i)**. ATR_H è la media del true
  range delle 14 candele da H ore che finiscono a i, i−H, …: è nota alla decisione (l'ALC usava l'ATR all'esito).
- Previsioni indipendenti: n_ind = n / H.
- IC di Wilson su n_ind.
- p unilaterale contro il 50% con bootstrap a blocchi settimanali (2.000 estrazioni).
- Precisione senza le 3 settimane migliori.
- **Placebo**: esiti spostati circolarmente di k settimane intere dentro il campione (k casuale fra 4 e N−4, 200 estrazioni).
  Restano le stesse direzioni e la stessa quota di «su», ma il legame temporale si perde. Il p è la quota di estrazioni con
  precisione ≥ quella osservata.
- Confronto con il contrarian (M1, M2, M3 contro C): Δ di precisione sulle stesse decisioni (quelle in cui entrambe le regole
  hanno una direzione), p unilaterale con bootstrap settimanale.

### 4.2 Calibrazione (A)

- Brier su tutte le decisioni con esito non pari, senza filtro ATR. Si confronta con la frequenza storica dei «su»
  dell'addestramento (climatologia, stesso walk-forward): BSS = 1 − Brier / Brier_clim. Si riporta anche il Brier di 0,5.
- Tabella per fasce di p: 0–0,40, 0,40–0,45, 0,45–0,48, 0,48–0,50, 0,50–0,52, 0,52–0,55, 0,55–0,60 e 0,60–1. Per ogni fascia si
  riportano n, n_ind, la probabilità media prevista e la frequenza osservata.
- **Calibrato** se BSS ≥ 0 e se ogni fascia con n_ind ≥ 100 ha |osservata − prevista| ≤ max(3 punti, 3·√(0,25 / n_ind)).
- M3 usa le probabilità di M1.

### 4.3 Molteplicità

Una sola famiglia di ipotesi direzionali per campione: **Holm, m = 28**. È formata da:
- (M1, M2, M3, C) > 50% × 2 orizzonti × 2 asset = 16;
- (M1, M2, M3) > C × 2 orizzonti × 2 asset = 12.

Il cono non è un'ipotesi direzionale e non entra in Holm.

### 4.4 Criteri del prodotto A (per asset e orizzonte)

Una regola **passa il criterio assoluto in un campione** se valgono tutte queste condizioni:
- n_ind ≥ 300;
- precisione ≥ 53%;
- p Holm < 0,05;
- precisione senza le 3 settimane migliori ≥ 53%;
- placebo p < 0,05.

**M1, M2 o M3 passano** se valgono tutte queste condizioni:
- criterio assoluto in sviluppo **e** in prova;
- **battono C**: Δ > 0 con p Holm < 0,05 in entrambi i campioni;
- **calibrate** (par. 4.2) in entrambi i campioni;
- **congelate**: il modello stimato con i soli esiti noti al 01/01/2025, senza ristime, applicato a tutta la prova, ha precisione
  ≥ 53%. È il modo in cui il modello si usa dal vivo, con coefficienti fissi.

**C passa** se supera il criterio assoluto in entrambi i campioni.

**Scelta**:
- la prima regola che passa, nell'ordine M1, M2, M3;
- altrimenti C, se passa («altrimenti si usa il contrarian, che è più semplice»);
- altrimenti **nessuna direzione**: la pagina mostra solo il cono e la precisione storica onesta delle basi.

**Vicini** (solo per la regola scelta; criterio assoluto con p grezzo < 0,05 in entrambi i campioni):
- per M1, M2 e M3 ci sono 4 vicini: α 10⁻⁴ e 10⁻², ristima ogni 1 e ogni 28 giorni. Ne servono almeno 3;
- per C ci sono 3 vicini, con il ritorno passato su un'altra finestra: 2, 3 e 6 ore per H = 1; 2, 8 e 12 ore per H = 4. Ne
  servono almeno 2.

Altrimenti la regola è «fragile» e non si esporta.

### 4.5 Criteri del prodotto B (per asset e orizzonte)

Un metodo è **calibrato in un campione** se:
- n_ind ≥ 300;
- la quota di esiti **dentro il cono 10–90 sta fra 76% e 84%**;
- la quota sotto il quantile 10 sta fra 7% e 13%;
- la quota sopra il quantile 90 sta fra 7% e 13%.

Per B2 serve anche che ogni terzile di regime con n_ind ≥ 100 abbia una quota dentro fra 74% e 86%.

**Scelta**:
- **B2** se è calibrato in sviluppo e in prova, se è calibrato anche **congelato** (quantili e soglie stimati con gli esiti
  noti al 01/01/2025, applicati alla prova) e se la sua perdita pinball media (quantili 10, 50 e 90) è ≤ quella di B1 in
  entrambi i campioni;
- altrimenti **B1**, se è calibrato in entrambi i campioni e congelato;
- altrimenti nessun cono a quell'orizzonte.

Descrittivi: quota sotto il quantile 50, IC bootstrap settimanale della copertura, periodi 2021–23 e 2024–oggi.

### 4.6 Conto descrittivo (non è un criterio)

- Per ogni regola (M1, M2, M3, C, MOM) si fa un'operazione ogni H ore, alle ore UTC multiple di H, nella direzione della regola:
  1x, ingresso e uscita alle chiusure, commissioni dello 0,05% per lato, funding reale per ogni pagamento in (ingresso,
  uscita]. Il long paga il tasso positivo.
- Si riportano R lordo e netto in unità di ATR_H, il rendimento netto medio per operazione e lo stesso senza le 3 migliori.
- Con 10.000 $ composti, dal 2021, in sviluppo e in prova, si riportano capitale finale, rendimento, DD sul capitale di fine
  giornata, operazioni, WR e MAR.
- Confronti: il buy & hold dello stesso asset e, come riferimento non ricalcolato, W3.2 (78.474 $, DD −21,1%).
- Atteso: negativo.
- Descrittivo anche M1 congelato **senza dtk4 e doi4** (termini a 0), per sapere quanto perde se dal vivo mancano il delta e
  l'OI del perp.

## 5. Uscita per il prodotto (`modello.json`, solo per ciò che passa)

`pb_run.py esporta` scrive i coefficienti e i quantili stimati con **tutti gli esiti noti al 01/12/2026 00:00 UTC**. `radar/`
li applica dal vivo **senza riaddestrare**, con `pb_core.apply_direction` e `apply_cone` come implementazione di riferimento
(testata: riproduce la ricerca a 1e-12). Formato:

```
{"versione": 1, "studio": "research/previsione_breve", "dati_fino_a": "2026-11-30T23:59Z", "creato": "...",
 "ingressi": ["r1z","r4z","r24z","pos24","dtk4","doi4","fund"],
 "definizioni": {... testo di ogni ingresso, di sigma1h, rho, probabilità e cono ...},
 "direzione": {"BTC": {"1h": SPEC | null, "4h": SPEC | null}, "ETH": {...}},
 "cono":      {"BTC": {"1h": CONO | null, "4h": CONO | null, "24h": CONO | null}, "ETH": {...}}}
SPEC (M1/M2/M3) = {"regola": "M1", "intercetta": b0, "coef": {ingresso: b}, "media": {ingresso: μ}, "scala": {ingresso: s},
                   "clip": 5.0, "soglia_fiducia": τ (solo M3, altrimenti null)}
SPEC (contrarian) = {"regola": "contrarian"}     # direzione = −segno(C_t − C_t−H)
CONO = {"metodo": "B1"|"B2", "soglie_regime": null | [ρ33, ρ67], "quantili": [[q10,q50,q90]] (B1) o 3 terne (B2),
        "unita": "sigma1h*sqrt(H)"}
```

- Probabilità dal vivo: p = 1 / (1 + exp(−(b0 + Σ b_j · clip((x_j − μ_j) / s_j, ±5)))). Un ingresso mancante dà un termine 0.
  Con M3, se |p − 0,5| < τ non si mostra nessuna direzione.
- Cono dal vivo: regime = numero di soglie ≤ ρ; prezzi = C · exp(q · σ1h · √H).
- Le parti respinte valgono `null`. Il file non si scrive se nulla passa.

**Vincoli per il dal vivo** (fase successiva, non in questo studio):
- La decisione vale dalla **chiusura dell'ora**, non dall'istante del giro: il registro deve usare come inizio la chiusura
  dell'ora.
- Le fonti devono essere le stesse dello studio. Prezzi, delta taker e OI vengono dal **perp Binance**: i server USA non
  raggiungono fapi, quindi servono Coinalyze `BTCUSDT_PERP.A`/`ETHUSDT_PERP.A` (ohlcv-history 1 h con volume e volume in
  acquisto; open-interest-history 1 h in moneta), da verificare.
- Il delta spot di `data-api.binance.vision` e l'OI OKX **non** sono equivalenti. Se si usano, il termine va a 0 e si dichiara.
- Il funding viene da `data/cz_funding_8h.csv` (stessa convenzione: ultimo pagato).
- Coefficienti fissi: la riesportazione si fa a mano, con gli stessi comandi, quando ci sono nuovi dati.

## 6. Test di onestà (fatto, solo dati sintetici: `onesta.txt`, ESITO: PASSA)

Generatore: passeggiata aleatoria oraria sulla stessa griglia 2020 → 11/2026. Ha queste caratteristiche:
- volatilità a regimi (log-σ AR(1) 0,995);
- prezzo martingala;
- massimo e minimo dell'ora dal ponte browniano;
- delta taker AR(1), OI e funding persistenti, ma senza legame con il futuro.

**Semi 1 e 2 (rumore)**. Soglie e risultati:
- precisione di M1, M2, M3, C e MOM a 1 h e 4 h, in sviluppo e in prova, entro 50% ± 2 punti. Risultato: 40 valori fra
  48,2% e 51,8%, media 50,1%;
- nessuna regola passa il criterio assoluto;
- BSS ≤ +0,005. Risultato: da −0,0024 a +0,0001;
- M1 con le fasce entro tolleranza;
- B1 e B2 calibrati a 1, 4 e 24 h. Risultato: 24 coperture fra 79,1% e 81,2%, code fra 9,2% e 11,3%, terzili fra 74,9% e
  82,4%.

**Controllo positivo, seme 3**: segnale piantato, la media del rendimento dell'ora dopo è −0,15 × il rendimento appena chiuso.
- M1 a 1 h raggiunge il 55,8% in sviluppo e il 56,7% in prova;
- passa il criterio assoluto (p 0,0005, placebo 0,005);
- è calibrata (BSS +0,011 e +0,013);
- il coefficiente di r1z è sempre < 0;
- MOM sta al 43–44%.

**Sviluppo del test** (solo dati sintetici, prima di qualunque dato reale):

(1) La prima tolleranza delle fasce (±3 punti fissi) bocciava M1 su puro rumore: fasce da circa 260 previsioni indipendenti
fuori di 4 punti per solo campionamento. Ho sostituito la soglia con max(3 punti, k·errore standard). Con k = 2,5 un modello
con segnale piantato e leggermente mal specificato falliva all'estremo per un soffio, e con circa 16 fasce valutate per
regola la probabilità di bocciare per caso un modello calibrato è circa il 15%; con k = 3 è circa il 4%. Quindi k = 3.

(2) Su puro rumore **M2 (365 giorni) produce probabilità troppo sicure**: dice 0,44 e succede il 49,5%. È un'informazione sulla
variante, non un difetto della procedura: in `onesta.txt` è riportata come «informativo» e su dati reali il criterio di
calibrazione la boccerà, se succede lo stesso.

(3) Prova a secco di tutta la FASE 2 (backtest, vicini, esporta) su sintetici con segnale piantato, fuori dalla cartella dello
studio. La pipeline gira e sceglie correttamente C quando la logistica non batte il contrarian (il segnale piantato è proprio
un'inversione dell'ultima ora). `modello.json` si scrive con le sole parti che passano.

## 7. Tempi (dati sintetici della stessa lunghezza)

- Ingressi: 0,1 s per asset.
- Un walk-forward logistico: 3 s (309 ristime).
- Un asset completo (2 orizzonti × 2 finestre, placebo, coni 1/4/24 h, conto): 11–13 s.
- `backtest` su due asset: circa 25 s; `vicini`: circa 30 s per cella con C, fino a circa 2 minuti per cella con M (ristima
  giornaliera).
- Test unitari: 31 in 12 s.
- Nessun sottoinsieme: si usano tutte le ore dal 2020.

## 8. Ordine dei comandi (FASE 2, dopo il commit)

```
python3 -I research/previsione_breve/test_pb.py          # 31 test
python3 -I research/previsione_breve/pb_run.py onesta    # deve dire PASSA (backtest e vicini lo richiedono)
python3 -I research/previsione_breve/pb_run.py backtest  # direzione.csv, calibrazione.csv, cono.csv, conto.csv, verdetti.csv
python3 -I research/previsione_breve/pb_run.py vicini    # vicini.csv, solo per le regole scelte
python3 -I research/previsione_breve/pb_run.py esporta   # modello.json, solo ciò che passa
```
Prerequisito: `pb_data.py build` (già fatto; ricostruisce `SQ_CACHE/pb_build/{SYM}_1h.npz` in pochi secondi).

Poi vengono README.md (italiano: tabella e verdetto) e il testo proposto per la lezione in RESEARCH.md.

## 9. Limiti dichiarati

- Si usa solo Binance perp. ETH non ha OI nel 2021: il termine vale 0 e il coefficiente si stima dal 2022.
- Le previsioni a 4 h e 24 h si sovrappongono: l'inferenza usa blocchi settimanali e n_ind = n / H è un'approssimazione.
- Esecuzione del conto descrittivo:
  - avviene alle chiusure, senza slippage;
  - non c'è ritardo fra la decisione e l'ingresso;
  - il funding si paga anche quando l'uscita cade esattamente sul pagamento.
- Il cono è in σ della chiusura e non stima la probabilità di tocco intraday.
- Nessuna modifica a radar/, data/, tests/ o RESEARCH.md.

## Deviazioni

(nessuna)
