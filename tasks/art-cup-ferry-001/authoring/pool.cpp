// Original miniature. All object coordinates are in berth pitches, Z up.
// Compile as C++17. Reads a line-oriented physical record from stdin.
#include <cmath>
#include <cstdio>
#include <algorithm>
#include <vector>
#include <cstdlib>
using namespace std;
constexpr float pi=3.14159265359f, tau=2*pi;
struct V {
    float x,y,z;
    V operator+(V b) const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(float s) const{return {x*s,y*s,z*s};}
    V operator*(V b) const{return {x*b.x,y*b.y,z*b.z};}
    float dot(V b) const{return x*b.x+y*b.y+z*b.z;}
    V cross(V b) const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    V unit() const{return *this*(1/sqrtf(dot(*this)+1e-12f));}
};
V X{1,0,0},Y{0,1,0},Z{0,0,1};
V col(int n){return {(float)(n>>16),(float)(n>>8&255),(float)(n&255)};}
V rad(float a){return {cosf(a),sinf(a),0};}
float clamp1(float a){return min(1.f,max(0.f,a));}
float sq(float x){return x*x;}
float noise(int x,int y){
    unsigned n=unsigned(x)*2785521u+unsigned(y)*2308669u;
    n=(n^(n>>13))*1274126177u;return float(n^(n>>16))/4294967295.f;
}
struct Tri {V a,b,c,color; int mat;};
vector<Tri> world,stage,vessel,fixed_part;
vector<Tri>* obj;
V brass=col(0xe1a64a),gold=col(0xffda7b),edge=col(0x9f5325),ink=col(0x201f2b),
lac=col(0xb52c17),red=col(0xe05227),tile=col(0x254f50),leaf=col(0x357866),
cream=col(0xe3c794),dark=col(0x481e20),blue=col(0x147f52);
void tri(V a,V b,V c,V color,int m=0){obj->push_back({a,b,c,color,m});}
void quad(V a,V b,V c,V d,V color,int m=0){tri(a,b,c,color,m);tri(a,c,d,color,m);}
void box(V p,V h,V c,int m=0){
    V x=X*h.x,y=Y*h.y,z=Z*h.z;
    for(float s:{-1.f,1.f}){
        V a=p+x*s,b=p+y*s,d=p+z*s;
        quad(a-y-z,a+y-z,a+y+z,a-y+z,c,m);
        quad(b-x-z,b+x-z,b+x+z,b-x+z,c,m);
        quad(d-x-y,d+x-y,d+x+y,d-x+y,c,m);
    }
}
void tube(V a,V b,float r,float t,V color,int n=12,int m=0,bool cap=false){
    V axis=(b-a).unit(), u=axis.cross(fabs(axis.z)>.9f?Y:Z).unit(),v=axis.cross(u);
    V k=u;
    for(int i=1;i<=n;i++){
        float angle=tau*i/n;
        V l=u*cosf(angle)+v*sinf(angle);
        quad(a+k*r,a+l*r,b+l*t,b+k*t,color,m);
        if(cap){tri(b,b+k*t,b+l*t,color,m);tri(a,a+l*r,a+k*r,color,m);}
        k=l;
    }
}
void pole(V a,V b,float r,V color,int n=8,int m=0){tube(a,b,r,r,color,n,m,true);}
void disc(V p,float z0,float z1,float r,float t,V color,int n=24,int m=0){
    tube(p+Z*z0,p+Z*z1,r,t,color,n,m,true);
}
void ring(V p,float r,float w,V color,int n=48,int m=0){
    V q=X;
    for(int i=1;i<=n;i++){
        V l=rad(i*tau/n);
        quad(p+q*(r-w),p+l*(r-w),p+l*r,p+q*r,color,m);
        q=l;
    }
}
void orb(V p,float r,float h,V color,int m=0,int n=12){
    for(int i=-3;i<3;i++){
        float a=i*pi/6,b=(i+1)*pi/6;
        tube(p+Z*(h*sinf(a)),p+Z*(h*sinf(b)),r*cosf(a),r*cosf(b),color,n,m);
    }
}
void lotus(){
    // Palest celadon lid, small gilded chrysanthemum bud, fluted ojival brass cup.
    V p{};
    disc(p,-.17,-.08,.16,.238,ink,32);
    disc(p,-.08,-.05,.24,.244,brass,32,1);
    disc(p,-.05,.02,.238,.19,lac,32,2);
    disc(p,.02,.035,.19,.184,gold,32,1);
    disc(p,.035,.148,.101,.162,col(0xa69b78),32,1);
    disc(p,.148,.166,.166,.169,dark,32);
    disc(p,.166,.185,.169,.173,gold,32,1);
    for(int i=0;i<12;i++){
        V e=rad(tau*i/12),f=Z.cross(e);
        V a=e*.112+Z*.015,b=e*.232+Z*.084;
        V c=e*.19+Z*.024-f*.045,d=c+f*.09,h=e*.19+Z*.045;
        tri(a,c,h,lac);tri(a,d,h,red);
        tri(b,c,h,red);tri(b,d,h,lac);
        pole(c,b,.006,brass,4,1);pole(d,b,.006,brass,4,1);
        pole(e*.112+Z*.05,e*.165+Z*.148,.008,brass,5);
    }
    disc(p,.185,.195,.174,.169,col(0xb6ba95),32);
    disc(p,.195,.225,.169,.144,col(0xf5ffff),32,4);
    disc(p,.225,.235,.144,.08,col(0xf7ffff),32,4);
    disc(p,.235,.24,.08,.045,col(0xf9ffff),32,4);
    for(int i=0;i<8;i++){
        V a=rad(i*tau/8),b=a.cross(Z);
        tri(a*.105+Z*.235,a*.129+b*.011+Z*.232,a*.143-b*.008+Z*.228,tile);
    }
    disc(p,.24,.253,.045,.032,brass,16,1);
    orb(Z*.269,.033,.032,gold,1);
}
void lamps(V p,float r){
    pole(p,p-Z*.14,.009,ink);
    p=p-Z*.245;
    orb(p,r,r*1.28,col(0xf7551d),5,12);
    for(int i=-3;i<=3;i++){
        float q=i*.26;
        ring(p+Z*(q*r*1.28),r*sqrtf(1-q*q)+.004,.006,edge,20);
    }
    for(float s:{1.f,-1.f})
        pole(p+Z*(r*1.1*s),p+Z*(r*1.35*s),r*.52,brass,10,1);
    pole(p-Z*(1.3*r),p-Z*(2.5*r),r*.117,lac,6);
}
// Tiled hip roofs on a curving timber gallery.
void roof(V p,float w,float d,float h){
    float ridge=max(.06f,w-d*.79f);
    for(int side=0;side<4;side++){
        float s=side%2?1:-1;
        auto tilepoint=[&](float u,float v){
            float ex=u*(w*(1-v)+ridge*v),ey=d*(1-v);
            float bend=powf(fabs(u),4)*sq(1-v);
            V pos=side<2 ? V{ex,s*ey,0}: V{s*((1-v)*w+v*ridge),ey*u,0};
            return p+pos+Z*(h*(.28f*v+.72f*v*v)+.27f*bend);
        };
        int count=side<2?int(w*19):int(d*19);
        for(int i=0;i<count;i++) {
            float u=2.f*i/count-1,l=2.f*(i+1)/count-1;
            V a=tilepoint(u,0),b=tilepoint(l,0);
            quad(a,b,b-Z*.083,a-Z*.083,dark);
            pole(a-Z*.061,b-Z*.061,.018,brass,6,1);
            pole(a,a-Z*.014,.039,edge,8);
            for(int j=0;j<8;j++) {
                float v=j/8.f,r=(j+1)/8.f;
                V A=tilepoint(u,v),B=tilepoint(l,v),C=tilepoint(l,r),D=tilepoint(u,r);
                quad(A,B,C,D,tile*(.83f+.32f*noise(i,j)),2);
                tube(A,D,.03,.029,tile*1.23f,7,2);
                pole(A,B,.009,ink,4);
            }
        }
        V c=tilepoint(1,0);
        for(int j=0;j<10;j++)pole(tilepoint(1,j*.1f)+Z*.034,tilepoint(1,j*.1f+.1f)+Z*.034,.048,brass,7,1);
        orb(c+Z*.065,.055,.067,gold,1,8);
        pole(c,c+Z*.18,.013,brass);
    }
    for(float s:{-1.f,1.f}){
        V a=p+Z*(h+.035);
        pole(a,a+X*(ridge*s),.069,tile*1.55,12,2);
        pole(a+Z*.066,a+X*(ridge*s)+Z*.066,.023,brass,8,1);
        V b=a+X*(ridge*s);
        for(int i=0;i<=5;i++){
            V c=b+V{.03f*s*(5-i),0,.0275f*i};
            orb(c,.031,.054,gold,1,6);
        }
    }
}
void heron(V p,int sign){
    // Cast bronze crane with brass beak, swept wings and a vermilion crown.
    V f={float(sign),0,0};
    for(float s:{-1.f,1.f}){
        V a=p+Y*(s*.06),b=a+Z*.25-f*.08;
        pole(a,b,.015,edge);pole(b,b+Z*.23+f*.11,.018,brass,8,1);
    }
    V body=p+Z*.48;
    orb(body,.168,.147,brass,1,16);
    tube(body,body-f*.33+Z*.07,.155,.018,brass,12,1);
    for(float s:{-1.f,1.f}){
        V root=body+Y*(s*.111);
        for(int i=0;i<12;i++){
            float t=i/11.f;
            V a=root+f*(.048-t*.12)+Z*(.097-t*.132);
            V b=a+Y*(s*(.14-.11*t))+Z*(.59f-.47f*t)-f*(.03+.38*t);
            V c=a+(b-a)*.65+Y*(s*.09);
            tube(a,c,.035,.032,brass,6,1);
            tube(c,b,.031,.006,i%2?gold:brass,6,1);
        }
    }
    V n=body+f*.126;
    for(int i=1;i<=16;i++){
        float t=i/16.f;
        V a=body+f*(.126+.063*sinf(t*tau)+.056*t)+Z*(.39*t);
        tube(n,a,.062-.026*t,.06-.026*t,brass,9,1);
        n=a;
    }
    orb(n,.068,.059,gold,1);
    orb(n+Z*.044,.042,.027,lac);
    orb(n-Y*.062,.013,.014,ink);
    tube(n+f*.05,n+f*.235-Z*.044,.028,.003,edge,8,1);
}
void gallery(int ax,int bx,int ay,float base){
    int by=ay+(ax<0?2:1);
    for(int y:{ay,by}){
        for(int i=ax;i<=bx;i++){
            V p{float(i),float(y),0};
            pole(p-Z*.16,p+Z*base,.041,lac,10,2);
            for(float j:{.05f,.37f,base-.17f,base-.03f})
                disc(p,j,j+.038,.048,.048,brass,10,1);
            box(p+Z*(base-.13),{.075,.074,.082},tile);
            for(float s:{-1.f,1.f}){
                pole(p+Z*(base-.24),p+Z*(base+.03)+X*(.255*s),.03,lac);
                pole(p+Z*(base-.24),p+Z*(base+.03)+Y*(.255*s),.03,lac);
            }
            if(i==bx)continue;
            for(int j=0;j<14;j++){
                auto arch=[&](int u){
                    float f=u/14.f;
                    return p+V{f,0,base-.29f+.225f*sqrtf(max(0.f,1-sq(2*f-1)))};
                };
                V a=arch(j),b=arch(j+1);
                quad(a,b,p+V{(j+1)/14.f,0,base},p+V{j/14.f,0,base},lac);
                pole(a,b,.019,brass,6,1);
            }
            lamps(p+X*.5+Z*base,.069);
        }
        for(float dz:{-.025f,.095f}){
            V p{(ax+bx)*.5f,float(y),base+dz};
            box(p,{.5f*(bx-ax)+.15f,.07,.043},lac);
            box(p-Z*.025,{.5f*(bx-ax)+.15f,.077,.008},brass,1);
        }
    }
    V p{(ax+bx)*.5f,(ay+by)*.5f,base+.13f};
    box(p-Z*.06,{(bx-ax)*.5f+.19f,(by-ay)*.5f+.19f,.055},dark);
    roof(p,(bx-ax)*.5+.38,(by-ay)*.5f+.41f,.51);
    if(ax<0){
        for(float d:{-1.f,1.f}){
            heron(p+V{d*.77f,0,.63},int(-d));
            lamps(p+V{d*2.23f,-1.31f,-.055},.115);
            lamps(p+V{d*.89f,-1.31f,-.055},.091);
            // Golden scrolls following the roof sweep.
            auto ornament=[&](float x,float y){
                float v=1-y/1.41f,scale=2.88f-v*.79f*1.41f;
                return p+V{x*d,-y,.047f+.51f*(.28f*v+.72f*v*v)+.27f*sq(sq(x/scale))*sq(1-v)};
            };
            for(int j=0;j<4;j++){
                for(int k=0;k<24;k++){
                    auto wave=[&](int n){
                        float t=n/24.f,ang=1.65f*pi*t;
                        return ornament(.46f+j*.55f+.29f*(1-.6f*t)*cosf(ang),
                                          .99f+.227f*(1-.54f*t)*sinf(ang));
                    };
                    pole(wave(k),wave(k+1),.019,brass,6,1);
                }
            }
            for(int j=0;j<3;j++){
                V center=ornament(.63f+j*.485f,.56f);
                for(int k=0;k<6;k++){
                    V a=rad(k*pi/3)*.089;
                    a.z=a.y*.54;
                    tube(center,center+a,.01,.038,brass,6,1);
                    tube(center+a,center+a*1.34,.038,.002,gold,6,1);
                }
                orb(center+Z*.018,.045,.05,red);
            }
        }
    } else {
        disc(p,.55,.64,.125,.10,brass);
        orb(p+Z*.73,.114,.17,brass,1);
        pole(p+Z*.89,p+Z*1.03,.02,gold);
        lamps(p+V{0,-.81,-.09},.124);
    }
}
void deck(bool show){
    box(Z*(-.4),{3.55,3.55,.22},dark,2);
    box(Z*(-.57),{3.58,3.58,.033},edge);
    box(Z*(-.545),{3.59,3.59,.008},brass,1);
    box(Z*(-.286),{3.57,3.57,.07},lac,2);
    box(Z*(-.355),{3.58,3.58,.008},gold,1);
    box(Z*(-.157),{3.16,3.16,.006},col(0x235a5c),3);
    for(int x=-2;x<=2;x++)for(int y=-2;y<=2;y++){
        V p{float(x),float(y),-.148};
        ring(p,.724,.033,ink,64);ring(p+Z*.001,.72,.006,brass,64,1);
        ring(p+Z*.001,.697,.005,edge,64,1);
        disc(p,0,.018,.077,.062,brass,12,1);
        disc(p,.018,.033,.045,.035,ink,12);
    }
    for(float s:{1.f,-1.f}) for(int d=0;d<2;d++){
        V u=d?Y:X,v=d?X:Y;
        V c=v*(s*3.35);
        box(c-Z*.16,u*3.56+v*.21+Z*.088,tile,2);
        box(c-Z*.069,u*3.56+v*.21+Z*.015,ink);
        for(float e:{-.195f,-.161f,.161f,.195f})box(c+v*e-Z*.052,u*3.56+v*.009+Z*.008,brass,1);
        for(int i=-8;i<=8;i++){
            V pos=c+u*(i*.363f)-Z*.048;
            for(int j=0;j<6;j++){
                V a=rad(j*tau/6),b=a.cross(Z);
                tri(pos+a*.013,pos+a*.125+b*.025,pos+a*.088-b*.028,j%2?brass:edge,1);
            }
            disc(pos,0,.009,.028,.022,red,8);
            V place=c+u*(i*.363f)+v*(s*.218)-Z*.444;
            for(int j=0;j<4;j++){
                float z=(j%2)?1:-1;
                V a=place+u*((j-2)*.075)+Z*(z*.046);
                V b=a+u*.075-Z*(z*.092);
                pole(a,b,.008,brass,4,1);
            }
        }
    }
    for(float x:{-3.35f,3.35f})for(float y:{-3.35f,3.35f}){
        V p{x,y,0};
        disc(p,-.09,-.035,.287,.285,edge);
        disc(p,-.035,-.012,.25,.22,gold,36,1);
        disc(p,-.012,-.006,.21,.204,ink,36);
        disc(p,-.006,0,.18,.18,blue,40,6);
        for(int i=0;i<8;i++){
            V a=rad(i*tau/8),b=a.cross(Z);
            V c=p+Z*.003;
            tri(c+a*.04,c+a*.138+b*.026,c+a*.086-b*.032,brass,1);
        }
        disc(p,.001,.015,.046,.043,brass,12,1);
        ring(p+Z*.001,.205,.01,brass,32,1);
        for(int i=0;i<12;i++) {
            V a=p+rad(i*tau/12)*.25;
            orb(a-Z*.024,.021,.023,gold,1,6);
        }
    }
    if(show){
        gallery(-3,2,-2,1.03);
        
    }
}
void plinth(){
    box(Z*(-2.36),{20,20,.05},col(0x543630),7);
    for(float j:{-1.f,1.f})for(float k:{-1.f,1.f}){
        V p{j*2.7f,k*2.7f,0};
        disc(p,-2.31,-2.14,.41,.35,ink);
        disc(p,-2.24,-2.2,.4,.4,brass,24,1);
    }
    box(Z*(-2.088),{3.34,3.34,.1},ink);
    box(Z*(-2.011),{3.353,3.353,.015},brass,1);
    box(Z*(-1.96),{3.25,3.25,.052},dark);
    for(float r:{.58f,.69f,1.44f,1.53f,2.92f}) ring(Z*(-1.9),r,.015,brass,80,1);
    disc({},-1.9,-1.48,.88,.55,ink,30);
    disc({},-1.52,-1.46,.56,.58,gold,30,1);
    disc({},-1.47,-.6,.47,.39,edge,30);
    orb(Z*(-.9),.41,.41,ink,2,16);
}
V up{},rightdir{},back{},eye,sight,across,down,light=V{-.58,-.32,1}.unit(),lu,lv;
V tilt(V a){return rightdir*a.x+back*a.y+up*a.z;}
void transform(const vector<Tri>& mesh,V c={}){
    for(auto &t:mesh)
       world.push_back({tilt(t.a+c),tilt(t.b+c),tilt(t.c+c),t.color,t.mat});
}
void compose(int mode,float a,float b,V* coords,int* payload){
    up=V{-a,-b,sqrtf(1-a*a-b*b)};
    rightdir=V{1-a*a/(1+up.z),-a*b/(1+up.z),a};
    back=V{rightdir.y,1-b*b/(1+up.z),b};
    world=fixed_part;
    obj=&world;
    for(float x:{-3.f,3.f}) for(float y:{-3.f,3.f}){
        V top=tilt({x,y,-.64}),foot{top.x,top.y,-1.895};
        disc(foot,0,.08,.24,.22,brass,18,1);
        pole(foot,top,.055,ink);
        V prev=foot+X*.153;
        for(int j=1;j<=90;j++){
            V next=foot+rad(tau*j/15)*.153+(top-foot)*(j/90.f);
            pole(prev,next,.028,brass,5,1);
            prev=next;
        }
        disc(top,-.044,0,.214,.226,edge);
    }
    static vector<Tri> dry,wet;
    if(!dry.size()){
        obj=&dry;deck(false);
        obj=&wet;deck(true);
    }
    transform(mode>=2?wet:dry);
    if(mode==1){
        for(int i=0;i<36;i++)if(payload[i]){
            stage.clear();obj=&stage;
            for(int j=0;j<3;j++){
                float z=j*.092;
                disc({},z-.14,z-.057,.231,.222,brass,32,1);
                disc({},z-.057,z-.049,.208,.222,edge,32);
            }
            ring(Z*.138,.16,.02,gold,32,1);
            disc({},.137,.157,.06,.068,gold,20,1);
            transform(stage,coords[i]);
        }
    }
    if(mode>=2)for(int j=0;j<36;j++)transform(vessel,coords[j]);
}
#ifndef SCALE
#define SCALE 2
#endif
constexpr int W0=1440,H0=1080,W=W0*SCALE,H=H0*SCALE,S=1280;
constexpr float F=1830*SCALE,D=18,shadowF=S*.082f;
float depths[W*H],shadow[S*S];V pixels[W*H];
unsigned char bytes[W0*H0*3];
void camera(float az){
    float el=39*pi/180;
    az*=pi/180;
    eye=V{sinf(az)*cosf(el),-cosf(az)*cosf(el),sinf(el)}*D;
    sight=eye.unit()*(-1);across=sight.cross(Z).unit();down=sight.cross(across);
    lu=light.cross(Y).unit();lv=light.cross(lu);
}
V project(V p){
    float z=1/(p.dot(sight)+D);
    return {W*.5f+p.dot(across)*F*z,H*.44f+p.dot(down)*F*z,z};
}
V sunlight(V p){return {S*.5f+p.dot(lu)*shadowF,S*.5f+p.dot(lv)*shadowF,p.dot(light)};}
float occlude(V p){
    V l=sunlight(p);
    int x=int(l.x),y=int(l.y);
    if(x<3||x>S-4||y<3||y>S-4)return 1;
    float* t=&shadow[y*S+x];float z=l.z+.025f;
    int c=(t[0]>z)+(t[S+1]>z)+(t[-S-1]>z)+(t[S-1]>z)+(t[1-S]>z);
    return 1-.079f*c;
}
V shade(const Tri& t){
    V mid=(t.a+t.b+t.c)*(1.f/3),n=(t.b-t.a).cross(t.c-t.a).unit(),view=(eye-mid).unit();
    if(n.dot(view)<0)n=n*(-1);
    float diffuse=clamp1(light.dot(n));
    float spec=clamp1(n.dot((view+light).unit()));
    float energy=.455f+.14f*n.z+.54f*diffuse;
    if(t.mat==4)return t.color*(.948f+.05f*n.z);
    if(t.mat==6)return t.color*(.86f+.16f*energy);
    if(t.mat==5)return t.color*(.85f+.25f*n.z);
    if(t.mat==1)return t.color*(energy*.92f+.13f)+V{72,47,14}*powf(spec,17);
    if(t.mat==2)return t.color*energy+V{66,48,30}*powf(spec,22);
    return t.color*energy;
}
template<bool sh>
void draw(const Tri& t){
    auto proj=[](V p){return sh?sunlight(p):project(p);};
    V a=proj(t.a),b=proj(t.b),c=proj(t.c);
    int w=sh?S:W,h=sh?S:H;
    int x0=max(0,int(min({a.x,b.x,c.x}))),x1=min(w-1,int(max({a.x,b.x,c.x})));
    int y0=max(0,int(min({a.y,b.y,c.y}))),y1=min(h-1,int(max({a.y,b.y,c.y})));
    if(x1<x0||y1<y0)return;
    float A=b.x-a.x,B=c.x-a.x,C=b.y-a.y,D1=c.y-a.y;
    float det=A*D1-B*C;
    if(fabs(det)<1e-6f)return;
    float ux=D1/det,uy=-B/det,vx=-C/det,vy=A/det;
    V lit=sh?V{}:shade(t);
    bool shadowed=t.mat!=6&&t.mat!=5&&t.mat!=4;
    for(int y=y0;y<=y1;y++){
        float u0=uy*(y+.5f-a.y),v0=vy*(y+.5f-a.y);
        for(int x=x0;x<=x1;x++){
            float u=u0+ux*(x+.5f-a.x),v=v0+vx*(x+.5f-a.x);
            if(u<0||v<0||u+v>1)continue;
            float z=a.z+(b.z-a.z)*u+(c.z-a.z)*v;
            int i=y*w+x;
            if constexpr(sh){
                shadow[i]=max(z,shadow[i]);
            } else if(z>depths[i]){
                depths[i]=z;
                if(!shadowed){pixels[i]=lit;continue;}
                V p=(t.a*((1-u-v)*a.z)+t.b*(u*b.z)+t.c*(v*c.z))*(1.f/z);
                float lightcoef=occlude(p);
                V l=lit;
                if(t.mat==3){
                    float xx=p.dot(rightdir),yy=p.dot(back);
                    float r=sinf(xx*5+yy*7)+sinf(xx*12-yy*15);
                    float ripple=sinf(39*yy+2*r+sinf(xx*4));
                    float glare=clamp1(.26f+.17f*r+.37f*ripple);
                    l=col(0x226365)+V{15,38,28}*glare+V{146,138,85}*sq(sq(sq(glare)));
                }
                if(t.mat==7){
                    float s=1+.23f*sinf(p.x*1.22f+p.y*.2f)+.075f*sinf(p.x*157)+.06f*sinf(p.y*167);
                    float ring=fabsf(sinf(p.x*5.4f)+cosf(p.y*5.4f));
                    l=col(0x553735)*(s*(1-.014f*min(36.f,p.dot(p))))+(ring<.075?V{10,7,4}:V{});
                }
                pixels[i]=l*lightcoef;
            }
        }
    }
}
void render(){
    fill_n(shadow,S*S,-100.f);fill_n(depths,W*H,-1.f);fill_n(pixels,W*H,V{});
    for(auto&t:world)if(t.mat!=7)draw<true>(t);
    for(auto&t:world)draw<false>(t);
    for(int y=0;y<H0;y++)for(int x=0;x<W0;x++){
        V s{};
        for(int j=0;j<SCALE;j++)for(int i=0;i<SCALE;i++)s=s+pixels[(SCALE*y+j)*W+SCALE*x+i];
        float paper=noise(x,y)*5-2.5;
        s=s*(1.f/(SCALE*SCALE))+V{paper,paper,paper};
        auto channel=[](float c){return (unsigned char)max(0.f,min(255.f,c));};
        int k=(y*W0+x)*3;
        bytes[k]=channel(s.x);bytes[k+1]=channel(s.y);bytes[k+2]=channel(s.z);
    }
    fwrite(bytes,1,sizeof(bytes),stdout);
}
int main(int argc,char** argv){
    obj=&fixed_part;plinth();obj=&vessel;lotus();
    camera(argc>1?atof(argv[1]):17);
    int mode,n;
    float old[74]{}; int last=-1;
    float a,b;V coords[36]{};
    while(scanf("%d%f%f%d",&mode,&a,&b,&n)==4){
        int payload[36]={};
        for(int i=0;i<n;i++){int k;scanf("%d",&k);payload[k]=1;}
        for(auto &p:coords)scanf("%f%f",&p.x,&p.y);
        bool same=mode==last&&old[72]==a&&old[73]==b;
        last=mode;old[72]=a;old[73]=b;
        for(int j=0;j<36;j++){
            same=same&&coords[j].x==old[2*j]&&coords[j].y==old[2*j+1];
            old[2*j]=coords[j].x;old[2*j+1]=coords[j].y;
        }
        if(same)fwrite(bytes,1,sizeof(bytes),stdout);
        else {compose(mode,a,b,coords,payload);render();}
    }
}
