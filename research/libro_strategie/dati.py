"""Dati comuni dell'Excel (excel.py) e della sezione «Confronto strategie» del sito (sito.py): legge i pkl di r_*.py, pulisce i testi, dà famiglia, giudizio e misure per periodo."""
from comune import *
import glob

S = {d["id"]: d for d in (pickle.load(open(p, "rb")) for p in glob.glob(str(FUORI / "*.pkl")))}; assert all(d["ok"] for d in S.values()); assert len(S) == 101, len(S)
REG = {"C2": "Vende allo scoperto una moneta 30 giorni prima che si sblocchi almeno il 5% dei suoi token e compra BTC per lo stesso importo: guadagna se la moneta fa peggio di BTC, anche in un mercato che sale. Chiude il giorno dello sblocco. Stop 30%, massimo 4 posizioni.",
       "S2": "W3.2 applicata alle altcoin liquide (almeno 50 M$ al giorno), massimo 3 posizioni, solo quando W3.2 su BTC è nello stesso verso.", "S3": "W3.2 sulle altcoin liquide nel verso di W3.2 su BTC, solo se il flusso della moneta è nel 20% più forte.",
       "S4": "W3.2 sulle altcoin liquide nel verso di W3.2 su BTC e con flusso forte, solo vendite allo scoperto.", "N2": "Vende allo scoperto i perp quotati da 15 a 180 giorni che stanno sotto il prezzo del primo giorno, coperti con BTC."}
PROVA = {"w32": "in uso sul sito", "w32_btc": "metà BTC di W3.2", "w32_eth": "metà ETH di W3.2", "w32_opzioni": "in uso dal 23/12/2026; le opzioni restano in utile anche senza le 2 migliori; solo 14 casi", "conto_unico": "seguita sulla carta, solo come registro", "solo_opzioni": "solo 14 opzioni", "trx": "in osservazione; 2 operazioni fanno gran parte dell'utile", "w32_trx": "in osservazione sulla carta",
         "due_7": "4 prove su 5; dipende da poche settimane", "due_lun": "accantonata da te; dipende da poche settimane", "libro": "4 prove su 5; dipende da poche settimane", "coro_C3": "stesse operazioni di W3.2 con più capitale: più rischio", "coro_C2": "meno regolare di W3.2", "coro_C1": "peggio di W3.2",
         "A1": "batte il caso, ma il calo è doppio", "A2": "non distinguibile dal caso; calo troppo alto", "A3": "non distinguibile dal caso; calo troppo alto", "A4": "utile, ma dipende dalla salita dell'oro", "C1": "non distinguibile dal caso; calo troppo alto", "C2": "la più interessante sulle altcoin; non confermata", "C3": "non distinguibile dal caso", "C4": "non distinguibile dal caso",
         **{f"C{i}_w32": "meglio di W3.2 nel passato; sblocchi non confermati" for i in range(1, 5)}, "S1": "non distinguibile dal caso; calo troppo alto", "S2": "non distinguibile dal caso; calo troppo alto", "S3": "non distinguibile dal caso; calo troppo alto", "S4": "solo 24 operazioni",
         "alt_A3": "3 prove su 4; 2021 decisivo", "R3": "confermata in parte; in osservazione sul sito", "w32_r3": "rispetta il calo del 10%; unione non confermata", "w32_rid": "W3.2 con meno capitale", "B1": "con costi doppi va a zero", "strappo4": "con gli stop resta poco", "strappo3": "con gli stop resta poco", "opz_B4": "utile piccolo, 22 operazioni", "N2": "non distinguibile dal caso; calo troppo alto", "rif_btc": "riferimento", "rif_eth": "riferimento"}
GIUD = {**dict.fromkeys(["w32", "w32_opzioni"], "In uso"), **dict.fromkeys(["conto_unico", "trx", "w32_trx", "R3"], "Sulla carta"), **dict.fromkeys(["w32_btc", "w32_eth", "w32_rid", "coro_C3"], "Variante di W3.2"), **dict.fromkeys(["rif_btc", "rif_eth"], "Riferimento"),
        **dict.fromkeys(["solo_opzioni", "due_7", "due_lun", "libro", "A4", "opz_B4", "C2", "C2_w32", "w32_r3", "strappo3", "strappo4"], "Da approfondire")}
