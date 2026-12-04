#version 330
in vec3 world,N; flat in int m; in float var,dist;
out vec4 frag;uniform float tim;uniform vec3 eye;uniform mat4 sunvp;uniform sampler2D shade;
const vec3 paper=vec3(.966,.961,.939),ink=vec3(.116,.143,.158),porcelain=vec3(.81,.825,.818),glass=vec3(.62,.819,.833),tag=vec3(.709,.683,.596);
float edge(float v,float w){return 1.-smoothstep(w,w+max(fwidth(v),.0001),abs(v));}
float shadow(vec3 p,vec3 n){vec3 q=(sunvp*vec4(p,1.)).xyz*.5+.5; float sum=0.;for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)sum+=step(q.z-.00072,texture(shade,q.xy+vec2(i,j)/1200.).r);return sum/9.;}
void main(){vec3 p=world,n=normalize(N),v=normalize(eye-p);float sh=shadow(p,n),light=dot(n,normalize(vec3(.72,1.,.39)))*.5+.5;vec3 c=paper;
if(m==1)c=mix(vec3(.55,.568,.563),vec3(.91,.901,.862),.37+.45*light+.12*var);
if(m==2)c=mix(ink,vec3(.28,.30,.308),.4*light);
if(m==3)c=(abs(p.x+1.50)<.4&&abs(p.y-.11)<.025)?tag:paper;
if(m==4)c=vec3(.39,.407,.402);if(m==5)c=mix(ink,vec3(.27,.3,.302),light);
if(m==6)c=vec3(.974,.855,.61);
if(m==7||m==14){c=abs(n.y)<.45?glass*.81:mix(porcelain,glass,.24+.16*cos(p.x*1.9+p.z));if(m==14)c=mix(c,paper,.22);}
if(m==8){vec3 r=reflect(-v,n);float rim=pow(1.-abs(dot(v,n)),2.2);c=mix(glass*.86,paper,smoothstep(-.6,.98,r.y));float pane=smoothstep(-.36,-.32,r.x)*(1.-smoothstep(.46,.51,r.x))*smoothstep(-.31,-.26,r.y)*(1.-smoothstep(.64,.69,r.y));pane*=1.-edge(r.x-.05,.018);pane*=1.-edge(r.y-.18,.028);float refl=1.-smoothstep(186.8,189.,tim);c=mix(c,vec3(1.),pane*refl);c=mix(c,ink,.67*rim);c=mix(c,glass*.64,edge(r.y+.36,.018)*refl*.7);}
if(m==9)c=mix(vec3(.77,.79,.785),paper,.53+.41*cos(var*28.27));
if(m==10){float ridge=1.45+.15*sin(p.z*.85)+.08*sin(p.z*2.3);c=mix(vec3(.57,.60,.596),paper,smoothstep(ridge,ridge+.018,p.y));c=mix(c,ink,.52*edge(p.y-2.18+.12*cos(p.z*.44),.007));}
if(m==12){float seam=edge(fract((p.x+6.2)/.48)-.5,.009);c=mix(porcelain,ink,seam*.27);}
if(m==15)c=paper;if(m!=10&&m!=8)c*=mix(vec3(.72,.746,.76),vec3(1.01),sh)*(.84+.16*light);
c=mix(c,paper,min(.12,max(0.,dist-6.)*.009));frag=vec4(c,clamp(dist/48.,.001,1.));}
