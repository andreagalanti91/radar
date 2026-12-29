"""Eventi e notizie sulle azioni seguite (richiesta dell'utente del 21/12/2026: Anthropic entrata nel Nasdaq-100 e scesa senza che
lo sapesse; «Nella sezione notizie inserisci questa nuova sulle azioni. Dobbiamo essere aggiornati su tutto.»). Solo informativo:
nessun effetto su W3.2, sullo scanner o sui registri sulla carta.

TITOLI SEGUITI (lista dinamica, `titoli`)
  a) mercati TradFi HIP-3 su cui i wallet seguiti hanno posizioni o ordini (data/seguiti/<indirizzo>.json, nomi da elenco.json);
  b) tutti i mercati TradFi elencati su Hyperliquid (perpDexs + meta per dex + perpConciseAnnotations per la categoria; le
     categorie "crypto" restano fuori), una volta al giorno;
  c) LISTA_FISSA: S&P 500, Nasdaq-100 e le mega-cap USA (più COIN e MSTR, legate a BTC, e ANT, chiesta dall'utente il 29/12/2026).
  Simbolo HIP-3 → ticker reale: MAPPA_HIP3 (dichiarata e testata); azioni USA non elencate = stesso simbolo (campo "mappa":
  "stesso simbolo"); indici, materie prime, valute e tassi senza voce = "non mappata" (nessun ticker inventato).
  Le notizie per titolo si scaricano solo per (a) e (c) (i titoli "prioritari"); per (b) valgono eventi d'indice e trimestrali.

FONTI (verificate il 21/12/2026 da qui e, per quanto noto, dal runner GitHub negli USA; User-Agent onesto UA, mai email)
  - Hyperliquid API pubblica (api.hyperliquid.xyz/info: perpDexs, meta, perpConciseAnnotations): API aperta e documentata.
    Stato: OK. Frequenza: 1 volta al giorno (FREQ["hl"]).
  - Google News RSS (news.google.com/rss/search): feed RSS pubblico, solo titolo, link e data, uso personale non commerciale.
    Usato per gli eventi d'indice (comunicati Nasdaq e S&P DJI e la loro ripresa nelle testate) e per le notizie per titolo.
    Stato: OK. Frequenza: al massimo 1 volta all'ora per ricerca.
  - Yahoo Finance RSS per simbolo (feeds.finance.yahoo.com/rss/2.0/headline?s=TICKER): feed RSS pubblico, i termini Yahoo lo
    consentono per uso personale non commerciale. Stato: OK. Frequenza: al massimo 1 volta all'ora per titolo.
  - Alpha Vantage EARNINGS_CALENDAR (CSV unico per tutto il mercato, orizzonte 3 mesi): API pubblica con chiave gratuita
    (termini: uso personale consentito, 25 richieste/giorno). Serve il Secret ALPHAVANTAGE_API_KEY; senza chiave la fonte è
    "esclusa" (la chiave "demo" vale solo per gli esempi della documentazione e non si usa nel giro). 1 richiesta al giorno.
  - SEC EDGAR (data.sec.gov/submissions, www.sec.gov/files/company_tickers.json): API pubblica, max 10 richieste/s, ma la SEC
    rifiuta (403/429 «Undeclared Automated Tool») uno User-Agent senza contatto email: ESCLUSA di default. Si attiva solo se
    l'utente imposta il Secret SEC_EDGAR_UA (testo completo dello User-Agent, con il contatto scelto dall'utente); allora
    8-K, S-1/F-1, 424B (quotazioni) e S-3 (offerte) dei titoli prioritari, 4 richieste/s al massimo, ogni 6 ore.
    Le scadenze di lockup NON si ricavano dai documenti (servirebbe leggere il testo del prospetto): solo dai titoli delle notizie.
  - Escluse: comunicati Nasdaq su GlobeNewswire e ir.nasdaq.com (403 Akamai a richieste automatiche), sito S&P DJI (403),
    nasdaq.com RSS per simbolo (connessione chiusa, HTTP/2 INTERNAL_ERROR), pagina PR Newswire di S&P DJI (solo HTML, nessun
    feed: niente scraping). I loro comunicati arrivano comunque tramite Google News.
  - Calendario dei ribilanciamenti: regola delle metodologie (S&P 500 trimestrale e Nasdaq-100: effettivi prima dell'apertura
    del lunedì dopo il terzo venerdì di marzo, giugno, settembre, dicembre; a dicembre il Nasdaq-100 fa la ricostituzione
    annuale). Festività di borsa non considerate (dichiarato nella nota dell'evento).

USCITA: giro() → dict per report["eventi_azioni"] (stessa scelta di news: chiave del report + cache in data/eventi_azioni.json
  con l'ultimo dato buono di ogni fonte e l'ora dell'ultimo scarico): aggiornato_il, titoli, prossimi (14 giorni), piu_avanti
  (15–90 giorni, solo alto impatto: lockup, trimestrali, indici), notizie (72 ore, max MAX_PER_TITOLO per titolo),
  fonti {nome: {stato: ok|errore|esclusa, motivo, n, at}}, controlli (qualità). Un errore di fonte resta nel log e in "fonti":
  non ferma il giro e non va mai su Telegram.

AVVISO «LA SERA PRIMA»: avviso_sera(report, ora, st) alle 20:00–20:59 di Roma, al massimo UN messaggio al giorno
  (st["eventi_azioni"]["sera"] = giorno di Roma, scritto solo a invio confermato), con gli eventi ad alto impatto di domani sui
  titoli seguiti (ingresso/uscita da un indice, anche quando domani è la chiusura in cui operano i fondi indice; trimestrale;
  lockup; quotazione). Nessun evento = nessun messaggio. Interruttore RADAR_EVENTI_AVVISI (predefinito "1").

SBLOCCHI DI ANT (richiesta dell'utente del 29/12/2026: «metti alert su ant devo shortare qualche giorno prima di entrambi gli
  sblocchi»): SBLOCCHI, tabella scritta a mano (il prospetto SEC non è leggibile in automatico). I due sblocchi pesanti dipendono
  dai risultati: data ufficiale in "risultati" quando Anthropic la annuncia; altrimenti stima di Alpha Vantage; altrimenti il
  termine ultimo. Ogni evento dice quale delle tre vale. avviso_sblocchi: due promemoria Telegram per ciascuno dei due (5 e 2
  giorni di borsa prima), un solo invio per promemoria e per data. Promemoria, non segnale: nessun effetto su W3.2.
"""
from __future__ import annotations

import csv
import html
import io
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from .news import _clean, _date, _safe_link, _stems

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
NOME_FILE = "eventi_azioni.json"
UA = "RadarSignal/1.0 (+https://github.com/andreagalanti91/radar)"
TIMEOUT = 12
BUDGET_S = 60                      # tempo massimo di rete per giro: poi si usa la cache
ROMA = ZoneInfo("Europe/Rome")
NY = ZoneInfo("America/New_York")
ORIZZONTE_GG = 14                  # "prossimi": eventi dei prossimi 14 giorni
NOTIZIE_ORE = 72                   # "notizie": ultime 72 ore
PIU_AVANTI_GG = 90                 # "piu_avanti": eventi ad alto impatto fra 15 e 90 giorni (lockup, trimestrali, indici)
MAX_PER_TITOLO = 8
MAX_NOTIZIE = 80                   # il blocco entra nel report: peso contenuto (~60 KB con i link di Google News)
FREQ = {"hl": 24 * 3600, "trimestrali": 24 * 3600, "indici": 3600, "notizie": 3600, "sec_cik": 24 * 3600, "sec": 6 * 3600}
SEC_PAUSA = 0.25                   # 4 richieste/s al massimo (limite SEC: 10/s)
KEY_STATO = "eventi_azioni"
ORA_SERA = 20                      # avviso alle 20:00–20:59 ora di Roma

HL_URL = "https://api.hyperliquid.xyz/info"
GNEWS = "https://news.google.com/rss/search"
YAHOO = "https://feeds.finance.yahoo.com/rss/2.0/headline"
AV_URL = "https://www.alphavantage.co/query"
SEC_TICKERS = "https://www.sec.gov/files/company_tickers.json"
SEC_SUB = "https://data.sec.gov/submissions/CIK{cik:010d}.json"

# ricerche Google News per gli eventi d'indice (comunicati ufficiali e loro ripresa)
Q_INDICI = {
    "NDX": '"Nasdaq-100" (join OR joins OR joining OR added OR removed OR exit OR "fast entry" OR reconstitution) when:14d',
    "SPX": '("set to join S&P 500" OR "to join the S&P 500" OR "join the S&P 500" OR "removed from the S&P 500" OR '
           '"replace" "in the S&P 500") when:21d',
}

ESCLUSE = {
    "Nasdaq (comunicati GlobeNewswire / ir.nasdaq.com)": "403 Akamai alle richieste automatiche: i comunicati arrivano da Google News",
    "S&P Dow Jones Indices (sito)": "403 alle richieste automatiche: i comunicati arrivano da Google News",
    "PR Newswire (pagina S&P DJI)": "solo pagina HTML, nessun feed: niente scraping",
    "Nasdaq.com RSS per simbolo": "connessione chiusa dal server (HTTP/2 INTERNAL_ERROR)",
}