FAM = {"W3.2": "W3.2 e varianti", "Unioni con W3.2": "W3.2 e varianti", "Altcoin": "Altcoin", "Palestra": "Palestra", "Modelli che imparano": "Modelli che imparano", "Balzi e strappi": "Balzi e strappi", "Dwell block": "Dwell block", "Riferimento": "Riferimento"}
def famiglia(d):
    k = d["id"]
    if k in ("coro_C1", "coro_C2"): return "W3.2 e varianti"
    if k.startswith("opz_") or k == "solo_opzioni": return "Opzioni"
    if k == "trx": return "Altcoin"
    if k in ("A1", "A2", "A3"): return "Oro"
    if k == "A4": return "W3.2 e varianti"
    if k in ("C1", "C2", "C3", "C4"): return "Sblocchi di token"
    return FAM[d["gruppo"]]


for k, d in S.items():
    d["regole"] = REG.get(k, d["regole"]).replace("Come B1,", "Compra subito dopo un balzo di prezzo e volume, su 12 monete,").replace("w3.2", "W3.2").replace("Come la rotazione a 8 settimane,", "Ogni mercoledì tiene fra BTC e oro quello salito di più, o dollari se scendono entrambi,").replace("Come la 4/8/12, ma riduce", "Rotazione BTC-oro su 4, 8 e 12 settimane, che riduce").replace("Come il condor, solo", "Vende una put e una call BTC lontane dal prezzo, solo")
    d["nota"] = d["nota"].strip().replace("55.400", "56.100").replace("chiesto dall'utente", "che hai chiesto").replace("Accantonata dall'utente", "Accantonata da te")
    if k == "pal_insieme_A0": d["nota"] += " Dopo il calo del 10% il conto quasi si ferma: 706 operazioni su 1.060 hanno un importo quasi nullo."
    c = d["curva"]; c = c[~c.index.duplicated(keep="last")]; d["giorni"] = c.reindex(pd.date_range(c.index[0], c.index[-1])).ffill(); d["fam"] = famiglia(d); su = c.iloc[-1] > K0
    d["giud"] = GIUD.get(k, "Non confermata" if su else "In perdita"); d["prova"] = PROVA.get(k, "in perdita" if not su else "in utile, ma rende meno di W3.2" if k.startswith("ml_") else "non distinguibile dal caso")
    o = d["ops"]; d["costi"] = 0.
    if o is not None: m = o["Lato"] == "—"; d["costi"] = float(o.loc[m, "Guadagno $"].sum()); o = o[~m].reset_index(drop=True); o["Moneta"] = o["Moneta"].astype(str).str.replace("BTC opzione ", "BTC ", regex=False); d["ops"] = o
ORDINE = sorted(S.values(), key=lambda d: -d["curva"].iloc[-1])


def w32_uguale(m):
    """Rendimento medio l'anno di W3.2 negli stessi giorni della misura m (None se W3.2 non copre il periodo)."""
    g = S["w32"]["giorni"]; a, b = m["dal"], m["al"]
    if a < g.index[0] or b > g.index[-1]: return None
    v = a - pd.Timedelta(days=1); return (float(g[b]) / (float(g[v]) if v in g.index else K0)) ** (365.25 / ((b - a).days + 1)) - 1


def misure(d, dal=None):
    """Misure giornaliere dal giorno dato (conto riportato a 10.000 $ alla vigilia); None se la strategia parte dopo."""
    g = d["giorni"]; i = g.index[0]
    if dal is not None:
        dal = T(dal)
        if i > dal + pd.Timedelta(days=1): return None
        if i < dal: b = float(g[dal - pd.Timedelta(days=1)]); g = g[dal:] / b * K0; i = dal
    c = pd.concat([pd.Series([K0], [g.index[0] - pd.Timedelta(days=1)]), g]); a = len(g) / 365.25; f = float(c.iloc[-1]); r = c.pct_change().dropna(); dd = c / c.cummax() - 1
    m = dict(dal=g.index[0], al=g.index[-1], fin=f, anno=(f / K0) ** (1 / a) - 1, calo=float(dd.min()), sharpe=float(r.mean() / r.std() * 365.25 ** .5) if r.std() > 0 else 0., n=None, na=None, vinte=None, pf=None)
    o = d["ops"]
    if o is not None:
        o = o if dal is None else o[o["Entrata"] >= i.normalize()]; k = o[o["Uscita"].notna()]["Guadagno $"]; p = -k[k <= 0].sum(); m.update(n=len(o), na=len(o) / a, vinte=float((k > 0).mean()) if len(k) else None, pf=float(k[k > 0].sum() / p) if p > 0 else None)
    return m
