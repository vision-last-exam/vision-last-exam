// CPU z-buffer for a profiled porcelain sector. Local y down, +z towards viewer.
#include <algorithm>
#include <array>
#include <cmath>
#include <memory>
#include <cstdint>
using namespace std;
namespace {
constexpr float R=24/(2*M_PI), T=.24, H=.064;
constexpr int Q=320;
using byte3=array<uint8_t,3>;
using byte4=array<uint8_t,4>;
struct V {
    float x,y,z;
    V operator+(V a) const {return {x+a.x,y+a.y,z+a.z};}
    V operator-(V a) const {return {x-a.x,y-a.y,z-a.z};}
    V operator*(float k) const {return {x*k,y*k,z*k};}
};
V cross(V a,V b){return {a.y*b.z-b.y*a.z,a.z*b.x-b.z*a.x,a.x*b.y-b.x*a.y};}
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V unit(V v){return v*(1.f/sqrtf(dot(v,v)+1e-18f));}
struct Vertex {V xyz; float u,v;};
template<int N, int M, int S> struct Raster {
    float c,s,cc,ss;
    float depth[M][N];
    float datum=0,offset=0,center=R-.5*T;
    byte3 (*image)[N];
    const byte4 (*art)[Q];
    const byte3 (*land)[Q];
    V rotate(V a) const {
        float z=c*a.z-s*a.x;
        return {c*a.x+s*a.z, cc*a.y-ss*z, ss*a.y+cc*z};
    }
    Vertex vertex(float u,float v,float rad) const {
        float a=(u-.5f+datum)/R;
        V p=rotate({sinf(a)*rad,v-.5f+offset,cosf(a)*rad-center});
        return {p*S+V{N*.5f-.5f,M*.5f-.5f,0},u*Q,v*Q};
    }
    void tri(Vertex a,Vertex b,Vertex c,int mat) {
        V A=b.xyz-a.xyz,B=c.xyz-a.xyz;
        V n=cross(A,B);
        if(n.z<.00001f) return;
        float ax=a.xyz.x,ay=a.xyz.y;
        int x0=max(0,(int)ceilf(min({ax,b.xyz.x,c.xyz.x})));
        int x1=min(N-1,(int)floorf(max({ax,b.xyz.x,c.xyz.x})));
        int y0=max(0,(int)ceilf(min({ay,b.xyz.y,c.xyz.y})));
        int y1=min(M-1,(int)floorf(max({ay,b.xyz.y,c.xyz.y})));
        if(x0>x1 || y0>y1) return;
        float den=1/n.z;
        n=unit(n);
        float diffuse=.58f+.42f*max(0.f,dot(n,V{-.485f,-.518f,.705f}))
                            +.17f*max(0.f,dot(n,V{.96f,.11f,.26f}));
        float glare=max(0.f,dot(n,V{-.496f,-.109f,.861f}));
        float hl=48.f*powf(glare,34.f)+36.f*powf(max(0.f,dot(n,V{.673f,-.23f,.703f})),53.f);
        const byte3 clay[]={{},{},{196,221,211},{59,93,104},{218,209,172},{183,133,62},{226,171,73},{103,31,24},{25,86,95},{242,221,158},{62,24,27}};
        for(int j=y0;j<=y1;++j){
            for(int i=x0;i<=x1;++i){
                float p=((i-ax)*B.y-(j-ay)*B.x)*den;
                float q=((j-ay)*A.x-(i-ax)*A.y)*den;
                if(p<-.0001f||q<-.0001f||p+q>1.0001f) continue;
                float z=a.xyz.z+p*A.z+q*B.z;
                if(z<=depth[j][i]) continue;
                depth[j][i]=z;
                int u=clamp(int(a.u+(b.u-a.u)*p+(c.u-a.u)*q),0,Q-1);
                int v=clamp(int(a.v+(b.v-a.v)*p+(c.v-a.v)*q),0,Q-1);
                auto col=mat==0?art[v][u].data():mat==1?land[v][u].data():clay[mat].data();
                for(int k=0;k<3;k++)
                    image[j][i][k]=uint8_t(min(255.f,diffuse*col[k]+hl));
            }
        }
    }
    void quad(Vertex a,Vertex b,Vertex c,Vertex d,int mat,bool rev=false){
        if(rev) swap(b,d);
        tri(a,b,c,mat);
        tri(c,d,a,mat);
    }
    void sector(const uint8_t *channels){
        // Raised polychrome work. Gentle relief, baked in at the edges.
        constexpr int F=64;
        Vertex line[F+1],prev[F+1];
        for(int j=0;j<=F;j++){
            for(int i=0;i<=F;i++){
                float u=float(i)/F,v=float(j)/F;
                float lift=(i&&i<F&&j&&j<F)?art[j*5][i*5][3]*.000046f:0;
                line[i]=vertex(u,v,R+lift);
                if(i&&j)quad(prev[i-1],prev[i],line[i],line[i-1],0);
            }
            copy(line,line+F+1,prev);
        }
        // Split the 3x3 detents into pockets, rails and lands.
        float edge[10];
        float rad[9][9];
        for(int i=0;i<10;i++)
            edge[i]=i/3/3.f+(i%3?1/6.f+(i%3==1?-H:H):0);
        for(int y=0;y<9;y++) for(int x=0;x<9;x++){
            bool cx=x%3==1,cy=y%3==1;
            auto p=channels[(y/3)*3+x/3];
            int dir=cx?(y%3==0?1:2):(x%3==0?4:8);
            rad[y][x]=R-T+((!cx&&!cy)?0:((cx&&cy)||(p&dir))?.088f:.024f);
        }
        for(int y=0;y<9;y++) for(int x=0;x<9;x++){
            float r=rad[y][x];
            float v=edge[y], w=edge[y+1];
            int mat=(r==R-T)?1:2;
            for(int h=0;h<4;h++){
                float du=(edge[x+1]-edge[x])*.25f;
                float a=edge[x]+h*du,b=a+du;
                quad(vertex(a,v,r),vertex(b,v,r),vertex(b,w,r),vertex(a,w,r),mat,true);
                for(int k=0;k<2;k++) {
                    bool border=k?y==8:y==0;
                    float l=border?R:rad[y+(k?1:-1)][x];
                    float V=k?w:v;
                    if(l>r)
                        quad(vertex(a,V,r),vertex(b,V,r),vertex(b,V,l),vertex(a,V,l),border?4:3,k);
                }
            }
            for(int k=0;k<2;k++){
                bool border=k?x==8:x==0;
                float l=border?R:rad[y][x+(k?1:-1)];
                float a=k?edge[x+1]:edge[x];
                if(l>r)
                    quad(vertex(a,v,r),vertex(a,w,r),vertex(a,w,l),vertex(a,v,l),border?4:3,!k);
            }
        }
    }
};
}
extern "C" void render(float yaw, float pitch, uint8_t *surface, uint8_t *pattern,
                       uint8_t *channels, uint8_t *dest) {
    Raster<320,320,256> r;
    r.s=sin(yaw);r.c=cos(yaw);r.ss=sin(pitch);r.cc=cos(pitch);
    r.image=reinterpret_cast<byte3 (*)[320]>(dest);
    r.art=reinterpret_cast<const byte4 (*)[Q]>(surface);
    r.land=reinterpret_cast<const byte3 (*)[Q]>(pattern);
    for(auto &row:r.depth) fill(row,row+320,-1000.f);
    r.sector(channels);
}

