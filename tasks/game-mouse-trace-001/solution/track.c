#include <math.h>
#include <stdlib.h>
#define W 860
#define H 430
#define B 4
#define P 4
#define K (P*2+1)
#define S (K*K)
#define CW (W/B)
#define CH (H/B)
typedef unsigned char byte;
typedef struct {float a[CH][CW],norm[CH][CW];} Small;

// Quarter-resolution image and contrast normalization for 9x9 patches.
static void reduce(const byte *img,Small *x) {
    for (int i=0;i<CH;i++) for(int j=0;j<CW;j++) {
        int s=0;
        for(int k=0;k<B;k++)for(int h=0;h<B;h++)s+=img[(i*B+k)*W+j*B+h];
        x->a[i][j]=s/(float)(B*B);
    }
    for (int i=P;i<CH-P;i++) for(int j=P;j<CW-P;j++) {
        float sum=0,ss=0;
        for(int k=-P;k<=P;k++)for(int h=-P;h<=P;h++){
            float a=x->a[i+k][j+h]; sum+=a;ss+=a*a;
        }
        x->norm[i][j]=1.f/sqrtf(fmaxf(ss-sum*sum/S,0)+S*0.4f);
    }
}
static inline float bil(const byte *a, int i, float fx, float fy) {
    return (a[i]+(a[i+1]-a[i])*fx)*(1.f-fy)+(a[i+W]+(a[i+W+1]-a[i+W])*fx)*fy;
}

// Subpixel translation using template gradients at two spatial scales.
static float refine(const byte *a,const byte*b,int x,int y,float *dx,float *dy,int step) {
    float X=*dx+x, Y=*dy+y,s=0,sx=0,sy=0;
    float av[121],gx[121],gy[121];
    const int R=5;
    int n=0;
    if(x<6*step||x>=W-6*step||y<6*step||y>=H-6*step)return -10;
    for(int i=-R;i<=R;i++)for(int j=-R;j<=R;j++){
        int m=(y+i*step)*W+x+j*step;
        av[n]=a[m];gx[n]=(a[m+step]-a[m-step])*(0.5f/step);gy[n]=(a[m+step*W]-a[m-step*W])*(0.5f/step);
        s+=av[n];sx+=gx[n];sy+=gy[n];n++;
    }
    float xx=0,yy=0,xy=0,aa=0;
    for(int i=0;i<n;i++){
        av[i]-=s/n;gx[i]-=sx/n;gy[i]-=sy/n;
        xx+=gx[i]*gx[i];xy+=gx[i]*gy[i];yy+=gy[i]*gy[i];aa+=av[i]*av[i];
    }
    float inv=1.f/(xx*yy-xy*xy+1.f);
    if((xx+yy)*inv>0.20f)return -5;
    float corr=0;
    for(int t=0;t<8;t++){
        int u=(int)X,v=(int)Y;
        if(u<5*step||u>=W-5*step-1||v<5*step||v>=H-5*step-1)return -10;
        float fx=X-u, fy=Y-v, bx=0,by=0,bb=0,ab=0,bd=0; int k=0;
        for(int i=-R;i<=R;i++)for(int j=-R;j<=R;j++){
            int l=(v+i*step)*W+u+j*step;
            float bv=bil(b,l,fx,fy)-b[v*W+u];
            bb+=bv*bv;ab+=av[k]*bv;bd+=bv;
            bx+=gx[k]*(av[k]-bv);by+=gy[k]*(av[k]-bv);k++;
        }
        float tx=(bx*yy-by*xy)*inv,ty=(by*xx-bx*xy)*inv;
        corr=ab/sqrtf(aa*fmaxf(bb-bd*bd/n,1)+1);
        if(tx*tx+ty*ty>64.f)return -2;
        X+=tx;Y+=ty;
        if(tx*tx+ty*ty<0.002f)break;
    }
    *dx=X-x;*dy=Y-y;return corr;
}

#ifdef _WIN32
__declspec(dllexport)
#endif
int match(const byte *a, const byte *b, float *out, int rx, int ry, int capacity) {
    Small *sa=malloc(sizeof(Small)),*sb=malloc(sizeof(Small));
    if (!sa || !sb) { free(sa); free(sb); return -1; }
    reduce(a,sa);reduce(b,sb);
    int N=0;
    for(int row=P;row<CH-P;row+=9)for(int col=P;col<CW-P;col+=9){
        // Skip the moving weapon in the bottom right.
        if(row>=61&&col>=121)continue;
        if(row>=43&&col>=152)continue;
        int x=-1,y=-1;float corner=30;
        for(int i=row;i<row+9&&i<CH-P;i++)for(int j=col;j<col+9&&j<CW-P;j++){
            float xx=0,xy=0,yy=0;
            for(int v=i-1;v<=i+1;v++)for(int u=j-1;u<=j+1;u++){
                float gx=sa->a[v][u+1]-sa->a[v][u-1],gy=sa->a[v+1][u]-sa->a[v-1][u];
                xx+=gx*gx;xy+=gx*gy;yy+=gy*gy;
            }
            float c=(xx*yy-xy*xy)/(xx+yy+1);
            if(c>corner){x=j;y=i;corner=c;}
        }
        if(x<0)continue;
        // Normalized cross-correlation over the coarse displacement window.
        float sum=0, p[K][K];
        for(int i=0;i<K;i++)for(int j=0;j<K;j++){p[i][j]=sa->a[i+y-P][j+x-P];sum+=p[i][j];}
        for(int i=0;i<K;i++)for(int j=0;j<K;j++)p[i][j]=(p[i][j]-sum/S)*sa->norm[y][x];
        float best=0.51f;int xx=-1,yy=-1;
        int x0=x-rx<P?P:x-rx,x1=x+rx>=CW-P?CW-P-1:x+rx,y0=y-ry<P?P:y-ry,y1=y+ry>=CH-P?CH-P-1:y+ry;
        for(int i=y0;i<=y1;i++){
            float score[CW]={0};
            for(int k=0;k<K;k++)for(int h=0;h<K;h++) {
                float f=p[k][h];
                for(int j=x0;j<=x1;j++) score[j]+=sb->a[i+k-P][j+h-P]*f;
            }
            for(int j=x0;j<=x1;j++){
                float sc=score[j]*sb->norm[i][j];
                if(sc>best){best=sc;xx=j;yy=i;}
            }
        }
        if(xx<0)continue;
        float dx=B*(xx-x),dy=B*(yy-y); x=B*x+2; y=B*y+2;
        float c1=refine(a,b,x,y,&dx,&dy,2),c2=refine(a,b,x,y,&dx,&dy,1);
        if(c1<0.55f||c2<0.62f)continue;
        if (N >= capacity) { free(sa); free(sb); return -1; }
        out[0]=x;out[1]=y;out[2]=dx;out[3]=dy;out[4]=best;out[5]=c1;out[6]=c2;out[7]=corner;
        out+=8;N++;
    }
    free(sa);free(sb);
    return N;
}
