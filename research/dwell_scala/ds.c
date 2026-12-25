#include <math.h>
#include <string.h>
typedef double D;
/* giorno g: livelli lv[off[g]..off[g+1]) crescenti, eta = barre dall'ultimo tocco a inizio giorno. out: 9 colonne per operazione */
#define ML 256
int sim(int n,const D*O,const D*H,const D*L,const D*C,const int*off,const D*lv,const int*eta,const signed char*tr,int b0,int b1,int fresco,int gradini,int ob,int lato,int filtro,D*out,int maxo){
  int k=0,b=b0; D cd_l[64];int cd_b[64];int nc=0; static signed char toc[ML]; int gt=-1;
  while(b<b1){
    int g=b/96; if(g!=gt){memset(toc,0,ML);gt=g;}
    int a=off[g],m=off[g+1]-a; if(m>ML)m=ML; const D*l=lv+a; D c=C[b-1]; int s=0,j=-1; D P=0;
    if(m>0){
      int up=0; while(up<m&&l[up]*(1-.001)<=c)up++; int dn=up-1; while(dn>=0&&l[dn]*(1+.001)>=c)dn--;
      for(int v=1;v>=-1;v-=2){ /* v=1 short a resistenza, v=-1 long a supporto */
        if(lato!=0&&lato!=v)continue; if(filtro&&tr[g]!=-v)continue; int i=v>0?up:dn;
        for(;i>=0&&i<m;i+=v){ /* primo livello valido nel verso */
          int ok=1; if(fresco){ if(toc[i]||eta[a+i]+b%96<fresco)ok=0; } else for(int q=0;q<nc;q++)if(b-cd_b[q]<96&&fabs(l[i]/cd_l[q]-1)<.005){ok=0;break;}
          if(ok)break; }
        if(i<0||i>=m)continue; D p=l[i]*(1-v*.001); int lat=1; for(int q=1;q<=4;q++)if((p-C[b-q])*v<=0)lat=0; if(!lat)continue;
        int tocca=v>0?H[b]>=p*1.0005:L[b]<=p*.9995; if(tocca){ if(s){s=0;j=-2;break;} s=v;j=i;P=p; } } }
    if(fresco)for(int i=0;i<m;i++)if(L[b]<=l[i]*1.001&&H[b]>=l[i]*.999)toc[i]=1;
    if(!s){b++;continue;}
    D pr[3];int ng=gradini; pr[0]=P; D ul=l[j];int i=j; for(int q=1;q<3;q++){ i+=s; while(i>=0&&i<m&&fabs(l[i]/ul-1)<.008)i+=s; if(i>=0&&i<m&&fabs(l[i]/ul-1)<.08){ul=l[i];} else {ul*=1+s*.03;i=s>0?m:-1;} pr[q]=ul*(1-s*.001); }
    D st; if(ng==1){ D x=(pr[1]/(1-s*.001)*(1+s*.002)-P)*s/P; i=j+s; int esiste=0; for(;i>=0&&i<m;i+=s)if(fabs(l[i]/l[j]-1)>=.008){esiste=fabs(l[i]/l[j]-1)<.08;break;} if(!esiste)x=.03; if(x<.01)x=.01; if(x>.05)x=.05; st=P*(1+s*x);} else st=pr[ng-1]*(1+s*.02);
    i=j-s; while(i>=0&&i<m&&(P-l[i])*s/P<.008)i-=s; D tl=(i>=0&&i<m)?(P-l[i])*s/P:.02; if(tl>.06)tl=.02; D TL=P*(1-s*tl);
    D rm=0; for(int q=0;q<ng;q++)rm+=(st-pr[q])*s/pr[q]/ng; /* perdita a scala piena su esposizione 1 */
    int f=1,x=b,meta=0; D ris=0,peg=0;/* quote uguali: ogni gradino vale 1/ng */
    D u=1.0/ng; int e=b; D costo=0; int fatto=0; D q_ap=u; D pm=pr[0],S=st; costo+=u*.0007;
    for(;x<n&&x<e+960;x++){
      int f0=f; { while(f<ng&&(s>0?H[x]>=pr[f]*1.0005:L[x]<=pr[f]*.9995)&&!meta){ f++; pm=0; for(int q=0;q<f;q++)pm+=1/pr[q]; pm=f/pm; q_ap=u*f; costo+=u*.0007; } }
      if(s<0)costo+=q_ap*.0003/96;
      D av=(pm-(s>0?H[x]:L[x]))*s/pm*q_ap+ris-costo; if(s>0?H[x]>=S:L[x]<=S){ D px=s>0?(x>e&&O[x]>S?O[x]:S):(x>e&&O[x]<S?O[x]:S); ris+=(pm-px)*s/pm*q_ap; costo+=q_ap*.0007; if(ris-costo<peg)peg=ris-costo; fatto=1;break; }
      if(av<peg)peg=av; if(x==e||f!=f0)continue; /* nessun obiettivo nella candela di un ingresso */
      D T=ob==0?(f==1?TL:pm*(1-s*.01)):ob==1?pm*(1-s*.01):ob==2?pm*(1-s*.02):(meta?TL:pm*(1-s*.01));
      if(s>0?L[x]<=T:H[x]>=T){ if(ob==3&&!meta){ ris+=.01*q_ap/2; costo+=q_ap/2*.0007; q_ap/=2; meta=1; S=pm; if((T-TL)*s<=0){ris+=.01*q_ap;costo+=q_ap*.0007;fatto=2;break;} if(s>0?C[x]>=S:C[x]<=S){costo+=q_ap*.0007;fatto=3;break;} } else { ris+=(pm-T)*s/pm*q_ap; costo+=q_ap*.0007; fatto=2;break; } } }
    if(!fatto){ if(x>=n)x=n-1; ris+=(pm-C[x])*s/pm*q_ap; costo+=q_ap*.0007; }
    if(k<maxo){ D*o=out+9*k++; o[0]=e;o[1]=x;o[2]=-s;o[3]=ris-costo;o[4]=rm;o[5]=f;o[6]=peg;o[7]=P;o[8]=fatto; }
    if(!fresco){ if(nc==64){memmove(cd_l,cd_l+1,63*sizeof(D));memmove(cd_b,cd_b+1,63*sizeof(int));nc=63;} cd_l[nc]=l[j];cd_b[nc++]=x; }
    /* tocchi durante l'operazione, fino al giorno d'uscita */
    { int gx=x/96; if(gx!=gt){memset(toc,0,ML);gt=gx;} int a2=off[gx],m2=off[gx+1]-a2; if(m2>ML)m2=ML; for(int y=gx==g?e:gx*96;y<=x;y++)for(int z=0;z<m2;z++)if(L[y]<=lv[a2+z]*1.001&&H[y]>=lv[a2+z]*.999)toc[z]=1; b=x+1; }
  }
  return k; }
