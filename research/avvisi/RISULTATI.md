# Avvisi Telegram informativi · taratura sui dati dal 01/01/2021 (06/12/2026)

**Conclusione.** Su 4 avvisi ne raccomando 3, tutti a bassa frequenza: "segnale W3.2 in formazione" solo come controllo della
domenica alle 20:00 UTC (~0,2 al mese per asset, precisione 100%, 4 ore di anticipo); "stop vicino" al 2% (~1 l'anno per asset,
raro perché gli stop di W3.2 scattano quasi sempre su crolli improvvisi: preavvisati solo 2 su 9); "movimento forte" a k = 5σ
(~3 al mese per asset). "Rottura di livello" **da NON attivare**: 4–5,5 avvisi al mese per asset (7–9 negli ultimi 12 mesi) e
68–81% di rientri entro 5 giorni (senza conferma 83–86%: la conferma serve poco). Con le soglie scelte BTC + ETH danno ~6,4 avvisi
al mese (1,5 a settimana); in 6 anni solo 6 giorni oltre 4 avvisi, 4 con la notte silenziosa.

Nessun effetto su W3.2 e nessuna metrica di profitto: si misurano solo frequenza e utilità descrittiva.

## Metodo
- PREREG.md scritto prima di eseguire (SHA256 `a53a0b8d…a7c45ffdf838`, modificato 17:29 UTC; script eseguito 17:4x UTC). Nessun commit
  (istruzione del coordinatore): l'ordine non è dimostrabile con git, solo con orari dei file e hash.
- Orari Binance spot: data/spot_1h.csv (BTC dal 02/2022) + data.binance.vision (BTC 01/2021–01/2022, ETH intero) in
  research/avvisi/dati/ (ignorata da git; `scarica.sh`). 51.874 ore per asset fino al 02/12/2026 23:00, 14 ore mancanti
  (fermi Binance); chiusura delle 23:00 identica alla chiusura giornaliera di data/spot.csv / eth_spot.csv (scarto 0%).
- Funzioni del tool importate: `weekly.simulate` (stato e trailing giorno per giorno sui dati fino a ieri), `weekly.plan`,
  `preview.scenarios/thresholds/current_flow/project/outcome` (proiezione della settimana in corso), `livelli.struttura/atr`.
  Le fasce giornaliere di `preview.scenarios` coincidono con `preview.outcome` ora per ora (0 discrepanze su 49 controlli).
- Stato W3.2 ricostruito ogni giorno con `simulate` sui dati fino al giorno prima: ingressi veri dal 2021 BTC 14, ETH 15 (gli
  stessi dello storico del tool). Avviso alla chiusura della candela oraria; livelli e stato del giorno precedente (anche alle
  23:00 si usa il giorno prima: prudente).
- Riproduzione: `research/avvisi/scarica.sh && python3 research/avvisi/misura.py` (~8 minuti, deterministico) →
  risultati.json, tabelle.md (le tabelle qui sotto sono copiate da tabelle.md).

## Deviazioni dichiarate (dopo il primo giro)
1. Quota base dello "stop vicino" calcolata male nel primo giro (contava anche le ore senza posizione): corretta; non entra
   nelle scelte.
2. Aggiunte dopo aver visto i risultati, solo descrittive e mai usate per scegliere: X = 3% e 5% per lo stop vicino (la griglia
   preregistrata dà quasi zero avvisi), "stop veri preavvisati entro 72h", elenco degli ingressi mancati dall'avviso 1.
3. Movimento forte: nessuna k della griglia principale scende sotto 6 al mese → usata l'estensione k ∈ {4, 5, 6} prevista
   nel PREREG (non è una deviazione, è dichiarata come estensione).

## Risultati
Dati: ore BTC 51874 (mancanti 14), ETH 51874 (mancanti 14); chiusura oraria 23:00 = chiusura giornaliera (scarto max BTC 0.0%, ETH 0.0%). Ingressi veri W3.2 dal 2021: BTC 14, ETH 15. Verifica fasce contro preview.outcome: BTC 0 discrepanze su 21, ETH 0 su 28.

### 1 · Segnale W3.2 in formazione (avvisi/mese · precisione · copertura · anticipo medio h)

