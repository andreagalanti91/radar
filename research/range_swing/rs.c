// motore range swing: segnali per timeframe, esiti sui 15 minuti
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define NX 12
typedef struct {int e; double stp,t1,t2,poc,vm,atr; int mask; signed char dir;} Sig;
static const double COST=0.0007;
// livelli del range per candela TF i: calcolati SOLO con candele < i (rh,rl,poc) ; lat = spostamento/ampiezza
void livelli(int n15,const double*H,const double*L,const double*C,const double*Q,int f,int tipo,const int*wk,const int*mo,
             double*rh,double*rl,double*poc,double*lat){
  int n=n15/f; double*h=malloc(n*8),*l=malloc(n*8);
  for(int i=0;i<n;i++){h[i]=-1;l[i]=1e18;for(int k=i*f;k<(i+1)*f;k++){if(H[k]>h[i])h[i]=H[k];if(L[k]<l[i])l[i]=L[k];}}
  int N=tipo==0?20:tipo==1?50:100; int ph=-1,pl=-1; int pa=-1,pb=-1;
  for(int i=0;i<n;i++){rh[i]=rl[i]=poc[i]=lat[i]=NAN; int a,b; // finestra [a,b) in 15 minuti
    if(tipo<=2){ if(i<N)continue; a=(i-N)*f;b=i*f; }
    else if(tipo<=4){ const int*g=tipo==3?wk:mo; int s=i*f; int cur=g[s]; b=s; while(b>0&&g[b-1]==cur)b--; if(b==0)continue; a=b-1; int pr=g[a]; while(a>0&&g[a-1]==pr)a--; if(a==0)continue; }
    else { int c=i-4; if(c>=3){int up=1,dn=1; for(int k=c-3;k<=c+3;k++){if(k==c)continue; if(h[k]>=h[c])up=0; if(l[k]<=l[c])dn=0;} if(up)ph=c; if(dn)pl=c;}
      if(ph<0||pl<0)continue; int m=ph<pl?ph:pl; if(i-m>500)continue; a=m*f;b=i*f; }
    if(tipo>=3&&a==pa&&b==pb&&i>0){rh[i]=rh[i-1];rl[i]=rl[i-1];poc[i]=poc[i-1];lat[i]=lat[i-1];continue;}
    pa=a;pb=b; double x=-1,y=1e18;
    if(tipo==5){x=h[ph];y=l[pl];if(x<=y)continue;} else for(int k=a;k<b;k++){if(H[k]>x)x=H[k];if(L[k]<y)y=L[k];}
    double w=x-y; if(w<=0)continue; double B[60]={0}; for(int k=a;k<b;k++){int j=(int)(((H[k]+L[k]+C[k])/3-y)/w*60); if(j<0||j>60)continue; if(j==60)j=59; B[j]+=Q[k];}
    int m=0; for(int j=1;j<60;j++)if(B[j]>B[m])m=j; rh[i]=x;rl[i]=y;poc[i]=y+(m+.5)*w/60; lat[i]=fabs(C[b-1]-C[a])/w; }
  free(h);free(l);}
