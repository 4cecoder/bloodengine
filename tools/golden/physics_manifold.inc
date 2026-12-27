// Sections of the manifold golden tests: sphere, capsule and hull collisions (convex_manifold.c, manifold.c).
// Included by physics.c. Blood twin: engine/physics/golden_manifold.blood (same draws, same order).

static void hman(const b3LocalManifold* m)
{
    hv(m->normal);
    hu((uint32_t)m->pointCount);
    for (int i = 0; i < m->pointCount; i++)
    {
        const b3LocalManifoldPoint* p = m->points + i;
        hv(p->point); hf(p->separation);
        hu(p->pair.owner1); hu(p->pair.index1); hu(p->pair.owner2); hu(p->pair.index2);
    }
}

static void hsat(const b3SATCache* c)
{
    hu(c->type); hf(c->separation); hu(c->indexA); hu(c->indexB); hu(c->hit);
}

static void hsimplex(const b3SimplexCache* c)
{
    hf(c->metric); hu(c->count);
    for (int i = 0; i < 4; i++) hu(c->indexA[i]);
    for (int i = 0; i < 4; i++) hu(c->indexB[i]);
}

static void haxis(const b3SeparatingAxis* a)
{
    hv(a->normal); hf(a->separation); hu((uint32_t)a->indexA); hu((uint32_t)a->indexB); hu((uint32_t)a->type);
}

static b3Quat maxis(b3Vec3 axis, float angle)
{
    b3CosSin cs = b3ComputeCosSin(0.5f * angle);
    b3Quat q = { { cs.sine * axis.x, cs.sine * axis.y, cs.sine * axis.z }, cs.cosine };
    return q;
}

typedef struct
{
    b3Vec3 ha, hb;
    b3Transform ta, xf;
} MScene;

// Two boxes: half widths, A's transform and B's transform relative to A, by mode (0 random, 1 face on face, 2 face on face turned,
// 3 edge on edge, 4 deep overlap, 5 far away).
static MScene mscene(int mode)
{
    MScene s;
    s.ha.x = rf(0.2f, 1.5f); s.ha.y = rf(0.2f, 1.5f); s.ha.z = rf(0.2f, 1.5f);
    s.hb.x = rf(0.2f, 1.5f); s.hb.y = rf(0.2f, 1.5f); s.hb.z = rf(0.2f, 1.5f);
    s.ta = b3Transform_identity;
    s.xf = b3Transform_identity;
    if (mode == 0 || mode == 4 || mode == 5)
    {
        s.ta.p = rv(2.0f);
        s.ta.q = rq();
    }
    if (mode == 0)
    {
        s.xf.p = rv(3.0f);
        s.xf.q = rq();
    }
    else if (mode == 1 || mode == 2)
    {
        float sep = rf(-0.05f, 0.05f);
        float px = rf(-0.3f, 0.3f);
        float pz = rf(-0.3f, 0.3f);
        s.xf.p.x = px; s.xf.p.y = s.ha.y + s.hb.y + sep; s.xf.p.z = pz;
        if (mode == 2)
        {
            float ang = rf(-1.0f, 1.0f);
            s.xf.q = maxis((b3Vec3){ 0.0f, 1.0f, 0.0f }, ang);
        }
    }
    else if (mode == 3)
    {
        float sep = rf(-0.05f, 0.05f);
        float px = rf(-0.2f, 0.2f);
        float pz = rf(-0.2f, 0.2f);
        float jitter = rf(-0.1f, 0.1f);
        s.ta.q = maxis((b3Vec3){ 1.0f, 0.0f, 0.0f }, 0.7853982f);
        s.xf.q = maxis((b3Vec3){ 0.0f, 0.0f, 1.0f }, 0.7853982f + jitter);
        s.xf.p.x = px;
        s.xf.p.y = ( s.ha.y + s.ha.z ) * 0.7071068f + ( s.hb.x + s.hb.y ) * 0.7071068f + sep;
        s.xf.p.z = pz;
    }
    else if (mode == 4)
    {
        s.xf.p = rv(0.5f);
        s.xf.q = rq();
    }
    else
    {
        s.xf.p = rv(6.0f);
        s.xf.q = rq();
    }
    return s;
}

