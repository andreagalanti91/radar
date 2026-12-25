"""Excel dello studio: Riepilogo, Idee, Monete, Anno per anno, Operazioni (online e stop su misura, BTC)."""
import json, numpy as np, pandas as pd, q; from concurrent.futures import ProcessPoolExecutor; from openpyxl import Workbook; from openpyxl.styles import Font, PatternFill, Alignment; from openpyxl.utils import get_column_letter as L_
KO = 60000
def uno(a): z = q.Mon(a); return a, {(v, p): z.opera(v, *p) for v in [()] + [(i,) for i in q.MOD] + [(3, 12)] for p in ((2018, 2022), (2023, 2026), (2018, 2026))}, z.g0
if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex: X = {a: (r, g) for a, r, g in ex.map(uno, q.MON)}
    T, g0 = X["BTC"]; F, B, G = Font(name="Arial", size=10), Font(name="Arial", size=10, bold=True), PatternFill("solid", fgColor="E8EEF9"); W = Workbook(); FI = (2018, 2026)
    def foglio(n, larg): s = W.create_sheet(n); [s.column_dimensions.__getitem__(L_(i + 1)).__setattr__("width", w) for i, w in enumerate(larg)]; s.sheet_view.showGridLines = False; return s
    def riga(s, r, v, f=None, b=False, col=1):
        for i, x in enumerate(v):
            c = s.cell(r, col + i, x); c.font = B if b else F; c.alignment = Alignment(wrap_text=True, vertical="top")
            if b: c.fill = G
            if f and f[i]: c.number_format = f[i]
    W.remove(W.active); R = foglio("Riepilogo", [46, 17, 17, 17, 17, 17]); OPS = {}
    for v, n in (((), "Op_online"), ((3,), "Op_stop_su_misura")):
        s = foglio(n, [18, 8, 12, 9, 10, 18, 12, 11, 12, 13, 14, 10]); t = T[(v, FI)]; N = len(t["e"]); OPS[v] = (n, N); riga(s, 1, ["Ingresso (UTC)", "Verso", "Prezzo", "Stop", "Obiettivo", "Uscita (UTC)", "Motivo", "Risultato", "Quota conto", "Utile $", "Conto $", "Anno"], b=True)
        for i in range(N):
            k = i + 2; riga(s, k, [(g0 + pd.Timedelta(minutes=int(t["e"][i]))).to_pydatetime(), "long" if t["s"][i] > 0 else "short", float(t["p"][i]), float(t["S"][i]), float(t["T"][i]), (g0 + pd.Timedelta(minutes=int(t["x"][i]))).to_pydatetime(), {1: "stop", 2: "obiettivo", 3: "pari", 4: "tempo"}[int(t["mot"][i])], float(t["r"][i]), f"=MIN(1,Riepilogo!$B$4/(D{k}+0.0009))", f"=K{k-1}*I{k}*H{k}" if i else f"=Riepilogo!$B$3*I{k}*H{k}", f"=K{k-1}+J{k}" if i else f"=Riepilogo!$B$3+J{k}", int(t["anno"][i])], ["dd/mm/yyyy hh:mm", None, "#,##0", "0.0%", "0.0%", "dd/mm/yyyy hh:mm", None, "0.00%", "0.0%", "#,##0", "#,##0", "0"])
        s.freeze_panes = "A2"; s.auto_filter.ref = f"A1:L{N+1}"
    riga(R, 1, ["Infraday: idee per migliorarla (BTC, 2018-2026)"]); R.merge_cells("A1:F1"); R["A1"].font = Font(name="Arial", size=14, bold=True)
    riga(R, 3, ["Capitale iniziale $ (modificabile)", KO], [None, "#,##0"]); riga(R, 4, ["Rischio a operazione (modificabile)", .005], [None, "0.0%"]); R["B3"].font = R["B4"].font = Font(name="Arial", size=10, color="0000FF")
    riga(R, 6, ["BTC", "Online", "Stop su misura"], b=True); f = lambda c: [c.format(n=n, m=N + 1) for n, N in OPS.values()]
    for i, (a, c, fm) in enumerate((("Operazioni", "=COUNT({n}!H2:H{m})", "0"), ("Vinte", "=COUNTIF({n}!H2:H{m},\">0\")/COUNT({n}!H2:H{m})", "0%"), ("Conto finale $", "={n}!K{m}", "#,##0"), ("Rendimento", "={n}!K{m}/$B$3-1", "0.0%"), ("Utili / perdite", "=SUMIF({n}!J2:J{m},\">0\")/-SUMIF({n}!J2:J{m},\"<0\")", "0.00"))): riga(R, 7 + i, [a, *f(c)], [None, fm, fm])
    riga(R, 12, ["Calo massimo (dallo studio, rischio 0,5%)", *(q.conto(T[(v, FI)])["dd"] for v in ((), (3,)))], [None, "0.0%", "0.0%"])
    for i, x in enumerate(("Su BTC la versione online resta la migliore: nessuna delle 13 idee la supera nei due periodi.", "«Stop su misura» (metà della volatilità giornaliera, fra 0,8% e 3%) supera le condizioni fissate prima, perché aiuta le altre monete. Con costi doppi però il vantaggio sparisce.", "Uscita parziale a +1% e stop in pari: meno calo, ma anche molto meno guadagno.", "Le regole sono state scelte sul 2018-22 e verificate sul 2023-26. Dettagli nei fogli Idee e Monete.")): riga(R, 14 + i, [x]); R.merge_cells(start_row=14 + i, start_column=1, end_row=14 + i, end_column=6); R.row_dimensions[14 + i].height = 44
    I = foglio("Idee", [30, 13, 13, 13, 13, 13, 13, 13, 13]); riga(I, 1, ["Modifica", "BTC conto 2018-22", "BTC conto 2023-26", "BTC conto 2018-26", "BTC calo", "BTC operazioni", "Sei monete: media 2018-22 (R)", "Sei monete: media 2023-26 (R)", "Operazioni sei monete"], b=True)
    for i, v in enumerate([()] + [(j,) for j in q.MOD] + [(3, 12)]):
        c = q.conto(T[(v, FI)]); u, w = (q.insieme([X[a][0][(v, p)] for a in q.MON]) for p in ((2018, 2022), (2023, 2026))); riga(I, 2 + i, [q.nome(v), *(q.conto(T[(v, p)])["fine"] * 6 for p in ((2018, 2022), (2023, 2026), FI)), c["dd"], c["n"], u[0], w[0], u[3] + w[3]], [None, "#,##0", "#,##0", "#,##0", "0.0%", "0", "+0.000;-0.000", "+0.000;-0.000", "#,##0"]); print(q.nome(v), round(c["fine"] * 6), round(c["dd"] * 100, 1), c["n"], f"{u[0]:+.3f} {w[0]:+.3f}")
    riga(I, 18, ["Ogni periodo parte da 60.000 $. R = guadagno medio diviso il rischio: +0,03 vuol dire 3 $ ogni 100 rischiati. Le modifiche non finaliste sono state verificate sul 2023-26 solo per completezza, a scelta fatta."]); I.merge_cells("A18:I18"); I.row_dimensions[18].height = 32; I.freeze_panes = "B2"
    M = foglio("Monete", [12, 15, 12, 17, 12, 19, 12]); riga(M, 1, ["Moneta", "Online", "Calo", "Stop su misura", "Calo", "Stop su misura e corsa ≥4%", "Calo"], b=True)
    for i, a in enumerate(q.MON): riga(M, 2 + i, [a] + [y for v in ((), (3,), (3, 12)) for c in [q.conto(X[a][0][(v, FI)])] for y in (c["fine"] * 6, c["dd"])], [None] + ["#,##0", "0.0%"] * 3)
    A = foglio("Anno per anno", [10, 14, 16, 14, 16]); riga(A, 1, ["Anno", "Online: op", "Online: utile $", "Su misura: op", "Su misura: utile $"], b=True)
    for i, y in enumerate(range(2018, 2027)): riga(A, 2 + i, [y] + [x for n, N in OPS.values() for x in (f"=COUNTIF({n}!L2:L{N+1},A{2+i})", f"=SUMIF({n}!L2:L{N+1},A{2+i},{n}!J2:J{N+1})")], ["0", "0", "#,##0", "0", "#,##0"])
    riga(A, 11, ["Totale"] + [f"=SUM({c}2:{c}10)" for c in "BCDE"], [None, "0", "#,##0", "0", "#,##0"], b=True)
    W._sheets = [W[n] for n in ("Riepilogo", "Idee", "Monete", "Anno per anno", "Op_online", "Op_stop_su_misura")]; W.save("Infraday_idee.xlsx")
