#version 330
in float across,opacity,warmth,inner,rim;uniform int ivory;out vec4 frag;
void main(){float a=(1.-smoothstep(inner,1.,abs(across)))*opacity;if(a<.025)discard;vec3 c=ivory==1?mix(vec3(.24,.33,.32),vec3(.39,.34,.28),rim):mix(vec3(.44,.65,.66),vec3(.967,.907,.734),rim);vec3 hot=ivory==1?vec3(.61,.22,.18):vec3(1.,.61,.51);frag=vec4(mix(c,hot,warmth),a);}
