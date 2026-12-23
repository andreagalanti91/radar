"""Due motori (solo lunedì con operazioni; 7 giorni come curva) e altcoin S1–S4."""
from comune import *
G = "Altcoin"
os.chdir(RIC / "due_motori"); sys.path[:0] = [str(RIC / "due_motori")]
import movimenti as MV
Tt, eq, costo, fermo, b = MV.calcola(); o = [op(r.Moneta, r.Lato, r.Entrata, None if pd.isna(r.Uscita) else r.Uscita, r[5], r[7], r[9], r[11], r.Motivo) for r in Tt.itertuples()]
o = [op(r["Moneta"], r["Lato"], r["Entrata"], None if pd.isna(r["Uscita"]) else r["Uscita"], r["Prezzo entrata"], r["Prezzo uscita"], r["Importo $"], r["Risultato $"], r["Motivo"]) for r in Tt.to_dict("records")]
o.append(op("(costi di spostamento fra i due motori)", "—", eq.index[-1], eq.index[-1], None, None, 0.0, -costo, "costo totale del periodo"))
TD = "W3.2 su BTC ed ETH, e con i soldi che W3.2 non usa un secondo libro: compra le 8 altcoin con il flusso d'acquisto più forte e vende allo scoperto le 8 più deboli. Si aggiorna una volta a settimana."
salva("due_lun", "Due motori, solo lunedì", G, TD + " Versione che opera solo il lunedì.", eq, o, None, nota="Accantonata dall'utente il 22/12 (troppe operazioni in perdita).")
C = pd.read_csv(RIC / "due_motori/curve.csv", index_col=0, parse_dates=True)
salva("due_7", "Due motori, diviso sui 7 giorni", G, TD + " Versione divisa in sette parti, una per giorno della settimana.", C["SUN due motori"] * K0, None, 188682, 2, nota="Senza le 10 settimane migliori il rendimento totale scende a +99%; attesa prudente del revisore 5–15 punti l'anno.")
salva("libro", "Solo il libro di altcoin (senza W3.2)", G, "Solo il secondo motore: 8 altcoin comprate e 8 vendute, diviso sui 7 giorni.", C["libro"] * K0, None, 68038, 2)
# S1–S4
os.chdir(RIC / "w32_unita"); sys.path[:0] = [str(RIC / "w32_unita")]
from multiprocessing import Pool
import run as R
U, E, K = R.U, R.E, R.K


def main():
    pn, _, _ = R.P.carica_ls(); M = E.matrici(pn); pf = E.L.pf14z(pn); M["cal"] = pn["open"].index
    R.FR = {s: pd.DataFrame({k: pn[k][s] for k in ("open", "high", "low", "close")} | {"funding": pn["f"][s], "pf14z": pf[s]}) for s in M["serie"] if pn["close"][s].notna().sum() >= 320 and np.nanmax(M["liq"][:, M["serie"].get_loc(s)]) >= U.LIQ}
    with Pool(3) as po: Z = po.map(R._uno, [(s, 6) for s in R.FR], chunksize=20)
    cand = {s: v for (s, _), v in Z if v}; e, lato, _ = R.nucleo(6); ixa = e["BTC"].index[e["BTC"].index <= U.A1]; tr = {(s, T(t["entry"])): t for s, v in cand.items() for t in v[0]}
    D = {"S1": ("Altcoin con il segnale W3.2", "W3.2 applicata alle altcoin liquide (almeno 50 M$ al giorno), massimo 3 posizioni.", 18715), "S2": ("Altcoin W3.2 nel verso di BTC", "Come sopra, solo quando W3.2 su BTC è nello stesso verso.", 38173), "S3": ("Altcoin W3.2 con BTC e flusso forte", "Come sopra, solo se il flusso della moneta è nel 20% più forte.", 18463), "S4": ("Altcoin W3.2 con BTC e flusso, solo short", "Come sopra, solo vendite allo scoperto.", 11307)}
    for v, (nome, testo, att) in D.items():
        q = U.scegli(cand, M, lato, v); eq = np.ones(len(ixa)); att_, chiuso, prima, out = [], 0., 1., []                       # come wu.conto_alt, segnando i dollari
        ini = {}; [ini.setdefault(x["entra"], []).append(x) for x in q]
        for i, g in enumerate(ixa):
            for x in ini.get(g, []): att_.append((x, prima / 3))
            vv = 0.
            for x, k in list(att_):
                r = float(x["eq"].asof(g)) / x["e0"] - 1 - x["extra"] if g < x["fine"] else x["pnl"]
                if g >= x["fine"]:
                    chiuso += k * r; att_.remove((x, k)); t = tr[x["serie"], x["entra"]]; ap = x["aperta"]
                    out.append(op(U.spoglia(x["serie"]), x["lato"], x["entra"], None if ap else x["fine"], t["entry_px"], t.get("exit_px") if not ap else float(pn["close"][x["serie"]][x["fine"]]), t["expo"] * k * K0, k * r * K0, "ancora aperta" if ap else MOT.get(t.get("reason"), t.get("reason"))))
                else: vv += k * r
            prima = eq[i] = 1 + chiuso + vv
        salva(v, nome, G, testo, pd.Series(eq, ixa) * K0, out, att, 2)


if __name__ == "__main__": main()
