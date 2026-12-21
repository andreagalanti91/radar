"""TradFi strategie · FAMIGLIA DEI TEST, VICINI, CONFRONTI, COSTI E PERIODI (PREREG.md §4–§8). Tutto fissato prima di ogni
esito. Holm su m = 18 test (F1 6, F2 2, F3 2, F4 2, F5 2, F6 2, F7 2); le famiglie senza dati entrano con p = 1."""
from __future__ import annotations

from dataclasses import dataclass, field

from ts_motore import Strumento

SVILUPPO = ("2000-01-01", "2017-12-31")
PROVA = ("2018-01-01", "2026-12-18")
DAL_2021 = ("2021-01-01", "2026-12-18")
FETTE = (("2021-01-01", "2023-12-31"), ("2024-01-01", "2026-12-18"))
CHIUSURA_CICLO = "2027-03-31"        # F6–F7 senza dati entro questa data: p = 1

# ------------------------------------------------------------------------------------------------ strumenti e costi per lato
STRUMENTI = {
    "indice":  Strumento(finanziato=True, fee=0.0005, slip=0.0005, prestito=0.005),
    "settore": Strumento(finanziato=True, fee=0.0005, slip=0.0005, prestito=0.005),
    "mercato": Strumento(finanziato=True, fee=0.0005, slip=0.0005, prestito=0.005),
    "energia": Strumento(finanziato=False, fee=0.0005, slip=0.0005, prestito=0.0),
    "valuta":  Strumento(finanziato=False, fee=0.0005, slip=0.0005, prestito=0.0),
    "azione":  Strumento(finanziato=True, fee=0.0005, slip=0.0010, prestito=0.01),
}

INDICI = ["SPX", "OEX", "DJX"]
SETTORI = [f"KF_{s}" for s in ("NoDur", "Durbl", "Manuf", "Enrgy", "Chems", "BusEq", "Telcm", "Utils", "Shops", "Hlth",
                               "Money", "Other")]
ENERGIA = ["BRENT", "HEATOIL"]
VALUTE = ["EURUSD", "USDJPY", "GBPUSD", "USDCHF", "AUDUSD", "USDCAD"]
VALUTE_USD = ["EUR", "JPY", "GBP", "CHF", "AUD", "CAD"]          # F7: USD per unità di valuta, con carry
UNIVERSI = {
    "indici": INDICI, "settori": SETTORI, "mercato": ["KF_MKT"], "energia": ENERGIA, "valute": VALUTE,
    "multi": ["SPX"] + ENERGIA + VALUTE, "spx": ["SPX"], "fx_usd": VALUTE_USD, "f6": ["SPX"],
}


@dataclass(frozen=True)
class Var:
    nome: str
    regola: str
    par: tuple = ()

    def p(self) -> dict:
        return dict(self.par)


def V_(nome, regola, **kw) -> Var:
    return Var(nome, regola, tuple(sorted(kw.items())))


BH = V_("BH", "bh")
T40 = V_("T40", "t40")


@dataclass(frozen=True)
class Test:
    id: str
    famiglia: str
    fase: str                 # "2a" (dati disponibili) | "2b" (dati delle chiavi)
    universo: str
    tipo: str                 # "paniere" (capitali separati per asset) | "portafoglio" (un solo capitale)
    variante: Var
    vicini: tuple
    confronti: tuple          # (nome, Var, universo)
    placebo: str              # episodi | mese | mensile | shift | eventi
    k3: str = "episodi"       # episodi | mesi
    min_trade: int | None = None
    ribilancia: bool = False
    vicini_min: int = field(default=0)


