"""Livelli da tutta la storia invece che da 3 anni (PREREG, aggiunta 2) -> esiti_tutta_storia.json"""
import itertools, json, numpy as np, metodo_video as M; from multiprocessing import Pool
M.SETT = 600
if __name__ == "__main__":
    M.somme(); ES = {}
    with Pool(3) as p: K = {t: M.calendario(p, t) for t in ("anni", "ombre")}
    for m in M.BAR:
        PE = M.perni(*M.barre(m))
        for t in K:
            F = M.segnali(PE, K[t], m)
            for s, o in itertools.product(range(2), range(2)): R = M.prova(F, s, o); ES[f"{t}|{M.SEG[s]}|{m}m|{M.OBI[o]}"] = {k: M.conto(R, *v) for k, v in dict(dev=(2018, 2023), pro=(2024, 2026), tutto=(2018, 2026), a26=(2026, 2026)).items()}
    g = int(np.datetime64("2026-12-18").astype(int)) - M.G0; VID = [40066.5, 40699.9, 42168.4, 42904, 43381.1, 44274.8, 46361.8, 47220.9, 47825.6, 50647, 52411]
    for t in K: ES["livelli " + t] = [round(float(x)) for x in K[t][g] if 39000 < x < 54000]; ES["scarto % " + t] = {str(v): round(100 * float(np.abs(K[t][g] / v - 1).min()), 2) for v in VID}
    (M.Q / "esiti_tutta_storia.json").write_text(json.dumps(ES, indent=1, ensure_ascii=False))
    for k, v in ES.items(): print(k, {a: (b["op"], b["utile"], b["conto"], float(b["calo"])) for a, b in v.items()} if "|" in k else v)