# ---------------------------------------------------------------- mappa HIP-3 → ticker reale
# simbolo HIP-3 senza prefisso del dex → (ticker, nome, classe, riferimento per notizie/quote). None = non TradFi (crypto).
MAPPA_HIP3: dict[str, tuple | None] = {
    # indici: simbolo d'indice, ETF di riferimento
    "SP500": ("SPX", "S&P 500", "indice", "^GSPC"), "US500": ("SPX", "S&P 500", "indice", "^GSPC"),
    "USA500": ("SPX", "S&P 500", "indice", "^GSPC"),
    "XYZ100": ("NDX", "Nasdaq-100", "indice", "^NDX"), "USTECH": ("NDX", "Nasdaq-100", "indice", "^NDX"),
    "SMALL2000": ("RUT", "Russell 2000", "indice", "IWM"),
    "JP225": ("N225", "Nikkei 225", "indice estero", "^N225"), "KR200": ("KS200", "KOSPI 200", "indice estero", "^KS200"),
    "NIFTY": ("NIFTY50", "Nifty 50", "indice estero", "^NSEI"), "VIX": ("VIX", "VIX", "indice", "^VIX"),
    # materie prime: future di riferimento
    "GOLD": ("XAU", "Oro", "materia prima", "GC=F"), "SILVER": ("XAG", "Argento", "materia prima", "SI=F"),
    "CL": ("WTI", "Petrolio WTI", "materia prima", "CL=F"), "USOIL": ("WTI", "Petrolio WTI", "materia prima", "CL=F"),
    "OIL": ("WTI", "Petrolio WTI", "materia prima", "CL=F"), "BRENTOIL": ("BRENT", "Petrolio Brent", "materia prima", "BZ=F"),
    "NATGAS": ("NG", "Gas naturale", "materia prima", "NG=F"), "GAS": ("NG", "Gas naturale", "materia prima", "NG=F"),
    "COPPER": ("HG", "Rame", "materia prima", "HG=F"), "PLATINUM": ("XPT", "Platino", "materia prima", "PL=F"),
    "PALLADIUM": ("XPD", "Palladio", "materia prima", "PA=F"), "CORN": ("ZC", "Mais", "materia prima", "ZC=F"),
    "WHEAT": ("ZW", "Grano", "materia prima", "ZW=F"), "HO": ("HO", "Gasolio", "materia prima", "HO=F"),
    "ALUMINIUM": ("ALI", "Alluminio", "materia prima", "ALI=F"),
    # valute e tassi
    "DXY": ("DXY", "Indice del dollaro", "valuta", "DX-Y.NYB"), "EUR": ("EURUSD", "Euro/dollaro", "valuta", "EURUSD=X"),
    "JPY": ("USDJPY", "Dollaro/yen", "valuta", "JPY=X"), "GBP": ("GBPUSD", "Sterlina/dollaro", "valuta", "GBPUSD=X"),
    "KRW": ("USDKRW", "Dollaro/won", "valuta", "KRW=X"),
    "2Y": ("US2Y", "Treasury 2 anni", "tasso", "^IRX"), "10Y": ("US10Y", "Treasury 10 anni", "tasso", "^TNX"),
    "30Y": ("US30Y", "Treasury 30 anni", "tasso", "^TYX"),
    # azioni con simbolo diverso dal ticker
    "ANTH": ("ANT", "Anthropic", "azione USA", "ANT"), "ANTHROPIC": ("ANT", "Anthropic", "azione USA", "ANT"),
    "USBOND": ("TLT", "iShares 20+ Year Treasury", "ETF", "TLT"),
    # azioni estere (ticker della borsa di quotazione)
    "SMSN": ("005930.KS", "Samsung Electronics", "azione estera", "005930.KS"),
    "SKHX": ("000660.KS", "SK hynix", "azione estera", "000660.KS"),
    "HYUNDAI": ("005380.KS", "Hyundai Motor", "azione estera", "005380.KS"),
    "SOFTBANK": ("9984.T", "SoftBank Group", "azione estera", "9984.T"),
    "KIOXIA": ("285A.T", "Kioxia", "azione estera", "285A.T"), "ADVANTEST": ("6857.T", "Advantest", "azione estera", "6857.T"),
    "IBIDEN": ("4062.T", "Ibiden", "azione estera", "4062.T"), "TENCENT": ("0700.HK", "Tencent", "azione estera", "0700.HK"),
    "XIAOMI": ("1810.HK", "Xiaomi", "azione estera", "1810.HK"), "MINIMAX": ("0100.HK", "MiniMax", "azione estera", "0100.HK"),
    "ZHIPU": ("2513.HK", "Zhipu AI", "azione estera", "2513.HK"),
    "CAMBRICON": ("688256.SS", "Cambricon", "azione estera", "688256.SS"),
    "AMEC": ("688012.SS", "AMEC", "azione estera", "688012.SS"), "GIGADEV": ("603986.SS", "GigaDevice", "azione estera", "603986.SS"),
    "RELIANCE": ("RELIANCE.NS", "Reliance Industries", "azione estera", "RELIANCE.NS"),
    # non TradFi (crypto e indici crypto sui dex HIP-3)
    "DRV": None, "TOTAL2": None, "OTHERS": None, "BTCD": None, "HYPE2": None, "ANSEM": None, "PAPER": None, "TREAD": None,
    "VAR": None, "BTC": None, "USDE": None, "XMR": None,
}
CATEGORIE_TRADFI = {"stocks", "stock", "indices", "commodities", "fx", "rates", "preipo"}
ETF = {"SMH", "EWY", "EWJ", "EWT", "EWZ", "KRE", "XLE", "XBI", "TLT", "SOXL", "SOXS", "TQQQ", "MAGS", "URNM", "IGV", "GDX",
       "DRAM", "KORU", "NCLD", "SNXX", "MUU", "KSTR", "VXX", "IWM", "QQQ", "SPY"}
# nomi delle società (per riconoscerle nei titoli delle notizie, con le maiuscole); alias aggiuntivi dopo il primo
NOMI = {
    "AAOI": ["Applied Optoelectronics"], "AAPL": ["Apple"], "ACN": ["Accenture"], "AMAT": ["Applied Materials"],
    "AMD": ["AMD", "Advanced Micro Devices"], "AMZN": ["Amazon"], "ANT": ["Anthropic"], "APP": ["AppLovin"],
    "ARM": ["Arm Holdings"], "ASML": ["ASML"], "AVGO": ["Broadcom"], "BABA": ["Alibaba"], "BB": ["BlackBerry"],
    "BE": ["Bloom Energy"], "BIRD": ["Allbirds"], "BMNR": ["Bitmine"], "BX": ["Blackstone"], "CBRS": ["Cerebras"],
    "CIEN": ["Ciena"], "CIFR": ["Cipher Mining", "Cipher"], "COHR": ["Coherent"], "COIN": ["Coinbase"], "COST": ["Costco"],
    "CRCL": ["Circle Internet", "Circle"], "CRDO": ["Credo"], "CRWD": ["CrowdStrike"], "CRWV": ["CoreWeave"],
    "CVX": ["Chevron"], "DELL": ["Dell"], "DKNG": ["DraftKings"], "EBAY": ["eBay"], "GEV": ["GE Vernova"], "GLW": ["Corning"],
    "GME": ["GameStop"], "GOOGL": ["Alphabet", "Google"], "GPRO": ["GoPro"], "HIMS": ["Hims & Hers", "Hims"],
    "HOOD": ["Robinhood"], "IBM": ["IBM"], "ICE": ["Intercontinental Exchange"], "INTC": ["Intel"], "IONQ": ["IonQ"],
    "IREN": ["IREN"], "LITE": ["Lumentum"], "LLY": ["Eli Lilly", "Lilly"], "LRCX": ["Lam Research"], "MELI": ["MercadoLibre"],
    "META": ["Meta Platforms", "Meta"], "MRNA": ["Moderna"], "MRVL": ["Marvell"], "MSFT": ["Microsoft"],
    "MSTR": ["Strategy Inc", "MicroStrategy"], "MU": ["Micron"], "NBIS": ["Nebius"], "NET": ["Cloudflare"], "NFLX": ["Netflix"],
    "NOK": ["Nokia"], "NOW": ["ServiceNow"], "NU": ["Nu Holdings", "Nubank"], "NVDA": ["Nvidia", "NVIDIA"], "ORCL": ["Oracle"],
    "PANW": ["Palo Alto Networks"], "PLTR": ["Palantir"], "QCOM": ["Qualcomm"], "RBLX": ["Roblox"], "RDDT": ["Reddit"],
    "RIVN": ["Rivian"], "RKLB": ["Rocket Lab"], "RTX": ["RTX"], "SMCI": ["Super Micro", "Supermicro"], "SNAP": ["Snap"],
    "SNDK": ["SanDisk", "Sandisk"], "SNOW": ["Snowflake"], "SOFI": ["SoFi"], "SPCX": ["SpaceX"], "STX": ["Seagate"],
    "TER": ["Teradyne"], "TSLA": ["Tesla"], "TSM": ["TSMC", "Taiwan Semiconductor"], "TTWO": ["Take-Two"],
    "TWST": ["Twist Bioscience"], "U": ["Unity Software"], "UMC": ["United Microelectronics"], "USAR": ["USA Rare Earth"],
    "VST": ["Vistra"], "WDC": ["Western Digital"], "WULF": ["TeraWulf"], "ZM": ["Zoom"],
    "SPX": ["S&P 500", "S&P500"], "NDX": ["Nasdaq-100", "Nasdaq 100"],
}
# ticker che sono anche parole comuni (o sigle) in maiuscolo: nei titoli valgono solo il nome o la forma "(NASDAQ: X)"/"$X"
AMBIGUI = {"NOW", "NET", "ICE", "COST", "BIRD", "BOT", "U", "BE", "BB", "NU", "ARM", "APP", "MU", "AI", "IT", "ON", "GM", "IPO",
           "ETF", "USA", "SEC", "FDA", "CEO", "LITE", "SNAP", "DELL", "IBM", "IREN", "ANT"}
# lista fissa minima: ticker → (nome, classe, riferimento)
LISTA_FISSA = {
    "SPX": ("S&P 500", "indice", "^GSPC"), "NDX": ("Nasdaq-100", "indice", "^NDX"),
    "AAPL": ("Apple", "azione USA", "AAPL"), "MSFT": ("Microsoft", "azione USA", "MSFT"), "NVDA": ("Nvidia", "azione USA", "NVDA"),
    "GOOGL": ("Alphabet", "azione USA", "GOOGL"), "AMZN": ("Amazon", "azione USA", "AMZN"), "META": ("Meta Platforms", "azione USA", "META"),
    "TSLA": ("Tesla", "azione USA", "TSLA"), "AVGO": ("Broadcom", "azione USA", "AVGO"), "COIN": ("Coinbase", "azione USA", "COIN"),
    "MSTR": ("Strategy", "azione USA", "MSTR"), "ANT": ("Anthropic", "azione USA", "ANT"),
}