def _vmin(n: int) -> int:
    return -(-2 * n // 3)


def _t(**kw) -> Test:
    t = Test(**kw)
    object.__setattr__(t, "vicini_min", _vmin(len(t.vicini)))
    return t


def _cf(u: str):
    return (("BH", BH, u), ("T40", T40, u))


def _f1(ls: bool, nome: str) -> tuple:
    return (V_(nome, "f1", ls=ls, tipo="mh", orizzonti=(1, 3, 12)),
            (V_(nome + "_TS12", "f1", ls=ls, tipo="mh", orizzonti=(12,)),
             V_(nome + "_SMA10M", "f1", ls=ls, tipo="sma10", orizzonti=(12,)),
             V_(nome + "_MH4", "f1", ls=ls, tipo="mh", orizzonti=(1, 3, 6, 12))))


def test_famiglia() -> list[Test]:
    T = []
    for tid, u, ls in (("F1-MH-LF·indici", "indici", False), ("F1-MH-LS·indici", "indici", True),
                       ("F1-MH-LF·settori", "settori", False), ("F1-MH-LS·energia", "energia", True),
                       ("F1-MH-LS·valute", "valute", True)):
        v, vic = _f1(ls, tid.split("·")[0])
        T.append(_t(id=tid, famiglia="F1", fase="2a", universo=u, tipo="paniere", variante=v, vicini=vic,
                    confronti=_cf(u), placebo="episodi"))
    vt = V_("F1-MH-LS-VT", "f1vt", n_vol=60, tetto=2.0, tipo="mh", orizzonti=(1, 3, 12))
    T.append(_t(id="F1-MH-LS-VT·multi", famiglia="F1", fase="2a", universo="multi", tipo="portafoglio", variante=vt,
                vicini=(V_("VT_vol20", "f1vt", n_vol=20, tetto=2.0, tipo="mh", orizzonti=(1, 3, 12)),
                        V_("VT_TS12", "f1vt", n_vol=60, tetto=2.0, tipo="mh", orizzonti=(12,)),
                        V_("VT_tetto1", "f1vt", n_vol=60, tetto=1.0, tipo="mh", orizzonti=(1, 3, 12))),
                confronti=_cf("multi"), placebo="episodi", ribilancia=True))
    cf2 = (("BH_mercato", BH, "mercato"), ("BH_settori", BH, "settori"), ("T40_mercato", T40, "mercato"))
    for tid, filtro in (("F2-R12-TOP3·settori", False), ("F2-R12-TOP3-T·settori", True)):
        n = tid.split("·")[0]
        T.append(_t(id=tid, famiglia="F2", fase="2a", universo="settori", tipo="portafoglio",
                    variante=V_(n, "f2", lookback=12, top=3, filtro=filtro),
                    vicini=(V_(n + "_L6", "f2", lookback=6, top=3, filtro=filtro),
                            V_(n + "_L9", "f2", lookback=9, top=3, filtro=filtro),
                            V_(n + "_TOP2", "f2", lookback=12, top=2, filtro=filtro),
                            V_(n + "_TOP4", "f2", lookback=12, top=4, filtro=filtro)),
                    confronti=cf2, placebo="mensile", ribilancia=True))
    T.append(_t(id="F3-VT20·indici", famiglia="F3", fase="2a", universo="indici", tipo="paniere",
                variante=V_("F3-VT20", "f3", n_vol=20, tetto=1.5, obiettivo=0.15),
                vicini=(V_("F3_vol60", "f3", n_vol=60, tetto=1.5, obiettivo=0.15),
                        V_("F3_tetto1", "f3", n_vol=20, tetto=1.0, obiettivo=0.15),
                        V_("F3_obi12", "f3", n_vol=20, tetto=1.5, obiettivo=0.12),
                        V_("F3_obi18", "f3", n_vol=20, tetto=1.5, obiettivo=0.18)),
                confronti=_cf("indici"), placebo="shift", k3="mesi", ribilancia=True))
    T.append(_t(id="F3-VT20xF1·indici", famiglia="F3", fase="2a", universo="indici", tipo="paniere",
                variante=V_("F3xF1", "f3f1", n_vol=20, tetto=1.5, obiettivo=0.15, tipo="mh", orizzonti=(1, 3, 12)),
                vicini=(V_("F3xF1_vol60", "f3f1", n_vol=60, tetto=1.5, obiettivo=0.15, tipo="mh", orizzonti=(1, 3, 12)),
                        V_("F3xF1_tetto1", "f3f1", n_vol=20, tetto=1.0, obiettivo=0.15, tipo="mh", orizzonti=(1, 3, 12)),
                        V_("F3xF1_TS12", "f3f1", n_vol=20, tetto=1.5, obiettivo=0.15, tipo="mh", orizzonti=(12,))),
                confronti=_cf("indici"), placebo="shift", k3="mesi", ribilancia=True))
    T.append(_t(id="F4-RSI2·SPX", famiglia="F4", fase="2a", universo="spx", tipo="paniere",
                variante=V_("F4-RSI2", "f4", tipo="rsi2", soglia=10.0, cali=3, uscita="sma5"),
                vicini=(V_("RSI2_s5", "f4", tipo="rsi2", soglia=5.0, cali=3, uscita="sma5"),
                        V_("RSI2_s15", "f4", tipo="rsi2", soglia=15.0, cali=3, uscita="sma5"),
                        V_("RSI2_u70", "f4", tipo="rsi2", soglia=10.0, cali=3, uscita="rsi70")),
                confronti=_cf("spx"), placebo="episodi", min_trade=30))
    T.append(_t(id="F4-CALI3·SPX", famiglia="F4", fase="2a", universo="spx", tipo="paniere",
                variante=V_("F4-CALI3", "f4", tipo="cali", soglia=10.0, cali=3, uscita="rialzo"),
                vicini=(V_("CALI2", "f4", tipo="cali", soglia=10.0, cali=2, uscita="rialzo"),
                        V_("CALI4", "f4", tipo="cali", soglia=10.0, cali=4, uscita="rialzo"),
                        V_("CALI3_sma5", "f4", tipo="cali", soglia=10.0, cali=3, uscita="sma5")),
                confronti=_cf("spx"), placebo="episodi", min_trade=30))
    T.append(_t(id="F5-TOM·SPX", famiglia="F5", fase="2a", universo="spx", tipo="paniere",
                variante=V_("F5-TOM", "f5tom", a=-1, b=3),
                vicini=(V_("TOM_-1+2", "f5tom", a=-1, b=2), V_("TOM_-2+3", "f5tom", a=-2, b=3),
                        V_("TOM_-1+4", "f5tom", a=-1, b=4)),
                confronti=_cf("spx"), placebo="mese", min_trade=30))
    T.append(_t(id="F5-PREFEST·SPX", famiglia="F5", fase="2a", universo="spx", tipo="paniere",
                variante=V_("F5-PREFEST", "f5fest", a=-1, b=-1),
                vicini=(V_("FEST_-2-1", "f5fest", a=-2, b=-1), V_("FEST_-1+1", "f5fest", a=-1, b=1),
                        V_("FEST_-3-1", "f5fest", a=-3, b=-1)),
                confronti=_cf("spx"), placebo="mese", min_trade=30))
    for tid, tipo in (("F6-USCITE·SP500", "uscita"), ("F6-INGRESSI·SP500", "ingresso")):
        n = tid.split("·")[0]
        T.append(_t(id=tid, famiglia="F6", fase="2b", universo="f6", tipo="portafoglio",
                    variante=V_(n, "f6", tipo=tipo, tenuta=20, ritardo=0),
                    vicini=(V_(n + "_T10", "f6", tipo=tipo, tenuta=10, ritardo=0),
                            V_(n + "_T40", "f6", tipo=tipo, tenuta=40, ritardo=0),
                            V_(n + "_R5", "f6", tipo=tipo, tenuta=20, ritardo=5)),
                    confronti=_cf("spx"), placebo="eventi", min_trade=30))
    T.append(_t(id="F7-CARRY2·valute", famiglia="F7", fase="2b", universo="fx_usd", tipo="portafoglio",
                variante=V_("F7-CARRY2", "f7", tipo="c2", n=2, ritardo=2, banda=0.0),
                vicini=(V_("CARRY1", "f7", tipo="c2", n=1, ritardo=2, banda=0.0),
                        V_("CARRY3", "f7", tipo="c2", n=3, ritardo=2, banda=0.0),
                        V_("CARRY2_r3", "f7", tipo="c2", n=2, ritardo=3, banda=0.0)),
                confronti=_cf("fx_usd"), placebo="mensile", ribilancia=True))
    T.append(_t(id="F7-CARRY-USD·valute", famiglia="F7", fase="2b", universo="fx_usd", tipo="portafoglio",
                variante=V_("F7-CARRY-USD", "f7", tipo="usd", n=2, ritardo=2, banda=0.0),
                vicini=(V_("CUSD_banda05", "f7", tipo="usd", n=2, ritardo=2, banda=0.5),
                        V_("CUSD_r3", "f7", tipo="usd", n=2, ritardo=3, banda=0.0)),
                confronti=_cf("fx_usd"), placebo="mensile", ribilancia=True))
    return T


TEST = test_famiglia()
M_HOLM = len(TEST)
assert M_HOLM == 18
