// C++17. Orthographic z camera, positive z toward lens; coordinates in mm.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>
#include <utility>
#include <cstdint>
using namespace std;
struct V {
    double x,y,z;
    V operator+(V a) const{return {x+a.x,y+a.y,z+a.z};}
    V operator-(V a) const{return {x-a.x,y-a.y,z-a.z};}
    V operator*(double k) const{return {x*k,y*k,z*k};}
    double dot(V a) const{return x*a.x+y*a.y+z*a.z;}
    double sq() const{return dot(*this);}
    V unit() const{return *this*(1/sqrt(max(1e-16,sq())));}
};
V col(int c){return {double(c>>16),double((c>>8)&255),double(c&255)};}
struct Cam {
    int w,h;
    double scale,dx,dy,az;
    vector<float> z;
    vector<unsigned char> pix;
    V L={-.47,-.54,.699};
    V R={.83,.15,.537};
    V P(V p){
        return {(p.x+az*p.z)*scale+dx,p.y*scale+dy,(p.z-az*p.x)*scale};
    }
    void init(int W,int H,double a,double b,double c,double d){
        w=W;h=H;scale=a;dx=b;dy=c;az=d;
        z.assign(w*h,-1e7);pix.resize(w*h*3);
        for(int i=0;i<h;i++)for(int j=0;j<w;j++){
            double t=.3+.7*sin(M_PI*(i+.5)/h)*sin(M_PI*(j+.5)/w);
            int p=(i*w+j)*3;
            pix[p]=6+6*t;pix[p+1]=12+14*t;pix[p+2]=19+18*t;
        }
    }
    void paint(int i,double depth,V n,V color,double gloss){
        if(depth<=z[i])return;
        double d=.60+.38*max(0.,n.dot(L))+.19*max(0.,n.dot(R));
        V J={0,0,1};
        double s=gloss*(.74*pow(max(0.,n.dot((L+J).unit())),22)+
                        .53*pow(max(0.,n.dot((R+J).unit())),42));
        V value=color*d+V{180,168,138}*s;
        z[i]=depth;int p=i*3;
        pix[p]=min(255.,value.x);pix[p+1]=min(255.,value.y);pix[p+2]=min(255.,value.z);
    }
    // Exact ray-intersection against a capsule (circular in camera space).
    void rod(V a,V b,double rad,int c,double gloss){
        a=P(a);b=P(b);
        V dir=b-a,C=col(c);double len=dir.sq(), r=rad*scale, r2=r*r;
        double inv=1/max(1e-16,len),ct=1-dir.z*dir.z*inv;
        int left=max(0,int(min(a.x,b.x)-r-1)),right=min(w-1,int(max(a.x,b.x)+r+1));
        for(int j=max(0,int(min(a.y,b.y)-r-1));j<=min(h-1,int(max(a.y,b.y)+r+1));j++)
        for(int i=left;i<=right;i++){
            V x={i+.5-a.x,j+.5-a.y,0};int idx=j*w+i;
            double tmp=x.dot(dir)*inv,root=(r2-x.sq())*ct+tmp*tmp*len;
            if(root>=0&&ct>1e-12){
                double t=(tmp*dir.z+sqrt(root))/ct,u=tmp+dir.z*t*inv;
                if(u>=0&&u<=1){
                    paint(idx,a.z+t,(x+V{0,0,t}-dir*u)*(1/r),C,gloss);
                    continue;
                }
            }
            for(auto p:{a,b}){
                V n={i+.5-p.x,j+.5-p.y,0};double q=r2-n.sq();
                if(q>=0){n.z=sqrt(q);paint(idx,p.z+n.z,n*(1/r),C,gloss);}
            }
        }
    }
    void tri(V a,V b,V c,int color,double gloss){
        V v=P(a),u=P(b)-v,t=P(c)-v;
        double det=u.x*t.y-t.x*u.y;if(abs(det)<1e-8)return;
        V n=V{u.y*t.z-t.y*u.z,t.x*u.z-u.x*t.z,det}.unit();
        if(det<0)n=n*(-1);
        int l=max(0,int(v.x+min({0.,u.x,t.x}))),r=min(w-1,int(v.x+max({0.,u.x,t.x})));
        for(int j=max(0,int(v.y+min({0.,u.y,t.y})));j<=min(h-1,int(v.y+max({0.,u.y,t.y})));j++)
        for(int i=l;i<=r;i++){
            double x=i+.5-v.x,y=j+.5-v.y;
            double f=(x*t.y-y*t.x)/det,g=(y*u.x-x*u.y)/det;
            if(min(f,g)>=-1e-6&&f+g<=1.000001)paint(j*w+i,v.z+f*u.z+g*t.z,n,col(color),gloss);
        }
    }
} cam;

extern "C" void begin_frame(int w,int h,double s,double x,double y,double a){cam.init(w,h,s,x,y,a);}
extern "C" void draw(int n,const double *data){
    for(int i=0;i<n;i++,data+=12){
        V a={data[0],data[1],data[2]},b={data[3],data[4],data[5]};
        if(data[9]>0)cam.rod(a,b,data[9],int(data[10]),data[11]);
        else cam.tri(a,b,{data[6],data[7],data[8]},int(data[10]),data[11]);
    }
}
extern "C" void finish_frame(unsigned char *dst){copy(cam.pix.begin(),cam.pix.end(),dst);}

// Assign depth to each sleeve. Test every nearby pair of unit steps, conservatively.
extern "C" int clearances(int n,int rows,int tries,const double *x,const double *B,const double *attempt,double *out){
    for(int j=0;j<n;j++){
        vector<int> nearby;
        for(int i=0;i<j;i++){
            for(int y=0;y<rows;y+=2){
                if(abs(x[i*rows+y]-x[j*rows+y])<40){nearby.push_back(i);break;}
            }
        }
        bool ok=false;
        for(int l=0;l<tries;l++){
            double z=attempt[j*tries+l];bool hit=false;
            for(int i:nearby){
                for(int y=0;y<rows;y++){
                    if(abs(x[i*rows+y]-x[j*rows+y])>35 || abs(B[y]*(z-out[i]))>18)continue;
                    for(int k=max(0,y-7);k<=min(rows-1,y+7);k++){
                        double u=x[i*rows+k]-x[j*rows+y],v=B[k]*out[i]-B[y]*z;
                        if(u*u+v*v+(y-k)*(y-k)<49){hit=true;break;}
                    }
                    if(hit)break;
                }
                if(hit)break;
            }
            if(!hit){out[j]=z;ok=true;break;}
        }
        if(!ok)return j;
    }
    return -1;
}
