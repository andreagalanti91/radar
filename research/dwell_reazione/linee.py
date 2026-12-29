import numpy as np,datetime as dt
K=np.load("k17.npy"); t,O,H,L,C=K[:,0],*K[:,1:5].T; f=lambda t: dt.datetime.utcfromtimestamp(t/1000+3600).strftime("%d/%m %H:%M")
for l in (52411,50647,47860,46362,44200):
    arm=0; i=1441
    while i<len(t):
        if arm and (H[i]>=l*.999 if arm>0 else L[i]<=l*1.001):
            d=-arm; j=min(i+1440,len(t)); fav=(H[i:j]/l-1) if d>0 else (1-L[i:j]/l); con=(1-L[i:j]/l) if d>0 else (H[i:j]/l-1); r=np.nonzero(con>=.005)[0]; ro=int(r[0]) if len(r) else None; a=fav[:ro] if ro else fav[:1] if ro==0 else fav; k=int(a.argmax())
            print(l,"LONG" if d>0 else "SHORT",f(t[i]),f"corsa {100*(C[i-1]/C[i-1441]-1)*-d:.1f}% sfora {100*con[:k+1].max():.2f}% torna {100*a.max():.2f}% dopo {k} min; rotto dopo {ro}; 24h: fav {100*fav.max():.2f} contro {100*con.max():.2f} ({j-i} min)"); arm=0
        if abs(C[i]/l-1)>=.005: arm=1 if C[i]<l else -1
        i+=1
