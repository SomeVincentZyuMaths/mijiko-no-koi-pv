#version 330
in vec2 uv;out vec4 frag;uniform int passid,version,palette,hasInk;uniform float tim,side,guard,focus,macro,fade;uniform vec2 resolution;uniform sampler2D art,words;
float hash(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
float noise(vec2 p){vec2 a=floor(p),b=fract(p);b=b*b*(3.-2.*b);return mix(mix(hash(a),hash(a+vec2(1,0)),b.x),mix(hash(a+vec2(0,1)),hash(a+1.),b.x),b.y);}
vec3 waterbg(vec2 p){vec3 base=palette==0?vec3(.045,.102,.131):palette==1?vec3(.040,.146,.155):palette==2?vec3(.143,.10,.157):vec3(.924,.877,.758);vec3 lit=palette==0?vec3(.12,.255,.275):palette==1?vec3(.13,.30,.275):palette==2?vec3(.29,.194,.248):vec3(.99,.945,.817);
 vec2 d=(p-vec2(.50+side*.23,.52))*vec2(1.60,1.);float pool=exp(-dot(d,d)*6.);float wash=noise(p*6.+vec2(.14*tim*.025,0.))*.44+noise(p*17.)*.10;vec3 c=mix(base,lit,.19+pool*.53+wash*.18);float v=dot(p-.5,p-.5);c-=v*(palette==3?.087:.06);
 // Sparse suspended grains, stable through the frame and well away from the letterforms.
 vec2 g=p*vec2(67,39)+vec2(.10*sin(tim*.065),tim*.012);vec2 id=floor(g),h=vec2(hash(id),hash(id+83.));vec2 dd=(fract(g)-(.16+.68*h))*vec2(1.,1.03);float dots=(1.-smoothstep(.02,.074,length(dd)))*smoothstep(.89,.985,hash(id+17.));c+=dots*(palette==3?-.10:.12);
 float artgrain=(hash(floor(p*resolution))-.5)*.022+(noise(p*vec2(280,140))-.5)*.014;return c+artgrain;}
void main(){if(passid==0){frag=vec4(version==5?waterbg(uv):vec3(.924,.846,.673),1.);return;}
 vec4 main=texture(art,uv);vec3 col=main.rgb;float space=side>0.?uv.x:1.-uv.x;
 if(version==4){float z=main.a*48.;float blur=macro>.5?clamp(abs(z-focus)*1.18,0.,4.3):clamp(abs(z-focus)*.35,0.,3.45);vec2 k=blur/resolution;col=col*.28+(texture(art,uv+k*vec2(1.,.10)).rgb+texture(art,uv+k*vec2(-.5,.86)).rgb+texture(art,uv+k*vec2(-.5,-.86)).rgb+texture(art,uv-k*vec2(1.,.10)).rgb+texture(art,uv+k*vec2(.5,.86)).rgb+texture(art,uv+k*vec2(.5,-.86)).rgb)*.12;
 float tooth=noise(uv*vec2(385,223))*.010;float centre=1.-smoothstep(.22,.48,abs(uv.y-.51));float wash=(1.-smoothstep(.34,.62,space+tooth))*(.20+guard*(.33+.43*centre));vec3 paper=mix(vec3(.927,.871,.753),vec3(.964,.915,.807),uv.y*.62+noise(uv*7.)*.24);col=mix(col,paper,wash);col+=(hash(floor(uv*resolution))-.5)*.032+(noise(uv*vec2(1080,135))-.5)*.012;col*=1.-.060*dot((uv-.5)*1.3,(uv-.5)*1.3);
 }else if(guard>.0){float mw=(1.-smoothstep(.455,.563,space))*guard;col=mix(col,waterbg(uv),mw*.99);}
 if(hasInk==1){vec4 w=texture(words,vec2(uv.x,1.-uv.y));col=mix(col,w.rgb,w.a);}
 frag=vec4(mix(vec3(.051,.068,.077),col,fade),1.);}
