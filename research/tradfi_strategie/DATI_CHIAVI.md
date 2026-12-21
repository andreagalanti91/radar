# Dati che richiedono le chiavi (F6, F7 e descrittivi) · 21/12/2026

Servono solo alla **fase 2b** (F6 eventi d'indice, F7 carry). F1–F5 girano con i dati già in cache (research/tradfi/DATI.md).
Script: `scarica_chiavi.py` (legge `FRED_API_KEY` e `TIINGO_API_KEY` dall'ambiente; da eseguire in un workflow GitHub con i
Secret, **non** in questa sessione). I dati grezzi vanno in un **artifact**, mai nel repo.

## 1. Cosa si scarica
| fonte | serie / simboli | richieste | uso |
|---|---|---|---|
| FRED (chiave gratuita) | tassi a breve mensili OCSE, 7 valute: `IR3TIB01{US,EZ,JP,GB,CH,AU,CA}M156N` (interbancario 3 mesi) e, come ripiego per i mesi mancanti, `IRSTCI01{…}M156N` (overnight) | 28 (2 per serie: dati + scheda) | F7: classifica per tasso (ritardo 2 mesi) e carry giornaliero |
| FRED | `NASDAQ100` (dal 1986), `NIKKEI225` | 4 | **solo descrittivi** (F1 e F3 su Nasdaq-100 e Nikkei): nessun test, m di Holm invariato |
| BCE (senza chiave) | Euribor 3 mesi mensile `FM/M.U2.EUR.RT.MM.EURIBOR3MD_.HSTA` | 1 | ripiego per l'euro |
| Tiingo (chiave gratuita) | elenco `supported_tickers.zip` (pubblico) + prezzi giornalieri rettificati (`adjClose`) dal 1998 dei titoli **entrati o usciti dall'S&P 500 dal 2000**, delistati compresi | 1 + 1 per titolo | F6 |

**Titoli per Tiingo: 1.034** (783 ingressi e 781 uscite dal 2000 nell'elenco punto nel tempo fja05680/sp500, aggiornato al
04/12/2026; 366 titoli hanno eventi nel campione di prova 2018–2026: si scaricano per primi). Una richiesta per titolo.

## 2. Limiti e calendario
- Piano gratuito Tiingo (da verificare sulla pagina dei prezzi alla creazione della chiave): 50 richieste/ora, 1.000/giorno,
  **500 simboli diversi al mese**. Lo script fa al più `--max-simboli` (450) titoli per lotto, 75 s fra le richieste (48/ora),
  riprende da dove si era fermato. Un lotto = ~9,4 ore = 2 lavori GitHub da ≤ 6 ore.
- **3 lotti in 3 mesi di calendario** (dicembre/gennaio/febbraio se la chiave arriva subito): dati completi entro febbraio
  2027. Chiusura del ciclo: **31/03/2027** (senza dati F6–F7 entrano in Holm con p = 1). Un mese di piano a pagamento
  ridurrebbe tutto a ~1 giorno (scelta dell'utente).
- FRED: 120 richieste al minuto; lo script fa 32 richieste con 1 s di pausa.

## 3. Condizioni d'uso
- Tiingo: dati per uso personale, **nessuna redistribuzione**. FRED: le serie OCSE sono riusabili con citazione; `NASDAQ100` e
  `NIKKEI225` sono di terzi con copyright (solo ricerca personale). BCE: riuso con citazione.
- Quindi: artifact del workflow + cartella locale `research/tradfi_strategie/cache_chiavi/` (ignorata da git); nel repo solo
  `impronte_chiavi.csv` (SHA-256) e `mappa.csv` riassunta nei risultati. **Se il repository è pubblico, gli artifact sono
  scaricabili da chiunque abbia accesso in lettura**: in quel caso cifrare l'archivio (gpg con una passphrase in un terzo
  Secret) oppure usare un repository privato.

## 4. Cosa NON si può avere (dichiarato, non sostituito)
- **Date di annuncio** delle modifiche all'S&P 500: fja05680 ha solo le date effettive. Il tratto «annuncio → effettivo» non è
  testabile; F6 misura solo il dopo (dall'effettivo).
- **Nasdaq-100 punto nel tempo** (come il caso ANT): nessun elenco storico con licenza utilizzabile. F6 è solo S&P 500.
- Copertura dei delistati su Tiingo: i ticker riusati (es. `AGN-201503`) possono non avere la vecchia società; lo script
  segna in `mappa.csv` «date non coperte» o «senza corrispondenza» e quei titoli restano esclusi («senza prezzi»). La quota di
  esclusi si riporta nei risultati (rischio di sopravvivenza se alta).

## 5. Passi per l'utente (chiavi) e per la sessione principale (workflow)
1. FRED: account gratuito su fredaccount.stlouisfed.org → «API Keys» → richiedi la chiave.
2. Tiingo: registrazione gratuita su tiingo.com → pagina «API» del proprio account → token.
3. GitHub → Settings → Secrets and variables → Actions → New repository secret: `FRED_API_KEY`, `TIINGO_API_KEY`.
4. Workflow manuale (da aggiungere a `.github/workflows/` dalla sessione principale), schema:
```yaml
name: dati-chiavi-tradfi
on: workflow_dispatch
jobs:
  scarica:
    runs-on: ubuntu-latest
    timeout-minutes: 350
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: "3.12"}
      - run: pip install pandas requests
      # lotti successivi: scaricare prima l'artifact precedente in dati_chiavi/ (gh run download) per riprendere
      - run: python3 -I research/tradfi_strategie/scarica_chiavi.py --uscita dati_chiavi --fred --bce --tiingo --max-simboli 260 --pausa 75 --max-ore 5.5
        env:
          FRED_API_KEY: ${{ secrets.FRED_API_KEY }}
          TIINGO_API_KEY: ${{ secrets.TIINGO_API_KEY }}
      - uses: actions/upload-artifact@v4
        with: {name: tradfi-chiavi-${{ github.run_id }}, path: dati_chiavi/, retention-days: 90}
```
5. Ad artifact completo: copiarlo in `research/tradfi_strategie/cache_chiavi/`, `python3 -I research/tradfi_strategie/ts_run.py
   --registra-chiavi`, committare `impronte_chiavi.csv` (ed eventuali deviazioni in PREREG.md), poi `--fase2b`.
