#include <math.h>
#include <string.h>
typedef double D;
#define ML 256
#define F(l,b) (l)[b]
/* tocchi: out 8 colonne: minuto, verso v (1 = resistenza da sotto), prezzo ordine, livello, livello oltre, livello indietro */
int tocchi(long n,const D*H,const D*L,const D*C,int ng,const int*off,const D*lv,const int*eta,int fresco,D*out,int maxo){
  static signed char toc[ML]; D cl[64];long cb[64];int nc=0,k=0;
  for(int g=11;g<ng;g++){ int a=off[g],m=off[g+1]-a; if(m>ML)m=ML; memset(toc,0,ML); const D*l=lv+a;
    for(long b=(long)g*1440;b<(long)(g+1)*1440&&b<n;b++)for(int i=0;i<m;i++){ if(H[b]<l[i]*.9985||L[b]>l[i]*1.0015)continue; int v=C[b-1]<l[i]*.999?1:C[b-1]>l[i]*1.001?-1:0;
      if(v&&!toc[i]){ D p=l[i]*(1-v*.001); if(v>0?H[b]>=p*1.0002:L[b]<=p*.9998){ int ok=1; for(int q=1;q<=60&&ok;q++)if((p-C[b-q])*v<=0)ok=0; if(fresco){if(eta[a+i]<fresco)ok=0;} else for(int q=0;q<nc&&ok;q++)if(b-cb[q]<1440&&fabs(l[i]/cl[q]-1)<.005)ok=0;
          if(ok&&k<maxo){ D*o=out+6*k++; o[0]=b;o[1]=v;o[2]=p;o[3]=l[i]; int j=i+v; while(j>=0&&j<m&&fabs(l[j]/l[i]-1)<.008)j+=v; o[4]=j>=0&&j<m?l[j]:0; j=i-v; while(j>=0&&j<m&&fabs(l[j]/l[i]-1)<.008)j-=v; o[5]=j>=0&&j<m?l[j]:0;
            if(!fresco){ if(nc==64){memmove(cl,cl+1,63*sizeof(D));memmove(cb,cb+1,63*sizeof(long));nc=63;} cl[nc]=l[i];cb[nc++]=b; } } } }
      if(fresco&&L[b]<=l[i]*1.001&&H[b]>=l[i]*.999)toc[i]=1; } }
  return k; }
/* da un tocco agli altri ingressi. out: minuto, verso dell'operazione s (+1 long), prezzo, limite? */
int rifiuto(long n,const D*O,const D*H,const D*L,const D*C,const D*t,int k,D*out){ for(int i=0;i<k;i++){ long b=t[6*i]; int v=t[6*i+1]; D l=t[6*i+3]; D*o=out+2*i; o[0]=-1;
    for(long y=b;y<b+240&&y+1<n;y++){ if(v>0?H[y]>=l*1.01:L[y]<=l*.99)break; if(y%15==14&&(l*(1-v*.001)-C[y])*v>0){o[0]=y+1;o[1]=O[y+1];break;} } } return 0; }
int cambio(long n,const D*H,const D*L,const D*C,const D*t,int k,D*out){ for(int i=0;i<k;i++){ long b=t[6*i]; int v=t[6*i+1]; D l=t[6*i+3]; D*o=out+2*i; o[0]=-1; long r=-1;
    for(long y=b;y<b+1440&&y<n;y++)if(y%60==59&&(C[y]-l*(1+v*.003))*v>0){r=y+1;break;} if(r<0)continue; D p=l*(1+v*.001);
    for(long y=r;y<r+2880&&y<n;y++)if(v>0?L[y]<=p*.9998:H[y]>=p*1.0002){o[0]=y;o[1]=p;break;} } return 0; }
/* esito di k ingressi: e, s(+1 long), p, ce (costo ingresso), S (distanza stop), T (distanza livello), uscita u. out: r netto, minuto d'uscita, minimo, motivo */
void esiti(long n,const D*O,const D*H,const D*L,const D*C,const D*ev,int k,int u,D cm,D ct,D fu,D*out){
  for(int i=0;i<k;i++){ const D*x=ev+6*i; long e=x[0]; int s=x[1]; D p=x[2],S=x[4],T=x[5]; D q=1,ris=-x[3],peg=ris,st=-S,best=0; int fase=0,mot=0; long y=e; D tr=0;
    D o1=u==0?.01:u==1?.02:u==2?.03:u==3?T:.01; D q1=u<=3?1:u<=5?.5:1./3;
    for(;y<n&&y<e+7200;y++){ D fav=((s>0?H[y]:L[y])/p-1)*s,con=((s>0?L[y]:H[y])/p-1)*s; if(s>0)ris-=q*fu/1440;
      if(con<=st){ D g=(O[y]/p-1)*s; D px=y>e&&g<st?g:st; ris+=q*(px-ct); if(ris<peg)peg=ris; q=0; mot=fase?3:1; break; }
      if(ris+q*con<peg)peg=ris+q*con; if(y==e)continue;
      if(fase==0&&fav>=o1){ ris+=q1*(o1-cm); q-=q1; fase=1; if(q<1e-9){q=0;mot=2;break;} st=0; if(u==4&&T<=o1+1e-9){ris+=q*(o1-cm);q=0;mot=2;break;} tr=u==5?.015:u==6?.02:0; best=o1; if(((C[y]/p-1)*s)<=0){ris+=q*((C[y]/p-1)*s-ct);q=0;mot=3;break;} continue; }
      if(fase>=1){ if(u==4&&fav>=T){ris+=q*(T-cm);q=0;mot=2;break;} if(u==6&&fase==1&&fav>=.02){ris+=q1*(.02-cm);q-=q1;fase=2;} if(fav>best)best=fav; if(tr>0&&(1+s*best)*(1-s*tr)*s-s>st)st=((1+s*best)*(1-s*tr)-1)*s; } }
    if(q>0){ if(y>=n)y=n-1; ris+=q*((C[y]/p-1)*s-ct); if(ris<peg)peg=ris; }
    D*o=out+4*i;o[0]=ris;o[1]=y;o[2]=peg;o[3]=mot; } }
