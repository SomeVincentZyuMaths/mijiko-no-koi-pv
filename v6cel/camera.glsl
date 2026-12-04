uniform vec2 focus, dest, travel, localShift, pivot;
uniform float zoom, localScale, roll;
const vec2 sheet=vec2(1672.,941.), center=sheet*.5;
const float focal=1420.;
// Register each cel/vertex at its own depth to the neutral drawing. Moving the
// physical camera parallel to the set then produces differential occlusion.
vec4 project(vec3 p){
    p.xy=(p.xy-pivot)*localScale+pivot+localShift;
    float d=1.-p.z/focal;
    vec2 world=(p.xy-center)*d;
    vec2 q=((world-travel)/d+travel+center-focus)*zoom;
    float co=cos(roll),si=sin(roll);q=mat2(co,si,-si,co)*q+dest;
    return vec4((q/sheet*2.-1.)*vec2(1.,-1.)*d,(-p.z/1000.)*d,d);
}
