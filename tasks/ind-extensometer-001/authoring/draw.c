#include <math.h>
#include <stdint.h>
void render(int n, double *tris,int size,float* z,uint8_t* ids,float* shade,int id){
 for(int i=0;i<n;i++,tris+=9){
 double *p=tris,*q=p+3,*r=p+6;
 double a=q[0]-p[0],b=q[1]-p[1],c=q[2]-p[2],d=r[0]-p[0],e=r[1]-p[1],f=r[2]-p[2];
 double det=a*e-b*d;if(fabs(det)<1.e-8)continue;
 double nx=b*f-c*e,ny=c*d-a*f,nz=det,len=sqrt(nx*nx+ny*ny+nz*nz);
 double s=(det>0?1:-1)/len;nx*=s;ny*=s;nz*=s;
 double l=.32+.5*fmax(0,-nx*.44-ny*.72+nz*.53)+.19*fmax(0,.93*nx+.3*nz)+.28*pow(fmax(0.,-.26*nx-.41*ny+.874*nz),20);
 int x0=fmax(0,floor(fmin(p[0],fmin(q[0],r[0])))),x1=fmin(size-1,ceil(fmax(p[0],fmax(q[0],r[0]))));
 int y0=fmax(0,floor(fmin(p[1],fmin(q[1],r[1])))),y1=fmin(size-1,ceil(fmax(p[1],fmax(q[1],r[1]))));
 for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
 double X=x+.5-p[0],Y=y+.5-p[1],u=(e*X-d*Y)/det,v=(a*Y-b*X)/det;
 if(u<0||v<0||u+v>1)continue;
 int k=y*size+x;double h=p[2]+u*c+v*f;
 if(h>z[k]){z[k]=h;ids[k]=id;shade[k]=l;}
 }
 }
}
