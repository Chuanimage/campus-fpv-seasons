// First pass at half width and height. Second pass preserves full detail at low velocity.
uniform sampler2D screenTex, depthTex, trailTex;
uniform mat4 back;
uniform float blurPass;
in vec2 uv;
out vec4 frag;

vec2 trail(vec2 p) {
    float depth = texture(depthTex, p).r;
    vec4 prior = back * vec4(p * 2. - 1., depth * 2. - 1., 1.);
    if (prior.w <= .001) return vec2(0.);
    // Previous pose is exactly 1/60 s back. Expose for half the interval.
    vec2 motion = .5 * (p - .5 - .5 * prior.xy / prior.w);
    return motion * min(1., .04 / max(1e-7, length(motion)));
}

vec3 grade(vec3 c) {
    c = (c - .45) * 1.115 + .445;
    c = mix(vec3(dot(c, vec3(.26,.62,.12))), c, 1.015);
    c = min(c, vec3(.67)) + .37 * (1. - exp(-max(c - .67, vec3(0.)) * 3.2));
    c = mix(c, vec3(.116,.169,.253), .036);
    return c * (1.035 - .268 * dot(uv - .5, uv - .5));
}

void main() {
    vec2 size = vec2(textureSize(screenTex,0));
    if (blurPass > .5) {
        vec2 delta = trail(uv);
        float blend = smoothstep(.75, 3.5, length(delta * size));
        vec3 c = textureLod(screenTex, uv, 0.).rgb;
        if (blend > .001) {
            for (int i = 1; i <= 4; ++i) {
                vec2 d = delta * (float(i) * .125);
                c += textureLod(screenTex, uv + d, 0.).rgb;
                c += textureLod(screenTex, uv - d, 0.).rgb;
            }
            c *= 1./9.;
        }
        frag = vec4(c, blend);
    } else {
        vec4 blurred = texture(trailTex,uv);
        vec3 c = texture(screenTex,uv).rgb;
        // Protect thin distant edges next to fast-moving foreground objects.
        float keep = smoothstep(.4, 2.75, length(trail(uv) * size));
        frag = vec4(grade(mix(c, blurred.rgb, min(keep,blurred.a))), 1.);
    }
}
