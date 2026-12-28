/** The planet's shaders, moved from planet/index.html without changing the look.
 *  One difference: `vn` reads its random values from a small 3D picture instead of computing them for every pixel. */
export const COMMON = /* glsl */ `precision highp sampler3D; uniform vec3 sun;uniform float time;uniform sampler3D tR;
float h13(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float vn(vec3 p){vec3 i=floor(p),f=p-i;f=f*f*(3.-2.*f);return texture(tR,(i+f+32.5)/64.).r;}
float fb(vec3 p){return vn(p)*.55+vn(p*2.1+7.)*.3+vn(p*4.3+3.)*.15;}`;

export const GLOBE_VERTEX = /* glsl */ `uniform sampler2D tN;varying vec2 vU;varying vec3 vP,vW;
void main(){vU=uv;vP=normalize(position);float h=texture2D(tN,uv).b;vec3 p=position*(1.+(h-.62)*.034);vec4 w=modelMatrix*vec4(p,1.);vW=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`;

export const GLOBE_FRAGMENT = /* glsl */ `
uniform mat4 modelMatrix;uniform sampler2D tC,tN,tM,tL,tI;uniform float hot,pick,hotA,pulse;uniform vec3 pulseAt;varying vec2 vU;varying vec3 vP,vW;
void main(){
 vec3 N0=normalize(mat3(modelMatrix)*vP),V=normalize(cameraPosition-vW);
 vec3 P=vP;vec3 e=normalize(vec3(P.z,0.,-P.x)+1e-5),n=cross(P,e);
 e=mat3(modelMatrix)*e;n=mat3(modelMatrix)*n;
 vec3 T=texture2D(tN,vU).rgb;vec2 b=(T.rg*2.-1.)*smoothstep(1.,.992,abs(P.y));
 vec3 M=texture2D(tM,vU).rgb;float land=smoothstep(.35,.65,M.b),edge=(M.g-.5)/8.;
 // weather creeps along its own slab and never crosses the cut
 vec2 fl=vec2(fb(P*9.+time*.02)-.5,fb(P*9.+40.-time*.02)-.5)*.0035;
 float cl=mix(M.r,texture2D(tM,vU+fl).r,.7)*smoothstep(-.012,.006,edge);
 float up=texture2D(tM,vU+vec2(dot(sun,e),dot(sun,n))*.0022).r;
 float mu=dot(N0,sun),day=smoothstep(-.10,.26,mu);
 vec3 c=texture2D(tC,vU).rgb;
 // fine ground detail that the texture can't hold, faded in as you get close
 float near=smoothstep(4.6,1.9,length(cameraPosition));float g1=fb(P*150.),g2=fb(P*520.);
 c=pow(c,vec3(1.22))*1.42;c*=1.+near*((g1-.5)*.75+(g2-.5)*.7)*land;
 b+=near*(vec2(fb(P*260.),fb(P*260.+9.))-.5)*.9*land;
 vec3 N=normalize(N0+(e*b.x+n*b.y)*1.3*(1.-cl*.75));float dl=max(dot(N,sun),0.)*smoothstep(-.06,.10,mu);
 float graze=smoothstep(.0,.5,mu);
 vec3 sunC=mix(vec3(1.25,.62,.38),vec3(1.28,1.2,1.1),graze);
 vec3 col=c*(sunC*dl*1.95+vec3(.012,.03,.032)*day)*(1.-up*.45*land);
 float cs=clamp(.94+.9*(cl-up)+(g1-.5)*.35*near,.5,1.35);
 col=mix(col,sunC*vec3(.98,1.02,1.02)*(max(mu,0.)*1.56+.05*day)*cs,min(cl*1.12,.97));
 // teal air thickens toward the lit limb
 float fr=pow(1.-max(dot(N0,V),0.),2.6);
 col=mix(col,vec3(.12,.66,.78)*day*1.1+col*.35,fr*.8*day);
 // night: fires and cities, plus faint starlight so land never fully vanishes
 float night=1.-smoothstep(-.12,.16,mu);
 vec3 L=texture2D(tL,vU).rgb;float fl2=.82+.18*sin(time*3.+h13(floor(P*160.))*40.);
 col+=L*L*5.5*night*fl2*(1.-cl*.55);col+=c*vec3(.010,.020,.019)*night*(1.-fr)*land+cl*night*vec3(.006,.012,.012);
 // chasms: Doom's light sits deep in some cracks
 float vein=smoothstep(.52,.80,fb(P*3.1+vec3(0.,time*.035,0.))),fork=pow(1.-abs(fb(P*24.+time*.09)*2.-1.),7.);
 float gap=(1.-land)*smoothstep(.004,-.02,edge);
 col+=vec3(.05,.95,.32)*gap*vein*(.10+.75*fork)*(.55+.45*sin(time*.8+P.x*9.));
 col+=vec3(.03,.42,.16)*(1.-smoothstep(0.,.014,abs(edge)))*vein*.32*(.35+.65*(1.-day));
 // the Pulse: a wave of green that rewrites the ground it crosses
 if(pulse>=0.){float a=acos(clamp(dot(P,pulseAt),-1.,1.)),w=a-pulse*3.4+fb(P*7.)*.5;float g=exp(-w*w*60.)+.35*exp(-max(-w,0.)*4.)*step(w,0.);col+=vec3(.08,1.,.36)*g*(.25+.9*fork+.3*land)*(1.-pulse);}
 // hover and selection
 float id=floor(texture2D(tI,vU).r*255.+.5);float on=max(step(abs(id-hot),.5)*hotA,step(abs(id-pick),.5));
 col+=on*land*(c*.16+vec3(.012,.02,.016));col+=on*vec3(.55,1.,.75)*(1.-smoothstep(.0,.0065,abs(edge)))*.7;
 col=col/(1.+col*.28);col=mix(col,col*col*(3.-2.*col),.35);
 gl_FragColor=vec4(col,1.);
 #include <colorspace_fragment>
}`;

export const AIR_VERTEX = 'varying vec3 vN,vW;void main(){vN=normalize(mat3(modelMatrix)*position);vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}';

export const AIR_FRAGMENT = /* glsl */ `varying vec3 vN,vW;void main(){vec3 V=normalize(cameraPosition-vW);
 vec3 d=-V;float b=dot(cameraPosition,d);float h=sqrt(max(dot(cameraPosition,cameraPosition)-b*b,0.))-1.;vec3 q=normalize(cameraPosition-d*b);
 float mu=dot(q,sun),lit=smoothstep(-.28,.45,mu),in_=smoothstep(-.03,.0,h);
 float wob=fb(q*5.+vec3(0.,time*.05,0.)),ray=fb(q*vec3(26.)+time*.12);
 vec3 c=vec3(.30,.95,1.)*exp(-max(h,0.)*150.)*lit*1.25;
 c+=vec3(.05,.62,.70)*exp(-max(h,0.)*48.)*lit*.22;
 c+=vec3(.04,.85,.22)*exp(-max(h-.008,0.)*(20.+26.*wob))*smoothstep(.30,.72,wob)*(.25+.75*ray)*smoothstep(-.75,.35,mu)*.46;
 gl_FragColor=vec4(c*in_*smoothstep(.155,.06,h),1.);
#include <colorspace_fragment>
}`;
