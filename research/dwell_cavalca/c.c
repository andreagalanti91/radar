typedef double D;
/* ev: minuto, verso, prezzo, stop (distanza), obiettivo1 (distanza); modo 0 doppio, 1 insegue tr, 2 tendenza; td: verso della tendenza per giorno */
void corri(long n,const D*O,const D*H,const D*L,const D*C,const D*td,const D*ev,int k,int modo,D tr,D q1,long dur,D*out){
  const D cm=.0002,ct=.0007,fu=.0003,MAXT=.15;
  for(int i=0;i<k;i++){ const D*z=ev+5*i; long e=z[0],y=e; int s=z[1],m=0; D p=z[2],S=z[3],T=z[4],cas=-cm,q=1,st=-S,peg=cas,best=0,T2=modo==0?2*T:MAXT; if(T2>MAXT)T2=MAXT;
    for(;y<n&&y<e+dur;y++){ D a=((s>0?H[y]:L[y])/p-1)*s,b=((s>0?L[y]:H[y])/p-1)*s,o=y>e?(O[y]/p-1)*s:0; if(s>0)cas-=q*fu/1440;
      if(y>e&&q<1&&modo==2&&y%1440==0&&td[y/1440]*s<0){ cas+=q*(o-ct); q=0; m=5; break; }
      if(b<=st){ D x=y>e&&o<st?o:st; cas+=q*(x-ct); q=0; m=st<0?1:3; break; }
      if(cas+q*b<peg)peg=cas+q*b; if(y==e)continue;
      if(q==1&&a>=T){ cas+=q1*(T-cm); q-=q1; st=0; if(q<1e-12){ q=0; m=2; break; } if((C[y]/p-1)*s<=0){ cas+=q*((C[y]/p-1)*s-ct); q=0; m=3; break; } if(a>best)best=a; continue; }
      if(q<1&&a>=T2){ cas+=q*(T2-cm); q=0; m=2; break; }
      if(a>best)best=a;
      if(q<1&&modo==1){ D x=s>0?(1+best)*(1-tr)-1:1-(1-best)*(1+tr); if(x>st)st=x; if((C[y]/p-1)*s<=st){ cas+=q*((C[y]/p-1)*s-ct); q=0; m=3; break; } } }
    if(q>0){ if(y>=n)y=n-1; cas+=q*((C[y]/p-1)*s-ct); m=4; }
    if(cas<peg)peg=cas; D*u=out+4*i; u[0]=cas;u[1]=y;u[2]=peg;u[3]=m; } }
