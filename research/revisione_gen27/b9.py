"""B9 difetti riproducibili del percorso dal vivo + controllo che A3, A4, A5 siano corretti e A6, A7 ancora aperti. Usa il codice VERO di radar/ (cli, weekly,
provlog, coherence, limiti, journal, conferme) con dati alterati in memoria, Telegram finto, nessuna rete, nessun file di data/ scritto."""
import copy
import io
import re
import subprocess
import tempfile
from contextlib import redirect_stdout

from rg import *  # noqa: F401,F403
from radar import cli, coherence, conferme, intraday, journal, limiti, provlog, telegram as tg
from radar.data import stale_sources

NET = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("rete vietata"))  # noqa: E731
intraday.requests.get = NET; tg.requests.post = NET; os.environ["RADAR_HEARTBEAT"] = "1"


TMP = tempfile.mkdtemp()      # registri finti, uno per scenario


class Invio(list):
    def __bool__(self): return True      # radar.cli usa «send or telegram.send»: una lista vuota varrebbe come «nessun invio dato»
    def __call__(self, t, *a, **k): self.append(t); return 1000 + len(self)


def zitto(fn, *a, **k):
    with redirect_stdout(io.StringIO()) as b: r = fn(*a, **k)
    return r, b.getvalue()


def riga(t): return re.sub("<[^>]+>", "", t).replace("&gt;", ">").replace("&lt;", "<").split("\n")[0]
def testo(t): return re.sub("<[^>]+>", "", t).replace("&gt;", ">").replace("&lt;", "<")
def taglia(d, g): return {k: v[v.index <= g] for k, v in d.items()}
def vuota(df, a, b, col):
    df = df.copy(); df.loc[(df.index >= a) & (df.index <= b), col] = np.nan; return df


def ore(g, hi, lo, n=6): return pd.DataFrame({"open": (hi+lo)/2, "high": hi, "low": lo, "close": (hi+lo)/2}, index=pd.date_range(pd.Timestamp(g) + DAY, periods=n, freq="h", tz="UTC"))


def giro_salute(d, cur, st, now):
    """Tutto ciò che il giro orario direbbe all'utente sui dati: fonti ferme, messaggio di salute, coerenza, riga di salute."""
    s = Invio(); dt = cli.source_dates(d); stl = stale_sources(d, now); prov = zitto(provlog.update, build_features(d), d, cur, Path(tempfile.mkdtemp(dir=TMP)), now)[0]
    coh = zitto(coherence.update, d, cur, prov, st, s)[0]; pr = dt["spot"]; beh = cli.behind_lines(dt, pr)
    zitto(cli.heartbeat, cur, st, now, cli.data_until_of(dt), [], s, None, {}, stl, pr, beh); return s, cli.health(pr, [x for x in coh["problems"]], now, {}, stl, beh)


