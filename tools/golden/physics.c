// Runs Cheetah's copy of Box3D (MIT) and prints what it gives, as Blood tests: the port in engine/physics has to
// match every value, bit for bit. See tools/golden/physics.sh. Inputs come from the generator below, which has a twin in
// engine/physics/golden_support.blood: the two must agree. Long runs are printed as hashes.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "box3d/box3d.h"
#include "core.h"
#include "hull.h"
#include "manifold.h"

// ---------------------------------------------------------------------------
// Inputs and hashes, the same as golden_support.blood's

static uint32_t rng = 2463534242u;

static uint32_t next(void)
{
    rng ^= rng << 13;
    rng ^= rng >> 17;
    rng ^= rng << 5;
    return rng;
}

static float rf(float lo, float hi)
{
    return lo + (hi - lo) * ((float)(next() >> 8) * 5.9604645e-8f);
}

static uint64_t H;

static const char* only = NULL;
static int tracing = 0;
static int tcount = 0;

static void hu(uint32_t w)
{
    if (tracing) printf("%d %u\n", tcount++, w);
    H = (H ^ (uint64_t)w) * 0x100000001b3ull;
}

static uint32_t bits(float f)
{
    uint32_t u;
    memcpy(&u, &f, 4);
    return u;
}

static void hf(float f) { hu(bits(f)); }
static void hv(b3Vec3 v) { hf(v.x); hf(v.y); hf(v.z); }
static void hq(b3Quat q) { hf(q.v.x); hf(q.v.y); hf(q.v.z); hf(q.s); }
static void hm(b3Matrix3 m) { hv(m.cx); hv(m.cy); hv(m.cz); }
static void begin(void) { H = 0xcbf29ce484222325ull; rng = 2463534242u; }

static b3Vec3 rv(float r) { b3Vec3 v = { rf(-r, r), rf(-r, r), rf(-r, r) }; return v; }
static b3Quat rq(void)
{
    b3Quat q = { rv(1.0f), rf(-1.0f, 1.0f) };
    return b3NormalizeQuat(q);
}

static int want(const char* name)
{
    return only == NULL || strcmp(only, name) == 0;
}

// A test block: open_tests("title"); ...sections each with `if (want(NAME)) { begin(); ...; out(NAME); }`; close_tests().
static void open_tests(const char* title)
{
    if (!only) printf("test \"%s\" {\n", title);
}

static void close_tests(void)
{
    if (!only) puts("}\n");
}

static void out(const char* name)
{
    if (only) return;
    printf("    assert be.physics.golden.%s() == 0x%016llx\n", name, (unsigned long long)H);
}

// ---------------------------------------------------------------------------
// Math

