#include <vector>
#include <algorithm>
#include <cmath>
typedef double D; typedef long N;
extern "C" {
// esito: istanti e[k], lato s, stop S, obiettivo T, limite in minuti. out: netto, minuto d'uscita, motivo (1 stop 2 obiettivo 3 tempo), punto peggiore
void esiti(N n,const D*O,const D*H,const D*L,const D*C,const N*e,int k,int s,D S,D T,N lim,D*out){
  for(int i=0;i<k;i++){ N y=e[i]; D p=O[y],r=-.0007,peg=r; int m=0; N f=std::min(n-1,y+lim-1);
    for(;;y++){ if(s>0)r-=.0003/1440; D con=((s>0?L[y]:H[y])/p-1)*s,fav=((s>0?H[y]:L[y])/p-1)*s;
      if(con<=-S){ D g=(O[y]/p-1)*s; D x=(y>e[i]&&g<-S)?g:-S; r+=x-.0007; m=1; if(r<peg)peg=r; break; }
      if(r+con<peg)peg=r+con; if(fav>=T){ r+=T-.0002; m=2; break; }
      if(y>=f){ r+=(C[y]/p-1)*s-.0007; m=(f<y+1&&y-e[i]+1<lim)?0:3; break; } }
    D*o=out+4*i; o[0]=r;o[1]=y;o[2]=m;o[3]=peg; } }
// primo fra livello sotto g e sopra u (frazioni) entro lim: 1 sotto, 2 sopra, 0 nessuno
void primo(N n,const D*O,const D*H,const D*L,const N*e,int k,D g,D u,N lim,int*out){ for(int i=0;i<k;i++){ D p=O[e[i]]; out[i]=0; for(N y=e[i];y<n&&y<e[i]+lim;y++){ if(H[y]>=p*(1+u)){out[i]=2;break;} if(L[y]<=p*(1-g)){out[i]=1;break;} } } }
// simili: per ogni richiesta q i K vicini fra i candidati con tempo di chiusura < tq, distanti >= gap nella stessa moneta
void simili(int nq,const float*Q,const N*tq,int np,const float*P,const N*tp,const N*chiuso,const int*mon,int d,int K,N gap,int*out,int da,int a){
  std::vector<std::pair<float,int>> v; for(int i=da;i<a;i++){ v.clear(); const float*q=Q+(N)i*d;
    for(int j=0;j<np;j++){ if(chiuso[j]>=tq[i])continue; const float*x=P+(N)j*d; float s=0; for(int z=0;z<d;z++){float w=q[z]-x[z];s+=w*w;} v.push_back({s,j}); }
    size_t m=std::min(v.size(),(size_t)K*20); std::partial_sort(v.begin(),v.begin()+m,v.end()); int c=0; int*o=out+(N)i*K; for(int z=0;z<K;z++)o[z]=-1;
    for(size_t z=0;z<m&&c<K;z++){ int j=v[z].second; bool ok=true; for(int w=0;w<c&&ok;w++)if(mon[o[w]]==mon[j]&&labs(tp[o[w]]-tp[j])<gap)ok=false; if(ok)o[c++]=j; } } }
}
