# Soglia long di distribuzione di W3.2 su ETH · PREREG (09/12/2026)

## 1. Scopo e dichiarazioni
**Diagnosi di rischio, non ricerca di una variante.** Domanda: quanto dipende il risultato di W3.2 su ETH dalla soglia
`FUND_HOT` (uscita dei long per distribuzione: funding medio 7 giorni > 0,0009/giorno con flusso perp < 0) e perché?

- **Nessuna modifica della soglia sarà adottata da questo studio**, qualunque sia il risultato: W3.2 resta com'è
  (`FUND_HOT` 0,0009, `FUND_COLD` −0,0003). Un moltiplicatore "migliore" di ×1,0 trovato qui non è un candidato: è un
  sintomo di fragilità. Per questo non c'è un test di miglioramento, né Holm né placebo: non si confronta una variante con la
  regola in uso, si misura la forma della curva attorno alla regola in uso.
- Esiti ammessi: una frase di rischio per RESEARCH.md ("ETH dipende da N trade vicini alla soglia …") e, se utile, una nota
  per il paper e per il monitoraggio (proposta all'utente, mai applicata da qui). Nessuna modifica a `radar/`, `data/`, `tests/`.
- **Cosa è già noto (lo studio non è cieco):** la revisione indipendente della lezione 142 ha visto su ETH MAR 1,00–1,06 per
  ×0,8–1,0, 0,70 a ×0,75, 0,52 a ×1,5; la lezione 142 ha visto ×0,5 (MAR 0,56, DD −40,4%). Durante la prova dei tempi di
  esecuzione del motore (prima di scrivere questo file) è stato stampato per errore un solo trade reale: ETH a ×1,2 con
  ritardo 8 h, primo long 01/06/2020 → 03/08/2020, uscita per distribuzione, +38,1%. Nessun altro numero reale è stato visto.

## 2. Dati e motore
- Dati congelati al 07/12/2026: `research/w33_verifica/dati` (BTC giornaliero dal 2014 e orario; ETH da 01/09/2019 e orario).
  Il funding esiste dal 01/01/2020 per entrambi: prima la regola vede zeri e la soglia non può scattare.
- Motore: `research/margini_w32/motore.py` (identità con `radar.weekly.simulate` già verificata), segnali con
  `bars(fund=(FUND_HOT·m, FUND_COLD))`. 10.000 $ a 1x, costi inclusi (commissioni, slippage 0,1%, funding reale sugli short).
- Periodi: BTC dal 01/01/2018, ETH da inizio dati (01/09/2019); in più "dal 2021" (partenza 01/01/2021 con 10.000 $).
  MAR = CAGR / |DD giornaliero|; la posizione aperta si chiude all'ultima chiusura con la commissione (come margini_w32).
- Codice: `esegui.py` (questa cartella). Provato solo su dati sintetici (`margini_w32/identita.py --sintetici`), che non
  dicono nulla sui risultati reali.

## 3. Controllo d'identità (prima di tutto)
A m = 1,0, con i segnali ricalcolati da `bars(fund=…)`, il motore deve coincidere con `radar.weekly.simulate` (stessi trade,
P&L entro 1e-9, equity entro 0,005 $, stessa posizione aperta) per BTC dal 2018, BTC dal 2021, ETH da inizio dati, ETH dal
2021. Se un controllo fallisce l'esecuzione si ferma (exit 1) e nulla viene interpretato.

## 4. Misure (fissate prima)
**M1 · curva.** m = 0,50, 0,55, …, 2,00 (31 punti), soglia short fissa, ritardo 0. Per BTC ed ETH, periodo intero e dal
2021: capitale finale, rendimento, DD giornaliero (con date di picco e minimo), MAR, trade, WR, numero di uscite long per
distribuzione. Buy & hold sugli stessi periodi. Riferimento: m = 1,0 = W3.2.

**M2 · trade che cambiano.** (a) A ogni passo m(k−1) → m(k): elenco completo dei trade diversi (cambiato / sparito / nuovo /
sostituto, con date, motivo d'uscita e P&L prima e dopo). (b) Contro m = 1,0 per ogni m. (c) "Plateau": tratti di m
consecutivi con elenco di trade identico, con MAR e DD. (d) Numero di trade distinti (escluse le sostituzioni) che cambiano
per qualche m in [0,80; 1,20], [0,75; 1,50] e [0,50; 2,00]. (e) Soglie critiche sul percorso di W3.2: per ogni long, con
c = fund7 / FUND_HOT nelle domeniche con flusso < 0 e funding reale, c_giu = massimo prima dell'uscita (abbassando m sotto
c_giu il long esce prima) e c_su = c della domenica d'uscita per le uscite "dist" (alzando m a c_su il long non esce lì).
Controllo di coerenza: il primo gradino osservato sotto e sopra ×1,0 deve coincidere con quello previsto da c_giu e c_su.

**M3 · finestre e ritardi.** La curva di M1 per ritardi di esecuzione 0 / 8 / 24 ore (candele orarie) e, per ogni ritardo,
nelle finestre 2019–20, 2021–23, 2024+ (curva continua del periodo intero rinormalizzata a 10.000 $ all'inizio della
finestra; ETH 2019–20 parte il 01/09/2019; BTC 2019–20 parte dallo stato del 2018).

**M4 · funding rispetto alla soglia.** Per BTC ed ETH, domeniche con 7 giorni di funding reale: percentili (50/75/90/95/99,
massimo) di c = fund7 / FUND_HOT e quota di domeniche con c > 0,5 / 0,75 / 0,8 / 0,9 / 1,0 / 1,1 / 1,2 / 1,25 / 1,5 / 2,0,
in quattro insiemi: tutte; flusso < 0; in long W3.2; in long W3.2 e flusso < 0 (le sole che la regola usa). Episodi di
settimane consecutive sopra ×1,0 e conteggio per anno.

**M5 · indice di fragilità (definito ora).** IF = numero dei 9 moltiplicatori 0,80, 0,85, …, 1,20 con MAR ≥ 90% del MAR a
×1,0 (periodo intero). Classi: **robusta** ≥ 7/9, **sensibile** 4–6/9, **fragile** ≤ 3/9. Riportati anche: IF sull'intera
griglia (su 31), tratto contiguo attorno a ×1,0 con MAR ≥ 90%, moltiplicatore col MAR massimo. Per ogni asset × ritardo ×
(periodo intero e finestre); se il MAR a ×1,0 è ≤ 0 l'indice è "non definito".

## 5. Regole di lettura (fissate ora)
- **Misura primaria:** IF di ETH, periodo intero, ritardo 0. BTC serve da confronto (stessa regola, stessa soglia).
- **Il rischio è confermato** se IF di ETH è "fragile" o "sensibile" a ritardo 0 **e** in almeno uno dei ritardi 8/24 h.
  Se ETH è "robusta" a tutti e tre i ritardi, la frase sarà: "il picco della revisione non si conferma con questa misura".
- **Origine del picco:** trade distinti che cambiano in [0,75; 1,50] (M2d): ≤ 2 → "picco da 1–2 trade"; 3–5 → "pochi trade";
  > 5 → "diffuso". Si nomina ogni trade e il suo c_giu / c_su.
- **Tempistica:** se la classe di ETH cambia fra i ritardi 0/8/24 h, la frase dice che la dipendenza è anche di tempistica
  (lezione 141: ±15% di capitale per 4–24 h è rumore).
- **Periodo:** si riporta in quali finestre (con MAR ×1,0 > 0) ETH è fragile/sensibile; se lo è solo in una finestra, la
  frase lo dice ("dipende da un solo periodo").
- **Funding (M4):** si confronta la quota di domeniche "in long e flusso < 0" con c in (0,75; 1,5] fra ETH e BTC; se su ETH è
  almeno il doppio di BTC la frase dice che ETH "vive più vicino alla soglia".
- **Asimmetria:** si riporta se la perdita di MAR è maggiore abbassando (m < 1) o alzando (m > 1) la soglia.
- **Nota di monitoraggio** (solo proposta): se ETH è fragile o sensibile, si propone di mostrare c = fund7 / FUND_HOT durante
  un long ETH aperto (informativo, nessuna azione), con l'elenco dei casi storici vicini.

## 6. Output
`risultati.txt`, `curva.csv`, `finestre.csv`, `trade_cambiati.csv`, `plateau.csv`, `soglie_critiche.csv`, `funding.csv`,
`fragilita.csv`; poi `RISULTATI.md` (tabella comparativa W3.2 / buy & hold / curva, verdetto di rischio, deviazioni) e la
frase proposta per RESEARCH.md. Ogni deviazione da questo file va scritta e committata prima di rieseguire.
