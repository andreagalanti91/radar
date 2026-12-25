"""Mappa di tutti i livelli Dwell di adesso. Uso: mappa.py uscita.png"""
import sys, io, contextlib; F = sys.argv[1]
with contextlib.redirect_stdout(io.StringIO()): exec(open("adesso.py").read())
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.dates as md
h = d[d.index >= "2026-12-02 12:00"].resample("2h").agg(dict(open="first", high="max", low="min", close="last")); fig, ax = plt.subplots(figsize=(10, 12), dpi=170, facecolor="#0e1116"); ax.set_facecolor("#0e1116")
for t, r in h.iterrows():
    c = "#d9dde3" if r.close >= r.open else "#4c7dff"; ax.plot([t, t], [r.low, r.high], color=c, lw=.8, zorder=3); ax.plot([t, t], [r.open, r.close], color=c, lw=2.4, solid_capstyle="butt", zorder=3)
fine = ora + pd.Timedelta(days=.6); og = [round(float(x), 1) for x in oggi]; S = [q for q in sorted(T) if 42800 < q < 54300]; ult = 0
for q in S:
    c = d[(d.low <= q * 1.001) & (d.high >= q * .999)]; gg = (ora - c.index[-1]).total_seconds() / 86400; su = q > P; col = "#5fe0b0" if q in og else "#e0b45f" if gg >= 3 else "#7d8794"; ax.axhline(q, color=col, lw=1.3 if col != "#7d8794" else .8, alpha=.9, zorder=2, ls="-" if col != "#7d8794" else (0, (4, 3)))
    ax.text(fine, q, f"{q:,.0f}".replace(",", ".") + (f"  ·  {gg:.0f} giorni fa" if gg >= 3 else ""), color="#e6e9ee", va="center", ha="left", fontsize=10.5)
ax.axhline(P, color="#4c7dff", lw=1, ls=":", zorder=4); ax.text(fine, P, f"{P:,.0f}  prezzo".replace(",", "."), color="#8fb0ff", va="center", fontsize=10.5, fontweight="bold")
ax.set_xlim(h.index[0], ora + pd.Timedelta(days=.4)); ax.set_ylim(42600, 54500); ax.xaxis.set_major_locator(md.DayLocator(interval=4)); ax.xaxis.set_major_formatter(md.DateFormatter("%d/%m")); ax.tick_params(colors="#9aa3af", labelsize=10); ax.set_yticks([])
for s in ax.spines.values(): s.set_visible(False)
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([], [], color="#e0b45f", lw=2, label="Non toccato da almeno 3 giorni"), Line2D([], [], color="#5fe0b0", lw=2, label="Calcolato oggi (ultimi 10 giorni)"), Line2D([], [], color="#7d8794", lw=1.5, ls="--", label="Già toccato di recente")], loc="lower left", facecolor="#161b22", edgecolor="none", labelcolor="#d9dde3", fontsize=10.5)
fig.suptitle("BTC · tutti i livelli Dwell", color="#f2f4f7", fontsize=17, fontweight="bold", x=.05, ha="left", y=.965); fig.text(.05, .928, f"Candele da 2 ore, prezzi Binance spot, {ora:%d/%m/%Y %H:%M} UTC", color="#9aa3af", fontsize=11); fig.subplots_adjust(left=.05, right=.8, top=.91, bottom=.05); fig.savefig(F, facecolor=fig.get_facecolor())
print(P, [(q, q in og) for q in S])