| Variante | Periodo | BTC | ETH |
|---|---|---|---|
| F0 | 2021→oggi | 0.37 · 50% · 13/14 · 103 | 0.39 · 54% · 15/15 · 80.7 |
| F0 | 2021–23 | 0.44 · 38% · 6/7 · 99 | 0.33 · 58% · 7/7 · 86.4 |
| F0 | 2024→oggi | 0.29 · 70% · 7/7 · 106.4 | 0.46 · 50% · 8/8 · 75.8 |
| F0 | ultimi 12 mesi | 0.25 · 100% · 3/3 · 74.3 | 0.33 · 75% · 3/3 · 32.7 |
| F6 | 2021→oggi | 0.34 · 58% · 14/14 · 91.4 | 0.31 · 59% · 13/15 · 84 |
| F6 | 2021–23 | 0.42 · 47% · 7/7 · 85.7 | 0.28 · 60% · 6/7 · 87.7 |
| F6 | 2024→oggi | 0.26 · 78% · 7/7 · 97 | 0.34 · 58% · 7/8 · 80.9 |
| F6 | ultimi 12 mesi | 0.25 · 100% · 3/3 · 69.3 | 0.17 · 100% · 2/3 · 43 |
| F12 | 2021→oggi | 0.32 · 61% · 14/14 · 84.6 | 0.28 · 65% · 13/15 · 65.7 |
| F12 | 2021–23 | 0.39 · 50% · 7/7 · 78.1 | 0.28 · 60% · 6/7 · 79.8 |
| F12 | 2024→oggi | 0.26 · 78% · 7/7 · 91 | 0.29 · 70% · 7/8 · 53.6 |
| F12 | ultimi 12 mesi | 0.25 · 100% · 3/3 · 63.3 | 0.17 · 100% · 2/3 · 37 |
| F24 | 2021→oggi | 0.30 · 67% · 14/14 · 71.4 | 0.23 · 75% · 12/15 · 57.2 |
| F24 | 2021–23 | 0.36 · 54% · 7/7 · 63.7 | 0.25 · 67% · 6/7 · 64 |
| F24 | 2024→oggi | 0.23 · 88% · 7/7 · 79 | 0.20 · 86% · 6/8 · 50.3 |
| F24 | ultimi 12 mesi | 0.25 · 100% · 3/3 · 51.3 | 0.17 · 100% · 2/3 · 25 |
| FV | 2021→oggi | 0.27 · 74% · 14/14 · 48.9 | 0.24 · 76% · 13/15 · 39.1 |
| FV | 2021–23 | 0.33 · 58% · 7/7 · 45.7 | 0.25 · 67% · 6/7 · 44 |
| FV | 2024→oggi | 0.20 · 100% · 7/7 · 52 | 0.23 · 88% · 7/8 · 34.9 |
| FV | ultimi 12 mesi | 0.25 · 100% · 3/3 · 52 | 0.17 · 100% · 2/3 · 35.5 |
| FD | 2021→oggi | 0.20 · 100% · 14/14 · 4 | 0.18 · 100% · 13/15 · 4 |
| FD | 2021–23 | 0.19 · 100% · 7/7 · 4 | 0.17 · 100% · 6/7 · 4 |
| FD | 2024→oggi | 0.20 · 100% · 7/7 · 4 | 0.20 · 100% · 7/8 · 4 |
| FD | ultimi 12 mesi | 0.25 · 100% · 3/3 · 4 | 0.17 · 100% · 2/3 · 4 |

### 2 · Stop vicino (avvisi/mese · /mese in posizione · toccato 24h · toccato 72h · stop veri preavvisati 72h)