static void math(void)
{
    open_tests("math matches Box3D");

    if (want("math_rotate")) {
        begin();
    for (int i = 0; i < 200; i++) { b3Quat q = rq(); b3Vec3 v = rv(10.0f); hv(b3RotateVector(q, v)); hv(b3InvRotateVector(q, v)); }
        out("math_rotate");
    }

    if (want("math_quat")) {
        begin();
    for (int i = 0; i < 200; i++) { b3Quat a = rq(), b = rq(); hq(b3MulQuat(a, b)); hq(b3InvMulQuat(a, b)); hq(b3Conjugate(a)); hq(b3NLerp(a, b, rf(0.0f, 1.0f))); }
        out("math_quat");
    }

    if (want("math_atan2")) {
        begin();
    for (int i = 0; i < 300; i++) { float y = rf(-5, 5), x = rf(-5, 5); hf(b3Atan2(y, x)); }
    hf(b3Atan2(0, 0)); hf(b3Atan2(0, -1)); hf(b3Atan2(1, 0));
        out("math_atan2");
    }

    if (want("math_cossin")) {
        begin();
    for (int i = 0; i < 300; i++) { b3CosSin cs = b3ComputeCosSin(rf(-40.0f, 40.0f)); hf(cs.cosine); hf(cs.sine); }
    for (int i = 0; i < 100; i++) { hf(b3UnwindAngle(rf(-100.0f, 100.0f))); }
        out("math_cossin");
    }

    if (want("math_angles")) {
        begin();
    for (int i = 0; i < 100; i++) { b3Quat q = rq(); hf(b3GetTwistAngle(q)); hf(b3GetSwingAngle(q)); }
    for (int i = 0; i < 100; i++) { b3Vec3 a = b3Normalize(rv(1.0f)), b = b3Normalize(rv(1.0f)); hq(b3ComputeQuatBetweenUnitVectors(a, b)); hv(b3Perp(a)); }
        out("math_angles");
    }

    if (want("math_matrix")) {
        begin();
    for (int i = 0; i < 100; i++)
    {
        b3Quat q = rq();
        b3Matrix3 m = b3MakeMatrixFromQuat(q);
        hm(m); hm(b3InvertMatrix(m)); hm(b3Transpose(m)); hv(b3Solve3(m, rv(3.0f))); hq(b3MakeQuatFromMatrix(&m));
        b3Matrix3 n = { rv(2.0f), rv(2.0f), rv(2.0f) };
        hm(b3MulMM(m, n)); hm(b3InvertMatrix(n)); hf(b3Det(n)); hm(b3Steiner(rf(0.1f, 5.0f), rv(2.0f)));
    }
        out("math_matrix");
    }

    if (want("math_segments")) {
        begin();
    for (int i = 0; i < 100; i++)
    {
        b3Vec3 p1 = rv(3), q1 = rv(3), p2 = rv(3), q2 = rv(3);
        b3SegmentDistanceResult r = b3SegmentDistance(p1, q1, p2, q2);
        hv(r.point1); hf(r.fraction1); hv(r.point2); hf(r.fraction2);
        r = b3LineDistance(p1, b3Sub(q1, p1), p2, b3Sub(q2, p2));
        hv(r.point1); hf(r.fraction1); hv(r.point2); hf(r.fraction2);
        hv(b3PointToSegmentDistance(p1, q1, p2));
    }
        out("math_segments");
    }

    if (want("math_transform")) {
        begin();
    for (int i = 0; i < 100; i++)
    {
        b3Transform t = { rv(5.0f), rq() }, u = { rv(5.0f), rq() };
        b3Vec3 p = rv(4.0f);
        hv(b3TransformPoint(t, p)); hv(b3InvTransformPoint(t, p));
        b3Transform m = b3MulTransforms(t, u), n = b3InvMulTransforms(t, u), k = b3InvertTransform(t);
        hv(m.p); hq(m.q); hv(n.p); hq(n.q); hv(k.p); hq(k.q);
        b3AABB a = { b3Neg(b3Abs(rv(2.0f))), b3Abs(rv(2.0f)) };
        b3AABB b = b3AABB_Transform(t, a);
        hv(b.lowerBound); hv(b.upperBound);
        hf(b3AABB_Area(a));
    }
        out("math_transform");
    }

    close_tests();
}

// Each piece's sections are in tools/golden/physics_NAME.inc, which defines `static void NAME(void)`.
#if __has_include("physics_distance.inc")
#include "physics_distance.inc"
#define HAVE_DISTANCE
#endif
#if __has_include("physics_manifold.inc")
#include "physics_manifold.inc"
#define HAVE_MANIFOLD
#endif
#if __has_include("physics_world.inc")
#include "physics_world.inc"
#define HAVE_WORLD
#endif
#if __has_include("physics_sleep.inc")
#include "physics_sleep.inc"
#define HAVE_SLEEP
#endif
#if __has_include("physics_joint.inc")
#include "physics_joint.inc"
#define HAVE_JOINT
#endif
#if __has_include("physics_query.inc")
#include "physics_query.inc"
#define HAVE_QUERY
#endif
#if __has_include("physics_tree.inc")
#include "physics_tree.inc"
#define HAVE_TREE
#endif

int main(int argc, char** argv)
{
    // physics NAME prints every word NAME hashes, to compare with apps/physics_dbg.
    if (argc > 1) { only = argv[1]; tracing = 1; }
    if (!only) {
        puts("/// Generated by tools/golden/physics.sh from Box3D's C code, as Cheetah has it. Do not edit.");
        puts("namespace be.physics.golden\n");
    }
    math();
#ifdef HAVE_DISTANCE
    distance();
#endif
#ifdef HAVE_MANIFOLD
    manifold();
#endif
#ifdef HAVE_TREE
    tree();
#endif
#ifdef HAVE_WORLD
    world();
#endif
#ifdef HAVE_SLEEP
    sleep_tests();
#endif
#ifdef HAVE_JOINT
    joint_tests();
#endif
#ifdef HAVE_QUERY
    query_tests();
#endif
    return 0;
}