def main():
    db, de = D.load_all(), D.load_asset("ETH"); fb = build_features(db)
    p("\n## B9. DIFETTI RIPRODUCIBILI (codice vero, dati alterati in memoria)")

    # ------------------------------------------------------------------ controllo dei vecchi
    p("\nCONTROLLO DEI DIFETTI DEL 22/12")
    cur = zitto(W.evaluate, fb)[0]; lv = cur["trail"]
    s, st, pr = Invio(), {"weekly": {"notified": [cur["signal_date"]], "entered": [cur["signal_date"]], "exit_done": [], "trail_notified": lv, "trail_sig": cur["signal_date"]}}, []
    vero = W.send_events; W.send_events = lambda *a, **k: 1 / 0
    try: zitto(cli.weekly_alerts, cur, st, s, ore(cur["date"], lv + 500, lv - 900), pr)
    finally: W.send_events = vero
    p(f"  A3 corretto: {'sì' if s and 'Stop toccato' in s[0] and pr else 'NO'} (eventi rotti → stop controllato lo stesso: «{riga(s[0]) if s else '-'}»; problema detto: «{pr[0] if pr else '-'}»)")
    h, hp = ore(cur["date"], lv - 100, lv - 900), ore(cur["date"], lv + 300, lv - 900)
    ev = zitto(W.check_intraday, cur, [], h, lv, hp)[0][0]; p(f"  A4 corretto: {'sì' if ev and ev[0].get('max_perp') else 'NO'} (solo il perpetuo tocca → «{riga(W.format_intraday(ev, cur)) if ev else '-'}»)")
    c2 = copy.deepcopy(cur); t = c2["history"]["trades"][-1]; t.update(exit=str((pd.Timestamp(cur["date"]) - 20*DAY).date()), exit_px=47000.0, reason="dist", pnl_pct=25.0, move_pct=28.0)
    c2["status"] = "nessuno"; prev = {"status": "aperto", "signal_date": cur["signal_date"], "notified": [cur["signal_date"]], "entered": [cur["signal_date"]], "exit_done": [], "exit_announced": [], "side": "short"}
    for k in ("signal_date", "side", "entry"): c2.pop(k, None)
    e5 = W.pending_events(c2, prev)[0]; p(f"  A5 corretto: {'sì' if any(x.get('tardi') for x in e5) else 'NO'} (uscita retroattiva di 20 giorni prima → {[x['type'] for x in e5]})")

    # ------------------------------------------------------------------ A6
    p("\nA6 ANCORA APERTO: la riga del perpetuo c'è ma è vuota → segnali spenti (o decisi con un flusso vecchio) senza nessun avviso")
    g = pd.Timestamp("2026-11-15"); now = g + pd.Timedelta(hours=24 + 9); ok = zitto(W.evaluate, build_features(taglia(db, g)))[0]
    p(f"  dati veri al {g.date()}: stato «{ok['status']}» {ok.get('side')}, flusso {ok['flow']:+.3f}")
    for gg, et in ((10, "un solo giorno vuoto, 10 giorni prima"), (4, "un solo giorno vuoto, 4 giorni prima")):
        x = taglia(db, g); x["perp"] = vuota(x["perp"], g - gg*DAY, g - gg*DAY, ["volume", "quote_volume", "taker_buy_volume"]); f = build_features(x)
        c = zitto(W.evaluate, f)[0]; w = W.weekly_bars(f).iloc[-1]; s, hl = giro_salute(x, c, {"heartbeat": None}, now)
        p(f"  {et}: stato «{c['status']}», flusso usato dalla decisione {w['flow']:+.3f}, flusso mostrato {c['flow']:+.3f} · messaggi all'utente: {len(s)} · riga di salute: {hl}")
    x = taglia(db, g); x["funding"] = vuota(x["funding"], g - 9*DAY, g, ["funding"]); c = zitto(W.evaluate, build_features(x))[0]; s, hl = giro_salute(x, c, {}, now)
    p(f"  funding vuoto negli ultimi 10 giorni: funding medio 7g usato {c['fund7']:.6f} (vero {ok['fund7']:.6f}) · messaggi: {len(s)} · salute: {hl}")
    g2 = pd.Timestamp("2024-03-10"); x = taglia(db, g2); a = zitto(W.evaluate, build_features(x))[0]; x["funding"] = vuota(x["funding"], g2 - 9*DAY, g2, ["funding"]); b = zitto(W.evaluate, build_features(x))[0]
    p(f"  stessa cosa il {g2.date()}, quando W3.2 usciva per distribuzione a 68.887 $: con i dati veri «{a['status']}» ({a.get('reason')}), con il funding vuoto «{b['status']}» → uscita persa in silenzio")

    p("\nA6-bis (nuovo): ARCHIVIO BINANCE FERMO. Il perpetuo arriva da OKX (senza acquisti aggressivi) e le metriche, che servono a stimarli, stanno sullo STESSO archivio")
    for gg in (1, 3, 8):
        x = taglia(db, g); a0 = g - (gg - 1)*DAY; x["perp"] = vuota(x["perp"], a0, g, ["taker_buy_volume"]); x["perp"].loc[x["perp"].index >= a0, "source"] = "okx"; x["metrics"] = x["metrics"][x["metrics"].index < a0]
        f = build_features(x); c = zitto(W.evaluate, f)[0]; w = W.weekly_bars(f); s, hl = giro_salute(x, c, {}, now); u = W.live_flow(f); u = u[u.notna()].index[-1]
        p(f"  archivio fermo da {gg} giorni: stato «{c['status']}», flusso della decisione {w['flow'].iloc[-1]:+.3f} (vero {ok['flow']:+.3f}; ultimo giorno con flusso calcolabile {u.date()}) · messaggi: {len(s)}" + "".join("\n      «" + " | ".join(z for z in testo(m).split("\n") if z)[:330] + "»" for m in s) + f"\n      riga di salute: {hl}")

    # ------------------------------------------------------------------ A7
    p("\nA7 ANCORA APERTO")
    r = pd.read_csv(D.DATA_DIR / "provlog.csv"); r = r[pd.to_datetime(r["date"]).dt.month == 12]; rit = (pd.to_datetime(r["fund7_d_at"]) - pd.to_datetime(r["date"])).dt.days
    p(f"  (a) il funding esatto di Coinalyze vale come provvisorio: window_src con fonte tutta «coinalyze» = «{provlog.window_src(pd.Series('coinalyze', pd.date_range('2026-12-01', '2026-12-27')), pd.Timestamp('2026-12-27'), 7)}». Nel registro vero le decisioni di dicembre sono diventate definitive dopo {rit.tolist()} giorni, scarto sul funding {r['d_fund7'].abs().max():.1e}")
    c = copy.deepcopy(ok); sig = ok["signal_date"]; st1 = W.diff_events(ok, {"notified": [], "entered": [], "exit_done": [], "exit_announced": [], "status": "nessuno"})[1]
    c_in = zitto(W.evaluate, build_features(taglia(db, g + DAY)))[0]; ev2, st2 = W.diff_events(c_in, st1)
    x = taglia(db, g + 2*DAY); x["perp"] = vuota(x["perp"], g - 10*DAY, g - 10*DAY, ["volume", "taker_buy_volume"]); c3 = zitto(W.evaluate, build_features(x))[0]; ev3, _ = W.diff_events(c3, st2)
    p(f"  (b) domenica {sig}: segnale → {[e['type'] for e in W.diff_events(ok, {'notified': [], 'entered': [], 'exit_done': [], 'exit_announced': []})[0]]}; martedì: {[e['type'] for e in ev2]}; mercoledì i dati rivisti cancellano l'operazione: stato «{c3['status']}», eventi all'utente: {[e['type'] for e in ev3]}")
    s = Invio(); stc = {"trades": coherence.trades_sig(c_in)}; coh = zitto(coherence.update, x, c3, None, {"coherence": stc}, s)[0]
    p(f"      arriva solo l'avviso generico di coerenza: «{' | '.join(z for z in testo(s[0]).split(chr(10)) if z)}»" if s else "      nemmeno l'avviso di coerenza")
    p("      da quel momento nessuno sorveglia più lo stop di chi è entrato: " + str(zitto(W.check_intraday, c3, [], ore(c3["date"], 99999, 90000), None)[0][0]))

    # ------------------------------------------------------------------ nuovi
    p("\nN1. IMPORTI SEMPRE SU 30.000 $: dopo una perdita il rischio vero sale sopra il 25%")
    wk = W.weekly_bars(fb).loc[g]; pl = W.plan(-1, float(wk["close"]), float(wk["atr"]), float(wk["ema21"]), W.asset_capital("BTC"))
    j = {"exchange": "bybit", "trades": [], "ref": {}}; q = pl["qty"]
    with redirect_stdout(io.StringIO()): journal.handle(f"/entrato {pl['entry_est']:.0f} {q} btc short", "2026-11-16T07:00:00", j, {}); ris = journal.handle(f"/uscito {pl['stop']:.0f} {q} btc", "2026-12-01T07:00:00", j, {})
    per = j["trades"][0]["pnl_usd"]; p2 = W.plan(-1, float(wk["close"]), float(wk["atr"]), float(wk["ema21"]), W.asset_capital("BTC")); conto = 30000 + per
    p(f"  piano su 30.000 $: nozionale {pl['notional']:,.0f} $, perdita allo stop {pl['loss_usd']:,.0f} $. Dopo uno stop pieno registrato nel diario ({per:,.0f} $) il conto è {conto:,.0f} $, ma il piano successivo è identico: nozionale {p2['notional']:,.0f} $ ({100*p2['notional']/conto:.0f}% del conto), perdita allo stop {p2['loss_usd']:,.0f} $ = {100*p2['loss_usd']/conto:.0f}% di quello che resta; dopo due stop {100*p2['loss_usd']/(conto-p2['loss_usd']):.0f}%")
    p(f"  e lo short «a margine isolato ≥ nozionale, leva 1x» non è più possibile: servono {p2['notional']:,.0f} $ e ce ne sono {conto:,.0f}. In chiaro: capital_of/asset_capital leggono solo RADAR_CAPITAL / RADAR_ETH_CAPITAL (radar/weekly.py, asset_capital; radar/journal.py, capital_of), mai il diario")
    F = {"BTC": (fb, db), "ETH": (build_features(de), de)}; tot = 0; comp = 0
    for a in F:
        R_ = W.simulate(F[a][0]); z = [t["pnl"] for t in tutte(R_)]; fisso, cap = 30000*sum(z), 30000*(np.prod([1+v for v in z]) - 1); tot += fisso; comp += cap
        p(f"  {a} dal 2021: reinvestendo (come nello storico mostrato) {30000+cap:,.0f} $; seguendo i messaggi, sempre su 30.000 $: {30000+fisso:,.0f} $")
    p(f"  insieme: {60000+comp:,.0f} $ contro {60000+tot:,.0f} $ → il rendimento dello storico NON è quello che si ottiene seguendo gli importi dei messaggi")

    p("\nN2. USCITE SENZA PROMEMORIA: il messaggio «Chiudi lunedì» parte una volta sola")
    cu = zitto(W.evaluate, fb[fb.index <= "2026-11-08"])[0]; s = Invio(); st = {"weekly": {"notified": [cu["signal_date"]], "entered": [cu["signal_date"]], "exit_done": [], "exit_announced": [], "signal_date": cu["signal_date"], "status": "aperto"}}
    zitto(cli.weekly_alerts, cu, st, s, pd.DataFrame()); n1 = len(s); a = zitto(conferme.update, st, pd.Timestamp("2026-11-09 12:00"), {"trades": []}, {"BTC": cu}, s)[0]; zitto(cli.weekly_alerts, cu, st, s, pd.DataFrame())
    p(f"  8/11/2026, uscita del long: messaggi {n1} («{riga(s[0])}»); dopo 12 ore senza /uscito: promemoria {len(a)}, messaggi in tutto {len(s)}; conferme.USCITE = {conferme.USCITE} (radar/conferme.py). Ritardare le sole uscite di 7 giorni: tabella B4")
    e1, k1 = zitto(lambda: W.check_intraday(cur, [], ore(cur["date"], lv + 500, lv - 900), told=lv))[0]
    e2, _ = zitto(lambda: W.check_intraday(cur, k1, ore(cur["date"], lv + 3000, lv + 2000), told=lv))[0]; p(f"  anche «Stop toccato» parte una volta per livello: primo giro {len(e1)} avviso, giro dopo con il prezzo ancora oltre {len(e2)}")

    p("\nN3. NESSUN ALLARME SE IL RADAR SI FERMA")
    for wf in ("daily.yml", "liqsnap.yml"):
        y = (ROOT / ".github/workflows" / wf).read_text(); m = re.findall(r"- name: (Avviso (?:push|test|workflow) fallit\w*)\n(?:.*\n){0,3}?\s+if: (.*)\n", y); p(f"  {wf}: {len(m)} avvisi tecnici, tutti condizionati a RADAR_AVVISI_TECNICI == '1': {all('RADAR_AVVISI_TECNICI' in q for _, q in m)}")
    log = subprocess.run(["git", "-C", str(ROOT), "log", "--format=%cI", "--grep=^data: aggiornamento"], capture_output=True, text=True).stdout.split(); t = pd.Series(pd.to_datetime(log, utc=True)).sort_values(); d_ = t.diff().dt.total_seconds() / 3600
    p(f"  spenti su richiesta dell'utente il 12/12/2026 (tests/test_avvisi_tecnici_spenti.py); il valore della variabile sul repository non si vede da qui. Se il giro non parte proprio (GitHub fermo, installazione fallita) l'unico segno è il riepilogo «Oggi» che non arriva.")
    p(f"  nei fatti: {len(t)} giri dal {t.iloc[0]:%d/%m/%Y} al {t.iloc[-1]:%d/%m/%Y} (di più la copia locale non contiene), intervallo mediano {d_.median():.1f} h, massimo {d_.max():.1f} h")

    p("\nN4. IL PRIMO STOP PIENO FARÀ SCATTARE «FUORI DAL BACKTEST» ANCHE SE È NELLE REGOLE")
    for a in ("BTC", "ETH"):
        f = F[a][0]; f = f[f["close"].notna()]; w = W.weekly_bars(f); L = limiti.LIMITS[a]; z = []
        for t in tutte(W.simulate(f)): z.append(W.plan(1 if t["side"] == "long" else -1, t["sig_close"], t["atr"], 1.0, 30000.0, a)["loss_usd"] / 300)
        ww = {"history": {"eq_dates": ["2026-12-30", "2026-12-31"], "eq1": [1.0, 1 - np.median(z)/100], "trades": [{"signal": "2026-12-27", "side": "long", "reason": "trail", "exit": "2026-12-31", "pnl_pct": -round(float(np.median(z)), 1)}]}}
        m = limiti.model_check(ww, a); p(f"  {a}: perdita prevista allo stop iniziale {np.median(z):.1f}% della quota (mediana degli ingressi); limiti d'allarme: operazione {L['trade_pct']}%, calo {L['dd_pct']}% → eventi: {m['events']}")
    p("  il messaggio consiglia «revisione e rischio dimezzato»: in quel momento una perdita prevista verrebbe letta come strategia rotta (radar/limiti.py, LIMITS)")
    for a, k in (("BTC", db), ("ETH", de)):
        c = zitto(W.evaluate, F[a][0], None, a)[0]; e = pd.Series(c["history"]["eq1"]); ora = e.iloc[-1]; pos = 1 + c["pnl_pct"]/100; allo = ora / pos * (1 + c["uscite"]["trail"]["pct_cap"]/100); p(f"  {a}: chi parte nel 2027 senza posizione riceve comunque gli allarmi del MODELLO: se lo short di oggi torna allo stop il conto del modello fa {100*(allo/e.max()-1):.1f}% dal massimo (soglia d'attenzione −15%)")

    p("\nN5. «LUNEDÌ TI CONFERMO IL PREZZO ESEGUITO»: la conferma arriva martedì")
    m = testo(W.format_event({"type": "w_signal", "w": ok})); fr = re.search(r"Lunedì ti confermo[^;.:]*", m).group(0); k = zitto(W.evaluate, build_features(taglia(db, g)))[0]
    p(f"  testo del segnale: «{fr}». Con i dati fino a domenica lo stato resta «{k['status']}» per tutto lunedì; l'ingresso compare solo con la candela di lunedì chiusa ({g.date()} + 2 giorni, dopo le 00:00 UTC di martedì): evento {[e['type'] for e in ev2]} con dati al {c_in['date']}")

    p("\nN6. DOMENICA MANCANTE NEI PREZZI: la decisione della settimana salta")
    x = taglia(db, g + DAY); x["spot"] = x["spot"].drop(g); c = zitto(W.evaluate, build_features(x))[0]; s, hl = giro_salute(x, c, {}, g + pd.Timedelta(hours=57)); p(f"  senza la candela spot del {g.date()} (lunedì presente): stato «{c['status']}» invece di «aperto» short · messaggi: {len(s)}" + "".join(f" «{' | '.join(z for z in testo(m).split(chr(10)) if z)}»" for m in s))
    p("  l'avviso c'è (buco nei dati) ma non dice che la decisione di W3.2 è saltata")

    p("\nN7. LIVELLO COMUNICATO E LIVELLO DEL MODELLO")
    sj = __import__("json").loads((D.DATA_DIR / "state.json").read_text())
    for a, k in (("BTC", "weekly"), ("ETH", "weekly_eth")):
        z = sj[k]; p(f"  {a}: ordine sull'exchange secondo l'ultimo messaggio {z['trail_notified']:,.2f}, modello {z['trail']:,.2f} ({100*abs(z['trail']/z['trail_notified']-1):.2f}% del livello): sotto lo 0,5% del prezzo lo spostamento non si comunica (TRAIL_STEP)")
if __name__ == "__main__": main()
