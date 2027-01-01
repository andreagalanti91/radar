# Conto su carta di Infraday contro le regole degli avvisi (01/01/2027)
Trovato rispondendo all'utente («che strategia di chiusura hai?»). Script di controllo con percorsi di sessione (motore e candele: research/dwell_2026).

| BTC, 60.000 $, rischio 0,5% | 2018-26 | In utile | Calo | 2026 (26 op.) | In utile 2026 | 2025-26 |
|---|---|---|---|---|---|---|
| Conto su carta (radar/infraday.py): stop 1,5% dall'ingresso, obiettivo sul livello | 84.457 | 47,3% | 8,9% | 58.903 | 42% | 59.076 |
| Avvisi e pagina (radar/setup_dwell.py): stop 1,5% oltre il livello, obiettivo 0,1% prima | 85.532 | 50,4% | 7,0% | 59.977 | 50% | 59.684 |

I backtest citati dal 26/12 (lezioni 184, 187, 195; Diario: 85.532, 59.977, 60.254, 101.925) usano le regole degli avvisi; il conto su carta è rimasto a quelle del 25/12.
Correzione proposta, NON applicata: portare radar/infraday.py alle regole degli avvisi (cambia i dati del conto su carta, serve il sì dell'utente). Anche RIF in infraday.py va aggiornato.
