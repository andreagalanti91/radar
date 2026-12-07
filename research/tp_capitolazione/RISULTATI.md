# Presa di profitto parziale su un evento di eccesso a favore · W3.2 BTC ed ETH · risultati (07/12/2026)

PREREG.md (commit 8943faa, codice incluso). Dati congelati fino al 06/12/2026, 10.000 $, 1x, costi di W3.2. Revisione
separata non ancora fatta.

## Verdetto
**Nessuna variante passa: 0 su 11.** Il criterio 1 (finale non peggiore in BTC P1, BTC P2 ed ETH P2) fallisce sempre.
Fallisce anche quando si toglie il trade aperto, e i vicini non lo soddisfano mai. W3.2 resta invariata.

Nei LONG, dopo un evento di eccesso il prezzo in mediana continua nella direzione del trade: vendere in quel momento taglia la
coda che fa il rendimento (stessa conclusione delle lezioni 73 e 109). Nei SHORT è il contrario: nei 3 casi chiusi il prezzo è
rimbalzato entro una settimana (vedi paragrafo Short). Correzione dalla revisione indipendente del 07/12.

Il placebo è sotto 0,10 per V1–V4, V7 e V8, ma va letto bene. Le varianti sono peggiori di W3.2; la stessa vendita fatta
in un giorno casuale dello stesso trade è ancora peggiore. Quindi l'evento è un momento di vendita meno cattivo del caso,
non un miglioramento rispetto a non vendere. Il p basso è in parte meccanico: il giorno casuale può cadere già al 2° giorno
del trade, prima di qualsiasi corsa, e vendere presto nei trade vincenti costa di più; dice solo che vendere dopo una corsa costa
meno che vendere in un giorno qualsiasi, non che l'evento porti informazione.

## Tabella (finale in $ · DD giornaliero % · CAGR/DD)
Curva continua dal 2018 (ETH da 09/2019). Ogni finestra riparte da 10.000 $.

**Con il trade aperto** (short BTC ed ETH valutati alla chiusura del 06/12):

| Variante | BTC P1 2018–20 | BTC P2 2021→ | ETH P2 2021→ | WR BTC P2 | Trade con evento (BTC+ETH) | p placebo | Criteri |
|---|---|---|---|---|---|---|---|
| Buy & hold | 21.046 · −81,2 · 0,35 | 16.020 · −76,6 · 0,11 | 19.406 · −79,3 · 0,15 | – | – | – | – |
| **W3.2** | **25.142 · −37,3 · 0,97** | **114.524 · −21,1 · 2,41** | **42.847 · −27,5 · 1,01** | 93% | – | – | – |
| V1 A1,5 vendi 25% | 21.587 · −34,7 · 0,84 | 102.998 · −21,1 · 2,28 | 46.521 · −27,5 · 1,08 | 93% | 15 | 0,040 | solo 5 |
| V2 A1,5 vendi 50% | 18.379 · −31,5 · 0,72 | 91.484 · −21,1 · 2,14 | 50.284 · −27,5 · 1,14 | 93% | 15 | 0,032 | solo 5 |
| V3 A2,0 vendi 25% | 25.225 · −33,5 · 1,08 | 104.227 · −21,1 · 2,29 | 42.847 · −27,5 · 1,01 | 93% | 6 | 0,001 | solo 5 |
| V4 A2,0 vendi 50% | 25.146 · −30,4 · 1,18 | 94.214 · −21,1 · 2,18 | 42.847 · −27,5 · 1,01 | 93% | 6 | 0,003 | solo 5 |
| V5 B3 vendi 25% | 21.062 · −34,7 · 0,81 | 96.771 · −21,1 · 2,21 | 38.113 · −27,5 · 0,92 | 93% | 16 | 0,565 | – |
| V6 B3 vendi 50% | 17.394 · −31,6 · 0,64 | 80.145 · −21,1 · 1,99 | 33.317 · −27,5 · 0,82 | 93% | 16 | 0,556 | – |
| V7 B4 vendi 25% | 21.179 · −34,7 · 0,82 | 108.567 · −21,1 · 2,34 | 38.921 · −27,5 · 0,94 | 93% | 11 | 0,046 | solo 5 |
| V8 B4 vendi 50% | 17.646 · −31,6 · 0,66 | 101.943 · −21,1 · 2,27 | 35.164 · −27,5 · 0,86 | 93% | 11 | 0,041 | solo 5 |
| V9 A2,0 trailing 1,5 | 27.546 · −31,3 · 1,29 | 99.762 · −21,1 · 2,24 | 42.847 · −27,5 · 1,01 | 94% | 6 | 0,388 | – |
| V10 B4 trailing 1,5 | 22.535 · −31,3 · 0,99 | 91.877 · −25,1 · 1,81 | 34.826 · −34,2 · 0,69 | 88% | 11 | 0,713 | – |
| V11 A2,0 25% + rientro | = V3 (rientro mai scattato) | 104.227 · −21,1 · 2,29 | 42.847 · −27,5 · 1,01 | 93% | 6 | 0,163 | – |

