# Soglia long di distribuzione di W3.2 su ETH · RISULTATI (09/12/2026)

PREREG e codice committati prima dell'esecuzione (3e2f926). Esecuzione: `esegui.py` senza modifiche, 248 simulazioni, 20 s.
Il controllo d'identità è superato 4 volte su 4: a ×1,0 i risultati coincidono con `radar.weekly.simulate`. Dati congelati al
07/12/2026. Output completo in `risultati.txt`; CSV: `curva.csv`, `finestre.csv`, `trade_cambiati.csv`, `plateau.csv`,
`soglie_critiche.csv`, `funding.csv`, `fragilita.csv`. **Diagnosi di rischio: nessuna modifica della soglia viene proposta.**

## Verdetto (regole del PREREG)
- **Il rischio, nella forma preregistrata, non è confermato.** L'indice di fragilità di ETH è 9/9 a ritardo 0 e 7/9 a 8 h e a
  24 h, quindi "robusta" a tutti e tre i ritardi. Entro ±20% della soglia il MAR di ETH resta fra 0,95 e 1,06.
  Frase prevista dal PREREG: "il picco della revisione non si conferma con questa misura".
- **Il rischio vero sta appena fuori da ±20%: due scogli.** Il tratto stabile va da ×0,80 a ×1,25. Ai due lati il MAR si
  dimezza e il DD passa da −27,5% a −36/−40%:
  - **×0,75:** MAR 0,70, DD −36,0%;
  - **×1,30:** MAR 0,59, DD −40,0%.

  BTC regge su 23 dei 31 moltiplicatori della griglia, ETH solo su 10. Senza la soglia (×1,5 o più) ETH scende a MAR 0,52.
- **Origine.** Fra ×0,75 e ×1,5 cambiano 6 trade di ETH: per la regola del PREREG è "diffuso". Ogni scoglio però nasce da
  1–2 trade:
  - **scoglio in basso:** il long dell'11/11/2024 (c = fund7/soglia 0,850 l'08/12/2024);
  - **scoglio in alto:** i due long del 2021, ciascuno uscito per distribuzione:
    - long dell'08/03/2021, c 1,162 il 16/05/2021, all'uscita sul top di maggio 2021;
    - long del 09/08/2021, c 1,268 il 05/09/2021.
- **Tempistica:** la classe non cambia con i ritardi. A 8 e 24 h però il vantaggio di ×0,80–0,85 sparisce (MAR 0,84 e 0,75):
  il tratto buono si stringe a ×0,90–1,25.
- **Periodo:** ETH è "robusta" in tutte e tre le finestre. Nel 2019–20 la curva è piatta (MAR 3,83 per ogni m). Gli scogli
  stanno nel 2021–23 (×1,30: MAR 1,47 → 0,51, DD −40,0%) e nel 2024+ (×0,75: MAR 0,80 → 0,45).
- **Funding (M4):** ETH non vive più vicino alla soglia di BTC. Nelle domeniche con un long aperto e flusso < 0, la quota con c
  in (0,75; 1,5] è 9,2% per ETH e 9,7% per BTC. BTC anzi ha casi più vicini a ×1,0 (c 0,996 a ottobre 2021, 0,941 a settembre
  2021, 1,072 a novembre 2020), ma su BTC ogni gradino vale poco (MAR fra 1,18 e 1,27 in [0,8; 1,2]). La fragilità di ETH
  quindi non nasce dalla frequenza dei casi vicini: nasce dal peso di ciascuno. ETH ha poche uscite per distribuzione (5 in
  7 anni), tre di queste con c fra 1,16 e 1,27, e un DD che dipende da quelle.
- **Asimmetria:** lo scoglio in basso è più vicino (−25%) di quello in alto (+30%) ed è di poco più lieve (MAR 0,70 contro
  0,59). Togliere la soglia costa più che dimezzarla (MAR 0,52 contro 0,54, DD −40,0% contro −40,4%): praticamente lo stesso.

