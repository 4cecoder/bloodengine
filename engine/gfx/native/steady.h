/* One clean, full-size picture out of many small, shaky ones, for Vulkan: what MetalFX's temporal scaler does on a Mac. Written
 * from published work, each named beside its formula; in the Metal subset, so msl.c translates it as it does the engine's own.
 * Karis, "High Quality Temporal Supersampling", SIGGRAPH 2014, also weighs samples by 1/(1+luma) against fireflies. That is
 * for unbounded light; what comes in here is tone mapped already, and weighing it again would darken every edge. */
static const char STEADY[] =
"#include <metal_stdlib>\n"
"using namespace metal;\n"
"struct SteadyOut { float4 clip [[position]]; };\n"
"vertex SteadyOut vs_steady(uint v [[vertex_id]]) {\n"
"    float2 p = float2((v << 1) & 2, v & 2);\n"
"    SteadyOut o;\n"
"    o.clip = float4(p * 2.0 - 1.0, 0.0, 1.0);\n"
"    return o;\n"
"}\n"
/* YCoCg (Malvar and Sullivan 2003): its box fits a neighbourhood's colours tighter than one in red, green and blue (Karis 2014). */
"float3 to_ycc(float3 c) { return float3(0.25 * c.r + 0.5 * c.g + 0.25 * c.b, 0.5 * c.r - 0.5 * c.b, -0.25 * c.r + 0.5 * c.g - 0.25 * c.b); }\n"
"float3 from_ycc(float3 c) { float t = c.x - c.z; return float3(t + c.y, c.x + c.z, t - c.y); }\n"
/* Catmull-Rom in nine bilinear reads (Sigg and Hadwiger, GPU Gems 2 ch. 20, as Jimenez, "Filmic SMAA", SIGGRAPH 2016, uses it
 * for history): sharp, where a bilinear read of last frame blurs a little more each frame. */
"float3 history(texture2d<float> past, float2 uv, float2 size) {\n"
"    constexpr sampler s(filter::linear, address::clamp_to_edge);\n"
"    float2 at = uv * size, c = floor(at - 0.5) + 0.5, f = at - c;\n"
"    float2 w0 = f * (-0.5 + f * (1.0 - 0.5 * f));\n"
"    float2 w1 = 1.0 + f * f * (-2.5 + 1.5 * f);\n"
"    float2 w2 = f * (0.5 + f * (2.0 - 1.5 * f));\n"
"    float2 w3 = f * f * (-0.5 + 0.5 * f);\n"
"    float2 w12 = w1 + w2;\n"
"    float2 a = (c - 1.0) / size, b = (c + w2 / w12) / size, d = (c + 2.0) / size;\n"
"    float3 sum = past.sample(s, float2(a.x, a.y)).rgb * w0.x * w0.y + past.sample(s, float2(b.x, a.y)).rgb * w12.x * w0.y + past.sample(s, float2(d.x, a.y)).rgb * w3.x * w0.y;\n"
"    sum += past.sample(s, float2(a.x, b.y)).rgb * w0.x * w12.y + past.sample(s, float2(b.x, b.y)).rgb * w12.x * w12.y + past.sample(s, float2(d.x, b.y)).rgb * w3.x * w12.y;\n"
"    sum += past.sample(s, float2(a.x, d.y)).rgb * w0.x * w3.y + past.sample(s, float2(b.x, d.y)).rgb * w12.x * w3.y + past.sample(s, float2(d.x, d.y)).rgb * w3.x * w3.y;\n"
"    return max(sum, float3(0.0));\n"
"}\n"
/* `k`: the jitter in the small picture's pixels, whether to forget, and nothing. */
"fragment float4 fs_steady(SteadyOut in [[stage_in]], constant float4& k [[buffer(0)]], texture2d<float> color [[texture(0)]], depth2d<float> depth [[texture(1)]], texture2d<float> motion [[texture(2)]], texture2d<float> past [[texture(3)]], texture2d<float> before [[texture(4)]]) {\n"
"    float2 small = float2(color.get_width(), color.get_height()), big = float2(past.get_width(), past.get_height());\n"
"    float2 uv = in.clip.xy / big;\n"
    /* The small picture's sample `i` shows the scene at i + 0.5 - jitter. */
