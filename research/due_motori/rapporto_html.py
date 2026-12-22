"""due_motori · impagina rapporto.json in RAPPORTO.html (pagina unica, senza risorse esterne)."""
import html
import json
from pathlib import Path

H = Path(__file__).resolve().parent
J = json.loads((H / "rapporto.json").read_text()); D, O, SC = J["misure"], J["op"], J["scenari"]
COL = [("w32rf", "W3.2 + titoli di stato"), ("w32", "W3.2 com'è"), ("m2", "Solo motore 2"), ("due7", "Due motori, 7 giorni"), ("due1", "Due motori, 1 giorno"), ("bh", "Compra e tieni")]


def n(x, d=0, s="", segno=False):
    if x is None: return "–"
    t = f"{x:{'+' if segno else ''},.{d}f}".replace(",", "§").replace(".", ",").replace("§", ".").replace("-", "−")
    return t + s


usd, pc, pcs, nu = (lambda x: n(x, 0, " $")), (lambda x: n(x, 1, "%")), (lambda x: n(x, 0, "%", True)), (lambda x: n(x, 2))


def tab(testa, righe, classe=""):
    r = "".join(f'<tr class="g"><th colspan="{len(testa)}">{html.escape(x)}</th></tr>' if isinstance(x, str) else "<tr><th>" + x[0] + "</th>" + "".join(f"<td>{c}</td>" for c in x[1:]) + "</tr>" for x in righe)
    return f'<div class="t {classe}"><table><thead><tr>' + "".join(f"<th>{t}</th>" for t in testa) + f"</tr></thead><tbody>{r}</tbody></table></div>"


def mis(nome, k, f): return [nome] + [f(D[c].get(k)) if k in D[c] else "–" for c, _ in COL]


grande = tab(["10.000 $ dal 01/01/2021 al 30/11/2026"] + [t for _, t in COL], [
    "Rendimento", mis("Capitale finale", "finale", usd), mis("Guadagno totale", "tot", pcs), mis("Rendimento annuo", "cagr", pc), mis("Rendimento annuo senza il 2021", "da22", pc),
    "Anno per anno", *[[str(a) + (" (fino a novembre)" if a == 2026 else "")] + [pcs(D[c]["anni"][str(a)]) for c, _ in COL] for a in range(2021, 2027)],
    "Rischio", mis("Calo massimo", "dd", pc), mis("Giorni sotto il massimo, periodo più lungo", "sotto", n), mis("Volatilità annua", "vol", pc), mis("Giorno peggiore", "g_min", pc), mis("Mese peggiore", "m_min", pc),
    mis("Mese migliore", "m_max", pc), mis("Mesi in guadagno", "m_pos", lambda x: n(x, 0, "%")), mis("12 mesi peggiori", "anno12", pc),
    "Qualità (più alto è meglio)", mis("Sharpe: guadagno per unità di oscillazione", "sharpe", nu), mis("Sortino: conta solo le oscillazioni in perdita", "sortino", nu), mis("Rendimento annuo diviso calo massimo", "mar", nu), mis("Settimane: guadagni diviso perdite", "pf", nu),
    "Quanto conta il giorno scelto (7 giorni possibili)", mis("Capitale finale mediano", "g_med", usd), mis("Giorno peggiore", "g_lo", usd), mis("Giorno migliore", "g_hi", usd), mis("Calo massimo medio", "g_dd", pc), mis("Calo massimo del giorno peggiore", "g_ddp", pc), mis("Sharpe medio", "g_sh", nu),
    "Con costi raddoppiati", mis("Capitale finale", "c2_finale", usd), mis("Calo massimo", "c2_dd", pc), mis("Sharpe", "c2_sharpe", nu),
    "Un anno a caso (3.000 anni ricostruiti dai dati)", mis("Probabilità di chiudere in perdita", "p_perdita", lambda x: n(x, 0, "%")), mis("Rendimento mediano", "mediana_anno", pcs), mis("Calo mediano nell'anno", "dd_anno", pc), mis("Calo in 1 anno su 20", "dd_anno5", pc)], "larga")

