# Schemi nei tocchi Dwell (scritto il 25/12/2026, prima dei risultati)
Richiesta dell'utente: ricreare tutti i setup passati con le regole del pannello «Prossimi setup», vedere com'è andata, imparare un algoritmo per i prossimi («sono dei pattern sempre uguali, vanno determinati»).
**Archivio**: ogni tocco 2018 → 24/12/2026 di un livello del giorno o in memoria (60 giorni), un solo setup per livello ogni 24 ore, come nel pannello. Da sotto short, da sopra long. Piano: ordine unico 0,1% prima del livello, stop 1,5% oltre, obiettivo livello dopo (0,8-6%, altrimenti 2%), costi compresi; riportata anche la scaletta a tre ordini. Si opera BTC; per imparare si usano sei monete (BTC ETH BNB SOL XRP LTC).
**Dati di ogni setup**, tutti noti il minuto prima e girati nel verso dell'operazione: contesto (corsa 1 e 4 ore, 1, 3, 7 giorni, in % e in volatilità; ampiezza; volatilità; VWAP del mese; media 200; posto nel range di 24 ore e 7 giorni; distanza del livello dopo e di quello oltre; volume e compratori/venditori 1 e 24 ore; livello del giorno; numero tondo; giorno e ora) e **forma del percorso**: 24 punti orari dell'ultimo giorno e 20 punti ogni 6 ore degli ultimi 5 giorni, divisi per la volatilità.
**Cinque metodi** (nessuna variante dopo i risultati):
1. *Famiglie di forma*: 12 gruppi di percorsi (k-means); si operano quelli che nel passato hanno media positiva con t ≥ 2.
2. *Regole a coppie*: ogni dato in tre fasce, tutte le condizioni singole e a coppie; valgono quelle con ≥150 casi, t ≥ 3 e media positiva in almeno il 70% degli anni passati; si opera se ne vale almeno una.
3. *Alberi*: LightGBM poco profondo su tutti i dati.
4. *Simili*: media dei 200 setup passati più simili (contesto + forma).
5. *Unione*: media dei posti in classifica di 3 e 4.
Metodi 3-5: si opera il 7% migliore, soglia presa sul passato lasciando fuori un anno alla volta (e voto > 0 per 3 e 4).
**Prova onesta**: per ogni anno 2021-26 si riaddestra solo su operazioni già chiuse prima del 1° gennaio. Una posizione alla volta, rischio 0,5%, 60.000 $.
**Promozione** se tutte: utile 2021-26 maggiore della regola «forte» (livello del giorno e corsa ≥3%) negli stessi anni, utile sia nel 2021-23 sia nel 2024-26, calo ≤10%, almeno 4 anni su 6 positivi, p < 0,05 dopo Holm (m = 5) contro la stessa procedura su livelli spostati a caso (40 serie, su tutte e sei le monete).
**Descrittivi**: esiti per grado, anno, verso, moneta; stabilità di ogni condizione (correlazione fra media 2018-21 e 2022-26): dice se gli «schemi sempre uguali» esistono. Già noto (lezioni 174-181): i tocchi in media perdono i costi, il voto lineare e ad alberi su BTC+ETH dà p 0,195. Di nuovo qui: sei monete, forma del percorso, livelli in memoria col piano del pannello, regole a coppie.
