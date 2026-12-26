// Independent world-space ray intersections. Projected AABBs only cull candidates.
#include <algorithm>
#include <cmath>
struct V {double x,y,z;};
V sub(V a,V b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
extern "C" void check(int count, V *tri, V *R, V *origin, double scale, double cx,double cy,unsigned char label,unsigned char *out, double *depth){
 V d={-R[2].x,-R[2].y,-R[2].z};
 for(int i=0;i<count;++i,tri+=3){
  V a=tri[0],b=sub(tri[1],a),c=sub(tri[2],a),h=cross(d,c);
  double det=dot(b,h); if(fabs(det)<1e-14)continue;
  double x0=512,y0=512,x1=-1,y1=-1;
  for(int j=0;j<3;++j){
    double x=(dot(tri[j],R[0])-cx)*scale+255.5,y=(dot(tri[j],R[1])-cy)*scale+255.5;
    x0=std::min(x,x0);y0=std::min(y,y0);x1=std::max(x,x1);y1=std::max(y,y1);
  }
  for(int y=std::max(0,int(ceil(y0)));y<=std::min(511,int(floor(y1)));++y)
   for(int x=std::max(0,int(ceil(x0)));x<=std::min(511,int(floor(x1)));++x){
    int id=y*512+x;
    V t=sub(origin[id],a),q=cross(t,b);
    double u=dot(t,h)/det,v=dot(d,q)/det,w=dot(c,q)/det;
    if(u>=0&&v>=0&&u+v<=1&&w>0&&w<depth[id]){out[id]=label;depth[id]=w;}
   }
 }
}
