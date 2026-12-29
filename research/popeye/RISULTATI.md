# Strategia Popeye (range deviation) · RISULTATI (29/12/2026)
**Verdetto: tutte e sei le varianti respinte.** Regole e criteri in `PREREG.md`, salvati prima del lancio (commit 640b845). Numeri completi in `out.txt` e `risultati.json`, operazioni in `operazioni.csv`.

R medio netto per operazione, BTC + ETH, range a 4h e 1h:

| Variante | 2018–2024 | n | Holm | 2025–11/2026 | n | placebo in prova | 10.000 $ dal 2021 | calo massimo |
|---|---|---|---|---|---|---|---|---|
| V1 rientro semplice | −0,29 | 774 | 1 | −0,18 | 219 | −0,21 | 1.731 | 82,7% |
| V2 con conferma sui 15 minuti (MSB) e retest | −0,16 | 460 | 1 | −0,11 | 117 | −0,12 | 6.237 | 39,7% |
| V3 = V2 + trend | +0,10 | 167 | 0,56 | −0,19 | 58 | −0,12 | 10.800 | 18,7% |
| V4 = V2 + volume | −0,17 | 342 | 1 | −0,12 | 86 | −0,09 | 6.438 | 35,6% |
| **V5 regola completa** | **+0,15** | 127 | 0,35 | **−0,12** | 42 | −0,11 | 10.863 | 12,0% |
| V6 nostra, attesa della metà range | +0,03 | 99 | 0,66 | −0,13 | 42 | −0,07 | 10.367 | 13,7% |

## Che cosa dice
- **Il setup da solo non ha vantaggio**: V1 e V2 perdono in entrambi i periodi e non fanno meglio di ingressi casuali con le stesse distanze.
- **La conferma sui 15 minuti riduce il danno** (da −0,29 a −0,16R) ma non lo trasforma in guadagno.
- **Il filtro che conta è il trend di fondo**: è l'unico che porta il 2018–2024 in positivo, con segno che però si inverte nel 2025–26. Il volume da solo non aggiunge nulla.
- V5 a 4h rende +0,44R su 48 operazioni, a 1h −0,06R su 121; ETH +0,33R, BTC −0,14R. Sono tagli guardati dopo: indizi, non prove. Su altre sei monete V5 perde (−0,10R su 435).
- Senza le tre migliori operazioni V5 è negativa sull'intero periodo (−2,9R).
- **Nessuna versione migliorata**: la candidata (V3) non è positiva nella prova finale, quindi per la regola scritta prima non si promuove.

## Limiti
- È la nostra traduzione meccanica. Popeye sceglie a mano quali setup prendere e usa livelli e confluenze che qui non ci sono: il test non misura la sua bravura.
- V1 entra a mercato: quando il prezzo d'ingresso cade vicinissimo allo stop il costo in R esplode (una perdita oltre 100R fra le altre monete). Non tocca V5, che entra al limite.
- Nella prova finale V5 ha 42 operazioni: poche per escludere un vantaggio piccolo, abbastanza per non affermarlo.

## Revisione indipendente (29/12/2026): verdetto confermato
- Le 169 operazioni di V5 ricalcolate con codice separato: zero differenze in ingressi, uscite, R, costi. Nessuno sguardo al futuro.
- Intervallo al 95% dell'R medio di V5, ricampionando i mesi: da −0,11 a +0,45 in sviluppo, da −0,46 a +0,39 in prova. La prova non dimostra che la regola perda: dice che non c'è evidenza che guadagni.
- V5 solo 4h: da −0,04 a +1,04, con 13 operazioni in prova. Idea per dati futuri, non un risultato.
- V1: 28 operazioni con lo stop vicinissimo pesano −78R su −264. Senza, V1 fa −0,22 / −0,10: respinta lo stesso.
- Il placebo estrae ingressi indipendenti mentre 26 operazioni su 169 si sovrappongono: il p di V5 è semmai ottimista.
- Dal vivo servono almeno 1.000 ore di storia a 15 minuti per il 4h; il modulo ne usa 2.880. Riprodotti maggio–novembre 2026: 27 ordini su 27 uguali.

## Dopo il lancio
- Motore corretto prima dell'uso dal vivo: i 15 minuti venivano tagliati all'ultima candela grande completa e la conferma sarebbe arrivata fino a 4 ore tardi. Le 2.533 operazioni del test sono rimaste identiche.
- Riproduzione ora per ora del 2026 con la finestra mobile di 120 giorni usata dal vivo: stesse operazioni del test in tutti i 12 blocchi (39 fra operazioni e ordini annullati).
- V5 gira sulla carta per scelta dell'utente (`radar/popeye.py`), come confronto con le operazioni di Popeye. Nessun effetto su W3.2.
