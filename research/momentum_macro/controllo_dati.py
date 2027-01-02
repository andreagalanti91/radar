"""Integrità delle tabelle dell'epoca: ogni fine mese deve avere ~26 mesi di dati, l'ultimo di 1–2 mesi prima; nessun salto assurdo."""
import pandas as pd
import mm_dati as M
for s in M.EPOCA:
    e = pd.read_csv(M.DATI / f"{s}_epoca.csv.gz", parse_dates=["vintage", "date"])
    g = e.groupby("vintage")["date"].agg(["count", "max"])
    et = (g.index.year - g["max"].dt.year) * 12 + g.index.month - g["max"].dt.month
    x = e.sort_values(["vintage", "date"]); sal = (x.groupby("vintage")["value"].pct_change().abs() > .05) if s != "UNRATE" else (x.groupby("vintage")["value"].diff().abs() > 1)
    print(f"{s}: {len(g)}/{len(M.MESI)} fine mese · righe per fine mese {g['count'].min()}–{g['count'].max()} · età dell'ultimo mese {et.value_counts().sort_index().to_dict()}"
          f" · età > 1: {[str(t.date()) for t in g.index[et > 1]][:20]} · doppioni {int(e.duplicated(['vintage', 'date']).sum())} · salti forti in {sorted(set(x[sal.fillna(False)]['date'].dt.strftime('%Y-%m')))}")