# ---------------------------------------------------------------- sblocchi di ANT (lockup dopo la quotazione del 19/11/2026)
# Quantità massime vendibili. Fonti lette il 29/12/2026: ecmsource.com e ceoeconomy.com, concordi fra loro, che citano il prospetto
# 424(b)(4) del 18/11/2026; il prospetto stesso rifiuta la lettura automatica. "risultati": (data, "dopo la chiusura" | "prima
# dell'apertura") SOLO da comunicato di Anthropic o SEC, mai da stime. "trimestre": come nel calendario di Alpha Vantage.
PROSPETTO_ANT = "https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm"
SBLOCCHI = [
    {"id": "ant-2027-01-05", "ticker": "ANT", "quante": "303 milioni", "data": "2027-01-05"},
    {"id": "ant-2027-01-19", "ticker": "ANT", "quante": "353 milioni", "data": "2027-01-19"},
    {"id": "ant-2027-02-02", "ticker": "ANT", "quante": "353 milioni", "data": "2027-02-02"},
    {"id": "ant-risultati-2026", "ticker": "ANT", "quante": "1,7 miliardi", "risultati": None, "trimestre": "2026-12-31",
     "dopo": "risultati 2026", "entro": "2027-04-02", "promemoria": True},   # bilancio annuale da depositare entro il 31/03
    {"id": "ant-risultati-t1-2027", "ticker": "ANT", "quante": "3,0 miliardi", "risultati": None, "trimestre": "2027-03-31",
     "dopo": "risultati del 1° trimestre 2027", "entro": "2027-05-17", "promemoria": True},   # 180° giorno dal prospetto
]
PROMEMORIA_GG = (5, 2)             # giorni di borsa prima dello sblocco
FESTE_BORSA = {date.fromisoformat(d) for d in (   # borsa USA chiusa, 2027
    "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25",
    "2027-12-24")}
INDICI = {"NDX": "Nasdaq-100", "SPX": "S&P 500"}


def mappa(mercato: str, categoria: str | None = None) -> dict | None:
    """Mercato HIP-3 ("xyz:ANT", "para:ANTH") → {ticker, nome, classe, riferimento, mappa}. None = non TradFi (crypto)."""
    dex, _, sym = mercato.partition(":")
    if not sym:
        dex, sym = "", dex
    sym = sym.upper()
    if sym in MAPPA_HIP3:
        v = MAPPA_HIP3[sym]
        if v is None:
            return None
        t, nome, classe, rif = v
        return {"ticker": t, "nome": nome, "classe": classe, "riferimento": rif, "mappa": "dichiarata"}
    cat = (categoria or "").lower()
    if cat == "crypto" or (categoria and cat not in CATEGORIE_TRADFI):
        return None
    if cat in ("indices", "commodities", "fx", "rates"):
        return {"ticker": sym, "nome": sym, "classe": {"indices": "indice", "commodities": "materia prima", "fx": "valuta",
                                                         "rates": "tasso"}[cat], "riferimento": None, "mappa": "non mappata"}
    classe = "ETF" if sym in ETF else "pre-IPO" if cat == "preipo" else "azione USA"
    return {"ticker": sym, "nome": (NOMI.get(sym) or [sym])[0], "classe": classe, "riferimento": sym, "mappa": "stesso simbolo"}


# ---------------------------------------------------------------- tempo e file
def _utc(now=None) -> datetime:
    if now is None:
        return datetime.now(timezone.utc)
    if hasattr(now, "to_pydatetime"):
        now = now.to_pydatetime()
    return now.replace(tzinfo=timezone.utc) if now.tzinfo is None else now.astimezone(timezone.utc)


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).isoformat(timespec="seconds")


def _age(at: str | None, now: datetime) -> float:
    try:
        return (now - datetime.fromisoformat(at)).total_seconds()
    except (TypeError, ValueError):
        return float("inf")


def carica(data_dir: Path) -> dict:
    try:
        return json.loads((Path(data_dir) / NOME_FILE).read_text())
    except (OSError, ValueError):
        return {}


def salva(data_dir: Path, cache: dict) -> None:
    """Scrittura atomica, solo se il contenuto cambia (il giro committa data/ ogni ora)."""
    p = Path(data_dir) / NOME_FILE
    txt = json.dumps(cache, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    try:
        if p.exists() and p.read_text() == txt:
            return
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text(txt)
        os.replace(tmp, p)
    except OSError as e:
        print(f"[eventi_azioni] cache non salvata: {type(e).__name__}")


# ---------------------------------------------------------------- rete (iniettabile nei test)
def http(method: str, url: str, params: dict | None = None, body: dict | None = None, ua: str = UA) -> bytes:
    import requests
    h = {"User-Agent": ua, "Accept-Encoding": "gzip, deflate"}
    for n in range(2):   # un solo nuovo tentativo, dopo 2 s, su 429 e 5xx (Google News risponde 503 a raffiche)
        r = (requests.post(url, json=body, headers=h, timeout=TIMEOUT) if method == "POST"
             else requests.get(url, params=params, headers=h, timeout=TIMEOUT))
        if n == 0 and (r.status_code == 429 or r.status_code >= 500):
            time.sleep(2)
            continue
        break
    r.raise_for_status()
    return r.content


class _Budget:
    def __init__(self, s: float = BUDGET_S):
        self.t0, self.s = time.monotonic(), s

    def ok(self) -> bool:
        return time.monotonic() - self.t0 < self.s


# ---------------------------------------------------------------- parser (puri)
def parse_rss(content: bytes, fonte: str) -> list[dict]:
    """Voci di un feed RSS (Yahoo o Google News): titolo pulito, link http(s), data ISO, testata. Google News aggiunge
    " - Testata" al titolo: si toglie e la testata va in "fonte"."""
    root = ET.fromstring(content)
    out = []
    for it in root.iter("item"):
        title = _clean(it.findtext("title") or "", 200)
        link = _safe_link(it.findtext("link"))
        d = _date((it.findtext("pubDate") or "").strip())
        src_el = it.find("source")
        src = (src_el.text or "").strip() if src_el is not None else ""
        if src and title.endswith(f" - {src}"):
            title = title[: -len(src) - 3].strip()
        if not title or not link or not d:
            continue
        out.append({"titolo": title.replace("\u200b", ""), "link": link, "data": _iso(d), "fonte": src or fonte,
                    "via": fonte, "sommario": _clean(it.findtext("description") or "", 300) if not src else ""})
    return out


def parse_hl(dexs: list, metas: dict[str, dict], annotazioni: list) -> list[dict]:
    """Mercati TradFi di Hyperliquid: [{"mercato": "xyz:ANT", "categoria": "stocks"}]. Solo mercati quotati (non delisted)
    dei dex HIP-3; categoria da perpConciseAnnotations; crypto escluse (anche senza annotazione se in MAPPA_HIP3 come None)."""
    cat = {n: (v or {}).get("category") for n, v in (annotazioni or [])}
    out = []
    for d in dexs or []:
        if not d or not d.get("name"):
            continue
        for u in (metas.get(d["name"]) or {}).get("universe", []):
            n = u.get("name") or ""
            if u.get("isDelisted") or ":" not in n:
                continue
            c = cat.get(n)
            if mappa(n, c) is None:
                continue
            out.append({"mercato": n, "categoria": c})
    return sorted(out, key=lambda x: x["mercato"])


def parse_trimestrali(text: str, tickers: set[str]) -> list[dict]:
    """CSV EARNINGS_CALENDAR di Alpha Vantage → righe dei soli ticker seguiti (symbol, name, reportDate, fiscalDateEnding,
    estimate, currency, timeOfTheDay). Righe senza data valida scartate."""
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        t = (r.get("symbol") or "").strip().upper()
        d = (r.get("reportDate") or "").strip()
        if t not in tickers or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
            continue
        try:
            stima = float(r.get("estimate") or "")
        except ValueError:
            stima = None
        out.append({"ticker": t, "nome": (r.get("name") or "").strip(), "data": d, "trimestre": (r.get("fiscalDateEnding") or "").strip(),
                    "stima_eps": stima, "momento": (r.get("timeOfTheDay") or "").strip()})
    return out


FORM_SEC = {"8-K": "comunicazione societaria (8-K)", "8-K/A": "rettifica 8-K", "S-1": "prospetto di quotazione (S-1)",
            "S-1/A": "prospetto di quotazione (S-1/A)", "F-1": "prospetto di quotazione (F-1)", "F-1/A": "prospetto di quotazione (F-1/A)",
            "424B4": "prezzo finale dell'offerta (424B4)", "424B1": "prezzo finale dell'offerta (424B1)",
            "S-3": "registrazione di un'offerta (S-3)", "S-3ASR": "registrazione di un'offerta (S-3ASR)"}
ITEM_8K = {"1.01": "accordo rilevante", "1.03": "procedura fallimentare", "2.01": "acquisizione o cessione completata",
           "2.02": "risultati trimestrali", "3.01": "avviso di delisting o mancato rispetto delle regole di quotazione",
           "5.02": "cambio di dirigenti o consiglieri", "7.01": "comunicazione al mercato (Reg FD)", "8.01": "altri eventi"}


def parse_sec(sub: dict, ticker: str, dal: str) -> list[dict]:
    """Documenti recenti (dal giorno `dal`) dal JSON submissions di EDGAR: solo i moduli di FORM_SEC."""
    rec = ((sub or {}).get("filings") or {}).get("recent") or {}
    cik = int(sub.get("cik") or 0)
    out = []
    for i, form in enumerate(rec.get("form") or []):
        if form not in FORM_SEC:
            continue
        d = (rec.get("filingDate") or [""])[i] if i < len(rec.get("filingDate") or []) else ""
        if not d or d < dal:
            continue
        acc = (rec.get("accessionNumber") or [""])[i].replace("-", "")
        doc = (rec.get("primaryDocument") or [""])[i]
        items = [x.strip() for x in ((rec.get("items") or [""])[i] or "").split(",") if x.strip()]
        desc = FORM_SEC[form] + (": " + ", ".join(ITEM_8K.get(x, f"voce {x}") for x in items) if items else "")
        tipo = ("trimestrale" if "2.02" in items else "quotazione" if form.startswith(("S-1", "F-1", "424B"))
                else "offerta" if form.startswith("S-3") else "societario")
        at = (rec.get("acceptanceDateTime") or [""])[i] if i < len(rec.get("acceptanceDateTime") or []) else ""
        out.append({"titolo": f"{ticker}: {desc}", "link": f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}",
                    "data": at.replace(".000Z", "+00:00") if at else f"{d}T00:00:00+00:00", "fonte": "SEC EDGAR",
                    "via": "SEC EDGAR", "tipo_sec": tipo, "form": form, "items": items, "ticker": ticker})
    return out