"    float2 q = uv * small + k.xy;\n"
"    int2 mid = int2(floor(q)), most_of = int2(small) - 1;\n"
"    float3 sum = float3(0.0), m1 = float3(0.0), m2 = float3(0.0);\n"
"    float weight = 0.0, best = 0.0, nearest = 2.0;\n"
"    int2 front = clamp(mid, int2(0), most_of);\n"
"    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {\n"
"        int2 at = clamp(mid + int2(x, y), int2(0), most_of);\n"
"        float3 c = to_ycc(color.read(uint2(at)).rgb);\n"
        /* A Gaussian fit to Blackman-Harris, exp(-2.29 d*d), d in the big picture's pixels (Karis 2014). */
"        float2 d = (float2(mid + int2(x, y)) + 0.5 - q) * (big / small);\n"
"        float w = exp(-2.29 * dot(d, d));\n"
"        sum += c * w; weight += w; best = max(best, w);\n"
"        m1 += c; m2 += c * c;\n"
"        float z = depth.read(uint2(at));\n"
"        if (z < nearest) { nearest = z; front = at; }\n"
"    }\n"
"    float3 now = sum / max(weight, 1e-6);\n"
    /* The motion of the nearest of the nine, so that an edge's pixels go with the thing in front (Karis 2014). */
"    float2 go = motion.read(uint2(front)).xy;\n"
"    float2 from = uv + go;\n"
"    if (k.z > 0.5 || from.x < 0.0 || from.x > 1.0 || from.y < 0.0 || from.y > 1.0) return float4(max(from_ycc(now), float3(0.0)), best);\n"
"    constexpr sampler s(filter::linear, address::clamp_to_edge);\n"
"    float had = past.sample(s, from).a;\n"
"    float3 old = to_ycc(history(past, from, big));\n"
"    float speed = length(go * big);\n"
    /* Variance clipping (Salvi, "An excursion in temporal supersampling", GDC 2016): a box of the mean and so many deviations,
     * wider where nothing moves, so that a still picture settles. History is drawn in towards the box's middle (Karis 2014). */
"    float3 mean = m1 / 9.0, dev = sqrt(max(m2 / 9.0 - mean * mean, float3(0.0)));\n"
"    float3 half_ = dev * mix(2.0, 1.0, saturate(speed * 2.0)) + 0.002;\n"
"    float3 off = old - mean;\n"
"    float3 over = abs(off) / half_;\n"
"    float far = max(over.x, max(over.y, over.z));\n"
"    if (far > 1.0) { old = mean + off / far; had *= 1.0 / min(far, 4.0); }\n"
    /* A box has room for the old colours of a thing that has gone, over a busy ground. So what was moving where this pixel comes
     * from, last frame, has to move as this pixel does, or what was gathered there was of something else (the motion-based
     * disocclusion of Lei Yang et al., "Amortized supersampling", SIGGRAPH Asia 2009, in its plainest form). One sample of the
     * small picture each way, for the old filter's reach over the edge. */
"    int2 was = int2(floor(from * small));\n"
"    float gap = 0.0;\n"
"    for (int i = 0; i < 5; i++) {\n"
"        int2 by = int2(i == 1 ? 1 : i == 2 ? -1 : 0, i == 3 ? 1 : i == 4 ? -1 : 0);\n"
"        gap = max(gap, length((before.read(uint2(clamp(was + by, int2(0), most_of))).xy - go) * big));\n"
"    }\n"
"    had *= 1.0 - saturate((gap - 2.0 - 0.25 * speed) * 0.5);\n"
    /* A running mean: each frame counts for as much as a sample of it fell near this pixel, and no more than so much is held, less
     * when moving, since what is carried over moving is a little wrong each time. */
"    float held = min(had, mix(18.0, 3.0, saturate(speed / 8.0)));\n"
"    float all = held + best;\n"
"    float3 c = mix(old, now, best / max(all, 1e-6));\n"
"    return float4(max(from_ycc(c), float3(0.0)), all);\n"
"}\n";
