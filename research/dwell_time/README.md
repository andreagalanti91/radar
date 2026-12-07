# Dwell time · permanenza oltre un livello (BTC, ETH orari, dal 2018) · NON FUNZIONA

Domanda dell'utente (07/12/2026): una permanenza lunga oltre un livello (accettazione) fa proseguire il movimento, una breve
con rientro (rifiuto) lo inverte? Sei famiglie di livelli senza dati futuri (struttura del tool, estremi 20/55 giorni, EMA21w,
numeri tondi, profilo di volume, tempo al prezzo), rotture in chiusura oraria, rifiuto ≤ 12 ore / accettazione ≥ 24 ore,
esiti misurati da quando la classe è nota, placebo con livelli spostati di 0,5–2 ATR (1000 ripetizioni), P1 2018–22 / P2 2023→.
PREREG e codice: commit bad1ac9. Dettagli, tabelle e deviazioni: RISULTATI.md; numeri: risultati/.

| | Esito |
|---|---|
| Famiglie che passano i 4 criteri | 0/6 (migliore L5 volume: p 0,08 grezzo, 0,49 con Holm; BTC 2018–22 negativo) |
| Delta accettazione − rifiuto a 7 giorni | cambia segno fra periodi o asset in tutte e 6 le famiglie |
| Rifiuti → inversione | no: dopo un rifiuto il rendimento medio a 7 giorni nel verso della rottura va da −0,9% a +7,9% (15 celle su 24 ≥ 0) |
| Trade di controllo dal 2021 (10k, 1x, costi) | BTC 3,2–6,9k, ETH 2,0–11,1k; buy & hold 16,0k / 19,5k; W3.2 114,6k / 42,9k |
| Tenute dei livelli (legenda del Grafico) | 38–46%, come livelli casuali (35–44%); nessuna famiglia migliore del caso dopo Holm |
| W3.2 | invariata; filtro dello stop e presa di profitto non testati (condizione preregistrata non soddisfatta); identità al centesimo verificata |

File per il tool: `affidabilita_famiglie.json` (per famiglia e asset: test, tenute, rotture accettate che proseguono di 1 ATR,
confronto con il placebo e frase per la legenda). Uso consigliato: solo testo informativo nel Grafico.

## Lezione 140 proposta (per RESEARCH.md)
**Lezione 140**: il tempo di permanenza oltre un livello non distingue le rotture che proseguono da quelle che invertono
(research/dwell_time, PREREG bad1ac9; BTC ed ETH orari dal 2018, 6 famiglie di livelli, 1000 placebo, Holm m = 6): 0/6
famiglie passano; il delta accettazione − rifiuto a 7 giorni cambia segno fra 2018–22 e 2023→ e fra BTC ed ETH, i rifiuti
(60–71% delle rotture, come nella lezione 138) non portano a un'inversione media e il trade "segui l'accettazione, vai contro
il rifiuto" perde dopo i costi su tutte le famiglie (dal 2021 BTC 3–7k, buy & hold 16k, W3.2 115k). Struttura, estremi 20/55
giorni, EMA21w, numeri tondi, POC/VAH/VAL e picchi TPO tengono il 38–46% dei test, quanto livelli spostati a caso: sono mappa,
non segnale, e la legenda del Grafico deve dirlo. Il rifiuto del 05/12/2026 sotto 42k (1 ora) seguito dal rimbalzo a 48k è un
caso, non una regola. Con le lezioni 68, 75–77, 106–107 e 138 l'idea "livello + conferma di prezzo" è chiusa anche su base
oraria; riaprirla solo con un'informazione diversa dal prezzo (flusso, posizionamento).
