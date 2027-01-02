def holm(p,m):
    v=sorted(p.items(),key=lambda a:a[1]); o={};x=0
    for i,(k,q) in enumerate(v): x=max(x,min(1,(m-i)*q)); o[k]=round(x,4)
    return o
p5=dict(D1=.0053,D4=.7802,D5=.3886,D6=.0038,D7=.0090)
p7=dict(p5,D2=.0020,D3=.0060)
print(5,holm(p5,5)); print(7,holm(p7,7)); print('7, D2 e D3 come mancanti (p=1)',holm(p5,7))
# D1 con p piu' severi
for a in(.0106,.015,.02,.05): print('D1',a,holm(dict(p7,D1=a),7))