// segnali; vm,vd: VWAP mese/giorno alla chiusura della candela; tr: +1/-1/0 tendenza 200 giorni
int segnali(int n15,const double*O,const double*H,const double*L,const double*C,const double*Q,const double*TB,int f,int setup,int dir,
            const double*rh,const double*rl,const double*poc,const double*lat,const double*vm,const double*vd,const signed char*tr,Sig*out){
  int n=n15/f,ns=0; double*h=malloc(n*8),*l=malloc(n*8),*c=malloc(n*8),*q=malloc(n*8),*tb=malloc(n*8),*at=malloc(n*8);
  // specchio per gli short: prezzi negativi
  for(int i=0;i<n;i++){double x=-1,y=1e18,s=0,t=0;for(int k=i*f;k<(i+1)*f;k++){if(H[k]>x)x=H[k];if(L[k]<y)y=L[k];s+=Q[k];t+=TB[k];}
    q[i]=s;tb[i]=t;c[i]=dir*C[(i+1)*f-1]; h[i]=dir>0?x:-y; l[i]=dir>0?y:-x;}
  double a=NAN; for(int i=0;i<n;i++){double tr0=i?fmax(h[i],c[i-1])-fmin(l[i],c[i-1]):h[i]-l[i]; a=i?(a*13+tr0)/14:tr0; at[i]=a;}
  int st=0,bi=-1; double BL=0,BW=0;
  #define RL(i) (dir>0?rl[i]:-rh[i])
  #define RH(i) (dir>0?rh[i]:-rl[i])
  for(int i=30;i<n-1;i++){ int e=(i+1)*f; if(e>=n15)break; if(isnan(rh[i])||isnan(rl[i])||isnan(rh[i-2])||isnan(rh[i-1]))continue;
    double lo=RL(i),hi=RH(i),w=hi-lo,mid=lo+w/2,p=dir*poc[i],m=dir*vm[i],mp=dir*vm[i-1]; int ok=0; double sl=0,t1=0,t2=0;
    if(setup==1){double R=RL(i-2),X=RH(i-2),mn=fmin(l[i],fmin(l[i-1],l[i-2])); if(mn<R&&c[i]>R&&(l[i]<R||c[i-1]<=R)){ok=1;sl=mn-.25*at[i];lo=R;hi=X;w=hi-lo;t1=lo+w/2;t2=hi;p=dir*poc[i-2];}}
    else if(setup==2){ int a1=l[i]<=lo+.25*w,b1=h[i]>=hi-.25*w; if(st==1&&c[i-1]<=mid&&c[i]>mid){ok=1;double mn=l[i];for(int k=1;k<5;k++)mn=fmin(mn,l[i-k]);sl=mn-.25*at[i];t1=(mid+hi)/2;t2=hi;st=0;}
      if(a1&&!b1)st=1;else if(b1)st=0;}
    else if(setup==3){ if(bi>=0){ if(c[i]<BL||i-bi>10)bi=-1; else if(l[i]<=BL*(1+dir*.001)){ok=1;sl=l[i]-.5*at[i];t1=BL+BW/2;t2=BL+BW;bi=-1;} }
      if(bi<0&&!ok&&c[i]>hi&&c[i-1]<=RH(i-1)){bi=i;BL=hi;BW=w;} }
    else if(setup==4){ if(c[i-1]>p&&l[i]<=p&&c[i]>p){ok=1;sl=l[i]-.25*at[i];t1=hi;t2=hi+w/2;} }
    else { if(c[i-1]>mp&&l[i]<=m&&c[i]>m){ok=1;sl=l[i]-.25*at[i];t1=hi;t2=hi+w/2;} }
    if(!ok)continue; double vma=0;for(int k=1;k<=20;k++)vma+=q[i-k]/20;
    int mk=0; if(q[i]>1.5*vma)mk|=1; double s=q[i]>0?(2*tb[i]/q[i]-1)*dir:0; if(s>0)mk|=2; if(c[i]>m)mk|=4; if(c[i]>dir*vd[i])mk|=8;
    if(setup<=2?p>c[i]:p<c[i])mk|=16; if(tr[i]==dir)mk|=32; if(lat[i]<=.3)mk|=64;
    Sig*g=out+ns++; g->e=e;g->stp=sl;g->t1=t1;g->t2=t2;g->poc=p;g->vm=m;g->atr=at[i];g->mask=mk;g->dir=dir; }
  free(h);free(l);free(c);free(q);free(tb);free(at);return ns;}
