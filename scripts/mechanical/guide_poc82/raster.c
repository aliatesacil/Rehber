// Orthographic z-buffer rasteriser for the PoC assembly guide. One call = one part: the part is drawn into its own
// buffers (so a clip plane can be capped: a pixel whose nearest fragment is a back face is inside the solid at the
// plane), then merged into the scene buffers.
#include <math.h>
#include <stdlib.h>
#include <string.h>
// tri: n*9 floats, world. cam: r[3],u[3],f[3],sx,sy,scale (screen x=(dot(r,p)-sx)*scale+w/2, y=h/2-(dot(u,p)-sy)*scale), depth=dot(f,p)
// planes: np*4 (a,b,c,d): keep a*x+b*y+c*z<=d
void raster(int n,const float*tri,const float*cam,int w,int h,float*zb,int*ib,float*nb,unsigned char*cb,int id,int np,const float*pl){
 const float*r=cam,*u=cam+3,*f=cam+6;float sx=cam[9],sy=cam[10],sc=cam[11];
 int bx0=w,by0=h,bx1=-1,by1=-1;
 float*s=malloc(sizeof(float)*9*(size_t)n);
 for(int i=0;i<n*3;i++){const float*p=tri+3*i;float a=p[0]*r[0]+p[1]*r[1]+p[2]*r[2],b=p[0]*u[0]+p[1]*u[1]+p[2]*u[2];
  float X=(a-sx)*sc+w*.5f,Y=h*.5f-(b-sy)*sc;s[3*i]=X;s[3*i+1]=Y;s[3*i+2]=p[0]*f[0]+p[1]*f[1]+p[2]*f[2];
  int x=(int)floorf(X),y=(int)floorf(Y);if(x<bx0)bx0=x;if(x>bx1)bx1=x;if(y<by0)by0=y;if(y>by1)by1=y;}
 if(bx0<0)bx0=0;if(by0<0)by0=0;bx1++;by1++;if(bx1>=w)bx1=w-1;if(by1>=h)by1=h-1;
 if(bx1<bx0||by1<by0){free(s);return;}
 int W=bx1-bx0+1,H=by1-by0+1;size_t N=(size_t)W*H;
 float*z=malloc(4*N);int*ti=malloc(4*N);for(size_t i=0;i<N;i++){z[i]=1e30f;ti[i]=-1;}
 // plane in (X,Y,depth): world p = r*a+u*b+f*d
 float pa[8],pb[8],pf[8];for(int k=0;k<np;k++){const float*P=pl+4*k;pa[k]=P[0]*r[0]+P[1]*r[1]+P[2]*r[2];pb[k]=P[0]*u[0]+P[1]*u[1]+P[2]*u[2];pf[k]=P[0]*f[0]+P[1]*f[1]+P[2]*f[2];}
 for(int i=0;i<n;i++){float*v=s+9*i;float x0=v[0],y0=v[1],z0=v[2],x1=v[3],y1=v[4],z1=v[5],x2=v[6],y2=v[7],z2=v[8];
  float A=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0);if(fabsf(A)<1e-9f)continue;
  int X0=(int)floorf(fminf(x0,fminf(x1,x2))),X1=(int)ceilf(fmaxf(x0,fmaxf(x1,x2))),Y0=(int)floorf(fminf(y0,fminf(y1,y2))),Y1=(int)ceilf(fmaxf(y0,fmaxf(y1,y2)));
  if(X0<bx0)X0=bx0;if(Y0<by0)Y0=by0;if(X1>bx1)X1=bx1;if(Y1>by1)Y1=by1;
  float iA=1.f/A;
  for(int y=Y0;y<=Y1;y++){float py=y+.5f;
   for(int x=X0;x<=X1;x++){float px=x+.5f;
    float w1=((px-x0)*(y2-y0)-(x2-x0)*(py-y0))*iA,w2=((x1-x0)*(py-y0)-(px-x0)*(y1-y0))*iA,w0=1-w1-w2;
    if(w0<-1e-5f||w1<-1e-5f||w2<-1e-5f)continue;
    float d=w0*z0+w1*z1+w2*z2;size_t q=(size_t)(y-by0)*W+(x-bx0);if(d>=z[q])continue;
    if(np){float a=(px-w*.5f)/sc+sx,b=(h*.5f-py)/sc+sy;int ok=1;for(int k=0;k<np;k++)if(pa[k]*a+pb[k]*b+pf[k]*d>pl[4*k+3]){ok=0;break;}if(!ok)continue;}
    z[q]=d;ti[q]=i;}}}
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){size_t q=(size_t)y*W+x;if(ti[q]<0)continue;size_t Q=(size_t)(y+by0)*w+(x+bx0);
  const float*p=tri+9*ti[q];float e1[3]={p[3]-p[0],p[4]-p[1],p[5]-p[2]},e2[3]={p[6]-p[0],p[7]-p[1],p[8]-p[2]};
  float m[3]={e1[1]*e2[2]-e1[2]*e2[1],e1[2]*e2[0]-e1[0]*e2[2],e1[0]*e2[1]-e1[1]*e2[0]};float l=sqrtf(m[0]*m[0]+m[1]*m[1]+m[2]*m[2]);if(l<1e-20f)continue;
  m[0]/=l;m[1]/=l;m[2]/=l;float d=z[q];unsigned char cap=0;
  if(m[0]*f[0]+m[1]*f[1]+m[2]*f[2]>1e-6f){ // back face
   if(np){float a=(x+bx0+.5f-w*.5f)/sc+sx,b=(h*.5f-(y+by0+.5f))/sc+sy;float best=-1e30f;int kb=-1;
    for(int k=0;k<np;k++)if(pf[k]<-1e-6f){float dp=(pl[4*k+3]-pa[k]*a-pb[k]*b)/pf[k];if(dp>best&&dp<=d+1e-3f){best=dp;kb=k;}}
    if(kb>=0){d=best;m[0]=pl[4*kb];m[1]=pl[4*kb+1];m[2]=pl[4*kb+2];cap=1;}else{m[0]=-m[0];m[1]=-m[1];m[2]=-m[2];}}
   else{m[0]=-m[0];m[1]=-m[1];m[2]=-m[2];}}
  if(d<zb[Q]){zb[Q]=d;ib[Q]=id;nb[3*Q]=m[0];nb[3*Q+1]=m[1];nb[3*Q+2]=m[2];cb[Q]=cap;}}
 free(z);free(ti);free(s);}