OC = [("w32", "W3.2 insieme"), ("w32_btc", "di cui BTC"), ("w32_eth", "di cui ETH"), ("m2", "Motore 2, 7 giorni"), ("m2_lun", "Motore 2, solo lunedì")]
def op(nome, k, f): return [nome] + [f(O[c][k]) if k in O[c] else "–" for c, _ in OC]
oper = tab(["Singole operazioni chiuse"] + [t for _, t in OC], [op("Operazioni nel periodo", "n", n), op("Operazioni l'anno (per giorno operativo)", "anno", n), op("Percentuale vincente", "wr", pc), op("Vincenti fra i long", "wr_l", pc), op("Vincenti fra gli short", "wr_s", pc),
    op("Guadagno medio di una vincente", "vinc", lambda x: n(x, 1, "%", True)), op("Perdita media di una perdente", "perd", lambda x: n(x, 1, "%", True)), op("Guadagni totali diviso perdite totali", "pf", nu), op("Migliore", "migliore", pcs), op("Peggiore", "peggiore", pcs), op("Durata mediana in giorni", "giorni", n), op("Long", "long", n), op("Short", "short", n)], "larga")

VO = [("Rendimento", 20, 7, 7, 9, 9), ("Rischio", 20, 7, 5, 6, 6), ("Solidità della prova", 25, 6, 5, 5, 5), ("Costanza nel tempo", 15, 6, 4, 6, 5), ("Praticabilità a mano", 20, 9, 3, 3, 5)]
tot = [sum(v[1] * v[i] for v in VO) / 100 for i in range(2, 6)]
voti = tab(["Criterio", "Peso", "W3.2", "Solo motore 2", "Due motori, 7 giorni", "Due motori, 1 giorno"], [[a, f"{p}%", *x] for a, p, *x in VO] + [["<b>Voto finale</b>", "", *[f"<b>{n(t + 1e-9, 1)}</b>" for t in tot]]])
diff = tab(["", "W3.2 (motore 1)", "Motore 2"], [
    ["Che cosa sfrutta", "La direzione di BTC ed ETH", "Le differenze fra altcoin: comprate contro vendute"], ["Mercati", "BTC ed ETH", "Perpetui di altcoin con almeno 50 M$ al giorno, BTC ed ETH esclusi"],
    ["Posizioni aperte", "0, 1 o 2", "16 (8 long e 8 short) per giorno operativo"], ["Decisione", "Chiusura della domenica", "Una volta a settimana, in uno o in tutti i 7 giorni"],
    ["Ingresso", "Tendenza a 40 e 20 settimane, EMA21 e flusso concordi", "Le 8 monete con flusso più forte e le 8 con flusso più debole"], ["Uscita", "Stop che segue il prezzo, EMA21, distribuzione", "La moneta esce dal 40% migliore o peggiore della classifica"],
    ["Stop sulla posizione", "Sì, 2,5 volte l'oscillazione media settimanale", "<b>No</b>"], ["Quando soffre", "Mercato laterale, falsi segnali", "Inversioni improvvise fra monete, short che esplodono"],
    ["Capitale impegnato", f"In media {n(100 - J['fermo'])}%", "Quello che W3.2 lascia fermo"], ["Ordini", f"Circa {n(O['w32']['ordini'])} l'anno", f"Circa {n(O['m2_lun']['ordini'] / 52.18, 1)} a settimana per giorno operativo, 65 con tutti e 7"],
    ["Media settimanale quando il mercato sale / scende", " / ".join(n(J["mercato"]["w32"][k], 2, "%", True) for k in ("mercato_su", "mercato_giu")), " / ".join(n(J["mercato"]["m2"][k], 2, "%", True) for k in ("mercato_su", "mercato_giu"))]], "testo")
scen = tab(["Vantaggio vero del motore 2", "Capitale finale", "Rendimento annuo", "Calo massimo", "Sharpe", "Mediana dei 7 giorni", "Calo medio dei 7 giorni"],
           [["W3.2 + titoli di stato, per confronto", usd(D["w32rf"]["finale"]), pc(D["w32rf"]["cagr"]), pc(D["w32rf"]["dd"]), nu(D["w32rf"]["sharpe"]), usd(D["w32rf"]["g_med"]), pc(D["w32rf"]["g_dd"])]] +
           [[f"{k} punti l'anno", usd(v["finale"]), pc(v["cagr"]), pc(v["dd"]), nu(v["sharpe"]), usd(v["med"]), pc(v["dd7"])] for k, v in SC.items()] +
           [["32 punti (come nel test)", usd(D["due7"]["finale"]), pc(D["due7"]["cagr"]), pc(D["due7"]["dd"]), nu(D["due7"]["sharpe"]), usd(D["due7"]["g_med"]), pc(D["due7"]["g_dd"])]])
