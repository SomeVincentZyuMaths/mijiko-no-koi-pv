#version 330
in vec2 uv;out vec4 frag;uniform sampler2D art,words;uniform float focus,wash,fade,alpha,dx;uniform int card;uniform vec3 reveal;
void main(){vec4 a=texture(art,uv);vec2 px=1./vec2(textureSize(art,0));vec2 k=px*min(4.3,abs(a.a*48.-focus)*1.42);vec3 c=.28*a.rgb;for(int j=0;j<6;j++){float rad=float(j)*1.0472;c+=texture(art,uv+k*vec2(cos(rad),sin(rad))).rgb*.12;}
 float paper=(1.-smoothstep(.29,.57,uv.x))*(.84+.14*(1.-smoothstep(.24,.52,abs(uv.y-.53))));c=mix(c,vec3(.966,.959,.936),paper*wash);
 vec2 top=vec2(uv.x-dx*px.x,1.-uv.y);float row=1.;if(card==1&&top.y>.571)row=reveal.x;
 if(card==2){row=top.y<.47?reveal.x:(top.y<.565?reveal.y:reveal.z);top.x-=(row-1.)*6.*px.x;}
 vec4 w=texture(words,top);c=mix(c,w.rgb,w.a*alpha*row);frag=vec4(mix(vec3(.078,.091,.098),c,fade),1.);}
