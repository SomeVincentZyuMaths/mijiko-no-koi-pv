#version 330
in vec4 spec; // curve progress, contour index, family, side of the stroke
uniform mat4 vp;uniform vec2 resolution;uniform float tim,breath;uniform int form,ivory;uniform vec3 eye;
out float across, opacity, warmth, inner, rim;
const float tau=6.2831853, pi=3.14159265;
vec3 contour(float a,float q,int fam){
 float h=a*tau;float b=fam==1||fam==3||fam==5?1.:-1.;float th=q*pi;float r=sin(th);float z=cos(th);float tt=tim*.28;
 // Two capillary surfaces on opposite sides of the same axial plane.
 if(form==0||form==1){float fl=.08*sin(3.*h+z*3.+tt)+.038*cos(5.*h-z*2.);float R=r*(1.+fl)*(.92+.08*z);float y=z*(form==0?1.04:1.17);float x=R*cos(h),zz=R*sin(h)*.67;float twist=.28*y+.20*sin(tt*.32);
   vec3 p=vec3(x*cos(twist)-zz*sin(twist),y,zz*cos(twist)+x*sin(twist));p.x+=.21*y+.11*y*y;
   if(fam==1||fam==3||fam==5){p*=.67;p.y-=.035;p.x+=.055;}
   return p;}
 if(form==2||form==3){float rad=.014+1.02*pow(q,.82);float ripple=(.085*sin(h*3.-2.2*q+tt*.37)+.098*cos(2.*h+.65))*q;float amp=.25+.30*(1.-q*q);float scale=form==3?1.10:1.;float curl=.26*q*q*sin(2.*h+1.2*q+tt*.24);
   return vec3((rad+ripple)*cos(h)*scale+.11*q*q, .88*(rad+ripple)*sin(h)+.095*sin(h*2.+tt*.36)*q, b*(.125+amp*(1.-q))+.26*cos(h+.3)*q+curl);}
 if(form==4){float v=q*2.-1.;float r=.28+.67*pow(abs(v),1.78)+.08*sin(h*3.+2.*v+tt)*abs(v);float cx=.21*sin(2.7*v+.34),cz=.09*sin(3.14*v);return vec3(cx+r*cos(h),v*1.06+.07*sin(h)*abs(v),cz+r*.73*sin(h));}
 if(form==5){float u=q;float ang=(a-.5)*2.44;float x=(a-.5)*2.55;float zz=(u-.5)*1.60;float y=.52*sin(2.4*x+1.45*zz+tt*.46)*(.66+.28*cos(3.*zz))+.18*x*x-.17+ .13*sin(4.1*zz-.8*x);if(b>0.){y-=.12;zz+=.04;}return vec3(x,y,zz);}
 if(form==6){float r=.10+1.09*q;float y=b*(.11+.32*(1.-q*q));return vec3(r*cos(h),y+.19*cos(h+.4)*q,r*.78*sin(h));}
 if(form==7){float v=q*1.95-.96;float rr=.30+.54*(1.-q)+.19*cos(q*tau)+.075*sin(4.*h-q*3.+tt*.45);return vec3(rr*cos(h)+.16*v,v,rr*sin(h)*.85);}
 float rr=.055+q*1.25;float damp=form==9?.18:.36;float w=damp*sin(8.*rr-tt*1.3)*exp(-1.22*rr);return vec3(rr*cos(h),w+.045*rr*rr*sin(3.*h+tt*.45),rr*.85*sin(h));}

vec3 point(float a,float q,int fam){
 if(fam==2||fam==3){if(form==5)return contour(q,a,fam);return contour(q,a,fam);}
 if(fam==4||fam==5){float Q=(form==2||form==3||form==6)?.96:(form==4?.5:.52+.07*sin(tim*.32));if(form>=8)Q=.66;return contour(a,Q,fam);}
 if(fam==6){ // Slender tangible edge of the long coverslip, never an interface frame.
   float d=a*4.;vec2 p=d<1.?mix(vec2(-1.16,-.93),vec2(1.16,-.93),d):d<2.?mix(vec2(1.16,-.93),vec2(1.16,.93),d-1.):d<3.?mix(vec2(1.16,.93),vec2(-1.16,.93),d-2.):mix(vec2(-1.16,.93),vec2(-1.16,-.93),d-3.);return vec3(p.x,p.y,p.x*.15+q*.033-.016);}
 return contour(a,q,fam);}
void main(){float a=spec.x,q=spec.y;int fam=int(spec.z+.1);float side=spec.w;bool dual=(form==0||form==1||form==2||form==3||form==5||form==6);
 bool hide=((fam==1||fam==3||fam==5)&&!dual)||(fam==6&&form!=2&&form!=3&&form!=6)||(fam==2&&form>=8)||(fam==0&&form==9&&q<.48);
 if(hide){gl_Position=vec4(3.,3.,0.,1.);across=opacity=warmth=inner=rim=0.;return;}
 vec3 p=point(a,q,fam);vec3 pA=point(max(0.,a-.0011),q,fam),pB=point(min(1.,a+.0011),q,fam);
 vec4 c=vp*vec4(p,1.),l=vp*vec4(pA,1.),r=vp*vec4(pB,1.);vec2 tangent=(r.xy/r.w-l.xy/l.w)*resolution;float ln=max(.0001,length(tangent));vec2 normal=vec2(-tangent.y,tangent.x)/ln;
 float front=clamp(.50+.46*dot(p,normalize(eye)),.02,1.);bool gold=fam==4;float w=gold?3.60:(fam==5?1.65:(fam<=1?1.88:1.30));if(fam==6)w=1.55;w*=resolution.y/1080.;float radius=max(.83,w*.52+.56);
 gl_Position=c;gl_Position.xy+=normal*side*radius*2./resolution*c.w;
 across=side;inner=clamp(1.-.89/radius,0.,.86);warmth=gold?1.:(fam==5?.65:0.);rim=front;
 opacity=gold?.99:(fam==0?.32+.51*front:(fam==1?.13+.28*front:(fam==6?.27:.11+.19*front)));if(form>=8&&fam==0)opacity*=.62+.38*pow(sin(q*19.+tim*.18),2.);if(form==9&&!gold)opacity*=1.-smoothstep(235.,241.,tim);opacity*=.97+.03*breath;}