dati = json.dumps(dict(date=J["date"], s=[dict(k=k, n=t, c=c, e=[round(1e4 * x) for x in J["curve"][k]], d=J["dd_serie"][k]) for k, t, c in (("due7", "Due motori, 7 giorni", 1), ("w32rf", "W3.2 + titoli di stato", 2), ("m2", "Solo motore 2", 3), ("bh", "Compra e tieni", 4))]))

CSS = """:root{--s:#fff;--p:#f9f9f9;--t:#191919;--u:#666;--g:#e7e7e7;--a:#c2c2c2;--c1:#257de0;--c2:#f47230;--c3:#00b894;--c4:#f2a600}
@media(prefers-color-scheme:dark){:root{--s:#191919;--p:#0b0b0b;--t:#efefef;--u:#9c9c9c;--g:#303030;--a:#474747;--c1:#338ced;--c2:#e76624;--c3:#00a888;--c4:#d28e05}}
*{box-sizing:border-box}body{margin:0;background:var(--p);color:var(--t);font:16px/1.55 system-ui,sans-serif}main{max-width:1120px;margin:auto;padding:28px 16px 60px}h1{font-size:28px;line-height:1.2;margin:0 0 6px}h2{font-size:20px;margin:40px 0 8px}p,li{max-width:75ch}.u{color:var(--u);font-size:14px}
.t{overflow-x:auto;background:var(--s);border:1px solid var(--g);border-radius:8px;margin:12px 0}table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}.larga table{min-width:900px}.testo table{min-width:620px}th,td{padding:7px 12px;border-bottom:1px solid var(--g);text-align:right;vertical-align:top}th:first-child{text-align:left;font-weight:500;position:sticky;left:0;background:var(--s);min-width:150px;max-width:260px}thead th{font-weight:600;vertical-align:bottom}.testo td,.testo th{text-align:left}tr:last-child>*{border-bottom:0}.g th{background:var(--p)!important;color:var(--u);font-size:13px}
.f{background:var(--s);border:1px solid var(--g);border-radius:8px;padding:14px;margin:12px 0;position:relative}.f h3{font-size:16px;margin:0 0 4px}.l{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:13px;color:var(--u);margin:4px 0 6px}.l i{display:inline-block;width:16px;height:2px;margin-right:6px;vertical-align:middle}svg{display:block;width:100%;height:auto;touch-action:pan-y}svg text{fill:var(--u);font-size:12px}
.k{position:absolute;pointer-events:none;background:var(--s);border:1px solid var(--a);border-radius:6px;padding:8px 10px;font-size:13px;display:none;white-space:nowrap}.k b{margin-right:6px}.k i{display:inline-block;width:12px;height:2px;margin-right:6px;vertical-align:middle}"""
JS = """const X=%s;const NS='http://www.w3.org/2000/svg';const f=(x,d=0)=>x.toLocaleString('it-IT',{maximumFractionDigits:d,minimumFractionDigits:d,useGrouping:'always'});
function el(n,a,p,t){const e=document.createElementNS(NS,n);for(const k in a)e.setAttribute(k,a[k]);if(t!=null)e.textContent=t;p.append(e);return e}
function graf(id,key,log,tick,fmt){const box=document.getElementById(id),W=Math.max(320,box.clientWidth-30),Hh=W<600?260:340,L=66,R=8,T=8,B=24;const s=X.s,n=X.date.length;const all=s.flatMap(q=>q[key]);let lo=log?Math.min(...all)*.95:-80,hi=log?Math.max(...all)*1.05:0;const g=log?Math.log:z=>z;
const x=i=>L+(W-L-R)*i/(n-1),y=v=>T+(Hh-T-B)*(g(hi)-g(v))/(g(hi)-g(lo));box.querySelector('svg')?.remove();const v=el('svg',{viewBox:`0 0 ${W} ${Hh}`,role:'img',tabindex:0,'aria-label':box.querySelector('h3').textContent},box);
tick.forEach(t=>{el('line',{x1:L,x2:W-R,y1:y(t),y2:y(t),stroke:'var(--g)'},v);el('text',{x:L-6,y:y(t)+4,'text-anchor':'end'},v,fmt(t))});let a='';X.date.forEach((d,i)=>{const k=d.slice(0,4);if(k!==a){a=k;if(i<n-20)el('text',{x:x(i),y:Hh-6},v,k)}});
s.slice().reverse().forEach(q=>el('path',{d:q[key].map((z,i)=>(i?'L':'M')+x(i).toFixed(1)+' '+y(z).toFixed(1)).join(''),fill:'none',stroke:`var(--c${q.c})`,'stroke-width':2,'stroke-linejoin':'round'},v));
const h=el('line',{y1:T,y2:Hh-B,stroke:'var(--a)',visibility:'hidden'},v),k=box.querySelector('.k');let cur=n-1;
function show(i){cur=Math.max(0,Math.min(n-1,i));h.setAttribute('x1',x(cur));h.setAttribute('x2',x(cur));h.setAttribute('visibility','visible');k.replaceChildren();const t=document.createElement('div');t.textContent=X.date[cur].split('-').reverse().join('/');k.append(t);s.forEach(q=>{const r=document.createElement('div'),c=document.createElement('i'),b=document.createElement('b');c.style.background=`var(--c${q.c})`;b.textContent=fmt(q[key][cur],1);r.append(c,b,q.n);k.append(r)});k.style.display='block';const px=x(cur)+14;k.style.top=(v.getBoundingClientRect().top-box.getBoundingClientRect().top+4)+'px';k.style.left=Math.max(4,Math.min(px+16,box.clientWidth-k.offsetWidth-4)-(px+16+k.offsetWidth>box.clientWidth?0:0))+'px';if(px+16+k.offsetWidth>box.clientWidth)k.style.left=Math.max(4,px-k.offsetWidth-12)+'px'}
function via(){h.setAttribute('visibility','hidden');k.style.display='none'}v.addEventListener('pointermove',e=>{const r=v.getBoundingClientRect();show(Math.round(((e.clientX-r.left)*W/r.width-L)/(W-L-R)*(n-1)))});v.addEventListener('pointerleave',via);v.addEventListener('blur',via);v.addEventListener('focus',()=>show(cur));v.addEventListener('keydown',e=>{if(e.key==='ArrowLeft')show(cur-1);if(e.key==='ArrowRight')show(cur+1)})}
function tutto(){graf('eq','e',true,[5000,10000,20000,50000,100000,200000],z=>f(z)+' $');graf('dd','d',false,[0,-20,-40,-60,-80],(z,d)=>f(z,d?1:0)+'%%')}tutto();addEventListener('resize',tutto)""" % dati
leg = '<div class="l">' + "".join(f'<span><i style="background:var(--c{c})"></i>{t}</span>' for t, c in (("Due motori, 7 giorni", 1), ("W3.2 + titoli di stato", 2), ("Solo motore 2", 3), ("Compra e tieni", 4))) + "</div>"
C = J["corr"]
corpo = f"""<h1>W3.2 e Due motori a confronto</h1><p class="u">10.000 $ dal 01/01/2021 al 30/11/2026, BTC ed ETH in conti uguali, costi e funding compresi. Preparato il 22/12/2026.</p>
<p><b>W3.2 resta la strategia da usare: voto {n(tot[0], 1)}.</b> Due motori rende di più nel test ({usd(D['due7']['finale'])} contro {usd(D['w32rf']['finale'])}), ma prende {n(tot[2], 1)} perché la prova è meno solida e richiede molti più ordini. Va seguita sulla carta, non con soldi veri.</p>
<h2>I voti</h2>{voti}<p class="u">I voti sono un mio giudizio da 1 a 10 sui numeri qui sotto, non una misura statistica. Anche senza contare la praticabilità W3.2 resta avanti di un soffio: {n(sum(v[1] * v[2] for v in VO[:4]) / 80, 1)} contro {n(sum(v[1] * v[4] for v in VO[:4]) / 80, 1)} di Due motori con 7 giorni.</p>
<h2>Le differenze</h2>{diff}<p>Due motori non è un'alternativa a W3.2: è W3.2 invariata più il motore 2 sul capitale fermo. I due si muovono in modo quasi indipendente: la correlazione settimanale è {nu(C['m2'])}.</p>
<h2>Andamento</h2><div class="f" id="eq"><h3>Capitale da 10.000 $</h3><div class="u">Scala logaritmica: la stessa altezza vale la stessa percentuale</div>{leg}<div class="k"></div></div><div class="f" id="dd"><h3>Distanza dal massimo precedente</h3><div class="u">Zero vuol dire nuovo massimo; valore peggiore della settimana</div>{leg}<div class="k"></div></div>
<h2>Tutti i dati</h2>{grande}<ul><li><b>Il confronto corretto è con «W3.2 + titoli di stato»:</b> anche lì il capitale fermo rende qualcosa.</li><li><b>La domenica è il giorno più fortunato di W3.2.</b> La mediana dei 7 giorni è un'attesa più onesta per tutte le versioni.</li><li><b>«1 giorno»</b> usa il motore 2 solo il lunedì, insieme agli ordini di W3.2. Nel test non rende meno di 7 giorni, ma dipende di più dalla fortuna: a seconda del giorno va da {usd(D['due1']['g_lo'])} a {usd(D['due1']['g_hi'])}.</li></ul>
<h2>Le operazioni</h2>{oper}<p>W3.2 vince spesso con poche operazioni: {O['w32']['n']} in quasi sei anni sono poche per fidarsi della percentuale. Il motore 2 vince in meno di metà dei casi e guadagna perché le vincenti sono più grandi. Uno short può perdere più del capitale messo su quella moneta: il caso peggiore è {pcs(O['m2']['peggiore'])}. Servono entrambi i lati: secondo il revisore circa due terzi del guadagno in punti percentuali vengono dai long e un terzo dagli short, ma i ruoli si scambiano da un anno all'altro.</p>
<h2>Se il motore 2 rendesse meno</h2><p>Nel test il motore 2 batte il mercato di 32 punti l'anno. Il revisore indipendente considera prudente 5–15. Qui il guadagno in più viene tolto e le oscillazioni restano uguali.</p>{scen}<p>Con 5–15 punti Due motori renderebbe ancora più di W3.2, ma con un calo massimo più profondo. Se il vantaggio non ci fosse, si avrebbero meno soldi e più rischio.</p>
<h2>Che cosa ha trovato il revisore</h2><p>Ha riscritto la regola da zero senza vedere i miei numeri e ottiene 68.512 $ per il motore 2, contro {usd(D['m2']['finale'])}.</p>
<ul><li><b>Il calcolo regge:</b> nessuno sguardo al futuro, nessun dato impossibile che crei il risultato. 253 prove con il flusso spostato nel tempo arrivano al massimo a +10,7 punti.</li><li><b>Poche settimane fanno quasi tutto:</b> senza le 10 migliori su 308 il motore 2 finisce a 19.901 $ invece di 68.512.</li><li><b>Poche monete contano molto:</b> senza le 10 migliori si scende a 23.469 $.</li><li><b>Lunghi periodi fermi:</b> dal 2022 a metà 2024 il vantaggio è piccolo e non dimostrato.</li><li><b>Fra un terzo e metà del vantaggio è momentum</b> e altri effetti già noti, non flusso.</li><li><b>È in calo proprio adesso:</b> il minimo del −22% è del 27/11/2026.</li><li><b>Un colpo di fortuna a fine periodo:</b> la moneta EVAA passa da 2,72 a 16,82 negli ultimi due giorni. Senza gli ultimi tre giorni il finale è 63.444 $.</li><li><b>Dentro la giornata può andare molto peggio:</b> nel caso più pessimistico −31% in un giorno, il 19/05/2021.</li></ul>
<h2>Limiti</h2><ul><li>I dati del motore 2 erano già stati usati in uno studio precedente: non è una prova su dati nuovi.</li><li>Uno dei cinque criteri scritti prima non è passato: in media sui 7 giorni il calo è {n(abs(D['due7']['g_dd'] - D['w32rf']['g_dd']), 1)} punti più profondo. L'esito ufficiale è «ipotesi».</li><li>Prezzi delle altcoin da una sola fonte (Binance). Non verificati: slittamento nei movimenti violenti, accesso ai perpetui dall'UE, imposte.</li><li>Il test assume che il capitale fermo sia subito disponibile come garanzia per i perpetui.</li><li>Anche W3.2 ha un punto debole: la sua uscita più redditizia (distribuzione) non scatta da marzo 2024.</li></ul>"""
(H / "RAPPORTO.html").write_text(f'<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>W3.2 e Due motori a confronto</title><style>{CSS}</style></head><body><main>{corpo}</main><script>{JS}</script></body></html>')
print([round(t, 2) for t in tot]); print({k: (v["finale"], v["cagr"], v["dd"], v["sharpe"], v["med"], v["dd7"]) for k, v in SC.items()})