**Senza il trade aperto** (dati tagliati al 15/11 per BTC e al 08/11 per ETH):

| | W3.2 | V1 | V2 | V3/V11 | V4 | V5 | V6 | V7 | V8 | V9 | V10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BTC P2 finale | **89.330** | 80.135 | 70.996 | 81.091 | 73.115 | 75.290 | 62.197 | 83.878 | 78.019 | 77.815 | 71.665 |
| ETH P2 finale | **33.840** | 36.742 | 39.714 | 33.840 | 33.840 | 29.873 | 25.918 | 30.739 | 27.772 | 33.840 | 27.505 |

- **Riferimento "2021+ partenza flat"** (convenzione del diario): W3.2 BTC 100.606 $ (78.474 $ al 15/11 più il +28% dello
  short aperto), V1–V11 fra 74.016 $ e 97.716 $.
- **IS 2021–23 / OOS 2024→ BTC:** W3.2 38.108 / 30.052 $. Solo V1 e V2 sono appena sopra W3.2 nel 2024→ (30.130 e 30.109 $),
  tutte sotto nel 2021–23.
- **Il DD di BTC P1 migliora con quasi ogni variante** (−30/−35% contro −37,3%), perché si vende metà o un quarto nel long
  del 2019. Ma il finale scende: il guadagno di DD vale quanto rischiare meno (lezione 109).
- **ETH migliora con V1 e V2**, per due trade che W3.2 ha restituito: il long di agosto 2025 (+12 punti log con V2) e lo
  short di novembre 2022 (+6 punti). Su BTC le stesse regole perdono 11–19 punti log nei grandi long del 2019–2021 e del 2024.

## Parte descrittiva (trade.csv, eventi.csv)
- **MFE e restituito.** BTC dal 2018: 23 trade, MFE sulla chiusura mediano +34%, movimento finale mediano +14%, restituito
  mediano 54%. ETH: 16 trade, MFE +32%, finale +11%, restituito 73%.
- **Quanti eventi.** Trade con almeno un evento (BTC+ETH): A1,5 15 · A2,0 6 · B3 16 · B4 11 · C1,5 12 · C2 9. E-B scatta
  spesso già nei primi giorni dei long forti (anche 30 giorni-evento per trade): non è un evento raro.
- **Cosa succede dopo il primo evento** (movimento a favore del trade, mediane a 1/2/4 settimane):

  | Evento | 1 settimana | 2 settimane | 4 settimane | Uscita W3.2 rispetto all'evento |
  |---|---|---|---|---|
  | A1,5 | +2,4% | +5,4% | +4,2% | +4,3% |
  | A2,0 | +2,7% | +11,7% | +8,4% | +4,2% |
  | B3 | +3,3% | +12,8% | +11,3% | +20,0% |
  | B4 | +3,0% | +13,0% | +8,2% | +18,0% |
  | Tutti i giorni dei trade | +0,4% | +0,8% | +0,5% | – |

  Dopo un evento di eccesso il prezzo continua nella stessa direzione più che in un giorno qualsiasi del trade. Il trailing
  di W3.2 esce in mediana oltre il prezzo dell'evento.
- **Short.** Gli eventi A1,5 sui short sono 3 chiusi + 1 aperto. Vendere a metà avrebbe dato +5,0 (BTC 11/2022), +6,8
  (BTC 02/2026), +5,8 (ETH 11/2022) punti log e +0,5 sul trade aperto BTC 12/2026 (al 06/12, provvisorio). Sono 3 casi chiusi,
  notati guardando i risultati: non è una regola. Andrebbe preregistrata a parte e fallirebbe quasi certamente per numerosità (come la lezione 125).

## Caso dicembre 2026 (solo descrizione)
- **BTC.** Short dal 16/11 a 65.285,70 $; ultima chiusura 46.428,74 $ (06/12); trailing 60.631,09 $; MFE intragiornaliero
  +37,5% (minimo orario 40.832,87 $ il 05/12 alle 13:00 UTC). Eventi: A1,5, A2,0 e B3 alla chiusura del 04/12, con ordine
  all'apertura del 05/12 a 45.500 $; B4 alla chiusura del 05/12, con ordine il 06/12 a 43.078 $.
