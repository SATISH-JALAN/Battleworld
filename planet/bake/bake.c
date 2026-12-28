// Battleworld planet baker. Original layout: reads domains.txt, writes raw maps for pack.py.
// gcc -O3 -march=native -ffast-math -fopenmp bake.c -o bake -lm && ./bake 4096 out/
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <stdint.h>
#include <string.h>
typedef struct{float x,y,z;}V;
static V v(float x,float y,float z){V a={x,y,z};return a;}
static V add(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);}
static V mul(V a,float s){return v(a.x*s,a.y*s,a.z*s);}
static float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static V norm(V a){return mul(a,1/sqrtf(dot(a,a)));}
static V cross(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static float cl(float x){return x<0?0:x>1?1:x;}
static float ss(float a,float b,float x){x=cl((x-a)/(b-a));return x*x*(3-2*x);}
static float mix(float a,float b,float t){return a+(b-a)*t;}
static V mixv(V a,V b,float t){return add(mul(a,1-t),mul(b,t));}
static uint32_t H(int x,int y,int z){uint32_t h=x*374761393u+y*668265263u+z*2147483647u*3u+z*1274126177u;h=(h^(h>>13))*1274126177u;h^=h>>16;h*=2246822519u;return h^(h>>15);}
static float gr(uint32_t h,float x,float y,float z){h&=15;float u=h<8?x:y,w=h<4?y:(h==12||h==14)?x:z;return((h&1)?-u:u)+((h&2)?-w:w);}
static float noise(V p){int X=floorf(p.x),Y=floorf(p.y),Z=floorf(p.z);float x=p.x-X,y=p.y-Y,z=p.z-Z;
 float u=x*x*x*(x*(x*6-15)+10),w=y*y*y*(y*(y*6-15)+10),t=z*z*z*(z*(z*6-15)+10);
 #define G(i,j,k) gr(H(X+i,Y+j,Z+k),x-i,y-j,z-k)
 return mix(mix(mix(G(0,0,0),G(1,0,0),u),mix(G(0,1,0),G(1,1,0),u),w),mix(mix(G(0,0,1),G(1,0,1),u),mix(G(0,1,1),G(1,1,1),u),w),t);}
static float fbm(V p,int o){float a=.5,s=0;for(int i=0;i<o;i++){s+=a*noise(p);p=add(mul(p,2.03f),v(17.1,3.7,9.2));a*=.5;}return s;}
static float ridge(V p,int o){float a=.5,s=0,w=1;for(int i=0;i<o;i++){float n=1-fabsf(noise(p));n*=n*w;w=cl(n*1.8f);s+=a*n;p=add(mul(p,2.07f),v(5.1,13.7,1.2));a*=.5;}return s;}
static V warp(V p,float f,float a,int o,float k){return add(p,mul(v(fbm(add(mul(p,f),v(k,0,0)),o),fbm(add(mul(p,f),v(0,k+31,0)),o),fbm(add(mul(p,f),v(0,0,k+57)),o)),a));}
typedef struct{char id[32];int n,b1,b2;float lat,lon,size,st,ang,cloud,light,lift;V c,t,b,col,lc;}D;
D d[128];int N;
static V hex(const char*s){unsigned x;sscanf(s,"%x",&x);return v(((x>>16)&255)/255.f,((x>>8)&255)/255.f,(x&255)/255.f);}
// four colour stops per biome, low to high ground
static float R[10][4][3]={
 {{.30,.15,.09},{.62,.31,.17},{.80,.52,.32},{.93,.77,.58}},     //0 desert
 {{.04,.09,.05},{.10,.22,.10},{.24,.36,.15},{.47,.50,.27}},     //1 jungle
 {{.02,.12,.17},{.04,.30,.36},{.16,.50,.52},{.62,.74,.66}},     //2 ocean and islands
 {{.12,.19,.10},{.33,.39,.19},{.56,.54,.32},{.75,.71,.58}},     //3 temperate
 {{.10,.11,.14},{.22,.23,.27},{.36,.36,.39},{.56,.54,.54}},     //4 city
 {{.05,.03,.03},{.16,.08,.07},{.32,.15,.11},{.52,.30,.22}},     //5 volcanic
 {{.38,.56,.62},{.62,.76,.80},{.84,.91,.93},{1,1,1}},           //6 ice
 {{.20,.05,.12},{.45,.13,.25},{.70,.32,.42},{.95,.72,.76}},     //7 crystal
 {{.09,.10,.10},{.20,.21,.19},{.34,.34,.30},{.50,.49,.44}},     //8 dead
 {{.20,.23,.26},{.42,.46,.50},{.63,.68,.72},{.88,.91,.94}}};    //9 metal
static V ramp(int b,float t){t=cl(t)*2.999f;int i=t;t-=i;return mixv(v(R[b][i][0],R[b][i][1],R[b][i][2]),v(R[b][i+1][0],R[b][i+1][1],R[b][i+1][2]),t);}
static float relief(int b,V p){switch(b){
 case 0:return .35f*ridge(mul(p,9),6)+.45f*(fbm(mul(p,14),6)+.5f);
 case 1:return .55f*(fbm(mul(p,16),7)+.5f)+.25f*ridge(mul(p,12),5);
 case 2:{float h=fbm(warp(mul(p,7),1,.6,3,2),6);return h>.13f?.4f+(h-.13f)*3:.12f+.1f*h;}
 case 3:return .5f*(fbm(mul(p,11),7)+.5f)+.3f*ridge(mul(p,8),6);
 case 4:{V q=mul(p,150);float c=((H(floorf(q.x),floorf(q.y),floorf(q.z))&255)/255.f);return .25f+.3f*c*ss(-.1,.2,fbm(mul(p,8),4))+.25f*(fbm(mul(p,12),5)+.4f);}
 case 5:return .75f*ridge(mul(p,10),7);
 case 6:return .5f+.35f*ridge(mul(p,7),6)+.2f*fbm(mul(p,30),4);
 case 7:{float r=ridge(mul(p,18),3);return .2f+.7f*r*r+.15f*fbm(mul(p,40),3);}
 case 8:return .45f*(fbm(mul(p,13),7)+.5f)+.2f*ridge(mul(p,20),4);
 default:{V q=mul(p,34),z=mul(p,110);float a=(H(floorf(q.x),floorf(q.y),floorf(q.z))&255)/255.f,c=(H(floorf(z.x),floorf(z.y),floorf(z.z))&255)/255.f;return .34f+.16f*a+.12f*c+.3f*fbm(mul(p,9),5);}}}
static V dir(float lat,float lon){float a=lat*M_PI/180,b=lon*M_PI/180;return v(cosf(a)*cosf(b),sinf(a),-cosf(a)*sinf(b));}
int main(int ac,char**av){int W=atoi(av[1]),Ht=W/2;char path[256];
 FILE*f=fopen("domains.txt","r");char c1[16],c2[16];
 while(fscanf(f,"%31s %d %f %f %f %f %f %d %d %f %f %f %15s %15s",d[N].id,&d[N].n,&d[N].lat,&d[N].lon,&d[N].size,&d[N].st,&d[N].ang,&d[N].b1,&d[N].b2,&d[N].cloud,&d[N].light,&d[N].lift,c1,c2)==14){
  D*q=d+N;q->c=dir(q->lat,q->lon);V up=fabsf(q->c.y)>.98?v(1,0,0):v(0,1,0);V e=norm(cross(up,q->c)),n=cross(q->c,e);float a=q->ang*M_PI/180;
  q->t=add(mul(e,cosf(a)),mul(n,sinf(a)));q->b=cross(q->c,q->t);q->col=hex(c1);q->lc=hex(c2);for(int m=0;m<N;m++)if(d[m].n==q->n){q->t=d[m].t;q->b=d[m].b;q->c=q->c;break;}N++;}
 fclose(f);size_t P=(size_t)W*Ht;
 float*h=malloc(P*4),*E=malloc(P*4);uint8_t*col=malloc(P*3),*lit=malloc(P*3),*cld=malloc(P),*mask=malloc(P),*id=malloc(P);
 #pragma omp parallel for schedule(dynamic,8)
 for(int j=0;j<Ht;j++)for(int i=0;i<W;i++){size_t k=(size_t)j*W+i;
  float lat=90-180*(j+.5f)/Ht,lon=360*(i+.5f)/W-180;V p=dir(lat,lon);
  V q=warp(p,2.2,.16,3,4);q=warp(q,6,.085,3,9);q=norm(warp(q,26,.022,5,22));       // sweeping curves, then torn edges
  float ql=asinf(q.y)*180/M_PI;float wl=mix(lat,ql,.16f)+54;                            // the Shield is held nearly straight
  int south=wl<0;float d1=9,d2=9;int a=0,an=-1;
  for(int m=0;m<N;m++){int s=d[m].lat<-54;if(s!=south)continue;
   float th=acosf(fmaxf(-1,fminf(1,dot(q,d[m].c))));float x=dot(q,d[m].t),y=dot(q,d[m].b),l=sqrtf(x*x+y*y)+1e-6f;
   x=x/l*th/d[m].st;y=y/l*th*sqrtf(d[m].st);float ds=sqrtf(x*x+y*y)/d[m].size;
   if(d[m].n==an){if(ds<d1){d1=ds;a=m;}}else if(ds<d1){d2=d1;d1=ds;a=m;an=d[m].n;}else if(ds<d2)d2=ds;}   // seeds with one number are one domain
  float F=(d2-d1)*.5f*d[a].size;float sh=fabsf(wl)*M_PI/180-.017f;F=fminf(F,sh);        // approx. radians to nearest edge
  float gw=.006f+.075f*powf(cl(.5f+1.15f*fbm(mul(p,2.3),3)),2.2f);                       // chasms swell and pinch shut
  gw+=.012f*fbm(mul(p,45),4);if(gw<.004f)gw=.004f;gw*=.42f;gw+=.035f*ss(.10,.30,fbm(add(mul(p,2.1),v(40,0,0)),3));     // a few places tear wide open
  gw=fminf(gw,.13f*d[a].size);                                                     // small islands keep their land
  int wall=fabsf(wl)<.62f+.1f*fbm(mul(p,60),2);
  float land=ss(gw,gw+.0035f,F);if(wall)land=1;D*o=d+a;int sea=o->n>=100;
  float mx=ss(-.16,.16,fbm(warp(add(mul(p,4.5),v(o->n,0,0)),1,.8,4,6),7));
  V rp=warp(add(p,v(o->n*.37f,0,0)),5,.12,3,1);
  float r1=relief(o->b1,rp),r2=relief(o->b2,rp),r=mix(r1,r2,mx);
  float fine=fbm(mul(p,90),4);
  V c=mixv(ramp(o->b1,r1*1.15f+fine*.35f),ramp(o->b2,r2*1.15f+fine*.35f),mx);
  float lum=dot(c,v(.3,.6,.1));float dl=dot(o->col,v(.3,.6,.1))+.05f;
  {float g=dot(o->col,v(.3,.6,.1));V soft=mixv(o->col,v(g,g,g),.35f);float k2=fminf(lum/dl,1.5f);c=mixv(c,mul(soft,k2),.26f);float gg=dot(c,v(.3,.6,.1));c=mixv(c,v(gg,gg,gg),.18f);}
  float lip=ss(gw+.018f,gw+.002f,F);c=mul(c,1-.45f*lip*(.6f+fine));
  if(sea){float w=fbm(warp(mul(p,9),1,.7,3,2),6),k=fbm(mul(p,60),4);c=mixv(v(.010,.055,.085),v(.035,.17,.21),cl(.45f+w*1.3f));c=mul(c,1+.35f*k);r=.05f+.05f*k;}
  // chasm: black below, striated rock walls near the rim
  float dep=cl((gw-F)/(gw+1e-5f));float ang=noise(mul(q,230))*.5f+noise(mul(add(p,mul(q,2)),120))*.5f;
  float wv=ss(.62,.0,dep)*ss(-.12,.42,ang);V cw=mul(mixv(v(.42,.40,.36),o->col,.3f),.62f*wv);
  float hh=sea?.40f+r:.42f+.20f*o->lift+.40f*r;hh=mix(.28f*(1-dep)*(.75f+.5f*ang),hh,land);
  if(wall){float cr=fmodf((lon+180)*2.2f,1.f)<.16f;c=mul(v(.76,.67,.52),.62f+.3f*fine+(cr?.3f:0));hh=.80f;}
  c=mixv(cw,c,land);
  // weather belongs to its slab: rotated, stretched and cut at the edge
  V s=add(add(mul(o->t,dot(p,o->t)*2.1f),mul(o->b,dot(p,o->b)*(3.2f+o->st))),mul(o->c,dot(p,o->c)*3));s=add(s,v(o->n*3.1f,o->n*1.7f,0));
  V w1=warp(s,.8,1.1,4,3);w1=warp(w1,2.6,.42,4,8);float cb=fbm(mul(w1,1.25),7)+.30f*fbm(mul(w1,8),5);
  float th=.245f-.62f*o->cloud;float cv=ss(th,th+.42f,cb);cv=cv*.8f+.35f*ss(th-.22f,th+.25f,cb+.25f*fbm(mul(w1,20),4))-.12f;cv*=.90f+.75f*fbm(mul(w1,13),5);
  float ce=ss(gw*.55f,gw+.012f,F+.012f*fbm(mul(p,50),4));cv*=ce;if(wall)cv*=.1f;if(o->b1==4)cv*=.75f;
  // night lights
  V L=v(0,0,0);if(land>.5f){V g=add(mul(p,360),mul(v(noise(mul(p,170)),noise(add(mul(p,170),v(9,0,0))),noise(add(mul(p,170),v(0,9,0)))),1.6f));int X=floorf(g.x),Y=floorf(g.y),Z=floorf(g.z);uint32_t hs=H(X,Y,Z);float rn=(hs&1023)/1023.f;
   float x=g.x-X-.5f,y=g.y-Y-.5f,z=g.z-Z-.5f;float dd=ss(.5,.08,sqrtf(x*x+y*y+z*z));
   float cn=cl(fbm(add(mul(p,9),v(0,o->n,0)),6)*2.1f+.42f);float dn=o->light*powf(cn,1.6f);
   if(rn<dn*.9f+.004f)L=mul(o->lc,dd*(.6f+.6f*((hs>>10)&255)/255.f));
   L=add(L,mul(o->lc,.34f*dn*dn*(.7f+fine)));
   if(o->b1==5||o->b2==5){float cr=ridge(mul(rp,13),4);L=add(L,mul(v(1,.27,.05),ss(.72,.88,cr)*(o->b1==5?1:mx)*.9f));}}
  if(wall)L=(fmodf((lon+180)*.8f,1.f)<.12f&&fabsf(wl)<.22f)?v(1,.62,.25):v(.03,.018,.008);
  h[k]=hh;E[k]=F-gw;id[k]=wall||fabsf(wl)*M_PI/180<.012f?41:sea?0:o->n;
  mask[k]=255*land;cld[k]=255*cl(cv);
  uint8_t*C=col+k*3,*Q=lit+k*3;C[0]=255*powf(cl(c.x),.9f);C[1]=255*powf(cl(c.y),.9f);C[2]=255*powf(cl(c.z),.9f);Q[0]=255*cl(L.x);Q[1]=255*cl(L.y);Q[2]=255*cl(L.z);}
 uint8_t*nr=malloc(P*3),*mk=malloc(P*3);
 #pragma omp parallel for
 for(int j=0;j<Ht;j++){float la=(90-180*(j+.5f)/Ht)*M_PI/180,cs=fmaxf(cosf(la),.06f);int u=j?j-1:0,w=j<Ht-1?j+1:j;
  for(int i=0;i<W;i++){size_t k=(size_t)j*W+i;float hx=(h[(size_t)j*W+(i+1)%W]-h[(size_t)j*W+(i+W-1)%W])/cs,hy=h[(size_t)u*W+i]-h[(size_t)w*W+i];
   float s=W/4096.f*7.5f;hx*=s;hy*=s;float l=1/sqrtf(1+hx*hx+hy*hy);nr[k*3]=127.5f-127*hx*l;nr[k*3+1]=127.5f-127*hy*l;nr[k*3+2]=255*cl(h[k]);
   mk[k*3]=cld[k];mk[k*3+1]=255*cl(.5f+E[k]*8);mk[k*3+2]=mask[k];}}
 #define S(n,p,c) sprintf(path,"%s%s.raw",av[2],n);f=fopen(path,"wb");fwrite(p,c,P,f);fclose(f);
 S("color",col,3)S("relief",nr,3)S("masks",mk,3)S("lights",lit,3)S("ids",id,1)
 long cnt[256]={0};for(int j=0;j<Ht;j+=4)for(int i=0;i<W;i+=4)cnt[id[(size_t)j*W+i]]+=1000*cosf((90-180.f*j/Ht)*M_PI/180);
 double t=0;for(int i=0;i<256;i++)t+=cnt[i];for(int m=0;m<N;m++)if(d[m].n<100&&(!m||d[m].n!=d[m-1].n))printf("%s %.1f%%  ",d[m].id,100*cnt[d[m].n]/t);puts("");}
