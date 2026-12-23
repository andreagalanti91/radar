# Balzo del 22/12/2026 · risultati
**In breve.** Il balzo è partito da una notizia: prima non c'erano volumi, posizioni o book insoliti. Dodici cicli di studio (12 monete dal 2021, 20 monete nuove, spot 2018–2020, book dal 2023) dicono che questi movimenti **si possono vedere in fretta, non prevedere né sfruttare**. Nessuna strategia passa; un solo indizio resta da seguire sulla carta (strappo in salita, 4 ore). Il prodotto utile è la sentinella (`radar/sentinella.py`), che il 22/12 avrebbe avvisato 4 minuti dopo la partenza.

## Cronaca (UTC; in Italia un'ora in più)
| Ora | Fatto |
|---|---|
| 17:00–19:49 | niente di insolito su volumi, posizioni e liquidazioni |
| 19:50 | ZEC parte: 602 → 637 $ in 5 minuti |
| 19:54 | la sentinella avrebbe avvisato su ZEC a 639 $ («strappo») |
| 20:25 | BTC parte, 35 minuti dopo ZEC: 45.561 → 46.602 $ in 5 minuti; perp OKX 305 M$ contro 7–25 |
| 20:29 | avviso su BTC a 46.545 $; volume 18 volte il normale, 69% acquisti a mercato, 4,5 M$ di short liquidati |
| 22:20 | massimo della serata: BTC 49.300 $ (+8,6% dalle 19:49), ZEC +38% |

Open interest BTC in monete −4%, ZEC −10% nella prima mezz'ora: all'inizio hanno comprato soprattutto gli short che chiudevano. **Causa** secondo i giornali: Anthropic ha pubblicato 222 note di crittografia scritte da Claude; due riguardano Zcash e Bitcoin di fronte ai computer quantistici. Il nesso è dei giornali, coerente con i dati (ZEC per prima). *Trasparenza: questo studio è scritto da Claude, un prodotto di Anthropic; la causa è presa da fonti esterne.*

## Strategie provate (rischio 1% per operazione, costi e funding inclusi)
| Regola | Operazioni | R medio | PF prova | p | Esito |
|---|---:|---:|---:|---:|---|
| B1 rincorri il balzo | 1.478 | +0,06 | 1,10 | 0,16 | no: zero a costi doppi e con 5 minuti di ritardo; calo −16% |
| B2 solo se compra lo spot | 635 | −0,03 | 0,88 | 0,68 | no |
| B3 solo se è ricopertura di short | 571 | 0,00 | 0,94 | 0,52 | no |
| B4 compra il ritracciamento | 819 | −0,05 | 0,91 | 0,76 | no |
| B5 parte un'altra moneta, compra BTC | 426 | −0,01 | 0,98 | 0,62 | no |
| B6 partono in tre, compra BTC | 86 | +0,12 | 1,28 | 0,22 | no: 48 operazioni in prova, 6 vicini su 8, effetto indistinguibile dal caso |
| B7 vendi il balzo | 1.478 | −0,16 | 0,78 | 1,00 | no |
| Vendi il crollo | 2.504 | −0,14 | 0,72 | 1,00 | no |
| Ciclo 4 · compra il crollo | 3.440 su 20 monete nuove | −0,02 | 0,97 | 0,64 | no; 2018–2020 −0,01 |
| Ciclo 5 · volume a prezzo fermo, entra dove rompe | 1.148 in prova | +0,05 | 1,10 | 0,20 | no: −0,02 a costi doppi |
| Ciclo 8 · uscire da W3.2 se l'allarme è contrario | 351 allarmi | – | – | 0,67 | no: dopo l'allarme la posizione fa +0,5% in 24 h (a caso +0,2%) |

Il ciclo 4 insegna: sulle 12 monete il rimbalzo dopo un crollo sembrava solido (+1,0% in 24 ore in entrambi i periodi). Veniva da poche settimane; sui dati mai visti non c'era.

## Si vede prima?
- **Probabilità:** volumi e perp indicano i momenti in cui un'accensione nell'ora dopo è circa 11 volte più probabile, ma si passa solo dallo 0,3% al 3,7%. Comprare lì: −0,13% a un'ora, circa zero a 4 ore.
- **Order book:** aggiunto agli altri dati non migliora la previsione (AUC 0,747 contro 0,757 la logistica, 0,768 contro 0,765 gli alberi). Muri, lato sottile e squilibrio non dicono il verso (p corretti 0,37–0,43).
- **Preavvisi:** book svuotato e volume insolito a prezzo fermo sembravano forti (3,8 e 3,6 volte). A pari agitazione dell'ultima ora scendono a 1,6 e 1,2: dicevano soprattutto che il mercato era già nervoso.
- **Dopo l'allarme:** prosegue o torna indietro quasi alla pari (AUC 0,524).