// esito: ritorna 0 se scartata. rn = rendimento netto sul prezzo, sd = distanza stop, mae = punto peggiore, tpd = distanza obiettivo
int esito(int n15,const double*O,const double*H,const double*L,const double*C,const double*cfL,const double*cfS,int f,int maxb,const Sig*g,int X,int slx,
          int*xe,double*rn,double*sd,double*mae,double*tpd){
  int d=g->dir,e=g->e; double p=d*O[e],r=(p-g->stp)/fabs(p); if(r<=0)return 0; if(slx)r*=2; if(r<.005)r=.005; if(r>.10)return 0;
  double A=fabs(p),st=p-r*A,tp=0,tp2=0; int half=0,tra=0;
  switch(X){case 0:tp=g->t1;break;case 1:tp=g->poc;break;case 2:tp=g->t2;break;case 3:tp=g->t1;tp2=g->t2;half=1;break;case 4:tp=p+r*A;break;case 5:tp=p+2*r*A;break;
    case 6:tp=p+3*r*A;break;case 7:tp=p+.05*A;break;case 8:tp=p+.10*A;break;case 9:tp=p+.15*A;break;case 10:tp=g->vm;break;case 11:tra=1;tp=1e18;break;}
  if((tp-p)/A<.007)return 0; if(half&&tp2<=tp)return 0;
  int end=e+maxb; if(end>n15)end=n15; double worst=0,done=0,res=0; int hh=0; double mc=p,s0=st; int k;
  for(k=e;k<end;k++){double hi=d>0?H[k]:-L[k],lo=d>0?L[k]:-H[k],o=d*O[k],c=d*C[k];
    if(lo<=st){double x=o<st?o:st; double v=(x-p)/A; res=done+(hh?.5:1)*v; double w0=done+(hh?.5:1)*v; if(w0<worst)worst=w0; goto fine;}
    double w1=done+(hh?.5:1)*(lo-p)/A; if(w1<worst)worst=w1;
    if(half&&!hh){ if(hi>=tp){done=.5*(tp-p)/A;hh=1;st=p>st?p:st; if(hi>=tp2){res=done+.5*(tp2-p)/A;goto fine;}} }
    else { double T=half?tp2:tp; if(hi>=T){res=done+(hh?.5:1)*(T-p)/A;goto fine;} }
    if(tra&&(k+1)%f==0){if(c>mc)mc=c; double ns=mc-3*g->atr; if(ns>st)st=ns;} }
  k=end-1; res=done+(hh?.5:1)*(d*C[k]-p)/A; if(end==n15&&e+maxb>n15)k=n15-1;
  fine: { double fu=d>0?-(cfL[k]-cfL[e]):(cfS[k]-cfS[e]); *rn=res-2*COST+fu; *mae=worst-2*COST+(fu<0?fu:0); *sd=r; *xe=k; *tpd=half?(tp2-p)/A:tra?0:(tp-p)/A; (void)s0; return 1; } }
static const int REQ[14]={0,1,2,4,8,16,32,64,33,34,36,40,48,96};
static int passa(int m,int F){ if(F<14)return (m&REQ[F])==REQ[F]; return __builtin_popcount(m)>=F-11; } // 14:>=3 15:>=4 16:>=5
#define NF 17
#define NM 12
// statistiche: n, vinte, crescita, calo, PF, anni in utile, giorni esposti, media, anni con operazioni, media R, peggior op, esposizione media
static void stat(int m,const int*e,const int*x,const double*r,const double*sd,const double*ma,const int*yr,double risk,double*o){
  double eq=1,pk=1,dd=0,gp=0,gl=0,s=0,sr=0,wo=0,ex=0,days=0; int w=0; double Y[20];for(int i=0;i<20;i++)Y[i]=1;
  for(int i=0;i<m;i++){double q=risk/sd[i];if(q>1)q=1; double d0=1-eq*(1+q*ma[i])/pk; if(d0>dd)dd=d0; double v=q*r[i]; eq*=1+v; Y[yr[e[i]]]*=1+v; if(eq>pk)pk=eq; d0=1-eq/pk;if(d0>dd)dd=d0;
    if(r[i]>0){w++;gp+=v;}else gl-=v; s+=r[i];sr+=r[i]/sd[i];if(v<wo)wo=v;ex+=q;days+=(x[i]-e[i]+1)/96.;}
  int yp=0,yt=0;for(int i=0;i<20;i++){if(Y[i]>1)yp++;if(Y[i]!=1)yt++;}
  o[0]=m;o[1]=m?(double)w/m:0;o[2]=eq;o[3]=dd;o[4]=gl>0?gp/gl:99;o[5]=yp;o[6]=days;o[7]=m?s/m:0;o[8]=yt;o[9]=m?sr/m:0;o[10]=wo;o[11]=m?ex/m:0;}
