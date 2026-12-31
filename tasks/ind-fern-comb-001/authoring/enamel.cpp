// Orthographic software renderer. Lengths in pitches, image source in 3D.
// Analytic cylinders, spheres, triangulated panels, deferred workshop lights.
#include <cmath>
#include <algorithm>
#include <vector>
#include <cstdint>
using namespace std;
struct V {
    float x,y,z;
    V operator+(V b) const {return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const {return {x-b.x,y-b.y,z-b.z};}
    V operator*(float a) const {return {x*a,y*a,z*a};}
    V operator*(V b) const {return {x*b.x,y*b.y,z*b.z};}
    float dot(V b) const {return x*b.x+y*b.y+z*b.z;}
    V unit() const {return *this*(1.f/sqrtf(max(dot(*this),1.e-15f)));}
    V cross(V b) const {return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
};
struct Hit {float z=-1.e8; V n; int m=-1;};
const V base[]={
    {15,23,30},  // gunmetal
    {27,79,89},  // enamel
    {203,126,48},// bronze
    {226,175,81},// brass
    {173,189,193},// steel
    {114,54,30}, // wood
    {22,36,57},  // indigo
    {97,38,28},  // red
    {84,115,129},// grey
    {15,38,35},  // black green
    {219,201,158},// ceramic
    {201,111,44},// bright stems
    {58,151,144},// green
    {50,36,30}   // dark wood
};
inline float sat(float v){return min(1.f,max(0.f,v));}
inline float sq(float a){return a*a;}
inline float fourth(float a){return sq(a*a);}
inline float noise(int x,int y){uint32_t k=x*1442695041u+y*32452843u;
    k=(k^(k>>15))*2246822507u; k^=k>>13;return (k&65535u)/65535.f;}
class Painter {
public:
    int w,h;
    V center,u,v,r;
    float scale;
    vector<Hit> buf;
    Painter(int W,int H,const float* camera):w(W),h(H),buf(w*h) {
        auto a=(const V*)camera;
        center=a[0];u=a[1];v=a[2];r=v.cross(u);scale=camera[9];
    }
    V point(V a) const {
        a=a-center;
        return {w*.5f+a.dot(u)*scale,h*.5f+a.dot(v)*scale,a.dot(r)*scale};
    }
    void put(int x,int y,float z,V n,int m){
        auto &a=buf[x+y*w];
        if(z>a.z){a={z,n,m};}
    }
    void draw(const float *d){
        int kind=(int)d[0],m=(int)d[1];
        float R=d[2]*scale;
        const V* pts=(const V*)(d+3);
        V A=point(pts[0]), B=kind==0?A:point(pts[1]), C=kind==2?point(pts[2]):A;
        int x0=max(0,(int)floorf(min({A.x,B.x,C.x})-R));
        int x1=min(w,(int)ceilf(max({A.x,B.x,C.x})+R));
        int y0=max(0,(int)floorf(min({A.y,B.y,C.y})-R));
        int y1=min(h,(int)ceilf(max({A.y,B.y,C.y})+R));
        if(kind==0){
            for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){
                float a=x+.5f-A.x,b=y+.5f-A.y,q=R*R-a*a-b*b;
                if(q>0){float z=sqrtf(q);put(x,y,A.z+z,{a/R,b/R,z/R},m);}
            }
        }else if(kind==2){
            V U=B-A,F=C-A,n=U.cross(F);
            float den=n.z;
            if(fabsf(den)<.0001f)return;
            n=n.unit(); if(n.z<0)n=n*(-1.f);
            for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){
                float dx=x+.5f-A.x, dy=y+.5f-A.y;
                float b=(dx*F.y-dy*F.x)/den;
                float c=(dy*U.x-dx*U.y)/den;
                if(b>=-1.e-5f&&c>=-1.e-5f&&b+c<=1.00001f)
                   put(x,y,A.z+b*U.z+c*F.z,n,m);
            }
        }else{
            V D=B-A;
            float len=sqrtf(D.dot(D)); D=D*(1.f/len);
            float ux=D.x*D.x+D.y*D.y;
            for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){
                float a=x+.5f-A.x,b=y+.5f-A.y,g=a*D.x+b*D.y;
                if(ux>1.e-7f){
                    float q=R*R*ux-sq(a*D.y-b*D.x);
                    if(q>0){
                        float z=(g*D.z+sqrtf(q))/ux;
                        float e=g+z*D.z;
                        if(e>=0&&e<=len)put(x,y,A.z+z,(V{a,b,z}-D*e).unit(),m);
                    }
                }
                if(fabsf(D.z)>.00001f){
                    float e=D.z>0?len:0;
                    float z=(e-g)/D.z;
                    if(sq(a-e*D.x)+sq(b-e*D.y)+sq(z-e*D.z)<=R*R)
                        put(x,y,A.z+z,D*(D.z>0?1.f:-1.f),m);
                }
            }
        }
    }
    V shade(int x,int y) const{
        const Hit a=buf[x+y*w];
        if(a.m<0)return {16,21,28};
        V n=a.n;
        float amb=0;
        static const float dirs[][2]={{-.41,-.3},{.3,.42},{-.53,.1},{.41,-.19},{.0,-.85},{.02,.86},{1.15,.4},{-1.21,-.17},{-1.,-.86},{-1.5,-1.5}};
        for(auto &p:dirs){
            int X=x+roundf(p[0]*scale),Y=y+roundf(p[1]*scale);
            if(X<0||Y<0||X>=w||Y>=h) continue;
            float z=(buf[Y*w+X].z-a.z)/scale;
            if(z>-2 && z<3)amb+=sat((n.x*p[0]+n.y*p[1]+n.z*z-.025f)*1.45f)*sat(1.4f-fabsf(z)*.42f);
        }
        float ao=max(.46f,1.f-.071f*amb);
        float key=sat(-.42f*n.x-.56f*n.y+.713f*n.z);
        float rim=sat(.52f*n.x-.48f*n.y+.13f*n.z);
        V albedo=base[a.m];
        float tex=noise(x,y)-.5f;
        if(a.m==5||a.m==13){
            V p=center+(u*(x+.5f-w*.5f)+v*(y+.5f-h*.5f)+r*a.z)*(1.f/scale);
            float swirl=p.y+1.31f*p.z+.041f*p.x+.07f*sinf(p.x*.7f+p.y*.59f);
            tex+=1.15f*sinf(swirl*6.f)+.8f*sinf(swirl*28.f)+.65f*sinf(swirl*53.f);
        }
        bool metallic=a.m==2||a.m==3||a.m==4||a.m==8||a.m==11;
        V out=albedo*((.5f+.66f*key+.31f*rim+tex*.062f)*ao);
        V ref=n*(2*n.z)-V{0,0,1};
        float gleam=fourth(sat(ref.dot({-.42f,-.56f,.713f})));
        float stripe=sat(1.f-4.5f*fabsf(ref.y+.54f))*sat(.9f-.85f*ref.x);
        float edge=fourth(sat(ref.dot({.81f,-.11f,.57f})));
        float spec=(gleam*gleam*79+stripe*109+edge*82+fourth(1.f-n.z)*69)*ao;
        if(!metallic)spec*=a.m==5||a.m==13?.11f:.33f;
        out=out+V{1,.96,.87}*spec;
        return out;
    }
};
extern "C" void paint(int w,int h,int count,const float* camera,const float* prim,unsigned char* out){
    Painter p(w,h,camera);
    for(int i=0;i<count;i++) p.draw(prim+i*12);
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        V rgb=p.shade(x,y);
        auto d=out+3*(y*w+x);
        d[0]=min(255.f,rgb.x+.5f);
        d[1]=min(255.f,rgb.y+.5f);
        d[2]=min(255.f,rgb.z+.5f);
    }
}