| X | Periodo | BTC | ETH |
|---|---|---|---|
| 0.5% | 2021→oggi | 0.00 · 0 · – · – · 0/4 | 0.00 · 0 · – · – · 0/5 |
| 0.5% | 2021–23 | 0.00 · 0 · – · – | 0.00 · 0 · – · – |
| 0.5% | 2024→oggi | 0.00 · 0 · – · – | 0.00 · 0 · – · – |
| 0.5% | ultimi 12 mesi | 0.00 · 0 · – · – | 0.00 · 0 · – · – |
| 1% | 2021→oggi | 0.03 · 0.05 · 100% · 100% · 2/4 | 0.00 · 0 · – · – · 0/5 |
| 1% | 2021–23 | 0.00 · 0 · – · – | 0.00 · 0 · – · – |
| 1% | 2024→oggi | 0.06 · 0.09 · 100% · 100% | 0.00 · 0 · – · – |
| 1% | ultimi 12 mesi | 0.08 · 0.09 · 100% · 100% | 0.00 · 0 · – · – |
| 1.5% | 2021→oggi | 0.03 · 0.05 · 100% · 100% · 2/4 | 0.00 · 0 · – · – · 0/5 |
| 1.5% | 2021–23 | 0.00 · 0 · – · – | 0.00 · 0 · – · – |
| 1.5% | 2024→oggi | 0.06 · 0.09 · 100% · 100% | 0.00 · 0 · – · – |
| 1.5% | ultimi 12 mesi | 0.08 · 0.09 · 100% · 100% | 0.00 · 0 · – · – |
| 2% | 2021→oggi | 0.10 · 0.16 · 57% · 57% · 2/4 | 0.01 · 0.03 · 0% · 0% · 0/5 |
| 2% | 2021–23 | 0.08 · 0.15 · 0% · 0% | 0.00 · 0 · – · – |
| 2% | 2024→oggi | 0.11 · 0.18 · 100% · 100% | 0.03 · 0.06 · 0% · 0% |
| 2% | ultimi 12 mesi | 0.17 · 0.19 · 100% · 100% | 0.08 · 0.15 · 0% · 0% |
| 3% (est.) | 2021→oggi | 0.14 · 0.23 · 30% · 40% · 2/4 | 0.04 · 0.09 · 67% · 67% · 2/5 |
| 3% (est.) | 2021–23 | 0.17 · 0.29 · 0% · 0% | 0.00 · 0 · – · – |
| 3% (est.) | 2024→oggi | 0.11 · 0.18 · 75% · 100% | 0.09 · 0.17 · 67% · 67% |
| 3% (est.) | ultimi 12 mesi | 0.17 · 0.19 · 100% · 100% | 0.17 · 0.3 · 50% · 50% |
| 5% (est.) | 2021→oggi | 0.37 · 0.61 · 15% · 19% · 2/4 | 0.17 · 0.36 · 33% · 33% · 4/5 |
| 5% (est.) | 2021–23 | 0.31 · 0.53 · 0% · 0% | 0.03 · 0.06 · 0% · 0% |
| 5% (est.) | 2024→oggi | 0.43 · 0.67 · 27% · 33% | 0.31 · 0.63 · 36% · 36% |
| 5% (est.) | ultimi 12 mesi | 0.25 · 0.28 · 67% · 67% | 0.58 · 1.05 · 14% · 14% |

Quota base (ora qualsiasi in posizione, stop toccato entro 24/72h): BTC 0%/1%, ETH 0%/1%.

### 3 · Movimento forte (avvisi/mese unione 1h+4h; tra parentesi solo 1h / solo 4h; quota notturna dell'unione)

