"""Il motore rifà R2 (due conti separati, noto: 158.644 $) e spiega lo scarto sul conto condiviso."""
import run as R, pandas as pd, numpy as np
z0 = pd.Series(0., R.ix); I = {"BTC": R.ING["BTC"], "BTC_esce": R.ING["BTC_esce"], "ETH": [], "ETH_esce": []}
b = R.V.conto({"BTC": R.RW["BTC"], "ETH": z0}, I, R.EX, R.C, {"BTC": R.OB}, base=1., premio_base=1., usa=("BTC",))[0]
w = R.V.U.conto_opzioni(R.RW["BTC"], R.C["BTC"], R.OB, .05, R.ING["BTC"])[0]
print("\n== CONTROLLO"); print(f"conto BTC con opzioni: motore nuovo {b.iloc[-1]:.4f}, motore w32_unita {w.iloc[-1]:.4f}, scarto massimo sul giorno {(b/w-1).abs().max():.2%}")
print(f"R2 rifatto: {1e4*(b+R.eq['ETH']).iloc[-1]/2:,.0f} $ (noto 158.644)")
e = R.V.conto(R.RW, R.ING, R.EX, R.C, {}, base=1., q=0.)[0]; r = e/R.lib("coro_C3"); print("condiviso, rapporto nuovo/R1 a fine anno:", {str(k.year): round(v, 3) for k, v in r.resample("YE").last().items()})
