// Orthographic opaque ellipsoid renderer. Transform from world to unit sphere
// with three rows m. Solve the resulting quadratic along each viewing ray.
#include <cmath>
#include <cstdint>
#include <algorithm>
#include <vector>
using namespace std;
extern "C" void light(int width,int height,double scale,int n, double *list,unsigned char *out) {
 int N=width*height;
 vector<float> depth(N,-1e6),intensity(N);
 vector<int> index(N,-1);
 for(int j=0;j<n;j++){
    auto p=list+18*j;
    auto m=p+3;
    double a=m[2]*m[2]+m[5]*m[5]+m[8]*m[8];
    int X0=max(0,int((p[0]-p[15])*scale)),X1=min(width,int((p[0]+p[15])*scale)+1);
    int Y0=max(0,int((p[1]-p[16])*scale)),Y1=min(height,int((p[1]+p[16])*scale)+1);
    for(int y=Y0;y<Y1;y++)for(int x=X0;x<X1;x++){
       double u=(x+.5)/scale-p[0],v=(y+.5)/scale-p[1];
       double s=m[0]*u+m[1]*v,t=m[3]*u+m[4]*v,w=m[6]*u+m[7]*v;
       double b=s*m[2]+t*m[5]+w*m[8];
       double d=b*b-a*(s*s+t*t+w*w-1);
       if(d<=0)continue;
       double z=(sqrt(d)-b)/a;
       int i=y*width+x;
       if(z+p[2]<=depth[i]) continue;
       depth[i]=z+p[2];index[i]=j;
       s+=m[2]*z;t+=m[5]*z;w+=m[8]*z;
       double nx=m[0]*s+m[3]*t+m[6]*w,ny=m[1]*s+m[4]*t+m[7]*w,nz=m[2]*s+m[5]*t+m[8]*w;
       double r=1./sqrt(nx*nx+ny*ny+nz*nz);
       double f=max(0.,(-.43*nx-.56*ny+.71*nz)*r),h=max(0.,(-.23*nx-.30*ny+.926*nz)*r);
       h*=h;h*=h;h*=h;h*=h;h*=h;
       intensity[i]=.44+.61*f+.20*h+.10*(1-nz*r);
    }
 }
 for(int y=0;y<height;y++)for(int x=0;x<width;x++){
   int i=y*width+x;
   if(index[i]==-1)continue;
   auto p=list+18*index[i];
   double lum=intensity[i];
   for(int k=1;k<=4;k++){
      int dy=round(k*scale),dx=round(k*scale*.77);
      if(y>=dy&&x>=dx && depth[i-dy*width-dx]>depth[i]+1.4*k)lum*=.91;
   }
   double g=(p[17]==0)?1.:1+.04*sin(.48*x/scale+.85*sin(.18*y/scale)+.15*depth[i])+.023*sin(2.4*x/scale+.12*y/scale);
   for(int c=0;c<3;c++)out[4*i+c]=min(255.,lum*g*p[12+c]+max(0.,(lum-1.)*130));
   out[4*i+3]=255;
 }
}
