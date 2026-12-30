// A small deterministic pinhole stage. Units mm. Indexed carriers turn about -Z.
#include <vector>
#include <cmath>
#include <cstring>
#include <algorithm>
using namespace std;
constexpr double PI=3.141592653589793, R=475, pitch=PI/12;
struct P {
    double x=0,y=0,z=0;
    P operator+(P o)const{return {x+o.x,y+o.y,z+o.z};}
    P operator-(P o)const{return {x-o.x,y-o.y,z-o.z};}
    P operator*(double a)const{return {x*a,y*a,z*a};}
    P cross(P o)const{return {y*o.z-z*o.y,z*o.x-x*o.z,x*o.y-y*o.x};}
    double dot(P o)const{return x*o.x+y*o.y+z*o.z;}
    P unit()const{return *this*(1/sqrt(1e-24+dot(*this)));}
    P rot(double c,double s)const{return {x*c+y*s,y*c-x*s,z};}
};
struct F {
    float x,y,z,u,v,r,g,b;
};
struct V {
    P x,n;
    float u,v;
};
struct Surface {
    vector<V> v;
    int m,n,c,tex;
};
using Solid=vector<Surface>;
struct Rng {
    unsigned state;
    double ur(){state=1664525u*state+1013904223u;return state/4294967296.;}
    double U(double a,double b){return a+(b-a)*ur();}
} rng;
const int gold=0xe6a047, dark=0x112935, teal=0x187278, rust=0x9e3525, amber=0xe0b365,
          light=0xffe7b5, charcoal=0x242321, copper=0xbb6534, steel=0x55676d, sea=0x244e59;
