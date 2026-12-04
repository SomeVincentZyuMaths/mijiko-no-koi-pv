#version 330
in vec3 world,N; flat in int m; in float var,dist;
out vec4 frag;uniform float tim,evening,macro;uniform vec3 eye;uniform mat4 sunvp;uniform sampler2D shade;
float directSun(vec3 p,vec3 n){vec4 q=sunvp*vec4(p,1.);vec3 st=q.xyz*.5+.5;vec2 px=1./vec2(textureSize(shade,0));float sum=0.;float bias=.00043+.00062*(1.-abs(n.y));for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)sum+=step(st.z-bias,texture(shade,st.xy+vec2(i,j)*px*1.25).r);return sum/9.;}
float line(float x,float w){return 1.-smoothstep(w,w+max(fwidth(x),.0001),abs(x));}
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){vec2 a=floor(p),b=fract(p);b=b*b*(3.-2.*b);return mix(mix(hash(a),hash(a+vec2(1,0)),b.x),mix(hash(a+vec2(0,1)),hash(a+1.),b.x),b.y);}
const vec3 ink=vec3(.118,.134,.153), teal=vec3(.265,.355,.356),paper=vec3(.931,.875,.749), honey=vec3(.907,.686,.383);
void main(){vec3 p=world,n=normalize(N),V=normalize(eye-p);vec2 uv=abs(n.y)>.65?p.xz:(abs(n.x)>.65?p.zy:p.xy);
 float stripe=p.z*.91+p.x*.52+p.y*.28;float s=fract(stripe*.38+.09*sin(tim*.09));float sunlight=smoothstep(.016,.075,s)*(1.-smoothstep(.72,.79,s));
 float light=clamp(.50+.35*dot(n,normalize(vec3(.65,1.,.36)))+.20*sunlight,0.,1.);float stock=noise(uv*vec2(.8,1.9));vec3 c=paper;
 if(m==0){c=mix(vec3(.50,.535,.505),paper,.50+.45*sunlight);c*=.98+.038*stock;}
 if(m==1){float wood=.50+.38*light+.18*var; c=mix(vec3(.13,.13,.153),vec3(.76,.546,.327),wood);float vein=sin(uv.x*8.+noise(uv*vec2(.8,4.))*2.1+uv.y*32.);c-=vec3(.07,.047,.021)*smoothstep(.82,.98,vein)*.55;}
 if(m==2){c=mix(ink,vec3(.292,.286,.261),.32*light+.17*sunlight);}
 if(m==3)c=mix(vec3(.76,.72,.645),paper,.25+.72*light);
 if(m==4)c=mix(vec3(.34,.237,.18),vec3(.88,.699,.415),light*.93);
 if(m==5){c=mix(vec3(.147,.211,.213),vec3(.275,.365,.325),.46*sunlight+.31*stock);float chalk=0.;for(int i=0;i<3;i++){vec2 d=vec2((p.x+2.7-float(i)*.08)*.70,(p.y-2.18)*2.3);chalk+=line(length(d)-(.56+.07*float(i)),.009)*smoothstep(-.5,-.1,d.x);} c=mix(c,paper,.11*min(chalk,1.));}
 if(m==6)c=mix(vec3(.54,.154,.131),vec3(.73,.271,.18),light);
 if(m==7||m==14){float glint=sin(p.x*2.1-p.z*.81+.3);c=mix(vec3(.43,.60,.58),vec3(.86,.87,.727),.38+.32*glint+.19*light);if(abs(n.y)<.42)c=mix(teal,c,.49);if(m==14)c=mix(c,paper,.15);}
 if(m==8){vec3 refl=reflect(-V,n);float rim=pow(1.-abs(dot(n,V)),2.2);float sky=smoothstep(-.45,.45,refl.y);c=mix(vec3(.22,.39,.425),vec3(.88,.87,.72),sky);float rings=line(length((refl.xy-vec2(-.22,.36))*vec2(.78,1.4))-.47,.018);c=mix(c,vec3(.88,.63,.36),rings*.9);float pane=smoothstep(.21,.26,refl.x)*(1.-smoothstep(.63,.68,refl.x))*smoothstep(.16,.21,refl.y)*(1.-smoothstep(.74,.80,refl.y));pane*=1.-.85*line(refl.x-.415,.025);pane*=1.-.86*line(refl.y-.44,.018);c=mix(c,vec3(.998,.948,.765),pane);c=mix(c,ink,.70*rim);float gleam=pow(max(0.,dot(refl,normalize(vec3(-.46,.68,.57)))),34.);c+=vec3(.30,.24,.12)*gleam;}
 if(m==9)c=mix(vec3(.59,.62,.55),vec3(.989,.94,.79),.51+.35*cos(var*9.*3.1416)+.11*sunlight);
 if(m==10){float z=p.z;float h=p.y;float ridge=1.42+.25*sin(z*.85)+.16*sin(z*1.73);c=mix(vec3(.94,.76,.48),vec3(.91,.855,.69),clamp((h-1.)*.39,0.,1.));float distant=1.-smoothstep(ridge+.25,ridge+.27,h);c=mix(c,vec3(.61,.61,.50),distant);c=mix(c,teal,(1.-smoothstep(ridge,ridge+.018,h))*.78);float tile=fract(z*.50);float roof=1.30+.32*(1.-abs(tile*2.-1.));c=mix(c,ink,(1.-smoothstep(roof,roof+.015,h))*.85);float sun=1.-smoothstep(.43,.452,length(vec2(z+3.9,h-2.69)));c=mix(c,vec3(1.,.91,.60),sun);float cloud=line(h-3.22-.05*sin(z*1.3),.018)*smoothstep(.45,.76,sin(z*.7));c=mix(c,paper,cloud*.76);}
 if(m==12){float u=(p.x+6.2)/.48;float seam=line(fract(u)-.5,.014);float end=line(fract((p.z+3.4*hash(vec2(floor(u+.5),9.)))/3.55)-.5,.0025);float streak=smoothstep(.86,.98,sin(p.x*32.+noise(p.xz*vec2(3.5,.8))*3.));c=mix(vec3(.49,.455,.397),vec3(.852,.73,.552),sunlight*.78+.11*stock);c=mix(c,teal,max(seam,end)*.53+streak*.046);}
 if(m==10){float z=p.z,h=p.y;float ridge=1.40+.15*sin(z*.69);float chimney=step(abs(fract(z*.47)-.31),.024)*(1.-smoothstep(1.49,1.532,h));c=mix(c,ink,chimney*.7);float wave=line(h-(2.03-.13*cos(z*.43)),.009)+line(h-(2.14-.13*cos(z*.43)),.006);c=mix(c,teal,min(wave*.68,1.));float tree=abs(sin(z*1.2+.7));float crown=1.2+.56*pow(tree,7.)+.047*sin(z*19.);c=mix(c,vec3(.22,.294,.28),(1.-smoothstep(crown,crown+.018,h))*.73);}
 if(m==15)c=mix(vec3(.827,.749,.57),paper,light);
 if(m!=10&&m!=8){float sun=directSun(p,n);c=mix(c*vec3(.63,.69,.77)+vec3(.021,.023,.026),c*vec3(1.055,1.018,.952),sun);}
 // Crosshatch in surface coordinates, with derivative attenuation instead of flickering distant grids.
 float hatch=uv.x*22.+uv.y*18.;float h=(1.-smoothstep(.07,.26,abs(fract(hatch)-.5)))*(1.-smoothstep(.18,.53,fwidth(hatch)));
 if(m!=8&&m!=10)c*=1.-.09*h*(1.-sunlight*.75);float fog=(1.-exp(-.018*max(0.,dist-3.)))*.64;c=mix(c,vec3(.87,.802,.665),fog);
 vec3 dusk=mix(vec3(.105,.149,.193),vec3(.814,.774,.684),dot(c,vec3(.24,.65,.11)));dusk=mix(dusk,c*vec3(.78,.79,.91)+vec3(.012,.018,.048),.28);c=mix(c,dusk,evening*.91);frag=vec4(c,clamp(dist/48.,.004,1.));}
