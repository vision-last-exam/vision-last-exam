#include <cmath>
#include <random>
#include <algorithm>
using namespace std;
constexpr int N=16,K=256,D=1024;
extern "C" double relax(int *a, const float *h,const float *v, unsigned seed, int steps){
 mt19937 rng(seed);
 auto cost=[&](int i,int x){
   auto edge=[](const float *m,int u,int w){return (u<0||w<0)?0.:double(m[u*D+w]);};
   return (i%N?edge(h,a[i-1],x):0)+(i%N<N-1?edge(h,x,a[i+1]):0)+(i>=N?edge(v,a[i-N],x):0)+(i<K-N?edge(v,x,a[i+N]):0);
 };
 double value=0;
 for(int i=0;i<K;i++)value+=.5*cost(i,a[i]);
 double best=value;int b[K];copy(a,a+K,b);
 double T=.135, decay=exp(log(.005/T)/steps);
 auto slot=[&](){int i=1+rng()%(K-1);for(int j=0;j<3;j++){int m=1+rng()%(K-1);if(cost(m,a[m])<cost(i,a[i]))i=m;}return i;};
 for(int k=0;k<steps;k++,T*=decay){
   if(k%6==0){
     int y=rng()%N,x=rng()%N;
     int rows=1+rng()%min(N-y,int(1+rng()%5)),cols=1+rng()%(N-x);
     if(rng()%3==0)cols=N-x;
     if(x==0&&y==0)continue;
     int flip=1+rng()%3;
     auto boundary=[&](){
       double val=0;
       for(int r=y;r<y+rows;r++){
        int left=N*r+x,right=left+cols-1;
        if(x)val+=h[a[left-1]*D+a[left]];
        if(x+cols<N)val+=h[a[right]*D+a[right+1]];
       }
       for(int c=x;c<x+cols;c++){
        int top=y*N+c,bot=top+(rows-1)*N;
        if(y)val+=v[a[top-N]*D+a[top]];
        if(y+rows<N)val+=v[a[bot]*D+a[bot+N]];
       }
       return val;
     };
     auto change=[&](){
      for(int r=0;r<rows;r++)for(int c=0;c<cols;c++){
       int i=(y+r)*N+x+c,j=(y+((flip&1)?rows-1-r:r))*N+x+((flip==1||flip==2)?cols-1-c:c);
       if(i>j)continue;
       swap(a[i],a[j]);a[i]^=flip*K;if(i!=j)a[j]^=flip*K;
      }
     };
     double pre=boundary();change();double diff=boundary()-pre;
     if(diff>=0||exp(diff/T)>generate_canonical<double,32>(rng)){
       value+=diff;if(value>best){best=value;copy(a,a+K,b);}
     }else change();
     continue;
   }
   int i=slot(), j=rng()%5?slot():i;
   int d=rng()%3==1?1:0;
   if(i%N==15||j%N==15||abs(i-j)<=1)d=0;
   int l[]={i,i+1,j,j+1};
   if(!d)l[1]=j;
   int n=d?4:i==j?1:2;
   int old[4];double diff=0;
   for(int m=0;m<n;m++){int u=l[m];old[m]=a[u];diff-=cost(u,a[u]);a[u]=-1;}
   for(int m=0;m<n;m++){
     int u=l[m];int r=old[(m+n/2)%n]%K;

     double w[4],z=0;
     for(int p=0;p<4;p++)w[p]=cost(u,r+p*K);
     double mx=*max_element(w,w+4);
     for(auto &t:w){t=exp((t-mx)/T);z+=t;}
     double u0=generate_canonical<double,32>(rng)*z;
     int p=0;while(p<3&&(u0-=w[p])>0)p++;
     a[u]=r+p*K;diff+=cost(u,a[u]);
   }
   if(diff>=0||exp(diff/T)>generate_canonical<double,32>(rng)){
     value+=diff;
     if(value>best){best=value;copy(a,a+K,b);}
   } else {for(int m=0;m<n;m++)a[l[m]]=old[m];}
 }
 copy(b,b+K,a);
 return best;
}
