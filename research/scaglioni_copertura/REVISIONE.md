# Revisione indipendente · scaglioni, DCA e copertura · 02/01/2027
Motore separato, script in `controllo/`: conti giornalieri identici al centesimo, nessuna informazione futura, Holm applicato come scritto. **Esito confermato: 0 su 22.**
**Dove `RISULTATI.md` e questo testo non coincidono, vale questo testo.**

1. **U2, U3 e B1 dipendono da una sola operazione**, il long del 13/05/2019: senza, il vantaggio a pari calo passa da +3,2 / +5,3 / +5,6 a −3,8 / −3,3 / −1,2. Il criterio 4 (tolta la più favorevole) non la trova, perché
   incassando prima il picco è più basso e il calo sembra minore. Tutte e quattro (con U4) rendono meno di W3.2 nel 2018–20 e nel 2021–24, e di più solo nel 2025–26.
2. **Opzioni stimate il 20–25% troppo care** rispetto a 365 prezzi veri di Deribit (`controllo/opz_vere.csv`). Con prezzi veri B2 −13,8 e B3 −6,3 punti (il no regge); A4 −0,4, A5 −0,8, A6 +0,7: pareggio incerto, il segno dipende
   dalla data di rinnovo. Il calo resta −69% con le put e −47% con il collar.
3. **A3: il vantaggio viene dal non tenere BTC**, non dalla copertura. Vendere i BTC quando W3.2 non è long dà +26,9 punti contro +33,1; lo short aggiunge circa 6 punti di funding. In contanti scende a +17,6. Nel 2018 A3 ha perso il 46%.
4. **Margini:** pesano 1–3 punti, non sono l'ostacolo principale; restano rischio della piattaforma e tasse, non simulati.
5. Dal 2018 il confronto a pari calo poggia su un solo episodio (giugno 2019 – maggio 2020). Si dimostrano solo vantaggi di circa 16–20 punti l'anno (A3: 45).
6. Costi allo 0,1% e altre letture del PREREG: nessun esito cambia. `DEVIAZIONI.md` non era committato prima degli esiti: lo provano solo orario e impronta.

Nata dopo gli esiti, quindi non valutabile su questi dati: B1 con copertura tolta quando il guadagno scende sotto il 20%. Solo dati nuovi.
