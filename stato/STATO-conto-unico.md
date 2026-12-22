# STATO · Conto unico sulla carta (22/12/2026)
Richiesta: «Prepara conto unico» = W3.2 + opzioni 5% + un sesto a TRX, 10.000 $ dal 21/12/2026. **Pubblicato il 22/12/2026 su richiesta dell'utente.**
- Regole `research/conto_unico/REGOLE.md` · codice `radar/conto_unico.py` (agganciato in `radar/cli.py` dopo opzioni e TRX) · registro `data/conto_unico.json` (nasce al primo giro) · scheda in Posizioni (`#cuCard`, codice nella parte brevi.js) · test `tests/test_conto_unico.py`.
- Test sul passato (`riferimento.py`): 146.015 $, calo −20,4%, contro W3.2 72.236 $, −20,2%.
- Suite 1.668 OK, 62 saltati: le prove nel browser vogliono playwright per Python; rifatte con Node a 400 e 1280 px, 0 errori JS, 0 sforo.
- `radar/weekly.py`, `scanner.py`, `opzioni.py` non toccati. Il ramo pubblicato è già unito qui (REVISIONE.md in conflitto: tenuta la versione «pubblicate»).
- Verificato: giro 51022220804 riuscito, registro nato a 10.000 $ al 21/12, file pubblicati aperti a 400 e 1280 px senza errori.
**Prossimo passo:** prima riga del registro dopo la chiusura del 22/12 (primo giro del 23/12); verifiche 31/05/2027 e 30/11/2027.
