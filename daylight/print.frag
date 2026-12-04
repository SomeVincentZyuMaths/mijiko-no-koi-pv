#version 330
in vec2 uv;out vec4 frag;uniform sampler2D art,words;uniform float focus,letterAlpha,wash,fade;
void main(){vec4 a=texture(art,uv);vec2 k=vec2(1./1920.,1./1080.)*min(5.,abs(a.a*48.-focus)*1.7);vec3 c=a.rgb*.28;for(int i=0;i<6;i++){float ang=float(i)*1.0472;c+=texture(art,uv+k*vec2(cos(ang),sin(ang))).rgb*.12;}
float l=(1.-smoothstep(.26,.565,uv.x))*(.79+.17*(1.-smoothstep(.28,.51,abs(uv.y-.53))));c=mix(c,vec3(.967,.962,.939),l*wash);vec2 p=floor(uv*vec2(1920,1080));c+=(fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))))-.5)*.012;vec4 w=texture(words,vec2(uv.x,1.-uv.y));frag=vec4(mix(vec3(.078,.091,.098),mix(c,w.rgb,w.a*letterAlpha),fade),1.);}
