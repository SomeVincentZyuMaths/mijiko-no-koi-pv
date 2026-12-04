#version 330
in vec2 uv;out vec4 frag;uniform sampler2D art,words,cel,gesture;uniform float tim,focus,tilt,nearby,drift,opac,handAlpha,scaleC,camX,camY;uniform int mode;
const vec3 ink=vec3(.104,.122,.135),chalk=vec3(.967,.962,.939),mist=vec3(.73,.849,.85),metal=vec3(.37,.40,.403);
float aa(float d){return 1.-smoothstep(-.00085,.00085,d);} float line(float d,float w){return aa(abs(d)-w);}float circ(vec2 p,float r){return aa(length(p)-r);}float stroke(vec2 p,vec2 a,vec2 b,float w){vec2 d=b-a;return aa(length(p-a-d*clamp(dot(p-a,d)/dot(d,d),0.,1.))-w);}
float hash(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
vec3 optical(vec2 st){
 vec2 p=(st-vec2(.752,.495))*vec2(1.77778,1.);p+=vec2(drift*.036,tilt*.12);float rad=.451+.048*nearby;float r=length(p);float a=atan(p.y,p.x);
 vec3 outer=mix(ink,vec3(.165,.185,.19),.4+.19*cos(st.y*4.+st.x*5.));
 // Machined outer rim and an off-centre glass bevel; no numbers or overlay reticle.
 vec3 c=mix(outer,vec3(.36,.38,.374),circ(p,rad+.038));c=mix(c,ink,circ(p,rad+.029));c=mix(c,metal,line(r-rad-.016,.0017)*smoothstep(-.6,.8,sin(a-.7)));c=mix(c,mist,line(r-rad,.0035)*(.5+.45*cos(a+1.)));
 vec2 q=p/rad;float wet=tilt*.18+.02*sin(tim*.66);float surface=-.42+wet+.12*q.x+.021*sin(q.x*5.+tim*.93);float below=1.-smoothstep(surface-.015,surface+.015,q.y);vec2 f=q+vec2(drift*.11+.036*sin(q.y*8.+tim*.7)*below,tilt*.50);float sl=f.x+.41*f.y;
 vec3 scene=mix(vec3(.755,.766,.745),chalk,smoothstep(-.82,-.71,sl));scene=mix(scene,vec3(.897,.899,.866),smoothstep(.43,.49,sl));
 // Slender wires and the sloping roof beyond the window. The optic can approach without dragging the room.
 float roof=-.18+.22*f.x+.036*floor((f.x+1.)*3.);scene=mix(scene,metal,.47*aa(f.y-roof));scene=mix(scene,ink,.49*line(f.y-(.38-.06*f.x*f.x),.004));
 float sash=min(abs(sl+.60),abs(sl-.53));scene=mix(scene,metal,aa(sash-.025));scene=mix(scene,ink,aa(sash-.013));scene=mix(scene,metal,aa(abs(f.y+.25-.09*f.x)-.026));
 // An eye behind the objective briefly meets the narrator. Lashes, lid, pupil and a missed reflection.
 vec2 e=(q-vec2(.08+.13*drift,.18+.28*tilt))/(.79+.25*nearby);float arch=1.-pow(min(abs(e.x)/.58,1.),1.48);float aperture=aa(abs(e.x)-.58)*aa(e.y-.17*arch)*aa(-e.y-.115*arch);float presence=nearby*(1.-smoothstep(187.2,188.7,tim));float veil=smoothstep(.055,.34,e.y-.15*arch+.10*e.x);scene=mix(scene,vec3(.33,.35,.347),veil*presence*.57);float crease=line(e.y-.205*arch-.058+.035*e.x,.005)*aa(abs(e.x)-.47);scene=mix(scene,ink,crease*presence*.67);vec3 eye=mix(chalk,metal,circ(e-vec2(.012,.028),.142));eye=mix(eye,ink,circ(e-vec2(.012,.028),.083));eye=mix(eye,chalk,circ(e-vec2(-.035,.075),.025));scene=mix(scene,eye,aperture*presence);scene=mix(scene,ink,line(e.y-.17*arch,.012)*aa(abs(e.x)-.59)*presence);
 scene=mix(scene,mist,below*.57);scene=mix(scene,ink,line(q.y-surface,.006)*.80);scene=mix(scene,vec3(1.),line(q.y-surface+.021,.005)*.94);
 for(int i=0;i<9;i++){float j=float(i);vec2 b=vec2(-.9+fract(j*.372+.043*tim)*1.8,-.59-.22*sin(j*49.1+tim*.21));scene=mix(scene,metal,line(length(q-b)-(.009+.005*cos(j)),.003)*below*.61);}
 scene=mix(scene,ink,pow(clamp(length(q),0.,1.),9.)*.29);c=mix(c,scene,circ(p,rad-.006));
 // Foreground: the observer's paired, plumose swimming antennae. Only these dissolve.
 float br=0.;for(int k=0;k<2;k++){float s=k==0?-1.:1.;vec2 root=vec2(.17+s*.13,-.56);vec2 last=root;for(int j=1;j<=10;j++){float v=float(j)/10.;vec2 tip=root+vec2(s*(.26*v+.057*v*v)+.019*sin(tim*1.2+v*3.)*v,.49*v-.15*v*v+.016*sin(v*3.+tim)*v);br=max(br,stroke(p,last,tip,.0037-.0018*v));if(j>2){br=max(br,stroke(p,tip,tip+vec2(s*(.025+.036*v),.019+.03*v),.0015));br=max(br,stroke(p,tip,tip+vec2(-s*.026,.05),.0012));}last=tip;}}
 return mix(c,mist,br*(1.-smoothstep(201.19,202.77,tim))*.95);}
vec3 stage(vec2 st){vec2 p=st;p.x+=camX*.38;p.y+=camY*.21;vec3 c=chalk;float x=p.x-.05*p.y;float area=smoothstep(.41,.48,x);vec3 bg=mix(chalk,vec3(.883,.894,.875),smoothstep(.71,1.02,p.x+.23*p.y));// Dry leaves and stems outside the sash: shapes stay in the far parallax plane.
 vec2 garden=vec2(p.x+.003*sin(tim*.53),p.y);float twig=0.;for(int j=0;j<3;j++){float i=float(j);vec2 o=vec2(1.045-i*.023,.68+i*.092),end=o+vec2(-.157+i*.025,.109);twig=max(twig,stroke(garden,o,end,.0011));for(int k=1;k<6;k++){float h=float(k)/6.,side=mod(float(k),2.)*2.-1.;vec2 leaf=mix(o,end,h);vec2 l=garden-leaf;float a=l.x-.47*side*l.y;float b=l.y+.47*side*l.x;twig=max(twig,aa(length(vec2(a/.012,b/.0037))-1.));}}bg=mix(bg,metal,twig*.54);
 float w=min(abs(x-.677),abs(x-.918));bg=mix(bg,metal,aa(w-.006));bg=mix(bg,chalk,aa(abs(w-.013)-.002));bg=mix(bg,metal,aa(abs(p.y-.49-.055*x)-.005));float sill=.28+.075*x;bg=mix(bg,vec3(.69,.70,.678),aa(p.y-sill));bg=mix(bg,ink,aa(abs(p.y-sill)-.005));bg=mix(bg,vec3(.9,.9,.866),aa(p.y-sill+.025));c=mix(c,bg,area);
 vec2 cp=(vec2(st.x*1.77778,1.-st.y)-vec2(1.265+camX,.59+camY))/scaleC/vec2(.70,1.05)+.5;
 if(all(greaterThanEqual(cp,vec2(0.)))&&all(lessThanEqual(cp,vec2(1.)))){vec4 a=texture(cel,cp),b=texture(gesture,cp);c=mix(c,a.rgb,a.a*opac);c=mix(c,b.rgb,b.a*handAlpha);}return c;}
void main(){vec3 c;if(mode==0){vec4 a=texture(art,uv);vec2 k=vec2(1./1920.,1./1080.)*min(5.,abs(a.a*48.-focus)*1.7);c=a.rgb*.28;for(int j=0;j<6;j++){float ang=float(j)*1.0472;c+=texture(art,uv+k*vec2(cos(ang),sin(ang))).rgb*.12;}float wash=(1.-smoothstep(.26,.565,uv.x))*(.79+.17*(1.-smoothstep(.28,.51,abs(uv.y-.53))));c=mix(c,chalk,wash);}else c=mode==1?optical(uv):stage(uv);
 c+=(hash(floor(uv*vec2(1920,1080)))-.5)*.013;vec4 l=texture(words,vec2(uv.x,1.-uv.y));frag=vec4(mix(c,l.rgb,l.a),1.);}
