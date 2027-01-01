import json
S="/tmp/claude-0/s/531790966300/scratchpad/due_%d.json"
def c(n,ys):
    e=p=60000.;cal=0;N=w=0
    for y in ys:
        for o in json.load(open(S%y))[n]:
            cal=max(cal,1-e*(1+o[6]*o[5])/p); e*=1+o[6]*o[4]; p=max(p,e); cal=max(cal,1-e/p); N+=1; w+=o[4]>0
    return N,f"{w/N:.1%}",round(e),f"{cal:.1%}"
for n in("online","prima"):
    print(n,"2018-26",c(n,range(2018,2027)),"2025-26",c(n,[2025,2026])); print({y:c(n,[y]) for y in range(2018,2027)})
a,b=[{o[0]:o for o in json.load(open(S%2026))[n]} for n in("online","prima")]
for k in a:
    if k in b and abs(a[k][4]-b[k][4])>.0015: print(k,a[k][2:5],a[k][7],b[k][4],b[k][7])