# ---------------------------------------------------------------- riconoscimento: alias, tipo, date
def alias_di(info: dict[str, dict]) -> list[tuple[str, re.Pattern]]:
    """(ticker, regex) per riconoscere un titolo seguito in un titolo di notizia: nomi della società (con le maiuscole) e
    ticker in maiuscolo come parola (i ticker ambigui solo nella forma "(NASDAQ: X)" o "$X")."""
    out = []
    for t, x in info.items():
        names = list(NOMI.get(t) or [])
        if x.get("nome") and x["nome"] not in names and x["nome"] != t and x.get("classe") != "azione USA":
            names.append(x["nome"])
        pats = [re.escape(n) for n in names if n and n != t]
        if t in NOMI and t in NOMI[t]:
            pats.append(rf"(?<![\w$]){re.escape(t)}(?![\w-])")
        base = t.split(".")[0]
        if re.fullmatch(r"[A-Z]{2,5}", base) and base not in AMBIGUI and x.get("classe") in ("azione USA", "ETF", "pre-IPO"):
            pats.append(rf"(?<![\w$-]){re.escape(base)}(?![\w-])")
        if re.fullmatch(r"[A-Z]{1,5}", base) and x.get("classe") in ("azione USA", "ETF", "pre-IPO"):
            pats.append(rf"(?:\$|\((?:NASDAQ|NYSE|Nasdaq|NYSE American|Nyse)\s*:\s*){re.escape(base)}\b")
        if pats:
            flags = 0 if t not in INDICI else re.I
            out.append((t, re.compile(rf"(?:(?<=\W)|^)(?:{'|'.join(pats)})(?:'s|’s)?(?=\W|$)", flags)))
    return out


def trova(titolo: str, alias: list[tuple[str, re.Pattern]]) -> list[tuple[str, int]]:
    """Ticker citati nel titolo con la posizione della prima citazione."""
    out = []
    for t, rx in alias:
        m = rx.search(titolo)
        if m:
            out.append((t, m.start()))
    return sorted(out, key=lambda x: x[1])


_MESI = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}
_GIORNI = {g: i for i, g in enumerate(("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"))}
RX_DATA = re.compile(r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|"
                     r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?![\d%]|[.,]\d)(?:,?\s+(\d{4}))?", re.I)
RX_GIORNO = re.compile(r"\b(?:on|next|this)\s+(monday|tuesday|wednesday|thursday|friday)\b", re.I)


RX_OGGI = re.compile(r"\b(today|tomorrow)\b", re.I)


def date_nel_titolo(titolo: str, pub: datetime) -> list[tuple[int, str]]:
    """Date citate nel titolo, con la posizione: "on Dec. 21", "December 21, 2026", "on Monday", "today", "tomorrow" (giorno di
    New York della pubblicazione). Anno della pubblicazione, o il successivo se la data cadrebbe più di 30 giorni prima."""
    p = pub.astimezone(NY).date()
    out = []
    for m in RX_DATA.finditer(titolo):
        mese, g = _MESI[m.group(1)[:3].lower()], int(m.group(2))
        anno = int(m.group(3)) if m.group(3) else p.year
        try:
            d = date(anno, mese, g)
        except ValueError:
            continue
        if not m.group(3) and d < p - timedelta(days=30):
            d = date(anno + 1, mese, g)
        out.append((m.start(), d.isoformat()))
    for m in RX_GIORNO.finditer(titolo):
        wd = _GIORNI[m.group(1).lower()]
        out.append((m.start(), (p + timedelta(days=(wd - p.weekday()) % 7 or 7)).isoformat()))
    for m in RX_OGGI.finditer(titolo):
        out.append((m.start(), (p + timedelta(days=1 if m.group(1).lower() == "tomorrow" else 0)).isoformat()))
    return sorted(out)


def data_nel_titolo(titolo: str, pub: datetime, dopo: int = -1) -> str | None:
    """Prima data citata nel titolo dopo la posizione `dopo`; nessuna = None (mai inventata)."""
    return next((d for pos, d in date_nel_titolo(titolo, pub) if pos > dopo), None)


RX_NDX = re.compile(r"nasdaq[- ]?100|\bNDX\b|\bQQQ\b", re.I)
RX_SPX = re.compile(r"S&P\s?500", re.I)
RX_ING = re.compile(r"\b(join|joins|joining|enter|enters|entering|entry|inclusion|included|added to|addition to|debut|debuts|"
                    r"to be added)\b", re.I)
RX_USC = re.compile(r"\b(exit|exits|exiting|leave|leaves|leaving|drops? out|dropped from|is dropped|be dropped|getting dropped|"
                    r"removed|removal|booted|boot|kicked out|deleted|deletion|out of the)\b", re.I)
RX_ADD = re.compile(r"\b(add|adds|adding)\b", re.I)
RX_REPL = re.compile(r"\b(replace|replaces|replacing)\b", re.I)
RX_PASSATO = re.compile(r"\bsince (joining|entering)\b", re.I)
RX_IPOTESI = re.compile(r"\b(prediction|predicts?|could|might|top picks?|candidates?|contenders?|likely|possible|eligible|"
                        r"rumou?r\w*|may (?:join|be|get|enter|become))\b", re.I)


def eventi_indice(item: dict, alias) -> list[dict]:
    """Ingressi/uscite da Nasdaq-100 o S&P 500 citati nel titolo di una notizia. Regole: indice nominato (Nasdaq-100/NDX/QQQ o
    S&P 500); titoli ipotetici esclusi (RX_IPOTESI); per ogni titolo seguito citato vale il verbo più vicino che lo segue
    ; "replace": chi precede entra, chi segue esce; "add" (l'indice aggiunge X): chi segue
    entra; un verbo che precede il titolo seguito non vale (es. «X Joins ... When SpaceX Did the Same»). Data effettiva
    solo se scritta nel titolo (la prima dopo il verbo, altrimenti la prima del titolo)."""
    t = item["titolo"]
    idx = "NDX" if RX_NDX.search(t) else "SPX" if RX_SPX.search(t) else None
    if not idx or RX_IPOTESI.search(t):
        return []
    testo = RX_PASSATO.sub(lambda m: " " * len(m.group(0)), t)
    verbi = sorted([(m.start(), "ingresso") for m in RX_ING.finditer(testo)] + [(m.start(), "uscita") for m in RX_USC.finditer(testo)]
                   + [(m.start(), "add") for m in RX_ADD.finditer(testo)] + [(m.start(), "replace") for m in RX_REPL.finditer(testo)])
    if not verbi:
        return []
    pub = datetime.fromisoformat(item["data"])
    out = []
    for tk, pos in trova(t, alias):
        if tk in INDICI:
            continue
        dopo = [(p, v) for p, v in verbi if p > pos]
        prima = [(p, v) for p, v in verbi if p < pos]
        d, pv = None, pos
        if prima and prima[-1][1] in ("replace", "add") and (not dopo or dopo[0][1] not in ("ingresso", "uscita")):
            d, pv = ("uscita" if prima[-1][1] == "replace" else "ingresso"), prima[-1][0]
        elif dopo and dopo[0][1] != "add":
            d, pv = ("ingresso" if dopo[0][1] == "replace" else dopo[0][1]), dopo[0][0]
        if d:   # data: la prima scritta dopo il verbo ("Joins the Nasdaq-100 Today ... by Feb. 2" → oggi), altrimenti la prima
                # del titolo ("Anthropic to join Nasdaq 100 effective Dec. 21; CoreWeave to exit" → 21/12 anche per l'uscita)
            giorno = data_nel_titolo(testo, pub, pv) or data_nel_titolo(testo, pub)   # altrimenti la prima del titolo
            out.append({"indice": idx, "direzione": d, "ticker": tk, "data": giorno, "pub": item["data"],
                        "fonte": item["fonte"], "link": item["link"], "titolo": t})
    return out


TIPI = [   # (tipo, etichetta, regex sul titolo, punti) — il primo che corrisponde dà il tipo
    ("indice", "Indice", r"(nasdaq[- ]?100|s&p\s?500|index|indices).{0,60}\b(join\w*|enter\w*|inclusion|added|add|exit\w*|removed|"
                         r"replac\w*|debut|rebalanc\w*|reconstitution|reshuffle|fast entry)|\b(join\w*|enter\w*|inclusion|added|exit\w*|"
                         r"removed|replac\w*|debut)\b.{0,40}(nasdaq[- ]?100|s&p\s?500)", 4),
    ("lockup", "Lockup", r"\b(lock-?ups?|share unlock\w*|shares unlock|unlock\w*|free to sell)\b", 4),
    ("quotazione", "Quotazione", r"\b(ipo|initial public offering|direct listing|prices (its )?(ipo|offering)|files? (for|to go) public|"
                                 r"s-1|goes public|going public|listing debut)\b", 3),
    ("trimestrale", "Trimestrale", r"\b(earnings|quarterly (results|report)|q[1-4] (results|earnings|revenue)|results|guidance|"
                                   r"revenue|eps|profit warning|outlook)\b", 3),
    ("offerta", "Offerta di azioni", r"\b(secondary offering|stock offering|share sale|sells? shares|convertible|dilution|buyback|"
                                     r"share repurchase)\b", 3),
    ("operazione", "Acquisizione o fusione", r"\b(acquir\w*|acquisition|merger|merge|buyout|takeover|deal to buy)\b", 3),
    ("legale", "Regole e tribunali", r"\b(sec|doj|ftc|antitrust|lawsuit|sued|sues|probe|investigation|court|ban|fine[ds]?|"
                                     r"subpoena|export (rules|controls|legislation))\b", 2),
    ("analisti", "Analisti", r"\b(upgrade[sd]?|downgrade[sd]?|price target|initiat\w* coverage|outperform|underperform|strong (sell|buy)|"
                             r"overweight|underweight)\b", 1),
    ("prezzo", "Movimento di prezzo", r"\b(plunge\w*|sink\w*|sank|soar\w*|surge\w*|tumble\w*|jump\w*|slide\w*|slump\w*|rall(y|ies)|"
                                      r"crash\w*|sell-?off|falls?|fell|drops?|rises?|gains?|record high|all-time high)\b|\d+(\.\d+)?%", 2),
]
FORTE = r"\b(halt(ed)?|bankrupt\w*|fraud|recall|delist\w*|guidance cut|profit warning|investigation|default)\b"
OPINIONE = (r"\b(should you|is it (time )?to buy|time to buy|worth buying|better buy|here'?s (what|why|the price|how)|what a \$\d|i'?d pay|"
            r"history says|i'?m (still )?buying|reasons? to (buy|sell)|\d+ (stocks|etfs) to|best .{0,20}stocks?|millionaire|"
            r"prediction|could be worth|what to know|what does this mean)\b")