| k | Periodo | BTC | ETH |
|---|---|---|---|
| 2 | 2021→oggi | 31.63 (29.40 / 17.08) · notte 30% | 31.79 (29.17 / 17.11) · notte 31% |
| 2 | 2021–23 | 30.44 (28.24 / 16.01) · notte 32% | 30.97 (28.27 / 16.79) · notte 33% |
| 2 | 2024→oggi | 32.86 (30.58 / 18.17) · notte 29% | 32.63 (30.10 / 17.43) · notte 30% |
| 2 | ultimi 12 mesi | 32.77 (30.35 / 17.60) · notte 31% | 30.27 (27.77 / 17.76) · notte 30% |
| 2.5 | 2021→oggi | 19.81 (18.32 / 10.29) · notte 29% | 19.85 (18.20 / 9.77) · notte 32% |
| 2.5 | 2021–23 | 18.68 (17.23 / 9.51) · notte 31% | 19.15 (17.12 / 9.62) · notte 33% |
| 2.5 | 2024→oggi | 20.97 (19.43 / 11.10) · notte 27% | 20.57 (19.31 / 9.93) · notte 30% |
| 2.5 | ultimi 12 mesi | 19.76 (18.10 / 11.17) · notte 29% | 20.26 (18.85 / 10.59) · notte 32% |
| 3 | 2021→oggi | 12.76 (11.90 / 6.25) · notte 29% | 12.63 (11.46 / 6.12) · notte 32% |
| 3 | 2021–23 | 12.06 (11.31 / 5.73) · notte 32% | 12.09 (11.09 / 6.03) · notte 33% |
| 3 | 2024→oggi | 13.46 (12.49 / 6.79) · notte 26% | 13.18 (11.84 / 6.22) · notte 30% |
| 3 | ultimi 12 mesi | 13.34 (12.43 / 7.17) · notte 29% | 14.01 (12.68 / 7.17) · notte 33% |
| 3.5 | 2021→oggi | 8.45 (7.90 / 3.70) · notte 29% | 8.10 (7.46 / 3.84) · notte 32% |
| 3.5 | 2021–23 | 7.73 (7.37 / 3.50) · notte 31% | 7.98 (7.37 / 3.86) · notte 31% |
| 3.5 | 2024→oggi | 9.19 (8.44 / 3.91) · notte 28% | 8.22 (7.56 / 3.82) · notte 32% |
| 3.5 | ultimi 12 mesi | 9.26 (8.42 / 3.84) · notte 31% | 9.42 (8.51 / 4.92) · notte 34% |
| 4 (est.) | 2021→oggi | 5.94 (5.41 / 2.59) · notte 31% | 5.77 (5.31 / 2.49) · notte 32% |
| 4 (est.) | 2021–23 | 5.70 (5.20 / 2.64) · notte 32% | 5.61 (5.14 / 2.53) · notte 32% |
| 4 (est.) | 2024→oggi | 6.19 (5.62 / 2.54) · notte 30% | 5.93 (5.48 / 2.45) · notte 33% |
| 4 (est.) | ultimi 12 mesi | 6.34 (5.92 / 2.42) · notte 36% | 6.59 (6.00 / 2.92) · notte 34% |
| 5 (est.) | 2021→oggi | 3.22 (2.96 / 1.22) · notte 31% | 2.72 (2.53 / 1.10) · notte 31% |
| 5 (est.) | 2021–23 | 3.31 (2.97 / 1.36) · notte 32% | 2.47 (2.33 / 1.11) · notte 30% |
| 5 (est.) | 2024→oggi | 3.14 (2.94 / 1.08) · notte 30% | 2.97 (2.74 / 1.08) · notte 31% |
| 5 (est.) | ultimi 12 mesi | 3.42 (3.25 / 1.25) · notte 27% | 3.67 (3.59 / 0.92) · notte 32% |
| 6 (est.) | 2021→oggi | 1.66 (1.59 / 0.51) · notte 33% | 1.44 (1.39 / 0.51) · notte 34% |
| 6 (est.) | 2021–23 | 1.81 (1.75 / 0.61) · notte 32% | 1.36 (1.33 / 0.50) · notte 31% |
| 6 (est.) | 2024→oggi | 1.51 (1.43 / 0.40) · notte 34% | 1.51 (1.45 / 0.51) · notte 38% |
| 6 (est.) | ultimi 12 mesi | 1.58 (1.50 / 0.42) · notte 26% | 1.83 (1.83 / 0.33) · notte 32% |

### 4 · Rottura di livello (avvisi/mese · rientri entro 5 giorni · quota notturna)

| Variante | Periodo | BTC | ETH |
|---|---|---|---|
| C2 | 2021→oggi | 5.46 · 78% · 40% | 5.12 · 81% · 29% |
| C2 | 2021–23 | 3.92 · 73% · 41% | 3.39 · 80% · 28% |
| C2 | 2024→oggi | 7.05 · 81% · 39% | 6.90 · 82% · 30% |
| C2 | ultimi 12 mesi | 8.01 · 77% · 34% | 8.76 · 88% · 30% |
| M03 | 2021→oggi | 4.74 · 68% · 31% | 4.31 · 69% · 30% |
| M03 | 2021–23 | 3.36 · 62% · 32% | 2.72 · 69% · 37% |
| M03 | 2024→oggi | 6.16 · 71% · 31% | 5.93 · 69% · 26% |
| M03 | ultimi 12 mesi | 6.92 · 67% · 34% | 7.59 · 77% · 22% |
| C2oM | 2021→oggi | 5.46 · 79% · 39% | 5.12 · 81% · 30% |
| C2oM | 2021–23 | 3.92 · 74% · 41% | 3.39 · 80% · 30% |
| C2oM | 2024→oggi | 7.05 · 82% · 38% | 6.90 · 82% · 30% |
| C2oM | ultimi 12 mesi | 8.01 · 79% · 35% | 8.76 · 88% · 30% |
| grezzi | 2021→oggi | 5.80 · 83% · 40% | 5.41 · 86% · 26% |
| grezzi | 2021–23 | 4.20 · 80% · 48% | 3.59 · 84% · 29% |
| grezzi | 2024→oggi | 7.45 · 85% · 36% | 7.27 · 87% · 25% |
| grezzi | ultimi 12 mesi | 8.51 · 82% · 37% | 9.09 · 93% · 28% |

