#include <math.h>
typedef double D;
/* ev: minuto, verso, prezzo, costo ingresso, stop, obiettivo. be: soglia pari (0 = no); q1,o1: quota chiusa a o1 con stop in pari; dur: minuti. out: r, uscita, minimo, motivo */
void esci(long n,const D*O,const D*H,const D*L,const D*C,const D*ev,int k,D be,D q1,D o1,long dur,D*out){
  const D cm=.0002,ct=.0007,fu=.0003;
  for(int i=0;i<k;i++){ const D*z=ev+6*i; long e=z[0],y=e; int s=z[1],mot=0; D p=z[2],S=z[4],T=z[5],cas=-z[3],q=1,st=-S,peg=cas;
    for(;y<n&&y<e+dur;y++){ D a=((s>0?H[y]:L[y])/p-1)*s,b=((s>0?L[y]:H[y])/p-1)*s,o=y>e?(O[y]/p-1)*s:0; if(s>0)cas-=q*fu/1440;
      if(b<=st){ D x=y>e&&o<st?o:st; cas+=q*(x-ct); q=0; mot=st<0?1:3; break; }
      if(cas+q*b<peg)peg=cas+q*b; if(y==e)continue;
      if(q1>0&&q==1&&a>=o1&&o1<T){ cas+=q1*(o1-cm); q-=q1; st=0; if((C[y]/p-1)*s<=0){ cas+=q*((C[y]/p-1)*s-ct); q=0; mot=3; break; } continue; }
      if(a>=T){ cas+=q*(T-cm); q=0; mot=2; break; }
      if(be>0&&st<0&&a>=be){ st=0; if((C[y]/p-1)*s<=0){ cas+=q*((C[y]/p-1)*s-ct); q=0; mot=3; break; } } }
    if(q>0){ if(y>=n)y=n-1; cas+=q*((C[y]/p-1)*s-ct); mot=4; }
    if(cas<peg)peg=cas; D*u=out+4*i; u[0]=cas;u[1]=y;u[2]=peg;u[3]=mot; } }
