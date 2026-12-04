// Parameterized in metres; pos=(cloth width, distance down from rail, panel index).
float breath(float x){return smoothstep(0.,1.6,x)*(1.-smoothstep(1.6,4.6,x));}
vec3 linen(vec3 uvk,float t){float u=uvk.x,v=uvk.y,k=uvk.z;float p=k*1.713;
 float width=.90+.11*sin(p+.4);float z=-7.90+4.2*k+width*u;
 float gather=u*5.+.092*sin(6.283*u+p)*sin(3.14159*u);float waves=6.283*gather;
 float fold=sin(waves+.17*v*sin(4.3*u+p));float amp=.037+.014*v+.009*sin(9.*u+p);
 float w=smoothstep(.34,1.,v);float local=t-.34*k-.26*u-.32*v;
 float gust=breath(local-86.)+.65*breath(local-139.)+.48*breath(local-228.);
 float dx=gust*w*(.092+.034*sin(3.1*u+p));float dz=gust*w*(.033+.015*u);
 return vec3(5.83+amp*fold-.018*v*v-dx,3.88-2.18*v-.014*pow(sin(3.14159*5.*u),2.)*(1.-v)+v*(.023*cos(5.4*u+p)+.013*fold)+dx*.065,z+(u-.5)*.08*v+dz);}