ETICHETTA = {k: e for k, e, _, _ in TIPI} | {"societario": "Comunicazione societaria", "notizia": "Notizia"}


def classifica(item: dict, tickers: list[str]) -> dict:
    """Impatto di una notizia su un titolo seguito, con la stessa scala di radar/news.py (punteggio somma di voci leggibili in
    "perche"; alto ≥ 8, medio ≥ 5, basso sotto): titolo seguito nel titolo +3 (solo dal feed del titolo +1), tipo di evento
    (TIPI, il primo che corrisponde; un secondo tipo +1), parola forte +2, articolo d'opinione −2."""
    tl = f" {item['titolo']} ".lower()
    perche, score = [], 0
    if tickers:
        score += 3
        perche.append(f"{'/'.join(tickers)} nel titolo +3")
    elif item.get("ticker_feed"):
        score += 1
        perche.append(f"dal feed di {item['ticker_feed']} +1")
    tipo = item.get("tipo_sec")
    if tipo:
        pts = {"trimestrale": 4, "quotazione": 4, "offerta": 3}.get(tipo, 2)
        score += pts
        perche.append(f"documento SEC {item.get('form')} +{pts}")
    else:
        trovati = [(k, pts) for k, _, rx, pts in TIPI if re.search(rx, tl)]
        if trovati:
            tipo, pts = trovati[0]
            score += pts
            perche.append(f"{ETICHETTA[tipo]} +{pts}")
        if len(trovati) > 1:
            score += 1
            perche.append(f"anche {ETICHETTA[trovati[1][0]].lower()} +1")
    if re.search(FORTE, tl) or ("3.01" in (item.get("items") or []) or "1.03" in (item.get("items") or [])):
        score += 2
        perche.append("parola forte +2")
    if re.search(OPINIONE, tl):
        score -= 2
        perche.append("articolo d'opinione −2")
    tipo = tipo or "notizia"
    return dict(item, tickers=tickers, tipo=tipo, tipo_it=ETICHETTA.get(tipo, tipo), punteggio=score, perche=perche,
                impatto="alto" if score >= 8 else "medio" if score >= 5 else "basso")


# radici troppo comuni nei titoli sulle azioni per dire "stessa notizia" (si aggiungono a quelle di news._COMMON)
_COMUNI = {"nasd", "100", "500", "stoc", "shar", "inde", "join", "mark", "inve", "wall", "stre", "toda", "week", "comp"}


def stessa_notizia(a: str, b: str) -> bool:
    """Stessa regola di news.same_story (radici di 4 lettere in comune) ma più severa per le azioni: ≥ 3 radici in comune e
    ≥ 50% delle radici del titolo più corto, senza le radici comuni ai titoli di borsa (_COMUNI)."""
    sa, sb = _stems(a) - _COMUNI, _stems(b) - _COMUNI
    if not sa or not sb:
        return False
    c = len(sa & sb)
    return c >= 3 and c / min(len(sa), len(sb)) >= 0.5


def unisci(items: list[dict], ore: int = NOTIZIE_ORE) -> list[dict]:
    """Doppioni (stessa notizia da più testate o da più feed: stesso link o stessa_notizia entro `ore`, confronto col titolo
    del gruppo, senza catene): resta la più recente, le altre testate in "anche", ticker uniti, punteggio più alto del gruppo.
    Ingresso in ordine di data decrescente."""
    out: list[dict] = []
    for it in items:
        d = datetime.fromisoformat(it["data"])
        for k in out:
            if (it["link"] == k["link"] or (abs((datetime.fromisoformat(k["data"]) - d).total_seconds()) <= ore * 3600
                                            and stessa_notizia(k["titolo"], it["titolo"]))):
                k["_t"].append(it["titolo"])
                if it["fonte"] != k["fonte"] and it["fonte"] not in k.setdefault("anche", []):
                    k["anche"].append(it["fonte"])
                k["tickers"] = sorted(set(k["tickers"]) | set(it["tickers"]))
                if it["punteggio"] > k["punteggio"]:
                    for f in ("punteggio", "perche", "tipo", "tipo_it", "impatto"):
                        k[f] = it[f]
                break
        else:
            out.append(dict(it, _t=[it["titolo"]]))
    for k in out:
        k.pop("_t")
        k.pop("sommario", None)
    return out


# ---------------------------------------------------------------- calendario
def terzo_venerdi(anno: int, mese: int) -> date:
    d = date(anno, mese, 1)
    return d + timedelta(days=(4 - d.weekday()) % 7 + 14)


def giorno_borsa_prima(d: date) -> date:
    """Giorno di borsa precedente (solo fine settimana; festività USA non considerate)."""
    d -= timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def ribilanciamenti(oggi: date, giorni: int = ORIZZONTE_GG) -> list[dict]:
    """Date effettive dei ribilanciamenti di S&P 500 e Nasdaq-100 nella finestra (lunedì dopo il terzo venerdì di marzo, giugno,
    settembre, dicembre; dicembre = ricostituzione annuale del Nasdaq-100)."""
    out = []
    for anno in (oggi.year, oggi.year + 1):
        for mese in (3, 6, 9, 12):
            tv = terzo_venerdi(anno, mese)
            eff = tv + timedelta(days=3)
            if not oggi <= eff <= oggi + timedelta(days=giorni):
                continue
            nota = (f"I fondi indice operano alla chiusura di ven {tv.strftime('%d/%m')} (anche scadenza trimestrale delle "
                    "opzioni). Data dalla regola della metodologia: festività di borsa non considerate.")
            out.append({"data": eff.isoformat(), "ora": "prima dell'apertura", "tipo": "ribilanciamento", "tipo_it": "Ribilanciamento",
                        "titolo": "Ribilanciamento trimestrale dell'S&P 500", "tickers": ["SPX"], "impatto": "medio",
                        "fonte": "Metodologia S&P Dow Jones Indices", "link": "https://www.spglobal.com/spdji/en/indices/equity/sp-500/",
                        "chiusura_fondi": tv.isoformat(), "nota": nota})
            out.append({"data": eff.isoformat(), "ora": "prima dell'apertura", "tipo": "ribilanciamento", "tipo_it": "Ribilanciamento",
                        "titolo": ("Ricostituzione annuale del Nasdaq-100" if mese == 12 else "Ribilanciamento trimestrale del Nasdaq-100"),
                        "tickers": ["NDX"], "impatto": "medio", "fonte": "Metodologia Nasdaq-100",
                        "link": "https://indexes.nasdaqomx.com/Index/Overview/NDX", "chiusura_fondi": tv.isoformat(), "nota": nota})
    return out


def eventi_da_indici(grezzi: list[dict], info: dict[str, dict], controlli: list[str]) -> list[dict]:
    """Raggruppa gli eventi d'indice per (indice, direzione, ticker): data = la più citata fra i titoli (date diverse → riga nei
    controlli), fonti contate, link della testata più autorevole. Senza data nel titolo l'evento non va in "prossimi"."""
    gruppi: dict[tuple, list[dict]] = {}
    for e in grezzi:
        gruppi.setdefault((e["indice"], e["direzione"], e["ticker"]), []).append(e)
    pref = ("S&P Dow Jones Indices", "PR Newswire", "GlobeNewswire", "Reuters", "Bloomberg", "CNBC", "Barron's", "MarketWatch",
            "Yahoo Finance", "Nasdaq")   # testate prima; gli articoli d'opinione (OPINIONE) in fondo
    out = []
    for (idx, dirz, tk), lst in gruppi.items():
        date_ = Counter(e["data"] for e in lst if e["data"] and e["data"] >= e["pub"][:10])
        if not date_:
            continue
        (giorno, n), *altre = date_.most_common()
        if altre:
            controlli.append(f"{tk} / {INDICI[idx]}: date diverse fra le fonti ("
                             + ", ".join(f"{d} ×{c}" for d, c in date_.most_common()) + f"): uso {giorno}, la più citata")
        best = sorted((e for e in lst if e["data"] == giorno),
                      key=lambda e: (bool(re.search(OPINIONE, e["titolo"], re.I)),
                                     next((i for i, p in enumerate(pref) if e["fonte"].startswith(p)), 99), e["pub"]))[0]
        x = info.get(tk) or {}
        d = date.fromisoformat(giorno)
        out.append({"data": giorno, "ora": "prima dell'apertura", "tipo": f"indice_{dirz}",
                    "tipo_it": "Ingresso in un indice" if dirz == "ingresso" else "Uscita da un indice",
                    "titolo": f"{tk} {'entra nel' if dirz == 'ingresso' else 'esce dal'} {INDICI[idx]}",
                    "tickers": [tk], "indice": idx, "impatto": "alto" if x.get("priorita") else "medio",
                    "fonte": best["fonte"], "link": best["link"], "titolo_fonte": best["titolo"], "n_fonti": len(lst),
                    "chiusura_fondi": giorno_borsa_prima(d).isoformat(),
                    "nota": (f"Data dal titolo di {n} {'notizia' if n == 1 else 'notizie'}; i fondi indice "
                             f"{'comprano' if dirz == 'ingresso' else 'vendono'} alla chiusura di "
                             f"{giorno_borsa_prima(d).strftime('%d/%m')}.")})
    return out


def eventi_da_trimestrali(righe: list[dict], info: dict[str, dict]) -> list[dict]:
    mom = {"pre-market": "prima dell'apertura", "post-market": "dopo la chiusura"}
    out = []
    for r in righe:
        x = info.get(r["ticker"]) or {}
        out.append({"data": r["data"], "ora": mom.get(r.get("momento") or "", "orario non indicato"), "tipo": "trimestrale",
                    "tipo_it": "Trimestrale", "titolo": f"{r['ticker']}: risultati trimestrali (trimestre al {r.get('trimestre') or 'n.d.'})",
                    "tickers": [r["ticker"]], "impatto": "alto" if x.get("priorita") else "medio", "fonte": "Alpha Vantage",
                    "link": f"https://finance.yahoo.com/quote/{r['ticker']}/", "stima_eps": r.get("stima_eps"),
                    "nota": "Data prevista dal calendario delle trimestrali: può essere confermata o spostata dalla società."})
    return out