/* barre dall'ultimo tocco a inizio giorno (max 5760) */
void eta(int ng,const int*off,const D*lv,const D*H,const D*L,int*out){ for(int g=0;g<ng;g++)for(int i=off[g];i<off[g+1];i++){ int b=g*96-1,k=0; while(b>=0&&k<5760&&!(L[b]<=lv[i]*1.001&&H[b]>=lv[i]*.999)){b--;k++;} out[i]=k; } }
/* reazione al tocco: +1 respinto, -1 rotto, 0 ambiguo o oltre 10 giorni */
int reaz(int n,const D*H,const D*L,const D*C,const int*off,const D*lv,const int*eta_,int b0,int b1,int fresco,D*out,int maxo){ int k=0; static signed char toc[ML]; 
  D cl[64];int cb[64],nc=0;
  for(int b=b0;b<b1;b++){ int g=b/96; if(b%96==0||b==b0)memset(toc,0,ML); int a=off[g],m=off[g+1]-a; if(m>ML)m=ML;
    for(int i=0;i<m;i++){ D l=lv[a+i]; int v=C[b-1]<l*(1-.001)?1:C[b-1]>l*1.001?-1:0; if(v&&!toc[i]){ D p=l*(1-v*.001); int lat=1; for(int q=1;q<=4;q++)if((p-C[b-q])*v<=0)lat=0;
        if(lat&&(v>0?H[b]>=p*1.0005:L[b]<=p*.9995)){ int ok=fresco?eta_[a+i]+b%96>=fresco:1; if(!fresco)for(int q=0;q<nc;q++)if(b-cb[q]<96&&fabs(l/cl[q]-1)<.005)ok=0;
          if(ok&&k<maxo){ D*o=out+6*k++; o[0]=b;o[1]=v; static const D X[4]={.005,.01,.02,.03}; for(int z=0;z<4;z++){ o[2+z]=0; for(int y=b;y<n&&y<b+960;y++){ int rot=v>0?H[y]>=p*(1+X[z]):L[y]<=p*(1-X[z]); int res=y>b&&(v>0?L[y]<=p*(1-X[z]):H[y]>=p*(1+X[z])); if(rot&&res)break; if(rot){o[2+z]=-1;break;} if(res){o[2+z]=1;break;} } }
            if(!fresco){ if(nc==64){memmove(cl,cl+1,63*sizeof(D));memmove(cb,cb+1,63*sizeof(int));nc=63;} cl[nc]=l;cb[nc++]=b; } } } }
      if(fresco&&L[b]<=l*1.001&&H[b]>=l*.999)toc[i]=1; } }
  return k; }