namespace {
using Bench=Raster<1920,1280,214>;
Vertex project(Bench &r,V p) {
    return {r.rotate(p)*214+V{959.5f,639.5f,0},0,0};
}
// A solid of revolution along axis h. u cross h = v.
void lathe(Bench &r,V o,V h,V u,V v,float a,float b,float ra,float rb,int mat,int k=96){
    Vertex prev1,prev2;
    for(int i=0;i<=k;i++){
        float t=i*2*M_PI/k;
        V radial=u*sinf(t)+v*cosf(t);
        Vertex t1=project(r,o+h*a+radial*ra);
        Vertex t2=project(r,o+h*b+radial*rb);
        if(i)r.quad(prev1,t1,t2,prev2,mat);
        prev1=t1;
        prev2=t2;
    }
}
}
extern "C" void bench(float yaw, float spin, float height, uint8_t *surfaces, uint8_t *pattern, uint8_t *channels,uint8_t *dest){
    auto buffer=std::unique_ptr<Bench>(new Bench);
    auto &r=*buffer;
    r.s=sin(yaw);r.c=cos(yaw);r.ss=sin(-.30);r.cc=cos(-.30);
    r.image=reinterpret_cast<byte3 (*)[1920]>(dest);
    r.land=reinterpret_cast<const byte3 (*)[Q]>(pattern);
    r.center=0;
    for(auto &row:r.depth) fill(row,row+1920,-2000.f);
    for(int i=0;i<34;i++){
        r.art=reinterpret_cast<const byte4 (*)[Q]>(surfaces+i*Q*Q*4);
        r.datum=12+i%17-8;
        r.offset=i/17-.5f;
        r.sector(channels+9*i);
    }
    V Y{0,1,0},X{1,0,0},Z{0,0,1},O{0,height,0};
    V bar{sinf(spin),0,cosf(spin)};
    V across{cosf(spin),0,-sinf(spin)};
    // Polished brass axle in a vermilion grip.
    float t0=-1.16f,rad=0;
    auto cap=[&](float t,float a,int c){
        lathe(r,O,Y,X,Z,t0,t,rad,a,c);
        t0=t;rad=a;
    };
    cap(-1.13,.13,9);
    cap(-1.08,.19,6);cap(-1.01,.18,6);cap(-.97,.11,7);
    cap(-.92,.11,7);cap(-.9,.17,6);
    cap(-.88,.12,9);cap(-.40,.12,7);cap(-.38,.16,6);
    cap(-.36,.16,6);cap(-.34,.12,6);cap(-.19,.12,8);
    cap(-.17,.22,6);cap(-.10,.25,6);cap(.10,.25,7);
    cap(.16,.21,6);cap(.16,.0,6);
    for(int k=0;k<8;k++){
        float a=spin+k*M_PI/4;
        V o=O+V{.121f*sinf(a),0,.121f*cosf(a)};
        lathe(r,o,Y,X,Z,-.88,-.4,.006,.006,9,10);
    }
    for(int sign:{-1,1}){
        float x0=.18f,z=.105f;
        auto stem=[&](float x,float a,int c){
            lathe(r,O,bar*sign,across*sign,Y*(-1),x0,x,z,a,c);
            x0=x;z=a;
        };
        stem(.31,.11,6);stem(.33,.12,9);
        stem(.37,.12,6);stem(.42,.082,6);
        stem(2.88,.072,8);stem(2.92,.085,6);stem(2.96,.085,9);
        stem(3.23,.077,7);stem(3.27,.084,6);stem(3.34,.084,9);
        stem(3.37,.048,6);stem(3.42,.0375,7);
        stem(R-T+.056f,.0375,6);stem(R-T+.056f,0,9);
    }
}