def eventi_da_notizie(notizie: list[dict], info: dict[str, dict]) -> list[dict]:
    """Lockup e quotazioni con una data scritta nel titolo dopo la parola chiave (data non precedente alla pubblicazione). La
    parola chiave vale anche se il tipo principale della notizia è un altro (es. «entra nel Nasdaq-100 oggi, 1 miliardo di
    azioni libere di essere vendute dal 2 febbraio»)."""
    rx = {k: r for k, _, r, _ in TIPI}
    out = []
    for n in notizie:
        if not n["tickers"]:
            continue
        pub = datetime.fromisoformat(n["data"])
        for tipo in ("lockup", "quotazione"):
            m = re.search(rx[tipo], n["titolo"], re.I)
            d = data_nel_titolo(n["titolo"], pub, m.start()) if m else None
            if not d or d < pub.astimezone(NY).date().isoformat():
                continue
            tk = next((t for t in n["tickers"] if t not in INDICI), n["tickers"][0])
            out.append({"data": d, "ora": "orario non indicato", "tipo": tipo, "tipo_it": ETICHETTA[tipo],
                        "titolo": f"{tk}: {'scadenza del lockup' if tipo == 'lockup' else 'quotazione'}", "tickers": [tk],
                        "impatto": "alto" if (info.get(tk) or {}).get("priorita") else "medio", "fonte": n["fonte"],
                        "link": n["link"], "titolo_fonte": n["titolo"], "nota": "Data dal titolo della notizia."})
    return out


def di_borsa(d: date) -> bool:
    return d.weekday() < 5 and d not in FESTE_BORSA


def giorni_borsa_fra(da: date, a: date) -> int:
    """Giorni di borsa dopo "da" fino ad "a" compreso (0 se "a" non è nel futuro)."""
    return sum(di_borsa(da + timedelta(days=k)) for k in range(1, (a - da).days + 1))


def secondo_giorno_pieno(risultati: date, momento: str | None) -> date:
    """Secondo giorno di borsa pieno dopo i risultati: se escono prima dell'apertura quel giorno è il primo, altrimenti (dopo la
    chiusura o orario ignoto) si parte dal giorno dopo."""
    d, n = risultati - timedelta(days=1 if momento == "prima dell'apertura" else 0), 0
    while n < 2:
        d += timedelta(days=1)
        n += di_borsa(d)
    return d


def eventi_sblocchi(righe: list[dict], tabella: list[dict] | None = None) -> list[dict]:
    """Eventi "lockup" dalla tabella SBLOCCHI. certezza: "fissata" | "ufficiale" | "stimata" | "al più tardi"."""
    out = []
    for s in SBLOCCHI if tabella is None else tabella:
        ris, cert, nota = None, "fissata", "Data fissata dal prospetto."
        if s.get("data"):
            d = s["data"]
        else:
            r = next((x for x in righe if x["ticker"] == s["ticker"] and x.get("trimestre") == s["trimestre"]), None)
            if s.get("risultati"):
                ris, mom, cert = s["risultati"][0], s["risultati"][1], "ufficiale"
                nota = f"Secondo giorno di borsa pieno dopo i {s['dopo']}, annunciati per il {_gg(ris)}."
            elif r:
                ris, mom, cert = r["data"], {"pre-market": "prima dell'apertura"}.get(r.get("momento") or ""), "stimata"
                nota = f"Data stimata: secondo giorno di borsa dopo i {s['dopo']}, previsti il {_gg(ris)} da Alpha Vantage, non da Anthropic."
            else:
                cert, nota = "al più tardi", f"Data non ancora nota: secondo giorno di borsa dopo i {s['dopo']}. Questo è il termine ultimo."
            d = min(secondo_giorno_pieno(date.fromisoformat(ris), mom).isoformat(), s["entro"]) if ris else s["entro"]
        breve = f"sblocco fino a {s['quante']} di azioni" + ("" if cert in ("fissata", "ufficiale") else " (data stimata)" if cert == "stimata" else " (al più tardi)")
        out.append({"data": d, "ora": "orario non indicato", "tipo": "lockup", "tipo_it": ETICHETTA["lockup"],
                    "titolo": f"{s['ticker']}: {breve}", "tickers": [s["ticker"]], "impatto": "alto", "fonte": "prospetto, da fonti secondarie",
                    "link": PROSPETTO_ANT, "nota": nota + " Quantità massima vendibile, non venduta.", "id": s["id"], "breve": breve,
                    "certezza": cert, "risultati": ris, "promemoria": bool(s.get("promemoria"))})
    return out


# ---------------------------------------------------------------- titoli seguiti
def leggi_seguiti(data_dir: Path) -> list[dict]:
    """Wallet seguiti: [{"nome", "aggiornato_il", "mercati": {mercato: "posizione short"|"ordine"}}]; file mancanti saltati."""
    base = Path(data_dir) / "seguiti"
    try:
        elenco = json.loads((base / "elenco.json").read_text())
    except (OSError, ValueError):
        return []
    out = []
    for w in elenco:
        if w.get("seguito") is False:   # Wallet 1 e 2 dal 22/12/2026: raccolti ma non mostrati
            continue
        try:
            d = json.loads((base / f"{w['indirizzo']}.json").read_text())
        except (OSError, ValueError, KeyError):
            continue
        m: dict[str, str] = {}
        for o in d.get("ordini") or []:
            if ":" in (o.get("moneta") or ""):
                m[o["moneta"]] = "ordine"
        for p in d.get("posizioni") or []:
            if ":" in (p.get("moneta") or ""):
                m[p["moneta"]] = f"posizione {p.get('lato') or ''}".strip()
        out.append({"nome": w.get("nome") or w["indirizzo"][:10], "aggiornato_il": d.get("aggiornato_il"), "mercati": m})
    return out


def titoli_seguiti(seguiti: list[dict], hl: list[dict]) -> dict[str, dict]:
    """Ticker → {ticker, nome, classe, riferimento, mappa, mercati_hl, perche, priorita}. priorita = wallet o lista fissa."""
    out: dict[str, dict] = {}
    cat = {x["mercato"]: x.get("categoria") for x in hl}

    def add(m: dict | None, mercato: str | None, perche: str, prio: bool):
        if not m:
            return
        x = out.setdefault(m["ticker"], dict(m, mercati_hl=[], perche=[], priorita=False))
        if mercato and mercato not in x["mercati_hl"]:
            x["mercati_hl"].append(mercato)
        if perche not in x["perche"]:
            x["perche"].append(perche)
        x["priorita"] = x["priorita"] or prio
    for w in seguiti:
        for mercato, cosa in w["mercati"].items():
            add(mappa(mercato, cat.get(mercato)), mercato, f"{w['nome']}: {cosa}", True)
    for t, (nome, classe, rif) in LISTA_FISSA.items():
        add({"ticker": t, "nome": nome, "classe": classe, "riferimento": rif, "mappa": "dichiarata"}, None, "lista fissa", True)
    for x in hl:
        add(mappa(x["mercato"], x.get("categoria")), x["mercato"], "mercato su Hyperliquid", False)
    return dict(sorted(out.items(), key=lambda kv: (not kv[1]["priorita"], kv[0])))


# ---------------------------------------------------------------- giro
def _fonte(fonti: dict, nome: str, stato: str, n: int | None = None, at: str | None = None, motivo: str | None = None):
    fonti[nome] = {k: v for k, v in {"stato": stato, "n": n, "at": at, "motivo": motivo}.items() if v is not None}


def _senza_chiavi(testo: str) -> str:
    """Log senza segreti: l'URL di un errore HTTP di Alpha Vantage contiene la chiave (apikey=...)."""
    return re.sub(r"(apikey|api_key|token)=[^&\s]+", r"\1=***", testo, flags=re.I)


def _scarica(cache: dict, chiave: str, freq: int, now: datetime, fn, fonti: dict, nome: str, budget: _Budget, n_of=len):
    """Rinfresca cache[chiave] con fn() se più vecchia di `freq`; errore o tempo finito = ultimo dato buono, stato in fonti."""
    c = cache.get(chiave) or {}
    if _age(c.get("at"), now) < freq:
        _fonte(fonti, nome, "ok", n_of(c.get("dati") or []), c.get("at"), "dalla cache (frequenza massima rispettata)")
        return c.get("dati")
    if not budget.ok():
        _fonte(fonti, nome, "errore", None, c.get("at"), "tempo del giro finito: ultimo dato buono")
        return c.get("dati")
    try:
        dati = fn()
    except Exception as e:  # noqa: BLE001 — una fonte giù non ferma le altre
        print(f"[eventi_azioni] {nome}: {type(e).__name__} {_senza_chiavi(str(e))[:160]}")
        _fonte(fonti, nome, "errore", None, c.get("at"),
               f"{type(e).__name__}" + (f": uso il dato del {c['at'][:16]}" if c.get("at") else ": nessun dato precedente"))
        return c.get("dati")
    cache[chiave] = {"at": _iso(now), "dati": dati}
    _fonte(fonti, nome, "ok", n_of(dati), _iso(now))
    return dati


def _feed_titolo(t: dict, get) -> list[dict]:
    """Notizie di un titolo prioritario: Yahoo Finance RSS (simbolo di riferimento) + Google News (nome della società, solo
    azioni). Restituisce le voci delle fonti che hanno risposto; nessuna = eccezione."""
    voci, errori = [], []
    if t.get("riferimento"):
        try:
            voci += parse_rss(get("GET", YAHOO, {"s": t["riferimento"], "region": "US", "lang": "en-US"}), "Yahoo Finance")
        except Exception as e:  # noqa: BLE001
            errori.append(f"Yahoo {type(e).__name__}")
    if t["classe"] in ("azione USA", "pre-IPO", "azione estera") and t.get("nome") and t["nome"] != t["ticker"]:
        try:
            q = f'"{t["nome"]}" stock when:3d'
            voci += parse_rss(get("GET", GNEWS, {"q": q, "hl": "en-US", "gl": "US", "ceid": "US:en"}), "Google News")
        except Exception as e:  # noqa: BLE001
            errori.append(f"Google {type(e).__name__}")
    if errori and not voci:
        raise RuntimeError(", ".join(errori))
    for v in voci:
        v["ticker_feed"] = t["ticker"]
    return voci


RX_MERCATO = re.compile(r"S&P|Nasdaq|\bDow\b|Wall Street|\bstocks\b|\bfutures\b|\bequities\b|stock market|\bindex\b|"
                        r"\bFed\b|rate cut|inflation|\bCPI\b|\bPCE\b|payrolls|jobs report|Santa Claus rally", re.I)