Solid ships[5][24],fixedParts,water[3],ecc,*model;
unsigned char *silk,*back;
int W,H;
vector<float> zbuf;
unsigned char *frame;
double eyeX,eyeY,cs,sn,dolly;
int clamp255(int a){return max(0,min(a,255));}
void tri(F a,F b,F c,int tx){
    float det=(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
    if(abs(det)<.00001) return;
    int x1=max((int)ceil(min({a.x,b.x,c.x})),0), x2=min(W-1,(int)max({a.x,b.x,c.x}));
    int y1=max((int)ceil(min({a.y,b.y,c.y})),0), y2=min(H-1,(int)max({a.y,b.y,c.y}));
    if(x1>x2 || y1>y2) return;
    float dx=(c.y-a.y)/det,dy=(a.x-c.x)/det,ex=(a.y-b.y)/det,ey=(b.x-a.x)/det;
    for(int y=y1;y<=y2;y++){
        float fi=dx*(x1-a.x)+dy*(y-a.y),fj=ex*(x1-a.x)+ey*(y-a.y);
        int k=y*W+x1;
        for(int x=x1;x<=x2;x++,k++,fi+=dx,fj+=ex){
            float fk=1-fi-fj;
            if(min(fi,min(fj,fk))<-.00003) continue;
            float z=a.z*fk+b.z*fi+c.z*fj;
            if(z<zbuf[k])continue;
            zbuf[k]=z;
            float r=a.r*fk+b.r*fi+c.r*fj,g=a.g*fk+b.g*fi+c.g*fj,h=a.b*fk+b.b*fi+c.b*fj;
            if(tx>=0){
                int u=min(287,max(0,int((a.u*fk+b.u*fi+c.u*fj)*288/z)));
                int v=min(319,max(0,int((a.v*fk+b.v*fi+c.v*fj)*320/z)));
                auto img=silk+3*(tx*288*320+v*288+u);
                r*=img[0]/255.f;g*=img[1]/255.f;h*=img[2]/255.f;
            }
            frame[3*k]=clamp255(r);
            frame[3*k+1]=clamp255(g);
            frame[3*k+2]=clamp255(h);
        }
    }
}
void draw(const Solid& obj,double ang=0,P pos={}) {
    static vector<F> vv;
    double c=cos(ang),s=sin(ang);
    const P illum=P{-.39,.73,.56}.unit();
    for(auto &m:obj){
        vv.resize(m.v.size());
        auto C=m.c;
        float red=(C>>16)&255,gr=(C>>8)&255,bl=C&255;
        int j=0;
        for(auto& v:m.v){
            auto p=v.x.rot(c,s)+pos;
            auto n=v.n.rot(c,s);
            double x=p.x,y=p.y-32,z=p.z;
            double depth=dolly-(x*sn+z*cs);
            double inv=dolly/depth;
            F& t=vv[j++];
            t.x=W*.5+(x*cs-z*sn)*inv*W/178.;
            t.y=H*.5-y*inv*W/178.;
            t.z=inv;t.u=v.u*inv;t.v=v.v*inv;
            P view={(eyeX-x),-y,eyeY-z};
            if(n.dot(view)<0)n=n*(-1);
            double L=max(0.,n.dot(illum));
            double V=max(0.,n.dot(P{-.21+sn*.5,.41,.90}.unit()));
            double h=V*V;h*=h;h*=h;h*=h;h*=h;
            double shine=h*(m.tex>=0?11:(C==gold || C==copper || C==amber?145:33));
            double vgn=1-.08*pow(x/90,2)-.06*pow(y/54,2);
            double intensity=vgn*(m.tex>=0?.70+.45*L:.53+.63*L);
            t.r=red*intensity+shine;t.g=gr*intensity+shine*.89;t.b=bl*intensity+shine*.65+5;
        }
        for(int i=0;i<m.m;i++)for(int j=0;j<m.n;j++){
            int k=i*(m.n+1)+j,l=k+m.n+1;
            tri(vv[k],vv[l],vv[k+1],m.tex);
            tri(vv[k+1],vv[l],vv[l+1],m.tex);
        }
    }
}
template<class Fn> void grid(int m,int n,int color,Fn f,int tex=-1){
    model->push_back({{},m,n,color,tex});
    auto& s=model->back();
    s.v.reserve((m+1)*(n+1));
    for(int i=0;i<=m;i++)for(int j=0;j<=n;j++){
        double u=1.*i/m,v=1.*j/n;
        P p=f(u,v);
        P a=f(u+.0001,v)-f(u-.0001,v);
        P b=f(u,v+.0001)-f(u,v-.0001);
        s.v.push_back({p,a.cross(b).unit(),(float)u,(float)v});
    }
}
void rod(P a,P b,double r,int color,double r2=-1,int steps=7){
    if(r2<0)r2=r;
    auto axis=(b-a).unit();
    auto px=axis.cross(abs(axis.z)<.9?P{0,0,1}:P{0,1,0}).unit();
    auto py=axis.cross(px);
    grid(1,steps,color,[=](double u,double v){
        return a+(b-a)*u+(px*cos(v*2*PI)+py*sin(v*2*PI))*(r+(r2-r)*u);
    });
}
void bead(P center,double x,double y,double z,int color,int n=11){
    grid(n,n/2,color,[=](double u,double v){
        double a=2*PI*u,b=PI*(v-.5);
        return center+P{x*cos(a)*cos(b),y*sin(b),z*sin(a)*cos(b)};
    });
}
P bez(P a,P b,P c,P d,double t){
    double s=1-t;
    return a*(s*s*s)+b*(3*s*s*t)+c*(3*s*t*t)+d*(t*t*t);
}
void bend(P a,P b,P c,P d,double r,int col,double r2=-1,int seg=12){
    if(r2<0) r2=r;
    grid(seg,8,col,[=](double u,double v){
        auto p=bez(a,b,c,d,u);
        auto tangent=(bez(a,b,c,d,u+.001)-p).unit();
        auto px=P{0,0,1}.cross(tangent).unit();
        auto py=tangent.cross(px);
        return p+(px*cos(2*PI*v)+py*sin(2*PI*v))*(r+(r2-r)*u);
    });
}
void rivet(P p,double size){
    bead(p,size,size,size*.6,gold,8);
    rod(p+P{-.45*size,0,.61*size},p+P{.45*size,0,.61*size},size*.1,charcoal);
}
void housing(){
    // Carved side columns, column capitals and brass proscenium.
    model=&fixedParts;
    for(int side:{-1,1}){
        double x=84.*side;
        rod({x,-35,13},{x,101,13},6,dark,-1,16);
        for(int k=-2;k<=2;k++){
            double dx=k*2.3;
            rod({x+dx,-35,13+sqrt(36-dx*dx)},{x+dx,100,13+sqrt(36-dx*dx)},.52,copper);
        }
        for(int h:{-7,4,74,85}){
            rod({x,double(h)-2,13},{x,double(h)+2,13},8,rust,-1,18);
            for(int dy:{-2,2})rod({x,double(h+dy),13},{x,double(h+dy)+.8,13},8.4,gold,-1,18);
        }
        for(int h:{-5,80}){
            double s=h<0?-1.:1.;
            bend({x,h-14*s,15},{x-4*side,h+5*s,15},{x-11*side,h+9*s,15},{x-31*side,h+11*s,15},1.3,gold,.5);
            bend({x,h-8*s,16},{x-15*side,h-15*s,16},{x-24*side,h+8*s,16},{x-12*side,h+6*s,16},.65,copper,1.5);
            bead({x-12*side,h+6*s,16},2,2,2,gold);
        }
        for(int j=0;j<6;j++)rivet({x,9.+12*j,19.3},1.5);
    }
    for(double y:{-27.1,92.}){
        rod({-100,y,13},{100,y,13},2.5,dark);
        rod({-100,y,15.4},{100,y,15.4},.55,gold);
    }
    for(int s:{-1,1}) {
        bend({0,87,17},{s*4.,87,17},{s*7.,91,17},{s*19.,91,17},.9,copper,.3);
        bend({0,87,17},{s*1.,90,17},{s*4.,90,17},{s*12.,91,17},.5,gold,.27);
    }
    bead({0,88,18},1.9,2.3,1.4,gold);
    bead({0,88,19},1.4,1.7,1.0,rust);
    grid(2,1,dark,[](double u,double v){return P{220*u-110,-7.-27*v,-60};});
    rod({-100,-10.7,12},{100,-10.7,12},1.,copper);
    rod({-100,-10.9,13},{100,-10.9,13},.39,gold);
    // Die cut sea strips on independent eccentric drives.
    for(int k=0;k<3;k++){
        model=&water[k];
        double z=6+k*2.2;
        auto Y=[=](double x){
            return -1-3.18*k+1.5*sin(.232*x+2*k)+.9*sin(.39*x)-.36*sin(1.4*x);
        };
        grid(500,1,k==0?teal:(k==1?sea:dark),[=](double u,double v){
            double x=220*u-110;
            return P{x,Y(x)*(1-v)+v*(-11.2),z};
        });
        for(int j=0;j<3-k;j++){
            grid(500,1,j==0?amber:0x568b87,[=](double u,double v){
                double x=220*u-110;
                return P{x,Y(x)-1.6*j-.27*v,z+.15};
            });
        }
        if(k<2)for(int x=-109;x<109;x+=7){
            bend({x-2.,Y(x)-3,z+.25},{x-1.,Y(x)+1,z+.25},{x+1.,Y(x)+1,z+.25},
                 {x+3.,Y(x)-1,z+.25},.17,k?0x467c78:0x91b5a8,.04,7);
        }
    }
}
double foot(int i){
    // Stepped inner rims, tucked behind the wave strips. Depth of the wheel
    // changes the apparent drop of each rim beneath the water.
    static const double height[]={-13.,-16.5,-23.7,-27.4,-20.2};
    return height[i];
}
void races(int i) {
    auto at=[=](double u,double v){
        double theta=pitch*(u-.5);
        double radius=R+foot(i)+v;
        return P{radius*sin(theta),radius*cos(theta)-R,1.2};
    };
    grid(24,1,i%2?sea:rust,[=](double u,double v){return at(u,v*2.5-1.25);});
    for(int side:{-1,1}){
        grid(24,1,side==1?gold:copper,[=](double u,double v){
            return at(u,side*(.95+.39*v))+P{0,0,.15};
        });
    }
    for(int k=0;k<16;k++) {
        auto a=at(k/16.,0);
        bead(a,.75,.77,.43,dark,7);
        bead(a+P{0,0,.32},.39,.39,.27,amber,7);
        grid(1,1,copper,[=](double u,double v){
            return at((k+u+.03)/16.,.13*(2*v-1))+P{0,0,.05};
        });
    }
}
void eccentrics(){
    model=&ecc;
    bead({0,0,0},7.75,7.75,.77,gold,50);
    bead({0,0,.6},6.9,6.9,.71,sea,50);
    bead({0,0,.9},6.6,6.6,.65,dark,50);
    for(int i=0;i<24;i++){
        double a=i*PI/12;
        auto vec=P{cos(a),sin(a),0};
        rod(vec*7.3,vec*8.7,.69,amber,.57);
        if(i%4==0){
            rod(vec*1.5+P{0,0,1.7},vec*7.2+P{0,0,1.7},.63,copper,.39);
            bead(vec*5.5+P{0,0,1.72},.72,.72,.55,gold);
        }
    }
    bead({0,0,1.64},2.34,2.34,1.21,gold);
    bead({0,0,2.35},1.99,1.99,1.09,rust);
    rivet({0,0,3.41},1.13);
    bead({2.8,0,2.5},.94,.94,.84,light);
}

int palette(){return rng.ur()<.333?teal:rng.ur()<.5?rust:sea;}

void hull(int kind){
    // Hollow compound shell with an elliptical plan, gunwale, strakes and oars.
    int lacquer=palette();
    double sheer=rng.U(2.7,5.);
    auto shell=[=](double u,double v){
        double x=(2*u-1)*(34+14*v);
        double y=(1-v)*(-2)+v*(12+sheer*pow(2*u-1,4))+2*pow(2*u-1,2);
        double z=(1-pow(2*u-1,4))*4*(.57+.45*v);
        return P{x,y,z};
    };
    grid(56,12,lacquer,shell);
    grid(56,4,dark,[=](double u,double v){auto p=shell(u,1);p.z*=1-2*v;return p;});
    for(double h:{.23,.37,.85,.96}){
        grid(56,1,h>.9?gold:copper,[=](double u,double v){
            return shell(u,h+.038*v)+P{0,0,.14};
        });
    }
    for(int i=-6;i<=6;i++){
        auto b=shell(.5+i*.068,.64)+P{0,0,.22};
        bead(b,1.58,1.58,.34,gold,10);
        bead(b+P{0,0,.23},1.21,1.21,.35,dark,10);
        bead(b+P{.32,.38,.55},.49,.49,.11,teal,8);
    }
    for(int j=-9;j<10;j++){
        auto p=shell(.5+j*.048,1);
        rod(p,p+P{0,1.85,0},.16,gold);
    }
    grid(50,1,amber,[=](double u,double v){return shell(u,1)+P{0,1.7+v*.33,0};});
    for(int i=0;i<6;i++){
        bend({-32.,10,-1},{-41.,17.+i,-1},{-53.,12.+i,-1},
             {-53.+1.4*i,17.+1.66*i,-1},1.5-i*.12,i%2?copper:gold,.04);
    }
    double y=rng.U(23,27.);
    int headCol=rng.ur()<.5?light:gold;
    if(!kind){
        bend({39,12,0},{52,15,0},{39,y,0},{49,y,0},4.4,headCol,1.4,20);
        bead({49,y,0},3.6,2.8,2.4,headCol,16);
        bead({48.4,y+1.95,0},2.6,1.39,2,rust);
        rod({51,y-.5,0},{61,y-3.7,0},1.6,copper,.05);
        rod({51,y,0},{60.95,y-3.65,0},.79,gold,.058);
        bead({50.1,y+.15,2.2},.87,.91,.45,dark);
        bead({50.23,y+.31,2.65},.22,.25,.12,light);
        bend({50,y-.33,2.33},{44,y-1,2.1},{49,19,1.7},{41,15,2.7},.28,sea,1.);
    } else{
        bead({36,10,0},4.58,4.54,4.5,copper,16);
        bead({36,10,3.5},3.3,3.3,1.4,gold);
        rivet({36,10,4.8},1.2);
        bend({36,10,0},{38,17,0},{38,y,0},{51,y-3,0},4.2,headCol,3.4,20);
        bead({49,y-3,0},7.8,5.9,3.45,headCol,17);
        for(int i=0;i<6;i++){
            rod({43.-i,21.-i,0},{40.-1.31*i,29.-1.8*i,0},1.47,i%2?rust:copper,.16);
        }
        for(int i=0;i<3;i++)
            bend({49.-i*2,y+1-i,2.6},{44.-i*2,y,3.6},{45.-i*2,y-6,3.8},
                  {48.-i*2,y-8,3.1},.3,sea);
        bead({51,y-2,3.3},2,2,.55,copper);
        bead({51,y-2,3.75},1.3,1.3,.38,dark);
        bead({51.3,y-1.7,4.1},.33,.33,.15,light);
        bead({55.8,y-4,0},1.2,1.3,2.7,rust);
        bend({56,y-4,1},{61,y-4,1},{54,12,2},{60,15,2},.34,copper,.08);
        bend({56,y-4,1},{64,y-3,1},{59,19,1},{58,23,1},.24,gold,.10);
    }
    rod({0,foot(0),0},{0,0,0},2.7,gold);
}
void pavilion(int kind){
    int paint=palette();
    double x=rng.U(-36,-32),y=24;
    rod({x,foot(1)-1,0},{x,foot(1)-1,1.2},1.1,steel);
    rod({x,foot(1)-1,0},{x,13,0},1.8,copper);
    for(double z:{-2.,3.}){
        for(int s:{-1,1}){
            double a=x+s*9.2;
            rod({a,13,z},{a,31,z},.72,paint);
            rod({a,14,z},{a,15,z},1.,gold);
            rod({a,28,z},{a,29,z},1.,gold);
            rod({a,30,z},{a+s*3,31,z},.4,copper);
            bead({a+s*3,30,z},.7,1.1,.7,rust);
        }
        rod({x-11,15,z},{x+11,15,z},1.1,gold);
    }
    auto roof=[=](double u,double v){
        double a=2*u-1;
        return P{x+13*a,30+5*pow(1-abs(a),2)+1.6*pow(a,6)+1.8*(1-v),7*v-3.5};
    };
    grid(40,5,paint,roof);
    grid(40,1,gold,[=](double u,double v){return roof(u,1)+P{0,v,.17};});
    for(int i=0;i<=12;i++)rod(roof(i/12.,0),roof(i/12.,1),.21,amber);
    bead({x,37,0},1.2,1.75,1.2,gold);
    // A suspended bell with a clapper or an end-on barrel drum and beaters.
    if(!kind){
        rod({x,30,0},{x,35,0},.4,gold);
        bead({x,19,0},1.4,1.5,1.35,rust);
        grid(14,24,gold,[=](double u,double v){
            double q=(2.3+2.83*pow(1-u,4)+1.26*(1-u))*sqrt(1-u*u);
            return P{x+q*cos(2*PI*v),20+10*u,q*.63*sin(v*2*PI)};
        });
        rod({x,20,0},{x,20.5,0},4.8,amber,4.68,18);
        for(double j:{22.,23.,27.})rod({x,j,0},{x,j+.39,0},j<24?3.7:2.22,paint,-1,16);
    } else {
        bead({x,23.3,0},6.7,6.7,3.1,paint,17);
        for(double t:{5.72,4.9,3.8,1.1}){
            int c=t>5?gold:t>4?rust:t>2?light:copper;
            bead({x,23.3,3.2-t*.15},t,t,.55,c,18);
        }
        for(int k=0;k<16;k++){
            double a=k*PI/8;
            bead({x+5.3*cos(a),23.3+5.3*sin(a),3.1},.26,.26,.24,copper,7);
        }
        for(int s:{-1,1}){
            rod({x+s*6,17,4.2},{x-s*4,25,4.2},.24,charcoal);
            bead({x-s*4,25,4.2},.52,.52,.52,copper);
        }
    }
}
void canvas(int i,int slot){
    double x=(i==2?-31:i==3?0:31)+rng.U(-1.4,1.4);
    double low=(i==2?35:i==3?24:25)+rng.U(-1.2,1.2);
    double high=(i==2?70:i==3?82:67)+rng.U(-1.5,1.5);
    double width=(i==3?36:30)+rng.U(-1.5,1.5);
    double twist=rng.U(-1.6,1.6);
    double lean=rng.U(-3.5,3.5);
    int paint=palette();
    rod({x,foot(i)-1,-2.9},{x,foot(i)-1,1.1},.87,steel);
    rod({x,foot(i)-1,-2.9},{x+lean,high+7,-2.9},.94,copper,.48);
    bead({x+lean,high+7,-2.9},1,1.3,1,gold);
    for(int s:{-1,1})rod({x+s*width*.49,low,-3.4},{x+lean,high+4,-3.4},.136,charcoal);
    grid(12,2,paint,[=](double u,double v){
        return P{x+lean-11*u,high+6.3-3.8*v+sin(u*2*PI)-1.2*u,-2.42+cos(u*2*PI)};
    });
    auto fabric=[=](double u,double v){
        double q=2*u-1;
        return P{x+lean*(1-v)+q*width*(.42+.10*v)+1.54*sin(v*PI),
          high-(high-low)*v+q*twist+1.4*q*q*v,
          3.44*sin(PI*u)*sin(PI*(.86*v+.07))+.5*cos(PI*4*u)-1.48+q*twist*.64};
    };
    grid(24,24,0xffffff,fabric,(i-2)*24+slot);
    for(double v:{0.,1.}){
        auto left=fabric(-.05,v),right=fabric(1.05,v);
        grid(24,7,paint,[=](double u,double t){
            return fabric(1.1*u-.05,v)+P{0,.49*sin(2*PI*t),.49*cos(2*PI*t)};
        });
        bead(left,.68,.74,.7,gold);bead(right,.68,.74,.7,gold);
    }
    for(int k=0;k<=4;k++){
        double v=k*.25;
        grid(21,1,k==0||k==4?copper:amber,[=](double u,double h){
            return fabric(u,v)+P{0,h*.2,.16};
        });
    }
    for(double u:{0.,1.}){
        grid(1,20,copper,[=](double t,double v){return fabric(u,v)+P{t*.31,0,.21};});
        rod(fabric(u,1),{x,10,-2.1},.135,amber);
    }
}

extern "C" void setup(int w,int h,unsigned char *cloth,unsigned char *bg,int seed,unsigned char* jobs){
    W=w;H=h;silk=cloth;back=bg;
    zbuf.resize(W*H);
    housing();eccentrics();
    for(int i=0;i<5;i++)for(int j=0;j<24;j++){
        model=&ships[i][j];
        rng.state=seed*1937u+9319u*(i*24+j);
        for(int t=0;t<3;t++)rng.ur();
        races(i);
        if(i==0)hull(jobs[j]);
        else if(i==1)pavilion(jobs[24+j]);
        else canvas(i,j);
    }
}
extern "C" void shoot(unsigned char *im,double *travel,double t,double pan){
    frame=im;

    fill(zbuf.begin(),zbuf.end(),0);
    eyeX=pan;eyeY=620;dolly=hypot(eyeX,eyeY);sn=eyeX/dolly;cs=eyeY/dolly;
    // A backlit painting 87 mm behind the zero plane.
    for(int x=0;x<W;x++){
        double dx=(x-.5*W)*178./(W*dolly);
        double u=(eyeY+87)/(cs+dx*sn);
        int xp=min(2*W-1,max(0,int((eyeX+u*(cs*dx-sn))*W/178.+W)));
        for(int y=0;y<H;y++){
            int yp=min(2*H-1,max(0,int((y-H*.5)*u/dolly+H)));
            auto p=back+3*(2*W*yp+xp);
            auto q=im+3*(W*y+x);
            q[0]=p[0];q[1]=p[1];q[2]=p[2];
        }
    }
    for(int i=4;i>=0;i--){
        const double depth[]={0,-12,-36,-48,-24}; double z=depth[i];
        for(int j=0;j<24;j++){
            double a=remainder(j+travel[i],24.)*pitch;
            if(abs(a)>.43)continue;
            draw(ships[i][j],a,{R*sin(a),R*(cos(a)-1),z});
        }
    }
    for(int i=0;i<3;i++)draw(water[i],0,{2.8*sin(t*3+i*2.2),.75*cos(t*3+i*2.2),0});
    draw(fixedParts);
    for(int side:{-1,1})draw(ecc,t*3-PI*.5,{side*68.,-18.,21});
}
