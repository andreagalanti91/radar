# Dwell a scala · risultati · 25/12/2026 · **0 su 216 in utile dal 2018 al 2026**
Regole e codice fissati prima (commit 158ac88). BTC spot 15 minuti, 10.000 $, rischio 2%, 0,07% per lato.

**Il livello respinge?** Quota di tocchi in cui il prezzo torna indietro di x% prima di proseguire di x% (fra parentesi: livelli spostati a caso, 200 serie).
| BTC, resistenze | tocchi | 0,5% | 1% | 2% | 3% |
|---|---|---|---|---|---|
| Livelli del giorno | 1.599 | 44,0 (40,8) p 0,01 | 47,1 (45,1) p 0,05 | 47,7 (47,2) | 46,8 (47,9) |
| Non toccati da 3 giorni | 961 | 35,5 (36,4) | 42,3 (41,1) | 43,6 (42,9) | 44,4 (43,5) |
| Non toccati da 7 giorni | 513 | 32,9 (35,6) | 42,2 (40,0) p 0,05 | 42,0 (41,1) | 40,7 (40,5) |

La sola traccia è una piccola reazione ai livelli del giorno, circa 3 tocchi su 100 in più e solo sul mezzo punto; con 24 confronti può essere caso. Le quote sono sotto 50 perché nella candela del tocco
conta solo la rottura (scelta prudente, uguale per i livelli a caso).

**Si guadagna?** Ricerca 2018–22: 5 in utile su 216, 3 finaliste; prova 2023–26: 3 su 3 in perdita (6.225, 8.732, 8.025 $; p Holm 1), 0 su 11 altre monete. Sull'intero periodo 0 su 216.
| Short, livello non toccato da 7 giorni, obiettivo livello sotto | operazioni | vinte | vinte necessarie | conto finale | calo |
|---|---|---|---|---|---|
| Un ingresso | 282 | 48,9% | 58% | 4.362 $ | 56,9% |
| Due ingressi | 248 | 67,7% | 78% | 4.814 $ | 51,9% |
| Tre ingressi | 228 | 78,1% | 87% | 6.166 $ | 40,0% |

- **La scala alza le vincite, non il guadagno**: con tre ingressi si vince 0,57% e si perde 3,96% del capitale impegnato. In perdita tutti gli anni dal 2018 (due ingressi).
- **Costi**: a 0,02% per lato 4 su 216 in utile, a costo zero 18 su 216 ma 1 sola in entrambi i periodi.
- **Livelli migliori di altri?** 30.495 tocchi su 12 monete, per età, ore di permanenza, corsa del prezzo, volumi, delta, tendenza: respinti sempre 40–51% (esplorativo). Nessun filtro utile.
- **Operazione del 25/12**: short 50.600, massimo 50.705: respinta vera, ma è una delle circa 4–5 su 10 che vanno così.
- **Livelli**: i quattro dell'utente (metodo Chento) ritrovati entro 0,3%: 52.264, 50.771, 47.960, 46.450. `adesso.py` li elenca, `mappa.py` li disegna.
- Limiti: 15 minuti, stop prima dell'obiettivo nella stessa candela; non provata la scelta discrezionale dell'utente.
