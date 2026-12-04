#version 330
in vec3 pos,normal; in float material,variation;
uniform mat4 vp; uniform float tim;
out vec3 world,N; flat out int m; out float var,dist;
void main(){world=pos;m=int(material+.1);N=normal;var=variation;
 if(m==9){float hem=clamp((3.88-world.y)/2.3,0.,1.);world.x-=hem*hem*(.055+.075*sin(tim*1.15+world.z*1.7));world.z+=hem*.065*sin(tim*.74+world.y);}
 gl_Position=vp*vec4(world,1.);dist=gl_Position.w;}