def _pertinente(v: dict, t: str, alias_t) -> bool:
    """Una voce del feed di un titolo resta se il titolo (o il sommario) cita la società: i feed per simbolo portano anche
    articoli generici. Per gli indici serve una parola del mercato azionario USA nel titolo (RX_MERCATO)."""
    if t in INDICI:
        return bool(RX_MERCATO.search(v["titolo"]))
    if alias_t is None:
        return True
    return bool(alias_t.search(v["titolo"]) or alias_t.search(v.get("sommario") or ""))


def _compatta(v: dict) -> dict:
    """Voce salvata in cache: solo i campi mostrati (il sommario serve solo al filtro di pertinenza)."""
    return {k: v[k] for k in ("titolo", "link", "data", "fonte", "ticker_feed") if k in v}


def giro(data_dir: Path = DATA_DIR, now=None, get=None, env=None, budget_s: float = BUDGET_S) -> dict:
    """Raccoglie, aggiorna la cache in data/eventi_azioni.json e restituisce il blocco per report["eventi_azioni"]."""
    now = _utc(now)
    rete = get or (lambda m, u, p=None, b=None, ua=UA: http(m, u, p, b, ua))
    env = os.environ if env is None else env
    budget = _Budget(budget_s)

    def get(m, u, p=None, b=None, ua=UA):   # ogni richiesta controlla il tempo del giro (rete lenta = cache, non un giro bloccato)
        if not budget.ok():
            raise TimeoutError("tempo del giro finito")
        return rete(m, u, p, b, ua=ua)
    cache = carica(data_dir)
    fonti: dict = {}
    controlli: list[str] = []

    # (b) mercati TradFi di Hyperliquid, una volta al giorno
    def hl_fetch():
        dexs = json.loads(get("POST", HL_URL, None, {"type": "perpDexs"}))
        metas = {d["name"]: json.loads(get("POST", HL_URL, None, {"type": "meta", "dex": d["name"]})) for d in dexs if d}
        ann = json.loads(get("POST", HL_URL, None, {"type": "perpConciseAnnotations"}))
        out = parse_hl(dexs, metas, ann)
        if not out:
            raise ValueError("nessun mercato TradFi")
        return out
    hl = _scarica(cache, "hl", FREQ["hl"], now, hl_fetch, fonti, "Hyperliquid (mercati HIP-3)", budget) or []
    if not hl:
        controlli.append("mercati di Hyperliquid non disponibili: titoli solo da wallet e lista fissa")

    seguiti = leggi_seguiti(data_dir)
    for w in seguiti:
        if _age(w.get("aggiornato_il", "").replace("Z", "+00:00"), now) > 3 * 86400:
            controlli.append(f"{w['nome']}: posizioni ferme al {(w.get('aggiornato_il') or 'n.d.')[:10]}")
    info = titoli_seguiti(seguiti, hl)
    alias = alias_di(info)
    alias_map = dict(alias)

    # eventi d'indice (Google News), al massimo una volta all'ora per ricerca
    grezzi_idx, notizie_idx = [], []
    for idx, q in Q_INDICI.items():
        voci = _scarica(cache, f"indici_{idx}", FREQ["indici"], now,
                        lambda q=q: [_compatta(v) for v in parse_rss(get("GET", GNEWS, {"q": q, "hl": "en-US", "gl": "US",
                                                                                         "ceid": "US:en"}), "Google News")][:60],
                        fonti, f"Google News (eventi {INDICI[idx]})", budget) or []
        for v in voci:
            grezzi_idx += eventi_indice(v, alias)
            notizie_idx.append(dict(v, ticker_feed=idx, feed_indice=True))

    # trimestrali (Alpha Vantage, chiave gratuita), una volta al giorno
    key = (env.get("ALPHAVANTAGE_API_KEY") or "").strip()
    azioni = {t for t, x in info.items() if x["classe"] in ("azione USA", "pre-IPO")}
    if key:
        def av_fetch():   # chiave rifiutata o limite superato: Alpha Vantage risponde 200 con un JSON di avviso, non il CSV
            testo = get("GET", AV_URL, {"function": "EARNINGS_CALENDAR", "horizon": "3month", "apikey": key}).decode("utf-8", "replace")
            if not testo.startswith("symbol,"):
                raise ValueError(f"risposta non CSV: {_clean(testo, 80)}")
            return parse_trimestrali(testo, azioni)
        righe = _scarica(cache, "trimestrali", FREQ["trimestrali"], now, av_fetch, fonti, "Alpha Vantage (trimestrali)", budget) or []
    else:
        righe = (cache.get("trimestrali") or {}).get("dati") or []
        _fonte(fonti, "Alpha Vantage (trimestrali)", "esclusa", None, (cache.get("trimestrali") or {}).get("at"),
               "manca il Secret ALPHAVANTAGE_API_KEY (chiave gratuita)")

    # notizie per titolo prioritario (Yahoo + Google News), al massimo una volta all'ora per titolo
    prio = [x for x in info.values() if x["priorita"]]
    cn = cache.setdefault("notizie", {})
    da_fare = [x for x in prio if _age((cn.get(x["ticker"]) or {}).get("at"), now) >= FREQ["notizie"]]
    esiti: dict[str, object] = {}
    if da_fare and budget.ok():
        def uno(x):
            try:
                return x["ticker"], _feed_titolo(x, get)
            except Exception as e:  # noqa: BLE001
                return x["ticker"], e
        with ThreadPoolExecutor(4) as ex:
            esiti = dict(ex.map(uno, da_fare))
    limite = _iso(now - timedelta(hours=NOTIZIE_ORE))
    ok_n, err_n = 0, []
    for x in prio:
        t = x["ticker"]
        r = esiti.get(t)
        if isinstance(r, list):   # in cache solo le voci pertinenti e recenti, le più nuove prima
            buone = sorted((v for v in r if v["data"] >= limite and _pertinente(v, t, alias_map.get(t))),
                           key=lambda v: v["data"], reverse=True)
            n0 = 2 * MAX_PER_TITOLO   # le più nuove, più fino a 10 altre con un evento datato possibile (indice, lockup, quotazione)
            extra = [v for v in buone[n0:] if any(re.search(rx, v["titolo"], re.I) for k, _, rx, _ in TIPI
                                                   if k in ("indice", "lockup", "quotazione"))][:10]
            cn[t] = {"at": _iso(now), "dati": [_compatta(v) for v in buone[:n0] + extra]}
            ok_n += 1
        elif isinstance(r, Exception):
            err_n.append(t)
            print(f"[eventi_azioni] notizie {t}: {_senza_chiavi(repr(r))[:200]}")
        elif x in da_fare:
            err_n.append(t)
    vecchie = [t for t in cn if t not in info]
    for t in vecchie:
        cn.pop(t)
    _fonte(fonti, "Notizie per titolo (Yahoo Finance RSS + Google News)", "ok" if ok_n or not err_n else "errore",
           sum(len((cn.get(x["ticker"]) or {}).get("dati") or []) for x in prio),
           max([(cn.get(x["ticker"]) or {}).get("at") or "" for x in prio] or [""]) or None,
           (f"non aggiornati: {', '.join(err_n[:8])} (uso l'ultimo dato)" if err_n else
            None if ok_n else "dalla cache (frequenza massima rispettata)"))

    # SEC EDGAR (solo con User-Agent dichiarato dall'utente)
    sec_items = []
    sec_ua = (env.get("SEC_EDGAR_UA") or "").strip()
    if sec_ua:
        sget = lambda u: get("GET", u, None, None, ua=sec_ua)  # noqa: E731
        ciks = _scarica(cache, "sec_cik", FREQ["sec_cik"], now,
                        lambda: {v["ticker"]: v["cik_str"] for v in json.loads(sget(SEC_TICKERS)).values() if v.get("ticker") in azioni},
                        fonti, "SEC EDGAR (elenco CIK)", budget, n_of=len) or {}

        def sec_fetch():
            dal = (now - timedelta(days=ORIZZONTE_GG)).date().isoformat()
            out = []
            for x in prio:
                c = ciks.get(x["ticker"])
                if not c or x["classe"] != "azione USA":
                    continue
                if not budget.ok():
                    break
                time.sleep(SEC_PAUSA)
                out += parse_sec(json.loads(sget(SEC_SUB.format(cik=int(c)))), x["ticker"], dal)
            return out
        sec_items = _scarica(cache, "sec", FREQ["sec"], now, sec_fetch, fonti, "SEC EDGAR (documenti)", budget) or []
    else:
        _fonte(fonti, "SEC EDGAR", "esclusa", motivo="la SEC rifiuta uno User-Agent senza contatto email (403/429): "
                                                    "si attiva solo con il Secret SEC_EDGAR_UA")
    for nome, motivo in ESCLUSE.items():
        _fonte(fonti, nome, "esclusa", motivo=motivo)

    # notizie: feed per titolo + titoli d'indice + SEC, classificate e unite
    grezze = [dict(v) for x in prio for v in ((cn.get(x["ticker"]) or {}).get("dati") or [])]
    grezze += notizie_idx + [dict(v, ticker_feed=v["ticker"]) for v in sec_items]
    grezze = [v for v in grezze if v["data"] >= limite]
    cl = []
    for v in sorted(grezze, key=lambda v: v["data"], reverse=True):
        nel_titolo = [t for t, _ in trova(v["titolo"], alias)]
        if v.get("tipo_sec"):
            tk = [v["ticker"]]
        elif v.get("feed_indice"):   # ricerche sugli indici: i titoli citati, o l'indice se il titolo lo nomina
            rx = RX_NDX if v["ticker_feed"] == "NDX" else RX_SPX
            tk = nel_titolo or ([v["ticker_feed"]] if rx.search(v["titolo"]) else [])
        else:   # dal feed di un titolo: i titoli citati; se nessuno (citato solo nel sommario), quello del feed
            tk = nel_titolo or [v["ticker_feed"]]
        if tk:
            cl.append(dict(classifica(v, nel_titolo), tickers=tk))
    notizie = unisci(cl)
    per: Counter = Counter()
    scelte = []
    for n in sorted(notizie, key=lambda n: n["data"], reverse=True):
        if all(per[t] >= MAX_PER_TITOLO for t in n["tickers"]):
            continue
        for t in n["tickers"]:
            per[t] += 1
        scelte.append({k: n[k] for k in ("titolo", "link", "data", "fonte", "tickers", "tipo", "tipo_it", "impatto", "punteggio",
                                          "perche", "anche") if k in n})
    scelte = scelte[:MAX_NOTIZIE]
    for x in prio:
        if x["classe"] in ("azione USA", "pre-IPO") and not per[x["ticker"]] and x["ticker"] in cn:
            controlli.append(f"{x['ticker']}: nessuna notizia nelle ultime {NOTIZIE_ORE} ore dalle fonti attive")

    # prossimi 14 giorni
    oggi = now.astimezone(NY).date()
    fine = (oggi + timedelta(days=ORIZZONTE_GG)).isoformat()
    ev = (ribilanciamenti(oggi) + eventi_da_indici(grezzi_idx, info, controlli)
          + eventi_da_trimestrali([r for r in righe if r["ticker"] in info], info) + eventi_sblocchi(righe)
          # titoli in tabella: già quotati e con le date del prospetto, quindi niente lockup o «quotazione» letti da un titolo di giornale
          + [e for e in eventi_da_notizie(cl, info) if e["tickers"][0] not in {s["ticker"] for s in SBLOCCHI}])
    lontano = (oggi + timedelta(days=PIU_AVANTI_GG)).isoformat()
    visti, prossimi, piu_avanti = set(), [], []
    for e in sorted(ev, key=lambda e: (e["data"], {"alto": 0, "medio": 1, "basso": 2}[e["impatto"]], e["titolo"])):
        k = (e["data"], e["tipo"], tuple(e["tickers"]))
        if k in visti or e["data"] < oggi.isoformat():
            continue
        visti.add(k)
        e["perche"] = sorted({p for t in e["tickers"] for p in (info.get(t) or {}).get("perche", [])})
        e["nome"] = (info.get(e["tickers"][0]) or {}).get("nome") if e["tickers"] else None
        if e["data"] <= fine:
            prossimi.append(e)
        elif (e["data"] <= lontano or e.get("id")) and e["impatto"] == "alto" and e["tipo"] in TIPI_AVVISO:
            piu_avanti.append(e)

    salva(data_dir, cache)
    for c in controlli:
        print(f"[eventi_azioni] controllo: {c}")
    titoli = [{k: x[k] for k in ("ticker", "nome", "classe", "riferimento", "mappa", "mercati_hl", "perche", "priorita")
               if x["priorita"] or k not in ("riferimento", "mappa") or x["mappa"] != "stesso simbolo"}
              for x in info.values()]
    return {"aggiornato_il": _iso(now), "titoli": titoli, "prossimi": prossimi, "piu_avanti": piu_avanti[:20],
            "notizie": scelte, "fonti": fonti, "controlli": controlli}