static void manifold(void)
{
    open_tests("manifold matches Box3D");

    if (want("manifold_spheres")) {
        begin();
        for (int i = 0; i < 400; i++)
        {
            b3Sphere a, b;
            a.center = rv(1.0f); a.radius = rf(0.1f, 1.0f);
            b.center = rv(1.0f); b.radius = rf(0.1f, 1.0f);
            b3Transform xf;
            xf.p = rv(2.0f); xf.q = rq();
            if (i % 50 == 7) { xf.p = b3Neg(b.center); xf.q = b3Quat_identity; a.center = b3Vec3_zero; }
            b3LocalManifoldPoint pts[4] = { 0 };
            b3LocalManifold m = { 0 };
            m.points = pts;
            b3CollideSpheres(&m, 1, &a, &b, xf);
            hman(&m);
        }
        out("manifold_spheres");
    }

    if (want("manifold_capsule_sphere")) {
        begin();
        for (int i = 0; i < 400; i++)
        {
            b3Capsule a;
            a.center1 = rv(1.0f); a.center2 = rv(1.0f); a.radius = rf(0.1f, 0.6f);
            b3Sphere b;
            b.center = rv(1.0f); b.radius = rf(0.1f, 0.6f);
            b3Transform xf;
            xf.p = rv(1.5f); xf.q = rq();
            if (i % 40 == 5) { xf.q = b3Quat_identity; xf.p = b3Sub(b3Lerp(a.center1, a.center2, 0.3f), b.center); }
            b3LocalManifoldPoint pts[4] = { 0 };
            b3LocalManifold m = { 0 };
            m.points = pts;
            b3CollideCapsuleAndSphere(&m, 1, &a, &b, xf);
            hman(&m);
        }
        out("manifold_capsule_sphere");
    }

    if (want("manifold_capsules")) {
        begin();
        for (int i = 0; i < 600; i++)
        {
            b3Capsule a, b;
            b3Transform xf;
            if (i % 3 == 1)
            {
                float ay = rf(-0.3f, 0.3f);
                a.center1 = (b3Vec3){ -1.0f, ay, 0.0f }; a.center2 = (b3Vec3){ 1.0f, ay, 0.0f }; a.radius = rf(0.1f, 0.5f);
                float l1 = rf(0.5f, 1.2f), l2 = rf(0.5f, 1.2f);
                b.center1 = (b3Vec3){ -l1, 0.0f, 0.0f }; b.center2 = (b3Vec3){ l2, 0.0f, 0.0f }; b.radius = rf(0.1f, 0.5f);
                float px = rf(-0.8f, 0.8f), py = rf(-0.4f, 0.4f), pz = rf(-0.4f, 0.4f);
                float ang = rf(-0.15f, 0.15f);
                xf.p = (b3Vec3){ px, py, pz };
                xf.q = maxis((b3Vec3){ 0.0f, 0.0f, 1.0f }, ang);
            }
            else
            {
                a.center1 = rv(1.0f); a.center2 = rv(1.0f); a.radius = rf(0.1f, 0.6f);
                b.center1 = rv(1.0f); b.center2 = rv(1.0f); b.radius = rf(0.1f, 0.6f);
                xf.p = rv(1.5f); xf.q = rq();
            }
            b3LocalManifoldPoint pts[4] = { 0 };
            b3LocalManifold m = { 0 };
            m.points = pts;
            b3CollideCapsules(&m, 2, &a, &b, xf);
            hman(&m);
        }
        out("manifold_capsules");
    }

    if (want("manifold_incident")) {
        begin();
        for (int i = 0; i < 300; i++)
        {
            float hx = rf(0.2f, 1.5f), hy = rf(0.2f, 1.5f), hz = rf(0.2f, 1.5f);
            b3Transform t;
            t.p = rv(2.0f);
            t.q = rq();
            b3BoxHull bh = b3MakeTransformedBoxHull(hx, hy, hz, t);
            b3Vec3 n = b3Normalize(rv(1.0f));
            int v = (int)(next() % 8);
            hu((uint32_t)b3FindIncidentFace(&bh.base, n, v));
            int fo1 = (int)(next() % 2);
            int fi1 = (int)(next() % 256);
            int fo2 = (int)(next() % 2);
            int fi2 = (int)(next() % 256);
            b3FeaturePair p = b3MakeFeaturePair((b3FeatureOwner)fo1, fi1, (b3FeatureOwner)fo2, fi2);
            b3FeaturePair f = b3FlipPair(b3MakeFeaturePair(p.owner1 & 1, p.index1, p.owner2 & 1, p.index2));
            hu(p.owner1); hu(p.index1); hu(p.owner2); hu(p.index2);
            hu(f.owner1); hu(f.index1); hu(f.owner2); hu(f.index2);
        }
        out("manifold_incident");
    }

    if (want("manifold_axis")) {
        begin();
        for (int i = 0; i < 600; i++)
        {
            MScene s = mscene(i % 6);
            b3BoxHull ha = b3MakeTransformedBoxHull(s.ha.x, s.ha.y, s.ha.z, s.ta);
            b3BoxHull hb = b3MakeTransformedBoxHull(s.hb.x, s.hb.y, s.hb.z, b3Transform_identity);
            for (int e = 0; e < 2; e++)
            {
                b3AxisQuery q = b3ComputeSeparatingAxis(&ha.base, &hb.base, s.xf, e == 1);
                haxis(&q.faceA); haxis(&q.faceB); haxis(&q.edge); hu((uint32_t)q.separatedFeature);
            }
        }
        out("manifold_axis");
    }

    if (want("manifold_hulls")) {
        begin();
        for (int i = 0; i < 1200; i++)
        {
            MScene s = mscene(i % 6);
            b3BoxHull ha = b3MakeTransformedBoxHull(s.ha.x, s.ha.y, s.ha.z, s.ta);
            b3BoxHull hb = b3MakeTransformedBoxHull(s.hb.x, s.hb.y, s.hb.z, b3Transform_identity);
            b3LocalManifoldPoint pts[4] = { 0 };
            b3LocalManifold m = { 0 };
            m.points = pts;
            b3SATCache cache = { 0 };
            b3CollideHulls(&m, 4, &ha.base, &hb.base, s.xf, &cache);
            hman(&m); hsat(&cache);
        }
        out("manifold_hulls");
    }

    if (want("manifold_hulls_cache")) {
        begin();
        for (int i = 0; i < 90; i++)
        {
            MScene s = mscene(i % 6);
            b3BoxHull ha = b3MakeTransformedBoxHull(s.ha.x, s.ha.y, s.ha.z, s.ta);
            b3BoxHull hb = b3MakeTransformedBoxHull(s.hb.x, s.hb.y, s.hb.z, b3Transform_identity);
            b3SATCache cache = { 0 };
            for (int step = 0; step < 14; step++)
            {
                b3Vec3 dp = rv(0.03f);
                b3Vec3 dq = rv(0.02f);
                float ds = rf(-0.02f, 0.02f);
                s.xf.p = b3Add(s.xf.p, dp);
                s.xf.q.v = b3Add(s.xf.q.v, dq);
                s.xf.q.s = s.xf.q.s + ds;
                s.xf.q = b3NormalizeQuat(s.xf.q);
                b3LocalManifoldPoint pts[4] = { 0 };
                b3LocalManifold m = { 0 };
                m.points = pts;
                b3CollideHulls(&m, 4, &ha.base, &hb.base, s.xf, &cache);
                hman(&m); hsat(&cache);
            }
        }
        out("manifold_hulls_cache");
    }

    if (want("manifold_hulls_manual")) {
        begin();
        for (int i = 0; i < 300; i++)
        {
            MScene s = mscene(i % 6);
            b3BoxHull ha = b3MakeTransformedBoxHull(s.ha.x, s.ha.y, s.ha.z, s.ta);
            b3BoxHull hb = b3MakeTransformedBoxHull(s.hb.x, s.hb.y, s.hb.z, b3Transform_identity);
            for (int k = 0; k < 3; k++)
            {
                b3LocalManifoldPoint pts[4] = { 0 };
                b3LocalManifold m = { 0 };
                m.points = pts;
                b3SATCache cache = { 0 };
                cache.type = b3_manualFaceAxisA + k;
                b3CollideHulls(&m, 4, &ha.base, &hb.base, s.xf, &cache);
                hman(&m); hsat(&cache);
            }
        }
        out("manifold_hulls_manual");
    }

    if (want("manifold_hull_sphere")) {
        begin();
        for (int i = 0; i < 300; i++)
        {
            float hx = rf(0.2f, 1.2f), hy = rf(0.2f, 1.2f), hz = rf(0.2f, 1.2f);
            b3Transform ta = b3Transform_identity;
            if (i % 3 != 1) { ta.p = rv(1.0f); ta.q = rq(); }
            b3BoxHull bh = b3MakeTransformedBoxHull(hx, hy, hz, ta);
            b3Sphere sp;
            sp.radius = rf(0.1f, 0.6f);
            sp.center = rv(0.5f);
            b3Transform xf;
            xf.p = rv(i % 3 == 2 ? 0.4f : 2.0f);
            xf.q = rq();
            b3SimplexCache cache = { 0 };
            for (int step = 0; step < 3; step++)
            {
                b3LocalManifoldPoint pts[4] = { 0 };
                b3LocalManifold m = { 0 };
                m.points = pts;
                b3CollideHullAndSphere(&m, 1, &bh.base, &sp, xf, &cache);
                hman(&m); hsimplex(&cache);
                b3Vec3 dp = rv(0.05f);
                xf.p = b3Add(xf.p, dp);
            }
        }
        out("manifold_hull_sphere");
    }

    if (want("manifold_hull_capsule")) {
        begin();
        for (int i = 0; i < 400; i++)
        {
            float hx = rf(0.2f, 1.2f), hy = rf(0.2f, 1.2f), hz = rf(0.2f, 1.2f);
            b3Transform ta = b3Transform_identity;
            int mode = i % 4;
            if (mode == 0 || mode == 2) { ta.p = rv(1.0f); ta.q = rq(); }
            b3BoxHull bh = b3MakeTransformedBoxHull(hx, hy, hz, ta);
            b3Capsule cap;
            b3Transform xf;
            if (mode == 0 || mode == 2)
            {
                cap.center1 = rv(1.0f); cap.center2 = rv(1.0f); cap.radius = rf(0.1f, 0.5f);
                xf.p = rv(mode == 2 ? 0.3f : 2.0f);
                xf.q = rq();
            }
            else
            {
                float r = rf(0.1f, 0.4f);
                float l1 = rf(0.3f, 1.0f), l2 = rf(0.3f, 1.0f);
                float sep = rf(-0.05f, 0.05f);
                float px = rf(-0.3f, 0.3f), pz = rf(-0.3f, 0.3f);
                float ang = rf(-0.1f, 0.1f);
                cap.center1 = (b3Vec3){ -l1, 0.0f, 0.0f }; cap.center2 = (b3Vec3){ l2, 0.0f, 0.0f }; cap.radius = r;
                xf.p = (b3Vec3){ px, hy + r + sep, pz };
                xf.q = mode == 1 ? b3Quat_identity : maxis((b3Vec3){ 0.0f, 0.0f, 1.0f }, ang);
            }
            b3SimplexCache cache = { 0 };
            for (int step = 0; step < 3; step++)
            {
                b3LocalManifoldPoint pts[4] = { 0 };
                b3LocalManifold m = { 0 };
                m.points = pts;
                b3CollideHullAndCapsule(&m, 2, &bh.base, &cap, xf, &cache);
                hman(&m); hsimplex(&cache);
                b3Vec3 dp = rv(0.02f);
                xf.p = b3Add(xf.p, dp);
            }
        }
        out("manifold_hull_capsule");
    }

    close_tests();
}