### Regola anti-rumore (soglie scelte, BTC + ETH insieme)

| Periodo | avvisi/mese | /settimana | per tipo /mese | giorni con avvisi | giorni > 4 | max/giorno | notte | messaggi con notte silenziosa | giorni > 4 messaggi |
|---|---|---|---|---|---|---|---|---|---|
| 2021→oggi | 6.43 | 1.48 | formazione 0.38, movimento 5.94, stop 0.11 | 279/2162 | 6 | 8 | 29% | 416 (da 457) | 4 |
| 2021–23 | 6.23 | 1.43 | formazione 0.36, movimento 5.78, stop 0.08 | 136/1095 | 5 | 6 | 30% | 202 (da 224) | 3 |
| 2024→oggi | 6.65 | 1.53 | formazione 0.4, movimento 6.1, stop 0.14 | 143/1067 | 1 | 8 | 29% | 214 (da 233) | 1 |
| ultimi 12 mesi | 7.76 | 1.78 | formazione 0.42, movimento 7.09, stop 0.25 | 54/365 | 0 | 4 | 29% | 86 (da 93) | 0 |

Scelte preregistrate calcolate dallo script: {"formazione": "FD", "stop": 0.02, "movimento": 5.0, "movimento_estensione": true, "rottura": null, "rottura_solo_contesto": false}

## Lettura
- **Avviso 1.** Prima della domenica la proiezione cambia spesso idea: le varianti precoci (F0–F24) anticipano di 2–4 giorni ma
  sbagliano 1 volta su 2–3 (precisione 50–75%, nel 2021–23 38–67%). FV (da venerdì 20:00 UTC, ≥ 6 ore) arriva al 74–76% con
  ~40–50 ore di anticipo ma scende al 58–67% nel 2021–23. La regola preregistrata sceglie **FD** (domenica 20:00 UTC, parità di
  copertura con FV, vince la più tardiva): precisione 100% in entrambi i periodi, copertura BTC 14/14, ETH 13/15 (mancati
  ETH 27/03/2022 e 08/11/2026: la condizione si è formata nelle ultime 4 ore). Frequenza ~1 ogni 5 mesi per asset.
- **Avviso 2.** Dal 2021 gli stop/trailing di W3.2 sono scattati 4 volte su BTC e 5 su ETH; in 7 casi su 9 la chiusura
  oraria prima del tocco era a più del 2% (fino all'8%: 17/08/2023, 10/10/2025 crollo di un'ora). Con X = 2%: 8 avvisi in 6 anni
  (BTC 7, ETH 1), 4 seguiti dal tocco entro 24 ore (base: 0,3–0,5% delle ore in posizione), 2 stop veri su 9 preavvisati. Utile
  quando arriva, ma copre poco: non sostituisce l'avviso "stop toccato" del tool.
- **Avviso 3.** I rendimenti orari hanno code grasse: 3σ dà 12–13 avvisi al mese, 3,5σ 8–9. k = 5 dà 3,2 (BTC) e 2,7 (ETH)
  al mese, stabile fra 2021–23 e 2024–oggi e negli ultimi 12 mesi (3,4/3,7). Il 4h aggiunge poco all'1h (unione ≈ 1h + 10%).
  Notturni ~31%.
- **Avviso 4.** I livelli di struttura sono fitti (fasce del 3,2% su tutta la storia): una rottura oraria confermata capita 4–5
  volte al mese per asset e raddoppia negli ultimi 12 mesi; 7 volte su 10 il prezzo richiude dall'altra parte entro 5 giorni.
  Coerente con la nota del tool sulle rotture giornaliere (33 rientri su 63). Nessuna variante rispetta ≤ 4 al mese su
  entrambi gli asset → non si attiva (resta la mappa in dashboard).
- **Anti-rumore.** Il totale è dominato dal movimento forte (5,9 su 6,4 al mese). Giorni con più di 4 avvisi: 6 su 2.162 (max 8,
  il giorno di un crollo); con la notte silenziosa 23–07 i messaggi scendono da 457 a 416 e i giorni oltre 4 da 6 a 4. Un tetto
  di 4 messaggi al giorno (il resto in un riepilogo) toccherebbe meno di un giorno l'anno.

