#version 330
in vec3 world,N;in vec2 fabric;flat in int m;in float var,dist;
out vec4 frag;uniform float tim;uniform int macro;uniform vec3 eye;uniform mat4 sunvp;uniform sampler2D shade,clothShade,behind;
const vec3 paper=vec3(.959,.951,.927),ink=vec3(.121,.143,.153),cold=vec3(.49,.712,.727);
const vec2 disk[12]=vec2[](vec2(.13,.14),vec2(-.34,.15),vec2(.02,-.40),vec2(.46,-.29),vec2(-.30,-.52),vec2(.26,.59),vec2(-.61,.44),vec2(.74,.22),vec2(-.78,-.11),vec2(.64,-.65),vec2(-.17,.87),vec2(-.49,-.78));
float rule(float v,float w){return 1.-smoothstep(w,w+max(fwidth(v),.00015),abs(v));}
float random(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
float noise(vec2 p){vec2 a=floor(p),u=fract(p);u=u*u*(3.-2.*u);return mix(mix(random(a),random(a+vec2(1,0)),u.x),mix(random(a+vec2(0,1)),random(a+1.),u.x),u.y);}
float shadows(vec3 p,vec3 n){
 vec3 q=(sunvp*vec4(p,1.)).xyz*.5+.5;float z=q.z-(.00026+.00037*(1.-abs(n.y)));vec2 px=1./vec2(textureSize(shade,0));float block=0.,count=0.;
 for(int i=0;i<8;i++){float b=texture(shade,q.xy+disk[i]*px*5.5).r;if(b<z){block+=b;count+=1.;}}
 float gap=count>0.?max(0.,(z-block/count)*54.):0.;float radius=clamp(1.+gap*(macro==1?14.:4.2),1.,12.);float s=0.;
 for(int i=0;i<12;i++){float d=texture(shade,q.xy+disk[i]*px*radius).r;s+=smoothstep(z-.00010,z+.00010,d);}return s/12.;}
float facing(vec3 n,vec3 v){return pow(1.-clamp(abs(dot(n,v)),0.,1.),3.);}
void main(){vec3 p=world,n=normalize(N),v=normalize(eye-p),l=normalize(vec3(1.,.50,.36));float f=facing(n,v);vec3 c;
 if(m==10){float y=p.y,z=p.z;float farRidge=1.64+.105*sin(z*.73)+.075*cos(z*1.17),ridge=1.44+.13*sin(z*.85)+.064*sin(z*2.30);c=mix(vec3(.993,.974,.925),vec3(.87,.914,.928),smoothstep(1.6,4.2,y));c=mix(c,vec3(.775,.800,.784),1.-smoothstep(farRidge-.007,farRidge+.012,y));c=mix(c,vec3(.616,.657,.651),1.-smoothstep(ridge-.01,ridge+.018,y));c=mix(c,vec3(.41,.46,.468),rule(y-2.18+.12*cos(z*.44),.005)*.55);}
 else if(m==9){
   // True transmission: read the previously resolved opaque room at this exact camera.
   vec2 uv=gl_FragCoord.xy/vec2(textureSize(behind,0));vec2 px=1./vec2(textureSize(behind,0));
   vec3 bg=texture(behind,uv).rgb*.22;for(int i=0;i<6;i++)bg+=texture(behind,uv+disk[i]*px*11.).rgb*.13;
   float u=fabric.x,h=fabric.y;float doubleHem=max(1.-smoothstep(.018,.027,1.-h),max(1.-smoothstep(.008,.019,min(u,1.-u)),1.-smoothstep(.053,.069,h)));
   float top=exp(-h*20.)*(.35+.65*pow(max(0.,cos(u*31.416)),6.));float fold=clamp(.5+.49*dot(n,normalize(vec3(-.48,.18,.86))),0.,1.);
   float transmit=mix(.18,.40,fold)*(1.-.69*doubleHem);vec3 ivory=mix(vec3(.727,.745,.729),vec3(.972,.962,.925),fold);ivory-=.078*top+.040*doubleHem;
   c=mix(ivory,bg,transmit);float seam=rule(h-.023,.0008)+rule(h-.055,.0008);c-=.040*min(seam,1.);c+=.019*f;}
 else if(m==8){
   vec3 r=reflect(-v,n);float fres=pow(1.-abs(dot(n,v)),2.30);float sky=smoothstep(-.71,.76,r.y);
   c=mix(vec3(.45,.645,.657),vec3(.968,.958,.919),sky);float horizon=exp(-12.*abs(r.y+.27));c+=.045*horizon;
   float pane=smoothstep(-.36,-.315,r.x)*(1.-smoothstep(.46,.51,r.x))*smoothstep(-.31,-.263,r.y)*(1.-smoothstep(.64,.687,r.y));pane*=1.-rule(r.x-.05,.016);pane*=1.-rule(r.y-.18,.024);
   float refl=1.-smoothstep(187.99,189.26,tim);c=mix(c,vec3(.999,.996,.970),pane*refl);c=mix(c,vec3(.204,.327,.347),fres*.86);c+=vec3(.092,.104,.098)*pow(max(0.,dot(r,normalize(vec3(-.50,.76,.47)))),49.)*refl;}
 else{
   float sh=shadows(p,n),ndl=max(0.,dot(n,l)),hemi=n.y*.5+.5;float key=mix(.78,1.01,sh)*(.81+.11*hemi+.08*ndl);float spec=pow(max(0.,dot(n,normalize(v+l))),34.);c=paper;
   if(m==0)c=mix(vec3(.82,.828,.812),paper,.30+.53*hemi+.16*noise(p.xz*.45+p.y*.16));
   if(m==1){vec2 uv=abs(n.y)>.7?p.xz:p.xy;float grain=noise(uv*vec2(2.3,53.))*.62+noise(uv*vec2(.62,19.))*.38;c=mix(vec3(.698,.685,.620),vec3(.875,.860,.795),.27+.44*grain+.16*var);c+=spec*.025;}
   if(m==2||m==4){c=m==2?vec3(.155,.184,.194):vec3(.395,.419,.419);c+=vec3(.133,.145,.143)*(spec+.31*f)+.037*max(n.y,0.);}
   if(m==3)c=macro==1&&abs(p.x+1.5)<.4&&abs(p.y-.11)<.025?vec3(.771,.738,.631):paper;
   if(m==5)c=mix(vec3(.174,.216,.222),vec3(.245,.278,.275),.64*hemi+.28*noise(p.xy*1.1));
   if(m==6)c=vec3(.91,.818,.577);
   if(m==7||m==14){float face=smoothstep(.55,.91,abs(n.y));c=mix(vec3(.430,.670,.688),vec3(.840,.889,.870),face);c+=.046*f+.05*spec;}
   if(m==12){float seam=rule(fract((p.x+6.2)/.48)-.5,.008);c=mix(vec3(.782,.798,.782),vec3(.53,.562,.554),.36*seam+.06*noise(p.xz));}
   if(macro==0){vec3 q=(sunvp*vec4(p,1.)).xyz*.5+.5;float vis=0.;for(int i=0;i<4;i++)vis+=step(q.z-.001,texture(clothShade,q.xy+disk[i]*.0024).r);key*=mix(.89,1.,vis*.25);}
   c*=key;c=mix(c,c*vec3(.98,.999,1.02),1.-sh);
 }
 c=mix(c,paper,min(.11,max(0.,dist-6.)*.008));frag=vec4(c,clamp(dist/48.,.001,1.));}