## Tabella comparativa (10.000 $, costi inclusi; capitale · rendimento · DD · MAR · trade · WR)
| | ETH da 09/2019 | ETH dal 2021 | BTC dal 2018 | BTC dal 2021 |
|---|---|---|---|---|
| Buy & hold | 83.960 · +740% · −79,3% · 0,43 | 19.555 · +96% · −79,3% · 0,15 | 34.510 · +245% · −81,2% · 0,18 | 16.365 · +64% · −76,6% · 0,11 |
| ×0,50 | 42.099 · +321% · −40,4% · 0,54 · 17 · 59% | 30.522 · +205% · −40,4% · 0,51 · 16 · 56% | 284.726 · −36,6% · 1,24 · 25 · 72% | 100.498 · −21,6% · 2,20 · 15 · 87% |
| ×0,75 | 51.308 · +413% · −36,0% · 0,70 · 17 · 65% | 37.198 · +272% · −36,0% · 0,69 · 16 · 63% | 301.229 · −36,6% · 1,27 · 25 · 72% | 106.323 · −21,6% · 2,26 · 15 · 87% |
| ×0,80 | 59.226 · +492% · −26,1% · 1,06 · 17 · 65% | 42.939 · +329% · −26,1% · 1,07 · 16 · 63% | 307.552 · −37,3% · 1,25 · 23 · 78% | 107.421 · −21,1% · 2,33 · 14 · 93% |
| **×1,00 = W3.2** | **58.902 · +489% · −27,5% · 1,00 · 16 · 63%** | **42.704 · +327% · −27,5% · 1,01 · 15 · 60%** | **284.575 · −37,3% · 1,22 · 23 · 78%** | **99.396 · −21,1% · 2,24 · 14 · 93%** |
| ×1,20 | 53.849 · +439% · −27,5% · 0,95 · 16 · 63% | 39.040 · +290% · −27,5% · 0,94 · 15 · 60% | 262.151 · −37,3% · 1,18 · 23 · 78% | 92.717 · −21,1% · 2,16 · 14 · 93% |
| ×1,25 | 58.213 · +482% · −27,5% · 1,00 · 15 · 60% | 42.204 · +322% · −27,5% · 1,00 · 14 · 57% | come ×1,20 | come ×1,20 |
| ×1,30 | 46.444 · +364% · −40,0% · 0,59 · 15 · 53% | 33.672 · +237% · −40,0% · 0,57 · 14 · 50% | come ×1,20 | come ×1,20 |
| ×1,50 | 39.791 · +298% · −40,0% · 0,52 · 15 · 53% | 28.849 · +189% · −40,0% · 0,49 · 14 · 50% | 233.972 · −37,3% · 1,14 · 22 · 77% | 78.173 · −21,7% · 1,91 · 14 · 93% |
| ×2,00 | come ×1,50 | come ×1,50 | 240.450 · −37,3% · 1,15 · 22 · 77% | 69.488 · −21,7% · 1,78 · 14 · 93% |

**Indice di fragilità (IF su 9 · griglia su 31 · tratto contiguo con MAR ≥ 90% di ×1,0)**

| | ritardo 0 | 8 h | 24 h |
|---|---|---|---|
| ETH | 9/9 · 10/31 · ×0,80–1,25 | 7/9 · 8/31 · ×0,90–1,25 | 7/9 · 8/31 · ×0,90–1,25 |
| BTC | 9/9 · 23/31 · ×0,50–1,55 | 9/9 · 22/31 · ×0,50–1,55 | 9/9 · 17/31 · ×0,50–1,30 |

## Trade che fanno gli scogli di ETH (dettaglio in `trade_cambiati.csv`)
- **×0,85 → ×0,80 e ×0,80 → ×0,75 (scoglio in basso), long dell'11/11/2024:**
  - a ×1,0 esce il 13/01/2025 col trailing (−5,7%), senza rientro;
  - a ×0,80–0,85 esce per distribuzione il 09/12 (+20,2%) e rientra il 06/01/2025 (−17,1%; lo short di febbraio 2025 parte
    una settimana dopo). Il DD migliora comunque a −26,1%;
  - a ×0,75 esce già il 25/11 (+4,1%), e il DD peggiora a −36,0%.

  Lo stesso trade, uscito una settimana prima o dopo, sposta il MAR fra 0,70 e 1,06.
- **×1,15 → ×1,30 (scoglio in alto):**
  - long dell'08/03/2021: a ×1,20 non esce più per distribuzione al top di maggio 2021 (+74,5% → +59,5%);
  - long del 09/08/2021: a ×1,30 non esce il 06/09/2021 (+17,1%) e chiude col trailing a −6,6%. Da qui il DD −40,0%
    (picco 11/05/2021, minimo 10/03/2023).

  In mezzo, a ×1,25, il long del 30/10/2023 (+26,6%) ingloba quello del 22/01/2024 (+57,3%) e chiude a +115,3%: compensa
  per un solo gradino.
- **Uscite per distribuzione di ETH a ×1,0 e loro c_su** (alzando la soglia a quel valore il long non esce più lì): 2,69
  (08/2020), 1,16 (05/2021), 1,27 (09/2021), 1,20 (12/2023), 1,48 (03/2024). Il long ancora aperto più vicino al gradino in
  basso ha c_giu 0,85 (12/2024).

## Deviazioni dal PREREG
1. **Ambiente di esecuzione.** `radar/weekly.py` nel repo ha modifiche non committate di un altro agente. Per non usarle ho
   eseguito il codice del commit 3e2f926 da un'estrazione pulita (`git archive 3e2f926 radar research/...` nella scratchpad),
   con le uscite scritte in questa cartella. Codice e dati sono quelli del commit, senza modifiche. Per questo `risultati.txt`
   riporta il percorso della scratchpad come cartella dei dati.
2. **Controllo di coerenza delle soglie critiche: "NON coerente" su ETH è un artefatto di arrotondamento**, non un errore del
   motore. Il controllo confronta i moltiplicatori con c_giu arrotondato a 3 decimali. Il c dell'08/12/2024 vale 0,85017 ed è
   arrotondato a 0,850, quindi il gradino previsto risulta ×0,80. Con il valore esatto è ×0,85, cioè quello osservato. Sopra
   ×1,0 (previsto ×1,20, osservato ×1,20) e su BTC il controllo è coerente. Nessuna rieseguita, nessun verdetto cambia.