# ---------------------------------------------------------------- avviso Telegram «la sera prima»
TIPI_AVVISO = ("indice_ingresso", "indice_uscita", "trimestrale", "lockup", "quotazione")
GG = ("lun", "mar", "mer", "gio", "ven", "sab", "dom")


def avvisi_attivi(env=None) -> bool:
    env = os.environ if env is None else env
    return (env.get("RADAR_EVENTI_AVVISI") or "1").strip() == "1"


def _gg(d: str) -> str:
    x = date.fromisoformat(d)
    return f"{GG[x.weekday()]} {x.strftime('%d/%m')}"


def eventi_domani(blocco: dict, domani: str) -> list[tuple[dict, str]]:
    """(evento, "effettivo"|"chiusura") ad alto impatto con data = domani o, per gli indici, chiusura dei fondi = domani."""
    out = []
    for e in (blocco or {}).get("prossimi") or []:
        if e.get("impatto") != "alto" or e.get("tipo") not in TIPI_AVVISO or not e.get("tickers"):
            continue
        if e.get("data") == domani:
            out.append((e, "effettivo"))
        elif e.get("chiusura_fondi") == domani and e["tipo"].startswith("indice_"):
            out.append((e, "chiusura"))
    return out


def testo_sera(eventi: list[tuple[dict, str]], domani: str) -> str:
    from . import telegram as tg
    righe = []
    for e, quando in eventi:
        tk = e["tickers"][0]
        chi = f"<b>{tg.esc(tk)}</b>" + (f" ({tg.esc(e['nome'])})" if e.get("nome") and e["nome"] != tk else "")
        dove = INDICI.get(e.get("indice") or "", "")
        if e["tipo"].startswith("indice_"):
            verbo = "ingresso nel" if e["tipo"] == "indice_ingresso" else "uscita dal"
            if quando == "chiusura":
                r = (f"{chi} · domani alla chiusura i fondi indice {'comprano' if e['tipo'] == 'indice_ingresso' else 'vendono'}: "
                     f"{verbo} {tg.esc(dove)} effettivo {_gg(e['data'])}")
            else:
                r = f"{chi} · {verbo} {tg.esc(dove)}, effettivo prima dell'apertura"
        elif e["tipo"] == "trimestrale":
            stima = f" · stima EPS {e['stima_eps']:.2f}".replace(".", ",") if isinstance(e.get("stima_eps"), (int, float)) else ""
            r = f"{chi} · trimestrale ({tg.esc(e.get('ora') or 'orario non indicato')}){stima}"
        else:
            r = f"{chi} · {tg.esc(e.get('breve') or e.get('tipo_it', e['tipo']).lower())}"
        perche = "; ".join(p for p in e.get("perche") or [] if not p.startswith("mercato su"))
        righe.append("• " + r + (f"\n   <i>{tg.esc(perche)}</i>" if perche else ""))
    fonti = [f'<a href="{html.escape(e["link"], quote=True)}">{tg.esc(e["tickers"][0])} · {tg.esc(e["fonte"])}</a>' for e, _ in eventi if e.get("link")]
    return tg.msg(tg.head("📅", "Azioni", f"domani {_gg(domani)}"), *righe, tg.details(*fonti),
                  "Solo informativo: non è un segnale.", tg.foot("notizie", "Notizie"))


def avviso_sera(report: dict, ora, st: dict | None = None, send=None, env=None) -> bool:
    """Alle 20:00–20:59 di Roma, al massimo un messaggio al giorno con gli eventi ad alto impatto di domani; marcatore
    st["eventi_azioni"]["sera"] solo a invio confermato. Nessun evento, blocco assente o interruttore spento = nessun invio."""
    if not avvisi_attivi(env) or st is None:
        return False
    loc = _utc(ora).astimezone(ROMA)
    if loc.hour != ORA_SERA:
        return False
    oggi = loc.date().isoformat()
    s = st.get(KEY_STATO) or {}
    if s.get("sera") == oggi:
        return False
    blocco = (report or {}).get("eventi_azioni")
    if not isinstance(blocco, dict) or not blocco.get("prossimi"):
        return False
    domani = (loc.date() + timedelta(days=1)).isoformat()
    ev = eventi_domani(blocco, domani)
    if not ev:
        return False
    if send is None:
        from . import telegram as tg
        send = tg.send
    if send(testo_sera(ev, domani)):
        st[KEY_STATO] = dict(s, sera=oggi)
        return True
    print("[eventi_azioni] avviso della sera non confermato da Telegram: si riprova al prossimo giro della fascia")
    return False


# ---------------------------------------------------------------- promemoria Telegram «qualche giorno prima» degli sblocchi pesanti
def testo_sblocco(e: dict, mancano: int) -> str:
    from . import telegram as tg
    tk, cert = e["tickers"][0], e.get("certezza")
    quando = {"ufficiale": "", "stimata": " (data stimata, non ufficiale)", "al più tardi": " (termine ultimo: può essere già avvenuto)"}.get(cert, "")
    righe = [f"• <b>{tg.esc(tk)}</b> · {tg.esc(e['breve'].split(' (')[0])}",
             f"• Quando: <b>{_gg(e['data'])}</b>{quando}, fra {mancano} {'giorno' if mancano == 1 else 'giorni'} di borsa"]
    if e.get("risultati"):
        righe.append(f"• Risultati: {_gg(e['risultati'])}. Uno short aperto prima li attraversa: il prezzo può saltare in entrambi i versi")
    righe.append("• Promemoria chiesto da te: decidere se aprire lo short, con stop e importo già fissati")
    return tg.msg(tg.head("📅", tk, "sblocco azioni in arrivo"), *righe,
                  tg.details("Azioni vendibili non vuol dire vendute, e la data è nota al mercato.",
                             "Allo sblocco del 15/12/2026 il titolo è salito: 113,90 $ il 10/12, 136,88 $ il 17/12."),
                  "Promemoria: non è un segnale.", tg.foot("notizie", "Notizie"))


def avviso_sblocchi(report: dict, ora, st: dict | None = None, send=None, env=None) -> int:
    """Promemoria per gli eventi con "promemoria": il primo da 5 giorni di borsa prima, il secondo da 2, fra le 14:00 e le 21:59 di
    Roma nei giorni di borsa. Marcatore st["eventi_azioni"]["sblocchi"][id|data|soglia] solo a invio confermato: se la data cambia
    il promemoria riparte. Data comunicata tardi = parte solo quello della fascia in corso. Restituisce i messaggi inviati."""
    if not avvisi_attivi(env) or st is None:
        return 0
    loc = _utc(ora).astimezone(ROMA)
    blocco = (report or {}).get("eventi_azioni")
    if not 14 <= loc.hour < 22 or not di_borsa(loc.date()) or not isinstance(blocco, dict):
        return 0
    n = 0
    for e in (blocco.get("prossimi") or []) + (blocco.get("piu_avanti") or []):
        if not e.get("promemoria"):
            continue
        mancano = giorni_borsa_fra(loc.date(), date.fromisoformat(e["data"]))
        soglia = min((g for g in PROMEMORIA_GG if 1 <= mancano <= g), default=None)
        if soglia is None:
            continue
        s = st.get(KEY_STATO) or {}
        k = f"{e['id']}|{e['data']}|{soglia}"
        if k in (s.get("sblocchi") or {}):
            continue
        if send is None:
            from . import telegram as tg
            send = tg.send
        if send(testo_sblocco(e, mancano)):
            st[KEY_STATO] = dict(s, sblocchi=dict(s.get("sblocchi") or {}, **{k: loc.date().isoformat()}))
            n += 1
        else:
            print("[eventi_azioni] promemoria dello sblocco non confermato da Telegram: si riprova al prossimo giro")
    return n
