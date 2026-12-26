typedef double D;
/* ev: e,s,ingresso,stop,obiettivo. Stesse regole e costi di dwell_scaletta/sc.c con ordine unico. out: r,uscita,peggio,motivo */
void sim(long n,const D*O,const D*H,const D*L,const D*C,const D*ev,int k,long dur,D*out){
  const D cm=.0002,ct=.0007,fu=.0003;
  for(int i=0;i<k;i++){ const D*z=ev+5*i; long e=z[0],y=e; int s=z[1],mot=0; D p=z[2],S=z[3],T=z[4],cas=-cm,peg=0;
    for(;y<n&&y<e+dur;y++){ if(s>0)cas-=fu/1440; D con=s>0?L[y]:H[y],fav=s>0?H[y]:L[y];
      if((con-S)*s<=0){ D x=(y>e&&(O[y]-S)*s<0)?O[y]:S; cas+=(x/p-1)*s-ct; mot=1; break; }
      D m=cas+(con/p-1)*s; if(m<peg)peg=m;
      if(y>e&&(fav-T)*s>=0){ cas+=(T/p-1)*s-cm; mot=2; break; } }
    if(!mot){ if(y>=n)y=n-1; cas+=(C[y]/p-1)*s-ct; mot=4; }
    if(cas<peg)peg=cas; D*u=out+4*i; u[0]=cas;u[1]=y;u[2]=peg;u[3]=mot; } }