// ricerca completa per un timeframe e un tipo di range; res[setup5][F17][X12][sl2][lato3][NM]
void cerca(int n15,const double*O,const double*H,const double*L,const double*C,const double*Q,const double*TB,const double*cfL,const double*cfS,const int*yr,int f,int maxb,
           const double*rh,const double*rl,const double*poc,const double*lat,const double*vm,const double*vd,const signed char*tr,int e0,int e1,double risk,double*res){
  int n=n15/f; Sig*S=malloc((2*n+4)*sizeof(Sig)); int M=2*n+4; int*xe=malloc(M*4),*ok=malloc(M*4),*E=malloc(M*4),*XX=malloc(M*4); double*rn=malloc(M*8),*sd=malloc(M*8),*ma=malloc(M*8),*R=malloc(M*8),*D=malloc(M*8),*A=malloc(M*8),td;
  for(int s=1;s<=5;s++){ int a=segnali(n15,O,H,L,C,Q,TB,f,s,1,rh,rl,poc,lat,vm,vd,tr,S); int b=a+segnali(n15,O,H,L,C,Q,TB,f,s,-1,rh,rl,poc,lat,vm,vd,tr,S+a);
    for(int X=0;X<NX;X++)for(int z=0;z<2;z++){ for(int i=0;i<b;i++)ok[i]=(S[i].e>=e0&&S[i].e<e1)?esito(e1,O,H,L,C,cfL,cfS,f,maxb,S+i,X,z,xe+i,rn+i,sd+i,ma+i,&td):0;
      for(int F=0;F<NF;F++)for(int lt=0;lt<3;lt++){ int i=lt==1?a:0,j=a,ie=lt==1?a:a,je=lt==0?a:b,m=0,last=-1; if(lt==1)i=ie;
        while(i<ie||j<je){int g; if(i<ie&&(j>=je||S[i].e<=S[j].e))g=i++;else g=j++; if(!ok[g]||S[g].e<=last||!passa(S[g].mask,F))continue; E[m]=S[g].e;XX[m]=xe[g];R[m]=rn[g];D[m]=sd[g];A[m]=ma[g];m++;last=xe[g];}
        stat(m,E,XX,R,D,A,yr,risk,res+((((((s-1)*NF+F)*NX+X)*2+z)*3+lt)*NM)); } } }
  free(S);free(xe);free(ok);free(E);free(XX);free(rn);free(sd);free(ma);free(R);free(D);free(A);}
// elenco operazioni di una combinazione: colonne e,x,dir,rn,sd,mae,tpd,mask
int una(int n15,const double*O,const double*H,const double*L,const double*C,const double*Q,const double*TB,const double*cfL,const double*cfS,int f,int maxb,
        const double*rh,const double*rl,const double*poc,const double*lat,const double*vm,const double*vd,const signed char*tr,int e0,int e1,int s,int F,int X,int z,int lt,int sovr,double*out){
  int n=n15/f; Sig*S=malloc((2*n+4)*sizeof(Sig)); int a=segnali(n15,O,H,L,C,Q,TB,f,s,1,rh,rl,poc,lat,vm,vd,tr,S),b=a+segnali(n15,O,H,L,C,Q,TB,f,s,-1,rh,rl,poc,lat,vm,vd,tr,S+a);
  int i=lt==1?a:0,j=a,je=lt==0?a:b,m=0,last=-1;
  while(i<a||j<je){int g; if(i<a&&(j>=je||S[i].e<=S[j].e))g=i++;else g=j++; if(S[g].e<e0||S[g].e>=e1||(!sovr&&S[g].e<=last)||!passa(S[g].mask,F))continue; int x;double r,sd,ma,td; if(!esito(e1,O,H,L,C,cfL,cfS,f,maxb,S+g,X,z,&x,&r,&sd,&ma,&td))continue;
    double*o=out+8*m++; o[0]=S[g].e;o[1]=x;o[2]=S[g].dir;o[3]=r;o[4]=sd;o[5]=ma;o[6]=td;o[7]=S[g].mask;last=x;}
  free(S);return m;}
// ingresso libero (placebo): stop e obiettivo in distanza, uscita semplice
double libero(int e1,const double*O,const double*H,const double*L,const double*C,const double*cfL,const double*cfS,int maxb,int e,int d,double r,double t,int f,double atr){
  Sig g; double p=d*O[e]; g.e=e;g.dir=d;g.stp=p-r*fabs(p);g.t1=g.t2=p+t*fabs(p);g.poc=g.vm=g.t1;g.atr=atr;int x;double rn,sd,ma,td; return esito(e1,O,H,L,C,cfL,cfS,f,maxb,&g,t>0?0:11,0,&x,&rn,&sd,&ma,&td)?rn:NAN;}