## Sentinella
Punteggio = movimento a 5 minuti (in unità di volatilità giornaliera) × √(volume rispetto al normale), nei due versi. Due soglie, tarate sulla frequenza: circa 8 avvisi al mese per verso e moneta, di cui circa 2 «strappi».
| Prova 07/2024 → 12/2026 (BTC, ETH, SOL, ZEC) | |
|---|---:|
| Balzi visti prima di metà strada (un balzo = 1,5 volte la volatilità giornaliera in 4 ore) | 48% |
| Movimento che resta all'avviso, quando lo vede in tempo (mediana) | 60% |
| Dopo un avviso normale: prosegue / torna indietro | 40% / 37% |
| Dopo uno strappo: prosegue / torna indietro | 47% / 45% |
| La stessa cosa con il solo prezzo a 30 minuti (nessun volume) | 49,5% |

Metà dei balzi sfugge o arriva tardi: chi sale piano non fa scattare un allarme a 5 minuti. Il volume **non** migliora la copertura; serve a spiegare l'avviso.
**Lettura ogni 20 secondi** invece che a minuto chiuso: +7% di avvisi (BTC e ZEC, 09–11/2026), soglie invariate.

**Convalida su 28 monete mai usate per tarare l'allarme (ciclo 9):** confermata. Balzi visti in tempo 43,3% (avvisi a caso 3,0%), 7,4 avvisi al mese per moneta e verso, 24,9% dentro un vero balzo.

**Comprare lo strappo in salita e tenere 4 ore (cicli 10 e 11):** l'unico indizio della notte, non una strategia. Netto medio +0,75% su 28 monete fino a giugno 2024 e +0,80% su BTC, ETH, SOL, ZEC (p < 0,001), contro −0,1% di acquisti a caso. Ma nel 2018–2020 p 0,060, su BTC da solo p 0,23 e con stop, rischio 1% e 3 posizioni al massimo resta +0,8% l'anno (p 0,096, calo −8,9%). Si segue sulla carta: la sentinella registra il rendimento a 4 ore di ogni avviso.

**Order book ogni 10 secondi, raccolto dal vivo (ciclo 12):** BTC e ZEC, 2.364 letture in una notte. Lo squilibrio fra acquisti e vendite in attesa non indica il verso a 1 o 5 minuti (correlazioni fra −0,02 e +0,06, p Holm 1).

**Le discese lente non fanno scattare l'allarme:** nella notte ZEC è sceso da 835 a 702 $ in meno di 8 ore senza superare il 62% della soglia. È voluto: misura i movimenti a 5 minuti.

**Confluenze anomale e prime 50 (ciclo 13, 57 monete, 28 mai usate per tarare):** nove anomalie insieme (prezzo, volume a 5 minuti e a un'ora, volume e flusso spot, posizioni aperte, rottura delle 24 ore, altre monete, funding). A parità di avvisi, scegliere per numero di confluenze è peggio del punteggio movimento × √volume: 51% dentro un vero balzo contro 62% (−10,6 punti [−19,0; −1,7]). A prezzo fermo, 4 anomalie insieme danno un balzo entro 4 ore nel 18,8% dei casi contro 10,9% di minuti altrettanto agitati (1,72 volte [1,36; 2,14]): sotto la soglia di 2 fissata prima, si registra e non si manda. Su BTC, ETH e le altre 10 grandi nessun vantaggio (1,07). Prodotto: `radar/confluenze.py`.

**Limiti.** La versione finale è scelta a mano (ciclo 6) sapendo già com'era andato il 22/12: quel giorno non la convalida. Le soglie sono ricontrollate su un anno di OKX, la fonte dal vivo. Il messaggio usa il book OKX, lo studio quello di Binance. Dicembre non ha funding nell'archivio mensile. Gli orari scritti nei PREREG sono approssimati al minuto: fanno fede i commit.

File: `PREREG.md`, `PREREG-2.md` (sentinella, cicli 1–3 e 6–12), `PREREG-3.md` (cicli 4 e 5), `*_risultati.txt`, `regole.txt`, `previsione.txt`. Riprodurre: `scarica` dall'archivio Binance, poi `run.py`, `run_c.py`, `ciclo*.py`, `fonte_viva.py`, `rivivi.py`.
