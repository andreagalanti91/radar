# Uscite ideali per proteggere il profitto di W3.2 · risultati (21/12/2026)

PREREG e codice: 83b8ddb8 · fase 2 eseguita una volta: a0011af1 · revisione indipendente: verdetti confermati, lettura di A08
corretta · lezione 152 in RESEARCH.md.

## Verdetto

**Nessuna delle 38 uscite protegge il profitto di W3.2 meglio di una semplice riduzione del rischio.** 37 respinte, 0 passano,
1 «resta ipotesi (debole, non distinta dal caso)»: A08 META-30G. W3.2 non cambia; nessuna regola nuova entra nel registro sulla
carta (META-30G c'era già e ci resta, senza aspettative).

## Numeri principali (capitale da 10.000 $, calo massimo)

| Campione | W3.2 | A01 metà a +15% | A08 META-30G | C01 metà dopo 13 sett. |
|---|---|---|---|---|
| BTC dal 2021 | 84.820 (−21,1%) | ×0,74 (DD +3,1) | ×1,32 (DD +3,1) | ×1,28 (DD +2,8) |
| ETH dal 2021 | 39.572 (−27,5%) | ×0,78 (DD +2,1) | ×1,30 (DD +2,1) | ×1,14 (DD 0,0) |
| BTC+ETH dal 2021 | 62.196 (−20,2%) | ×0,75 (DD +5,1) | ×1,31 (DD +4,9) | ×1,24 (DD +2,2) |
| BTC dal 2018 | 242.755 (−37,3%) | ×0,53 (DD +6,9) | ×1,24 (DD +6,1) | ×1,34 (DD 0,0) |
| 94 alt (1.733 trade) | 18.042 (−22,2%) | ×0,78 (DD +2,7) | ×0,96 (DD +0,6) | ×1,00 (DD +0,5) |

DD = punti di calo massimo in meno rispetto a W3.2 (positivo = migliore).

Per famiglia (dettaglio in `risultati.txt`):
- **Prese fisse e scalini** (A01–A06): su BTC+ETH costano dal 19% al 35% del capitale, tranne «metà a +30%» (A02: ×1,12 su
  BTC+ETH ma ×0,82 sulle alt); gli scalini e la presa totale con rientro peggiorano anche il calo massimo.
- **Tetto alla restituzione** (B01–B04, B16): sul tutto costa il 17–21% su BTC+ETH e peggiora il calo massimo (fino a −9 punti); sulla metà
  (B03) è neutro su BTC ma costa il 12% su ETH.
- **Uscita veloce EMA10 / MACD** (B05–B08, C07–C08): su BTC/ETH dal 2021 non agisce quasi mai (W3.2 esce prima), effetto nullo.
- **Trailing più stretto** (B09–B12, B15, C09–C10): esce troppo presto e rientra peggio: calo massimo peggiore fino a −9 punti.
- **Opzioni di protezione** (B13–B14): il premio costa il 22–34% del capitale su BTC+ETH; nessuna protezione del calo massimo.
- **Prese in R** (C03–C04): neutre.
- **Regole del registro** (A07, A09): A09 F4-FLOW ×1,25 su BTC+ETH ma ×0,88 sulle alt; A07 F3-M50 ×1,00.

## Perché A08 non è un'uscita migliore (lettura corretta dalla revisione)

1. **Non è un campione nuovo.** META-30G è nata dalla lezione 135 sugli stessi dati BTC/ETH; il ×1,31 non la conferma.
2. **Su BTC/ETH vale quanto vendere metà in un giorno a caso delle stesse operazioni.** Controllo a posteriori del revisore,
   descrittivo e fuori dal PREREG (300 estrazioni): placebo mediano ×1,29 con DD +4,7 contro ×1,31 e +4,9 di A08; p 0,25
   (indipendente) e 0,28 (a blocchi). Per C01: placebo ×1,19 contro ×1,24, p 0,37 e 0,36.
3. **Dipende da poche finestre e dal periodo.** Senza le 3 finestre migliori: BTC21 ×1,07, ETH21 ×1,08, BTC18 ×1,005. Negli anni
   2018–2020 mai visti fa ×0,94. Interventi: 9 su BTC21, 8 su ETH21. Il guadagno è nel 2023–2026.
4. **Sulle alt, l'unico campione nuovo, non regge:** ×0,96; CAGR/DD 0,407 contro 0,429 di W3.2; W3.2 a rischio ridotto allo
   stesso calo massimo fa 17.849 $ contro 17.277 $; placebo p 0,995; Holm p 0,67; entrambi i vicini sotto W3.2.

Cosa si può dire: dal 2021 su BTC/ETH vendere metà di un'operazione lunga che ha già corso ha ridotto il calo massimo di 2–5
punti senza costare capitale, ma lo stesso risultato si ottiene vendendo in un giorno qualunque di quelle operazioni: è un
effetto delle operazioni lunghe del 2023–2026, non di un momento d'uscita ben scelto.

## Controlli

- Riproduzione di W3.2 al centesimo (BTC18, BTC21, ETH21, 94 alt) e dei motori precedenti (`verifica.txt`).
- 26 test verdi, compreso l'assenza di look-ahead per 38 varianti e 76 vicini; su dati sintetici senza effetto 38/38 respinte.
- Conteggi degli esiti come da §10 del PREREG; flag a–k ricalcolati dal revisore per A08, C01, B15, B03, A02: coincidono.
- B05, B06, C07 non agiscono su BTC/ETH dal 2021 (già in `conteggio.txt` prima della fase 2) perché W3.2 esce prima; agiscono
  sulle alt e su BTC 2018–20.
- Il placebo (stesse quote e finestre, giorni casuali tra attivazione e uscita di W3.2) è corretto; il test «stessi giorni =
  variante» passa.
- Deviazioni: nessuna. Il primo lancio della fase 2 non è partito (errore di redirezione della shell, python mai avviato,
  nessun file); `fase2.log` ha una sola intestazione con SHA 83b8ddb8.
- Lacuna di disegno, dichiarata: il placebo su BTC+ETH per le varianti con conferma sulle alt non era nel PREREG; il controllo
  del punto 2 è a posteriori.

## Idee, solo se richieste

1. Registro sulla carta: affiancare a META-30G la stessa metà in un giorno casuale sulle operazioni dal vivo, con criterio
   fissato prima (almeno 6 finestre chiuse).
2. Rifare A08 e C01 una volta, così come sono, su BTC 2014–2017 (unico campione BTC mai visto).
3. Se l'obiettivo è un calo massimo più basso, il confronto onesto è W3.2 con rischio fisso più basso (per esempio 0,20):
   sulle alt nessuna uscita lo batte.