- **Effetto per ora.** Con il prezzo del 06/12, vendere un quarto a 45.500 $ (V1/V3) vale +0,3 punti sul trade. Vendere
  metà a 43.078 $ (V8) vale +1,9 punti. Le regole avrebbero venduto il giorno dopo il crollo del 04/12, non sul minimo delle
  13:00 del 05/12, che nessuna regola su candele chiuse può prendere.
- **ETH.** Short dal 09/11 a 2.125,33 $; ultima chiusura 1.431,96 $; trailing 2.020,30 $. Solo B3 alla chiusura del 05/12,
  con ordine a 1.329,78 $.

## Deviazioni dal PREREG (dichiarate)
1. **Fonte dei dati.** `data/` locale finiva al 02/12, prima della capitolazione. I CSV di `data/` sono stati esportati dal
   ramo `origin/claude/vibrant-brahmagupta-fvv2gh` (commit 1d372e5, 07/12 07:21 UTC; `radar/data.py`, `features.py` e
   `weekly.py` sono identici a HEAD) in una cartella temporanea. `tp_cap_freeze.py` ha avuto un'aggiunta dopo il commit:
   la variabile `SRC` reindirizza `radar.data.DATA_DIR`. La logica non cambia e `data/` non è stata toccata. Un primo
   congelamento al 02/12 è stato sovrascritto prima di qualsiasi risultato (non verificabile da git). **Violazione del PREREG**
   (sez. deviazioni: committare prima di rilanciare): l'aggiunta di `SRC` non è stata committata prima del congelamento; tocca
   solo il percorso dei dati, non i rendimenti, quindi è innocua per il verdetto.
2. **Dati provvisori.** Il perp del 06/12 (BTC ed ETH) viene da OKX (provvisorio); il funding degli ultimi 6 giorni viene da
   Coinalyze, non dall'archivio Binance.
3. **Dati congelati in `.gitignore`** (`research/tp_capitolazione/data/`, ~2,6 MB): si rigenerano con
   `SRC=<export di 1d372e5> CUT=2026-12-06 python3 tp_cap_freeze.py`.
4. **Controllo d'identità superato** senza correzioni: 16 confronti su 4 frame, al centesimo. Nessun bug dell'aggancio.

## Lezione proposta per RESEARCH.md
**Lezione 139**: la presa di profitto parziale su W3.2 condizionata a un evento di eccesso a favore non migliora nulla:
0/11 varianti (research/tp_capitolazione, PREREG 8943faa). Eventi provati: velocità di 1,5–2 ATRw in 3 giorni, oppure
3–4 ATRw dalla EMA21w. Azioni: vendere 25/50%, stringere il trailing a 1,5 ATRw, rientro.
BTC 2021→ 80–109k $ contro 115k (W3.2); senza lo short aperto 62–84k contro 89k; 2018–20 sotto W3.2 tranne V3/V4 (alla pari) e il trailing stretto V9 (un solo trade, il long del 2019).
Nei long dopo questi eventi il prezzo continua (mediana a 2 settimane +5/+13% contro +0,8% di un giorno qualsiasi) e il
trailing esce oltre il prezzo dell'evento: vendere lì taglia la coda. Sui short è il contrario: nei 3 casi chiusi (BTC 11/2022,
02/2026, ETH 11/2022) il prezzo è rimbalzato entro una settimana e W3.2 è uscita 25–41% peggio dell'evento; vendere metà avrebbe
dato +5/+7 punti log per trade. Il caso aperto di dicembre 2026 vale +0,5 punti al 06/12 (provvisorio). Sono 3 casi: è
un'ipotesi da preregistrare (solo short, campione minimo dichiarato), non una regola. Vendere su evento migliora il DD come
rischiare meno e batte solo la vendita in un giorno casuale (placebo p 0,001–0,05, in parte meccanico), non il tenere. Il caso del 05/12/2026: le regole su candele chiuse avrebbero venduto a 45.500 $ o 43.078 $,
non al minimo di 40.833 $. Non riproporre prese di profitto su eventi di prezzo nei trade settimanali senza un'ipotesi nuova
e un campione di short più grande.

## Revisione indipendente (07/12/2026)
Verdetto 0/11 confermato, nessun problema grave; identità con radar.weekly.simulate e assenza di look-ahead riprodotte (troncando
i dati al giorno dopo 31 eventi). Cifre: 78.474 $ di RESEARCH.md = partenza flat 2021 sul frame del tool con dati al 15/11; la curva
continua è più alta di un fattore 1,138 perché al 01/01/2021 è già dentro il long del 14/12/2020; con lo short aperto (+28,2% al
06/12) 78k → 100,6k e 89k → 114,5k. Correzioni applicate: lato short (continuazione solo nei long), p del placebo in parte
meccanico, violazione procedurale di SRC, «3 chiusi + 1 aperto».
