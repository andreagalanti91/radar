"""momentum_macro · scarico (nessun esito calcolato qui). FRED fredgraph.csv e ALFRED alfredgraph.csv, senza chiave, con curl
com'è (come research/previsionale2/p2_fetch.py): al massimo 2 richieste insieme, pausa di 1 s. Un rifiuto ferma quella serie.
Uso: python mm_scarica.py correnti | epoca SERIE | oro | prezzi      → dati/"""
from __future__ import annotations

import io
import re
import subprocess
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.etree import ElementTree as ET

import pandas as pd

HERE = Path(__file__).resolve().parent
DATI = HERE / "dati"
CORRENTI = ["WALCL", "WTREGEN", "RRPONTSYD", "CPIAUCNS", "ICNSA", "BAA10Y", "DGS2", "DTWEXBGS", "DFF", "SP500"]
EPOCA = ["M2SL", "INDPRO", "UNRATE", "CPIAUCNS"]
MESI = pd.date_range("1985-12-31", "2026-12-31", freq="ME")
LOTTO = 12


def scarica(url: str, prove: int = 2) -> bytes:
    for k in range(prove):
        p = subprocess.run(["curl", "-sS", "-f", "-L", "-m", "90", url], capture_output=True)
        time.sleep(1.0)
        if p.returncode == 0 and p.stdout:
            return p.stdout
        err = p.stderr.decode()[:200]
        if "403" in err or "429" in err:          # rifiuto o limite: ci si ferma, non si aggira
            break
        time.sleep(4)
    raise RuntimeError(f"{url}: {err}")


def correnti() -> None:
    for s in CORRENTI:
        d = pd.read_csv(io.BytesIO(scarica(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}")), na_values=["."])
        d.columns = ["date", s]
        d = d.dropna()
        d.to_csv(DATI / f"{s}.csv.gz", index=False)
        print(s, d["date"].iloc[0], d["date"].iloc[-1], len(d), d[s].iloc[-1], flush=True)


def epoca(s: str) -> None:
    """Formato lungo: vintage (fine mese), date (mese osservato), value: gli ultimi 24 mesi noti a quella data."""
    lotti = [MESI[i:i + LOTTO] for i in range(0, len(MESI), LOTTO)]

    def uno(l):
        da = str((l[0] - pd.DateOffset(months=26)).replace(day=1).date())
        q = (f"https://alfred.stlouisfed.org/graph/alfredgraph.csv?id={','.join([s] * len(l))}"
             f"&vintage_date={','.join(str(x.date()) for x in l)}&cosd={','.join([da] * len(l))}")
        d = pd.read_csv(io.BytesIO(scarica(q)), na_values=["."])
        m = d.melt(d.columns[0], var_name="vintage", value_name="value").dropna()
        m.columns = ["date", "vintage", "value"]
        m["vintage"] = pd.to_datetime(m["vintage"].str.extract(r"_(\d{8})$")[0], format="%Y%m%d")
        m["date"] = pd.to_datetime(m["date"])
        if not (set(m["vintage"]) <= set(l) and (m["date"] < m["vintage"]).all()):
            raise ValueError(f"{s} {l[0].date()}: colonne {list(d.columns)[:3]}, righe anomale {m[~m['vintage'].isin(l) | (m['date'] >= m['vintage'])].head(3).to_dict('records')}")
        return m[m["date"] >= m["vintage"] - pd.DateOffset(months=26)]
    with ThreadPoolExecutor(2) as ex:
        t = pd.concat(list(ex.map(uno, lotti))).sort_values(["vintage", "date"])
    t[["vintage", "date", "value"]].to_csv(DATI / f"{s}_epoca.csv.gz", index=False)
    print(s, "vintage da", t["vintage"].min().date(), "a", t["vintage"].max().date(), "· fine mese senza dati:",
          [str(x.date()) for x in MESI if x not in set(t["vintage"])][:3], "… n", len(set(MESI) - set(t["vintage"])), flush=True)


def oro() -> None:
    """Oro mensile (media del mese) dal Pink Sheet della Banca Mondiale: serve prima dei future (30/08/2000)."""
    b = scarica("https://thedocs.worldbank.org/en/doc/18675f1d1639c7a34d463f59263ba0a2-0050012025/related/CMO-Historical-Data-Monthly.xlsx")
    z = zipfile.ZipFile(io.BytesIO(b))
    ns = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    ss = ["".join(t.text or "" for t in x.iter(f"{{{ns['a']}}}t")) for x in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    fogli = [x.get("name") for x in ET.fromstring(z.read("xl/workbook.xml")).find("a:sheets", ns)]
    k = fogli.index("Monthly Prices") + 1
    righe = []
    for r in ET.fromstring(z.read(f"xl/worksheets/sheet{k}.xml")).iter(f"{{{ns['a']}}}row"):
        v = {}
        for c in r:
            x = c.find("a:v", ns)
            if x is not None:
                v[re.match(r"[A-Z]+", c.get("r"))[0]] = ss[int(x.text)] if c.get("t") == "s" else x.text
        righe.append(v)
    col = next(c for v in righe for c, t in v.items() if str(t).strip() == "Gold")
    unit = [str(v[col]) for v in righe[:12] if col in v]
    o = [(f"{v['A'][:4]}-{v['A'][5:]}", float(v[col])) for v in righe if re.fullmatch(r"\d{4}M\d\d", str(v.get("A", "")))]
    d = pd.DataFrame(o, columns=["mese", "oro_medio"])
    d.to_csv(DATI / "oro_banca_mondiale.csv", index=False)
    print("oro", unit, d.iloc[0].tolist(), d.iloc[-1].tolist(), len(d))


if __name__ == "__main__":
    DATI.mkdir(exist_ok=True)
    {"correnti": correnti, "oro": oro}[sys.argv[1]]() if sys.argv[1] != "epoca" else epoca(sys.argv[2])
