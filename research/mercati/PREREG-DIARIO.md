# Diario dei range · PREREGISTRAZIONE (02/01/2027)
Scritta prima di vedere qualunque esito. Richiesta dell'utente: migliorare Mercati prendendo come base la lettura dei range di Popeye e tenere un diario che annota gli eventi prima dell'esito. Regole nostre
(`radar/diario_range.py`, range di `radar/mercati.py` invariato); nessun parametro riservato agli abbonati. Non è una strategia proposta: la stessa idea, in altre forme, è già stata respinta (Lezioni 158, 159, 163).

## Eventi
- **Uscita**: prima chiusura oraria oltre un bordo, venendo da dentro. I bordi sono quelli noti un'ora prima e restano fissi.
- **Rientro**: prima chiusura di nuovo dentro, entro 7 giorni.
- **Operazione di prova dal rientro**: verso il bordo opposto, stop all'estremo toccato durante l'uscita, al massimo 7 giorni; nella stessa candela vince lo stop; costi 0,2% andata e ritorno.
- Un solo evento aperto per mercato.

## Storia (una sola esecuzione, `diario_storia.py`)
Binance spot a 1 ora, 01/2024 → 12/2026. Ogni settimana le 45 crypto più scambiate di allora, comprese quelle poi tolte dalla quotazione; un evento conta solo se la moneta era nell'elenco in quel momento. Sezione BTC a parte.

## Ipotesi (3), una coda
1. **Uscita, 1 giorno**: il prezzo prosegue nel verso dell'uscita più dei costi (0,2%).
2. **Uscita, 7 giorni**: lo stesso a 7 giorni.
3. **Rientro**: l'operazione di prova guadagna, al netto dei costi.

Unità: il giorno (media di tutti gli eventi di quel giorno, perché le monete si muovono insieme). Valore p da 10.000 ricampionamenti a blocchi di 28 giorni con eventi; Holm su 3.
- **Utile**: Holm < 0,05 e media positiva nel 2024, nel 2025 e nel 2026. **Ipotesi**: positiva nei tre anni. **Non aiuta**: il resto.
- Attesa dichiarata: nessuna utile.
- Si riportano anche: numero, % in utile, risultato medio, e per BTC il conto da 60.000 $ (tutto il conto a ogni operazione, leva 1x) con il calo massimo a operazione chiusa, per anno.

## Dal vivo
Parte alla pubblicazione. Conta solo ciò che è stato scritto entro 6 ore dall'evento, sulle crypto dell'elenco. Nessun giudizio prima di 100 casi e 60 giorni diversi. Gli eventi precedenti all'avvio non entrano nei conti.
Qualunque esito resta informazione: nessun segnale, nessun avviso, W3.2 e Infraday non cambiano.

## Impronte SHA-256
    9d02494fcef8fa5b737e427bd3b3855ea9b1055e9b3f858e8847c00c0401cff8  radar/diario_range.py
    ab50347f736d6df2d80f72b57489e2b973ab39ff15cbf889b64e9604e8f4f556  research/mercati/diario_storia.py
