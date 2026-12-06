"""Grafici PNG (PIL) da risultati/h1h2.json: differenza evento − controllo con IC95 per orizzonte."""
import json
import os
from PIL import Image, ImageDraw, ImageFont
from comune import RIS, SOGLIE, ORIZZ


def font(sz):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


def pannelli(titolo, serie, nome_file, ylim):
    """serie: dict (S, P) -> list of (etichetta, colore, [(h, stima, lo, hi)])"""
    Wp, Hp, ml, mt = 520, 300, 70, 70
    W, H = ml + 2 * Wp + 30, mt + 3 * Hp + 60
    im = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(im)
    dr.text((ml, 15), titolo, fill="black", font=font(20))
    f = font(13)
    y0, y1 = ylim
    for r, S in enumerate(SOGLIE):
        for c, P in enumerate(("P1", "P2")):
            x_a, y_a = ml + c * Wp + 10, mt + r * Hp + 20
            pw, ph = Wp - 40, Hp - 60
            dr.rectangle([x_a, y_a, x_a + pw, y_a + ph], outline="#999")
            dr.text((x_a + 5, y_a - 18), f"S = {S} · {P}", fill="black", font=font(14))
            Y = lambda v: y_a + ph * (y1 - min(max(v, y0), y1)) / (y1 - y0)
            for g in range(int(y0 * 10), int(y1 * 10) + 1, 5):
                v = g / 10
                dr.line([x_a, Y(v), x_a + pw, Y(v)], fill="#000" if g == 0 else "#e5e5e5")
                dr.text((x_a - 48, Y(v) - 7), f"{v:+.1f}%", fill="#444", font=f)
            gruppi = serie[(S, P)]
            for k, h in enumerate(ORIZZ):
                xc = x_a + pw * (k + 0.5) / len(ORIZZ)
                dr.text((xc - 18, y_a + ph + 5), f"{h} min", fill="#444", font=f)
                for j, (et, col, pts) in enumerate(gruppi):
                    p = [q for q in pts if q[0] == h][0]
                    x = xc + (j - (len(gruppi) - 1) / 2) * 22
                    dr.line([x, Y(100 * p[2]), x, Y(100 * p[3])], fill=col, width=2)
                    dr.ellipse([x - 4, Y(100 * p[1]) - 4, x + 4, Y(100 * p[1]) + 4], fill=col)
            if r == 0 and c == 0:
                for j, (et, col, _) in enumerate(gruppi):
                    dr.rectangle([x_a + 10, y_a + 8 + 18 * j, x_a + 20, y_a + 18 + 18 * j], fill=col)
                    dr.text((x_a + 26, y_a + 6 + 18 * j), et, fill="black", font=f)
    dr.text((ml, H - 30), "Punti = media; barre = IC 95% bootstrap a blocchi per giorno. Asse tagliato a "
            f"[{y0:+.1f}%; {y1:+.1f}%].", fill="#444", font=f)
    im.save(os.path.join(RIS, nome_file))


def main():
    J = json.load(open(os.path.join(RIS, "h1h2.json")))
    T = J["tabelle"]

    def pts(gr, S, P):
        return [(t["h"], t["diff"], t["lo"], t["hi"]) for t in T if t["gruppo"] == gr and t["S"] == S and t["P"] == P]

    s1 = {(S, P): [("VENDITA − controllo", "#c0392b", pts("VENDITA", S, P)),
                   ("ACQUISTO − controllo", "#27ae60", pts("ACQUISTO", S, P))] for S in SOGLIE for P in ("P1", "P2")}
    pannelli("H1 · rendimento evento − controllo (perp BTCUSDT, %)", s1, "h1_evento_controllo.png", (-1.0, 1.0))
    s2 = {(S, P): [("NON ASSORBITO − ASSORBITO", "#8e44ad", pts("H2 NA−A", S, P))]
          for S in SOGLIE for P in ("P1", "P2")}
    pannelli("H2 · non assorbiti − assorbiti (rendimento grezzo, %)", s2, "h2_assorbimento.png", (-2.5, 2.5))
    print("ok")


if __name__ == "__main__":
    main()