3. Prima dell'esecuzione avevo visto un solo trade reale (dichiarato nel PREREG), oltre ai numeri della revisione.

## Frase di rischio proposta per RESEARCH.md
**Lezione 143** (09/12/2026, research/eth_soglia_distribuzione, PREREG 3e2f926, diagnosi senza varianti): la soglia long di
distribuzione di W3.2 regge entro ±20% anche su ETH (indice di fragilità 9/9 a ritardo 0, 7/9 a 8–24 h, MAR 0,95–1,06), ma
ETH sta su un tratto stabile stretto (×0,80–1,25, 10 moltiplicatori su 31 contro 23 di BTC) con due scogli. A ×0,75 il MAR
scende a 0,70 (DD −36%), per il solo long dell'11/2024. A ×1,30 scende a 0,59 (DD −40%), per i due long del 2021 usciti per
distribuzione con c = funding medio 7 giorni / soglia pari a 1,16 e 1,27. ETH non vive più vicino alla soglia di BTC (9% delle
domeniche rilevanti in (0,75; 1,5] per entrambi); ha poche uscite per distribuzione (5 in 7 anni) e ognuna pesa sul DD. Il
risultato di ETH dipende da 3 trade vicini alla soglia: un errore del 25–30% sulla soglia (o un cambio del regime del funding)
può dimezzare il MAR. Non è un motivo per cambiare la soglia (lo stesso trade dà 0,70 o 1,06 secondo la settimana d'uscita),
ma i numeri di ETH vanno letti con questa incertezza.

**Nota per paper e monitoraggio (solo proposta all'utente).**
- Mentre un long ETH è aperto, mostrare in dashboard c = fund7 / 0,0009 come dato informativo, senza nessuna azione.
- La fascia di attenzione è 0,75–1,3: è lì che, nello storico, la decisione di uscita è cambiata.
- Nel paper conviene dichiarare il risultato di ETH come "MAR 1,00 su un tratto ×0,80–1,25; 0,5–0,7 fuori", non come
  stima puntuale.

## Revisione indipendente (09/12/2026)

Esito: nessun problema bloccante. Riesecuzione dal commit 3d3fa48 identica byte per byte (7 CSV), identità 4/4,
verdetto preregistrato confermato ("robusta" a tutti i ritardi, rischio non confermato, origine "diffuso").
Deviazioni 1 (git archive) e 2 (arrotondamento 0,85017: c reale in (0,85; 0,8505)) confermate. Le correzioni sotto
prevalgono sul testo precedente.

1. "±20%" vale solo a ritardo 0. A 8 e 24 h l'IF è 7/9, il minimo della classe "robusta": a ×0,80 il MAR scende del
   14–24% (0,84 e 0,75 contro 0,98 e 0,99) e il DD a −32,5/−33,9%. Con i ritardi il tratto buono è −10%/+25%.
2. "Il MAR si dimezza" è inesatto: ai due lati scende del 30–40% (1,00 → 0,70 a ×0,75 e 0,59 a ×1,30); si dimezza
   solo a ×0,5–0,6 o da ×1,5. La lettura "scogli/plateau" è esplorativa, non prevista dalle regole del PREREG.
3. Ciascuno scoglio dipende da un solo trade: in basso il long dell'11/11/2024 (c_giu 0,850), in alto il long del
   09/08/2021 (c_su 1,268, +17,1% → −6,6%). Il long dell'08/03/2021 (c_su 1,162) costa solo MAR 1,00 → 0,95.
   I 6 trade che cambiano in [0,75; 1,5] nascono da 4 decisioni di soglia (03/2021, 08/2021, 12/2023, 11/2024):
   il 22/01/2024 sparisce a ×1,25 come conseguenza del 30/10/2023; lo short del 02/02/2025 si sposta di una
   settimana per il rientro del 06/01/2025.
4. Etichetta errata nella sezione dei trade: "×0,85 → ×0,80" va letto "×0,90 → ×0,85" (×0,80 e ×0,85 sono identici,
   59.226 $); l'altro gradino è ×0,80 → ×0,75.
5. Plateau: MAR ≥ 90% fra ×0,80 e ×1,25; con trade identici a W3.2 solo ×0,90–1,15. ×1,25 regge per compensazione
   (il long del 30/10/2023 ingloba quello del 22/01/2024).
6. Minori: BTC in [0,8; 1,2] ha MAR 1,18–1,25 (1,27 è a ×0,60–0,75). La quota 9,2% di ETH è su 65 domeniche
   (circa 6). Sul DD pesano solo le uscite del 08/2021 e 11/2024. Lo ×0,5 (0,54) non è confrontabile con lo 0,56
   della lezione 142, dove era dimezzata anche la soglia short.
7. Look-ahead: nessuno.
8. Nota di monitoraggio: invariata, con fascia di attenzione 0,85–1,3.

Lezione registrata in RESEARCH.md: lezione 143.
