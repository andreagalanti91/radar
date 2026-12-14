# STATO — Scanner: entrate chiare + Breve senza ALC

**Stato:** COMPLETATO
**Avvio:** 14/12/2026

## Prompt originale
Screenshot ATOM short nello scanner («prezzo d'ingresso nel prossimo aggiornamento settimanale», «stop da fissare
all'ingresso»). "Differenze tra scanner e breve · Nello scanner quando entra perché non si visualizza il prezzo di entrata?
Voglio capire in maniera chiara quando ci sono entrate in qualsiasi direzione · Fammi domande se serve · Lo scanner sembra
performare bene voglio utilizzarlo" + "Fai anche analisi successiva se conviene fare un merge tra le due sezioni · Breve non
sembra stia funzionando".
Risposte: 500 $ a posizione (leva 1x); avvisi: solo il riepilogo del lunedì; ALC: «se non c'è niente di utile per lo scanner,
togliere; analizza se conviene».

## Analisi (14/12)
- Breve funziona tecnicamente; dal vivo l'ALC sbaglia: direzione 4/14 (29%), target 4/21, cono a mano 5/24; cono calibrato
  BTC 33/44 (75%, atteso ~80%). Lezione 147: nessun vantaggio, lift 0,89 → nulla di utile per lo scanner → ALC tolto da Breve.
- Merge Scanner/Breve sconsigliato (orizzonti diversi); collegamento: entrate della settimana chiare nello scanner.

## Lavori
1. Scanner: prezzo d'ingresso reale (apertura del lunedì) e stop iniziale appena disponibili; sezione «Entrate e uscite di
   questa settimana» con quantità a 500 $, leva 1x, distanza stop, perdita allo stop. — agente
2. Breve: rimuovere ALC (fasce stimate, bias, percorso, cono a mano, calcolo orario); tenere candele, liquidazioni reali HL,
   livelli chiave, cono calibrato e registro del cono. — agente

## Prossima azione
Attendere gli agenti; suite pulita combinata, deploy con suite verde, verifica sito.

## Chiusura (14/12/2026)
Pubblicato con run 49253631640 (commit a499280b sul ramo di deploy); suite 1679 OK; sito verificato a 400/1280 px chiaro/scuro: Breve rimossa dal menu, scanner solo %, registro segnali, operazioni brevi in Posizioni, selettore Dwell Levels nel Grafico. Lezione 149 in RESEARCH.md. Nota minore aperta: a grafico 1 etichetta Dwell su 5 nascosta per sovrapposizione.
