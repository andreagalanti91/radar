/* per ogni ingresso: e, s, p, stop, obiettivo (frazioni) -> r, uscita, motivo */
void esci_v(long n,const double*O,const double*H,const double*L,const double*C,const double*x,long k,double*o){
 for(long i=0;i<k;i++){ const double*q=x+5*i; long e=q[0],y; double s=q[1],p=q[2],S=q[3],T=q[4],r=0,m=0; for(y=e;y<n&&y<e+14400;y++){ if(H[y]!=H[y])continue; double a=((s>0?L[y]:H[y])/p-1)*s,f=((s>0?H[y]:L[y])/p-1)*s;
   if(a<=-S){ double g=(O[y]/p-1)*s; r=(y>e&&g<-S?g:-S)-.0014; m=1; break; } if(y>e&&f>=T){ r=T-.0009; m=2; break; } }
  if(!m){ if(y>=n)y=n-1; while(C[y]!=C[y])y--; r=(C[y]/p-1)*s-.0014; } if(s>0)r-=.0003*(y-e)/1440; o[3*i]=r;o[3*i+1]=y;o[3*i+2]=m; } }
