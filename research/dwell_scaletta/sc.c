#include <math.h>
typedef double D;
/* ev: e,s,livello,primo prezzo,T livello dopo (prezzo, 0=manca). Uscita: cassa,uscita,peggio,motivo,ordini presi,medio */
void scala(long n,const D*O,const D*H,const D*L,const D*C,const D*ev,int k,int nr,const D*of,const D*pe,D sl,D ob,int ges,long dur,D*out){
  const D cm=.0002,ct=.0007,fu=.0003;
  for(int i=0;i<k;i++){ const D*z=ev+5*i; long e=z[0],y=e; int s=z[1],preso[8]={0},np=0,mot=0,meta=0; D l=z[2],px[8],q=0,cas=0,av=0,peg=0,S=l*(1-s*sl),T=0,q0=0;
    for(int j=0;j<nr;j++) px[j]=j?l*(1-s*of[j]):z[3];
    for(;y<n&&y<e+dur;y++){ int nuovo=0;
      if(!meta) for(int j=0;j<nr;j++) if(!preso[j]&&(j==0?y==e:(s>0?L[y]<=px[j]*.9998:H[y]>=px[j]*1.0002))){ preso[j]=1; np++; av=(av*q+px[j]*pe[j])/(q+pe[j]); q+=pe[j]; cas-=pe[j]*cm; nuovo=1; }
      if(nuovo){ q0=q; if(ob>0) T=av*(1+s*ob); else { D d=(z[4]/av-1)*s; T=z[4]>0&&d>=.008&&d<=.06?z[4]:av*(1+s*.02); } }
      if(s>0) cas-=q*fu/1440;
      D st=meta?av:S, con=s>0?L[y]:H[y], fav=s>0?H[y]:L[y];
      if((con-st)*s<=0){ D x=(y>e&&(O[y]-st)*s<0&&!nuovo)?O[y]:st; cas+=q*((x/av-1)*s-ct); q=0; mot=meta?3:1; break; }
      { D m=cas+q*(con/av-1)*s; if(m<peg)peg=m; }
      if(nuovo) continue;
      if(ges&&!meta){ D g=ges==1?av*(1+s*.01):av+(T-av)*.5; if((fav-g)*s>=0&&(T-g)*s>0){ cas+=q0*.5*((g/av-1)*s-cm); q-=q0*.5; meta=1; if((C[y]-av)*s<=0){ cas+=q*((C[y]/av-1)*s-ct); q=0; mot=3; break; } continue; } }
      if((fav-T)*s>=0){ cas+=q*((T/av-1)*s-cm); q=0; mot=2; break; } }
    if(q>0){ if(y>=n)y=n-1; cas+=q*((C[y]/av-1)*s-ct); mot=4; }
    if(cas<peg)peg=cas; D*u=out+6*i; u[0]=cas;u[1]=y;u[2]=peg;u[3]=mot;u[4]=np;u[5]=av; } }
