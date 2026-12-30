// Orthographic ray/ribbon renderer for a panel display drum.
// Positions in 0.1 mm. x right, y down. z towards the viewer.
// The helical path has period eight panels and advances across one course.
#include <cmath>
#include <cstdint>
#include <algorithm>
using namespace std;
constexpr int W=1280,H=720;
constexpr double side=648, P=8,diag=8.06225774829855, c=P/diag,s=1/diag,R=side*diag/(2*M_PI);
static unsigned char *img;
static float zb[H][W];
struct Pt {double x,y,z,a;};
static Pt wrap(double x,double y,double h) {
   double a=(x*c-y*s)/R, v=x*s+y*c,u=(R+h)*sin(a);
   return {W*.5+u*c+v*s,H*.5-u*s+v*c, (R+h)*cos(a)-R, a};
}
inline unsigned char clip(float x){return min(255.f,max(0.f,x));}
extern "C" void drum(unsigned char *rgb, int n, const double *objs, double slide) {
    img=rgb;
    for(int y=0;y<H;y++) for(int x=0;x<W;x++) {
        double t=((x-W*.5)*c-(y-H*.5)*s)/R;
        double a=asin(t), v=(x-W*.5)*s+(y-H*.5)*c;
        double u=R*a;
        double b=remainder(u*c+v*s+slide,side), d=remainder(-u*s+v*c,side);
        double k=max(abs(b),abs(d));
        double f=0.85-0.31*t-.36*t*t;
        double grain=0.91+.05*cos(1.45*b)+.06*cos(1.56*d);
        if(k>319) grain=.44;
        if(k>315&&k<316.8) grain=1.55;
        unsigned char *dst=img+3*(y*W+x);
        dst[0]=clip(19*f*grain); dst[1]=clip(54*f*grain); dst[2]=clip(67*f*grain);
        zb[y][x]=R*(cos(a)-1);
    }
    for(int j=0;j<n;j++,objs+=11) {
        double rad=objs[6];
        Pt a=wrap(objs[0]-slide,objs[1],objs[2]),b=wrap(objs[3]-slide,objs[4],objs[5]);
        if(min(a.x,b.x)>W+rad||max(a.x,b.x)<-rad||min(a.y,b.y)>H+rad||max(a.y,b.y)<-rad) continue;
        double dx=b.x-a.x, dy=b.y-a.y, dz=b.z-a.z, len2=dx*dx+dy*dy+1e-8;
        double inv=1./len2;
        double area=rad*rad;
        double az=.5*(a.a+b.a), rr=cos(az);
        double angle=atan2(dy,dx);
        double nx=sin(az)*c,ny=-sin(az)*s;
        double base=.78+.14*rr-.14*nx;
        double facing=.42+.58*pow(abs(cos(angle-.68)),3);
        for(int y=max(0,(int)(min(a.y,b.y)-rad));y<=min(H-1,(int)(max(a.y,b.y)+rad));y++)
          for(int x=max(0,(int)(min(a.x,b.x)-rad));x<=min(W-1,(int)(max(a.x,b.x)+rad));x++) {
             double p=x-a.x,q=y-a.y;
             double t=clamp((p*dx+q*dy)*inv,0.,1.);
             p-=t*dx;q-=t*dy;
             double u2=(p*p+q*q)/area;
             if(u2>1.) continue;
             double z=sqrt(1-u2), zhit=a.z+t*dz+.40*z*rad;
             if(zhit<zb[y][x]) continue;
             zb[y][x]=zhit;
             p/=rad;q/=rad;
             double diffuse=max(0.,.84*z-.34*p-.43*q);
             double gleam=max(0.,.95*z-.21*p-.24*q);
             gleam*=gleam; gleam*=gleam; gleam*=gleam; gleam*=gleam;
             double azimuth=(dy*p-dx*q)/sqrt(len2);
             double rib=.94+.075*sin(1.39*(objs[9]+sqrt(len2)*t)+4*azimuth);
             double brightness=(.60+.48*diffuse)*base*rib;
             int color=int(objs[7]),mat=int(objs[8]);
             double glint=gleam*(mat==1?98:(mat==2?52:38))*facing;
             unsigned char *dst=img+3*(y*W+x);
             for(int l=0;l<3;l++) dst[l]=clip(brightness*((color>>(16-l*8))&255)+glint);
          }
    }

    // Soft contact occlusion of nearby relief, with the cylinder slope removed.
    for(int y=8;y<H-8;y++) for(int x=8;x<W-8;x++) {
        unsigned char *dst=img+3*(y*W+x);
        if(dst[0]<45) continue;
        float t=((x-W*.5)*c-(y-H*.5)*s)/R;
        float slope=-t/sqrt(1.-t*t);
        float area=0;
        const int offsets[8][2]={{4,0},{2,4},{-4,2},{-2,-4},{6,5},{-5,6},{-7,-4},{4,-7}};
        for(auto &p:offsets) {
            float dh=zb[y+p[1]][x+p[0]]-zb[y][x]-slope*(p[0]*c-p[1]*s);
            area+=clamp(.35f*dh-.45f,0.f,1.f);
        }
        float f=1.-.071*area;
        for(int k=0;k<3;k++) dst[k]=clip(dst[k]*f);
    }
}
