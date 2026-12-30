// Orthographic ray tracer for the openwork master and two inner ornaments.
// Site frames are icosahedrally repeated, with no individually marked sockets.
#include <algorithm>
#include <cmath>
using namespace std;
struct V{
    double x,y,z;
    V operator+(V a) const {return {x+a.x,y+a.y,z+a.z};}
    V operator-(V a) const {return {x-a.x,y-a.y,z-a.z};}
    V operator*(double d) const {return {x*d,y*d,z*d};}
    double dot(V a) const {return x*a.x+y*a.y+z*a.z;}
    V unit() const {return *this*(1./sqrt(dot(*this)));}
};
static V ray[60],e[60],f[60];
static const V key=V{-.48,.65,.63}.unit(),sky=V{.54,.28,.78}.unit();
static double sat(double x){return max(0.,min(1.,x));}
static const V brass={231,159,61},cut={89,39,18},tint={116,220,239},
    patina={19,78,83},gold={255,221,146},ink={6,15,26},pearl={236,226,170},
    ruby={172,35,18},jade={22,178,166};
V lit(V c,V n,V p,double shine=.46){
    const double a=n.dot(key),b=n.dot(sky);
    const double l=.18+.75*sat(a)+.25*sat(b)+.18*sat(.5-p.y);
    V r=n*(2*n.z)-V{0,0,1};
    double m=pow(sat(r.dot(key)),9),h=pow(sat(r.dot(key)),62);
    double w=pow(sat(r.dot(sky)),25);
    double edge=pow(1-sat(p.z),3);
    return c*l+(gold*(.5*m+1.7*h)+tint*(.7*w+.32*edge))*shine;
}
struct Tile{double x,y,r,a; V u,v;double seam;};
Tile local(V p,V* frame){
    V d{frame[0].dot(p),frame[1].dot(p),frame[2].dot(p)};
    int j=0;
    double best=-1,other=-1;
    for(int k=0;k<60;k++){
        double z=d.dot(ray[k]);
        if(z>best){other=best;best=z;j=k;} else if(z>other)other=z;
    }
    double x=d.dot(e[j])*4.4,y=d.dot(f[j])*4.4;
    V u=frame[0]*e[j].x+frame[1]*e[j].y+frame[2]*e[j].z;
    V v=frame[0]*f[j].x+frame[1]*f[j].y+frame[2]*f[j].z;
    return {x,y,sqrt(x*x+y*y),atan2(y,x),u,v,best-other};
}
V surface(V p,Tile t){
    double a=t.a,r=t.r;
    V dir=t.u*cos(a)+t.v*sin(a);
    V ort=t.v*cos(a)-t.u*sin(a);
    auto tube=[&](double d,V c,double slope=0.)->V{
        V n=(dir-ort*slope).unit();
        n=n-p*n.dot(p);
        return lit(c,(p*sqrt(max(.01,1-d*d))+n*d).unit(),p,1.0);
    };
    // Central glass cabochon with a gold rolled bezel.
    if(r<.145){
        double h=r/.145;
        return lit(ruby*(.68+sat(.7-t.y*6)),(p*sqrt(1-h*h)+dir*h).unit(),p,1.1);
    }
    if(r<.192)return tube((r-.17)/.024,brass);
    if(r<.231)return lit(cut,p,p);
    // Narrow chased rails surrounding swept petals.
    double arg=6*a-5*r;
    double d=r-.419-.164*cos(arg),slope=-.984*sin(arg)/r;
    double dist=d/sqrt(1+slope*slope);
    if(abs(dist)<.033)return tube(dist/.034,brass,slope);
    if(d<0){
        double z=.42+.55*sat((-d)*8)+.16*cos(6*a+12*r);
        return lit(jade*z,(p+dir*(.23*cos(22*r))+ort*(.31*sin(arg))).unit(),p,.55);
    }
    double rail=(r-.765)-.085*sin(6*a-2.8);
    if(abs(rail)<.04)return tube(rail/.04,brass,.65*cos(6*a-2.8));
    double fl=(r-.904)-.043*sin(12*a+1.2);
    if(abs(fl)<.022)return tube(fl/.023,gold,.45*cos(12*a+1.2));
    const double bridge=sin(3*a-.8+1.36*r);
    if(abs(bridge)<.17 && r<.93){
        return lit(brass,(p+ort*(bridge*5)).unit(),p,.8);
    }
    if(rail<0)return {-1,0,0};
    if(r<.965){
        double v=.54+.31*cos(24*a-5*r)+.18*cos(r*86);
        return lit(patina*(1.16+v),(p+dir*(.29*cos(32*r))).unit(),p);
    }
    if(r<1.02)return tube((r-.992)/.03,brass);
    // Pierced spandrels between bosses.
    if(t.seam<.009) return lit(brass*(.72+.25*cos(152*t.seam)),p,p,.82);
    if(r>1.065)return {-1,0,0};
    return lit(brass*(.48+.28*cos(12*a+1.55)+.12*cos(r*48)),p,p,.42);
}
V inner(V p,Tile t){
    double r=t.r,a=t.a;
    double d=r-.55-.26*sin(a*5+3*r);
    if(abs(d)<.08)return lit(brass,(p+t.u*(d*7)).unit(),p,.76);
    if(r<.24)return lit(pearl,p,p,.35);
    if(d>0 && r<.92)return {-1,0,0};
    V c=d>0 ? cut:patina;
    return lit(c*(.93+.25*cos(15*a)),p,p);
}
extern "C" void prepare(V *r,V *a,V *b){
    for(int i=0;i<60;i++){ray[i]=r[i];e[i]=a[i];f[i]=b[i];}
}
extern "C" void carve(unsigned char* pix,V* pose,V* nested,int n,double radius){
    for(int j=0;j<n;j++)for(int i=0;i<n;i++){
        double x=(i+.5-n*.5)/radius,y=(n*.5-j-.5)/radius;
        double k=x*x+y*y;
        if(k>=1)continue;
        V p{x,y,sqrt(1-k)};
        V c=surface(p,local(p,pose));
        if(c.x<0){
            if(k<.85*.85){
                V q=V{x,y,sqrt(.85*.85-k)}*(1/.85);
                c=inner(q,local(q,nested))*.64;
                if(c.x<0)c=ink+V{156,53,10}*(.6+.36*cos(q.z*54+q.x*15));
            }else c=ink*1.23;
        }
        double ao=.77+.23*sqrt(p.z);
        c=c*ao;
        unsigned char* out=pix+3*(j*n+i);
        out[0]=min(255.,c.x);
        out[1]=min(255.,c.y);
        out[2]=min(255.,c.z);
    }
}
