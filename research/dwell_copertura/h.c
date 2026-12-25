#include <math.h>
typedef double D;
/* k ingressi ev = e, s, p, costo, S, T, X (livello dopo dal lato contrario). out: r netto, minuto d'uscita, minimo, motivo (1 stop, 2 obiettivo, 3 tempo, 4 pareggio, 5 rientro), coperture */
void copri(long n,const D*O,const D*H,const D*L,const D*C,const D*ev,int k,int m,D cm,D ct,D fu,D*out){
  for(int i=0;i<k;i++){ const D*z=ev+7*i; long e=z[0]; int s=z[1]; D p=z[2],S=z[4],T=z[5],X=z[6],cas=-z[3],h=0,xh=0,peg=cas,xf=0; int nh=0,inc=0,mot=0; long y=e;
    #define TOT(x) (cas+(x)+h*(xh-(x)))
    #define FINE(x,c,w) { xf=(x); cas=TOT(xf)-(c)-h*ct; h=0; mot=w; break; }
    for(;y<n&&y<e+14400;y++){ D a=((s>0?H[y]:L[y])/p-1)*s,b=((s>0?L[y]:H[y])/p-1)*s,o=y>e?(O[y]/p-1)*s:0;
      cas-=(s>0?1:h)*fu/1440;
      #define G(l) (o<(l)?o:(l))
      /* movimento contrario */
      if(m==0){ if(b<=-S)FINE(G(-S),ct,1) }
      else if(m==1){ if(h==0&&b<=-S){ if(nh==3)FINE(G(-S),ct,1) xh=G(-S);h=1;cas-=ct;nh++; } }
      else if(m==2){ if(inc){ if(b<=-X-.01)FINE(G(-X-.01),ct,1) } else { if(h==0&&b<=-S){ if(nh)FINE(G(-S),ct,1) xh=G(-S);h=1;cas-=ct;nh=1; }
          if(h>0&&b<=-X){ cas+=h*(xh+X)-cm;h=0;inc=1; if(b<=-X-.01)FINE(-X-.01,ct,1) } } }
      else if(m==3){ if(h==0&&b<=-S){ xh=G(-S);h=.5;cas-=.5*ct;nh++; } if(b<=-2*S)FINE(G(-2*S),ct,1) }
      else { if(h==0&&b<=-S){ xh=G(-S);h=2;cas-=2*ct;nh=1; } if(h>0&&b<=-2*S-T)FINE(-2*S-T,cm,2) }
      { D t=TOT(b); if(t<peg)peg=t; t=TOT(a); if(h>1&&t<peg)peg=t; }
      if(y==e)continue;
      /* movimento a favore: mai nello stesso minuto in cui si e' aperta o incassata la copertura */
      if(b<=-S&&m)continue;
      if(m==1&&h>0&&a>=-S/2){ cas+=h*(xh+S/2)-ct;h=0; }
      if(m==2){ if(inc){ D x=.001-cas+cm; if(a>=x)FINE(x,cm,4) } else if(h>0&&a>=0){ cas+=h*xh-ct;h=0; } }
      if(m==3&&h>0&&a>=0){ cas+=h*xh-.5*ct;h=0; }
      if(m==4&&h>0&&a>=0)FINE(0,ct,5)
      if(h==0&&a>=T)FINE(T,cm,2) }
    if(!mot){ if(y>=n)y=n-1; xf=(C[y]/p-1)*s; cas=TOT(xf)-ct-h*ct; mot=3; }
    if(cas<peg)peg=cas; D*q=out+5*i;q[0]=cas;q[1]=y;q[2]=peg;q[3]=mot;q[4]=nh; } }
