in vec4 tint;
in vec2 st;
out vec4 frag;
void main(){frag=vec4(tint.rgb,tint.a*(1.-smoothstep(.34,1.,dot(st,st))));}
