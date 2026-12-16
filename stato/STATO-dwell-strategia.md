# STATO — Strategia propria dai Dwell Levels + tutti i livelli nel Grafico

**Stato:** COMPLETATO
**Avvio:** 16/12/2026 · Modello consigliato: Opus, effort high · Autonomia: tutto A

## Prompt originale
1) «Ok io vorrei nel grafico all'attivazione del selettore, apparire tutti i livelli dwell. Fai anche uno studio su questi livelli,
sembra che Chento utilizzi questi livelli per fare long e short. Va analizzato»
2) «No. Non voglio darti altri trade di lui. Dobbiamo formare una nostra strategia partendo dai dwell level. Studiamo un algoritmo
profittevole, compariamolo e naalizziamo i dati.» → «Procedi»

## Decisioni (default A)
- Grafico: con l'interruttore acceso, oltre ai livelli di oggi (linee DW) e ai tratti dei giorni passati, le ZONE STORICHE (fasce 1%,
  ≥ 20 giorni in lista, somma dal 2020) come linee intere su tutto il grafico, intensità/spessore secondo i giorni; mirino: prezzo e giorni.
- Studio research/dwell_strategia/: famiglia di algoritmi fissata prima (rimbalzo al livello con ordine o con conferma, rottura,
  livelli + trend settimanale W3.2, livelli + flusso perp funding/OI, livelli storici vs 10 giorni, soglie 20/40/80 giorni), long e short,
  BTC+ETH 15m dal 2020, costi e funding; confronto con buy & hold, W3.2, livelli casuali su tutto l'intervallo, ingressi casuali; Holm,
  senza i 3 migliori, vicini, errore standard dell'R, sviluppo/prova come research/dwell_levels. Attesa a priori: respinta.
- Grafico pubblicato appena verificato, senza aspettare lo studio. Nessun trade di Chento nel confronto.

## Step
1. [x] Grafico: zone storiche (run 49770105093, verificato 16/12; da correggere: mirino tagliato a 400 px) (agente radar-ui) + test + suite + render + deploy + verifica
2. [x] PREREG + codice dello studio (agente radar-ricerca), commit prima della fase 2
3. [x] Fase 2 (18/18 respinte, commit dopo l esecuzione) una sola volta
4. [x] Revisione indipendente (radar-review) + lezione 150 in RESEARCH.md dopo la 149
5. [x] Risposta all'utente con confronto e verdetto

## Prossima azione
Step 1 e 2 in parallelo.