## SOGLIE RACCOMANDATE
```
[formazione_w32]
attivo: si
regola: FD
controllo: domenica 20:00 UTC (una sola valutazione)
condizione: W3.2 flat (nessuna posizione, nessun ingresso/uscita in sospeso) e preview.outcome(f, ultima_chiusura_oraria, 0) in {long, short}
max_avvisi: 1 per asset per settimana
frequenza_attesa_mese_per_asset: 0.2
precisione_storica: 1.00 (BTC 14/14, ETH 13/13)
copertura_storica: BTC 14/14, ETH 13/15
anticipo_ore: 4
preavviso_venerdi_FV: non attivare (precisione 0.74-0.76, 0.58-0.67 nel 2021-23)

[stop_vicino]
attivo: si
distanza_max_pct: 2.0
livello: weekly.check_intraday (trailing/stop del modello; con ingresso in sospeso max(stop piano, apertura - 2.5 ATRw))
condizione: chiusura oraria dal lato giusto e 0 < distanza <= 2%; nessun avviso se la candela ha gia toccato il livello
pausa_ore: 12 per (posizione, livello arrotondato al dollaro)
frequenza_attesa_anno_per_asset: BTC 1.2, ETH 0.2
toccato_entro_24h: 4/8 (base 0.3-0.5%)
stop_veri_preavvisati_72h: 2/9

[movimento_forte]
attivo: si
k: 5
sigma: dev. std dei rendimenti log orari delle 720 ore precedenti (candela corrente esclusa, minimo 600)
evento_1h: |r_1h| > k*sigma
evento_4h: |r_4h| > k*sigma*2
pausa_ore: 6 per asset e direzione (comune a 1h e 4h)
frequenza_attesa_mese: BTC 3.2, ETH 2.7 (ultimi 12 mesi 3.4 / 3.7)
quota_notte: 0.31

[rottura_livello]
attivo: no
motivo: 4.3-5.5 avvisi/mese per asset (7-9 negli ultimi 12 mesi); rientri entro 5 giorni 68-81% (senza conferma 83-86%)
uso: solo mappa in dashboard

[anti_rumore]
notte_silenziosa: 23:00-07:00 Europe/Rome, avvisi raggruppati in un messaggio alle 07:00
tetto_giornaliero_messaggi: 4 (oltre: un riepilogo)
eccezioni_notte: nessuna (avvisi informativi; lo "stop toccato" del tool resta immediato)
frequenza_attesa_totale_BTC_ETH: 6.4 avvisi/mese, 1.5/settimana, ~5.9 messaggi/mese con notte silenziosa
giorni_oltre_4_avvisi: 6 su 2162 (con notte silenziosa 4)
```

## Limiti
- Campioni piccoli: 29 ingressi veri e 9 stop toccati in 6 anni; le precisioni di FD e dello stop vicino si reggono su pochi casi.
- Il flusso perp del giorno prima è assunto disponibile da mezzanotte UTC (dal vivo arriva più tardi o provvisorio da OKX): può
  spostare di qualche ora le varianti precoci, non FD (alla domenica 20:00 il sabato c'è).
- Livelli e stato usano solo candele giornaliere complete (come il tool); dentro la giornata non si aggiornano.
- σ su 30 giorni: dopo un periodo calmo un movimento normale supera 5σ più facilmente (avvisi a grappolo nei risvegli di volatilità).

## Lezione proposta per RESEARCH.md
**Lezione 138 (avvisi informativi)**: con soglie tarate sulla frequenza dal 2021, solo tre avvisi restano silenziosi e utili:
conferma di un ingresso W3.2 alla domenica 20:00 UTC (100% di precisione, ma solo 4 ore di anticipo: prima di venerdì la
proiezione sbaglia 1 volta su 3–2), stop vicino al 2% (raro: gli stop di W3.2 scattano su crolli improvvisi, 7 su 9 senza
preavviso) e movimento orario oltre 5σ (≈ 3 al mese per asset; le code grasse rendono 3σ inutilizzabile, 12 al mese). Le rotture
orarie dei livelli di struttura sono rumore (4–9 al mese, 70–80% di rientri entro 5 giorni): restano mappa, non avviso.
