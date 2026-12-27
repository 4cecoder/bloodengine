// Sections for b3ShapeDistance and b3TimeOfImpact (src/distance.c). Mirrored in engine/physics/golden_distance.blood.

static void hdist(b3DistanceOutput o, const b3SimplexCache* c)
{
    hv(o.pointA); hv(o.pointB); hv(o.normal); hf(o.distance);
    hu((uint32_t)o.iterations); hu((uint32_t)o.simplexCount);
    hf(c->metric); hu(c->count);
    for (int k = 0; k < 4; k++) { hu(c->indexA[k]); hu(c->indexB[k]); }
}

static b3DistanceOutput dist_run(const b3Vec3* pa, int na, float ra, const b3Vec3* pb, int nb, float rb, b3Transform t, bool useRadii, b3SimplexCache* cache)
{
    b3DistanceInput in = { 0 };
    in.proxyA.points = pa; in.proxyA.count = na; in.proxyA.radius = ra;
    in.proxyB.points = pb; in.proxyB.count = nb; in.proxyB.radius = rb;
    in.transform = t;
    in.useRadii = useRadii;
    return b3ShapeDistance(&in, cache, NULL, 0);
}

static void htoi(b3TOIOutput o)
{
    hu((uint32_t)o.state); hv(o.point); hv(o.normal); hf(o.fraction); hf(o.distance);
    hu((uint32_t)o.distanceIterations); hu((uint32_t)o.pushBackIterations); hu((uint32_t)o.rootIterations); hu(o.usedFallback ? 1u : 0u);
}

static b3Sweep rsweep(float rc, float rl)
{
    b3Sweep s;
    s.localCenter = rv(rl);
    s.c1 = rv(rc);
    s.c2 = rv(rc);
    s.q1 = rq();
    s.q2 = rq();
    return s;
}

static b3TOIOutput toi_run(const b3Vec3* pa, int na, float ra, const b3Vec3* pb, int nb, float rb, b3Sweep sa, b3Sweep sb, float maxFraction)
{
    b3TOIInput in = { 0 };
    in.proxyA.points = pa; in.proxyA.count = na; in.proxyA.radius = ra;
    in.proxyB.points = pb; in.proxyB.count = nb; in.proxyB.radius = rb;
    in.sweepA = sa; in.sweepB = sb;
    in.maxFraction = maxFraction;
    return b3TimeOfImpact(&in);
}

static void distance(void)
{
    open_tests("distance matches Box3D");

    if (want("distance_points")) {
        begin();
        for (int i = 0; i < 200; i++)
        {
            b3Vec3 pa = rv(3.0f);
            b3Vec3 pb = rv(3.0f);
            b3Transform t;
            t.p = rv(2.0f);
            t.q = rq();
            float ra = rf(0.0f, 0.5f);
            float rb = rf(0.0f, 0.5f);
            b3SimplexCache cache = { 0 };
            b3DistanceOutput o = dist_run(&pa, 1, ra, &pb, 1, rb, t, (i & 1) != 0, &cache);
            hdist(o, &cache);
        }
        out("distance_points");
    }

    if (want("distance_segments")) {
        begin();
        for (int i = 0; i < 200; i++)
        {
            b3Vec3 pa[2], pb[2];
            pa[0] = rv(2.0f); pa[1] = rv(2.0f);
            pb[0] = rv(2.0f); pb[1] = rv(2.0f);
            b3Transform t;
            t.p = rv(2.0f);
            t.q = rq();
            float ra = rf(0.0f, 0.3f);
            float rb = rf(0.0f, 0.3f);
            bool useRadii = (i & 1) != 0;
            b3SimplexCache cache = { 0 };
            b3DistanceOutput o = dist_run(pa, 2, ra, pb, 2, rb, t, useRadii, &cache);
            hdist(o, &cache);
            b3Vec3 dp = rv(0.1f);
            t.p = b3Add(t.p, dp);
            o = dist_run(pa, 2, ra, pb, 2, rb, t, useRadii, &cache);
            hdist(o, &cache);
        }
        out("distance_segments");
    }

    if (want("distance_boxes")) {
        begin();
        for (int i = 0; i < 300; i++)
        {
            float hax = rf(0.1f, 1.0f);
            float hay = rf(0.1f, 1.0f);
            float haz = rf(0.1f, 1.0f);
            float hbx = rf(0.1f, 1.0f);
            float hby = rf(0.1f, 1.0f);
            float hbz = rf(0.1f, 1.0f);
            b3Transform la;
            la.p = rv(0.5f);
            la.q = rq();
            b3Transform lb;
            lb.p = rv(0.5f);
            lb.q = rq();
            b3BoxHull ba = b3MakeTransformedBoxHull(hax, hay, haz, la);
            b3BoxHull bb = b3MakeTransformedBoxHull(hbx, hby, hbz, lb);
            float spread = (i % 3 == 0) ? 0.5f : ((i % 3 == 1) ? 2.0f : 4.0f);
            b3Transform t;
            t.p = rv(spread);
            t.q = rq();
            float ra = rf(0.0f, 0.2f);
            float rb = rf(0.0f, 0.2f);
            bool useRadii = (i & 1) != 0;
            const b3Vec3* pa = b3GetHullPoints(&ba.base);
            const b3Vec3* pb = b3GetHullPoints(&bb.base);
            b3SimplexCache cache = { 0 };
            b3DistanceOutput o = dist_run(pa, ba.base.vertexCount, ra, pb, bb.base.vertexCount, rb, t, useRadii, &cache);
            hdist(o, &cache);
            b3Vec3 dp = rv(0.05f);
            t.p = b3Add(t.p, dp);
            o = dist_run(pa, ba.base.vertexCount, ra, pb, bb.base.vertexCount, rb, t, useRadii, &cache);
            hdist(o, &cache);
            b3Vec3 dq = rv(1.0f);
            t.p = b3Add(t.p, dq);
            t.q = rq();
            o = dist_run(pa, ba.base.vertexCount, ra, pb, bb.base.vertexCount, rb, t, useRadii, &cache);
            hdist(o, &cache);
        }
        out("distance_boxes");
    }

    if (want("distance_clouds")) {
        begin();
        for (int i = 0; i < 200; i++)
        {
            uint32_t wa = next();
            int na = 3 + (int)(wa % 9);
            uint32_t wb = next();
            int nb = 3 + (int)(wb % 9);
            b3Vec3 pa[12], pb[12];
            for (int k = 0; k < na; k++) pa[k] = rv(1.5f);
            for (int k = 0; k < nb; k++) pb[k] = rv(1.5f);
            b3Transform t;
            t.p = rv(2.5f);
            t.q = rq();
            float ra = rf(0.0f, 0.3f);
            float rb = rf(0.0f, 0.3f);
            bool useRadii = (i & 1) != 0;
            b3SimplexCache cache = { 0 };
            b3DistanceOutput o = dist_run(pa, na, ra, pb, nb, rb, t, useRadii, &cache);
            hdist(o, &cache);
            b3Vec3 dp = rv(0.2f);
            t.p = b3Add(t.p, dp);
            o = dist_run(pa, na, ra, pb, nb, rb, t, useRadii, &cache);
            hdist(o, &cache);
            // a cache that does not fit the new proxies' geometry: reuse it with a far transform
            t.p = rv(6.0f);
            o = dist_run(pa, na, ra, pb, nb, rb, t, useRadii, &cache);
            hdist(o, &cache);
        }
        out("distance_clouds");
    }

    if (want("distance_touching")) {
        begin();
        for (int i = 0; i < 240; i++)
        {
            float hax = rf(0.1f, 1.0f);
            float hay = rf(0.1f, 1.0f);
            float haz = rf(0.1f, 1.0f);
            float hbx = rf(0.1f, 1.0f);
            float hby = rf(0.1f, 1.0f);
            float hbz = rf(0.1f, 1.0f);
            b3Transform id = { { 0.0f, 0.0f, 0.0f }, { { 0.0f, 0.0f, 0.0f }, 1.0f } };
            b3BoxHull ba = b3MakeTransformedBoxHull(hax, hay, haz, id);
            b3BoxHull bb = b3MakeTransformedBoxHull(hbx, hby, hbz, id);
            float gap = (i % 4 == 0) ? 0.0f : ((i % 4 == 1) ? -0.01f : ((i % 4 == 2) ? 0.001f : 0.1f));
            float oy = rf(-0.5f, 0.5f);
            float oz = rf(-0.5f, 0.5f);
            b3Transform t = id;
            t.p.x = hax + hbx + gap;
            t.p.y = oy;
            t.p.z = oz;
            if (i % 8 >= 4)
            {
                t.q = rq();
            }
            bool useRadii = (i & 1) != 0;
            const b3Vec3* pa = b3GetHullPoints(&ba.base);
            const b3Vec3* pb = b3GetHullPoints(&bb.base);
            b3SimplexCache cache = { 0 };
            b3DistanceOutput o = dist_run(pa, ba.base.vertexCount, 0.05f, pb, bb.base.vertexCount, 0.05f, t, useRadii, &cache);
            hdist(o, &cache);
            o = dist_run(pa, ba.base.vertexCount, 0.05f, pb, bb.base.vertexCount, 0.05f, t, useRadii, &cache);
            hdist(o, &cache);
        }
        out("distance_touching");
    }

    if (want("distance_sweep")) {
        begin();
        for (int i = 0; i < 100; i++)
        {
            b3Sweep s = rsweep(2.0f, 0.5f);
            float t = rf(0.0f, 1.0f);
            b3Transform xf = b3GetSweepTransform(&s, t);
            hv(xf.p); hq(xf.q);
        }
        out("distance_sweep");
    }

    if (want("distance_toi_boxes")) {
        begin();
        for (int i = 0; i < 300; i++)
        {
            float hax = rf(0.1f, 1.0f);
            float hay = rf(0.1f, 1.0f);
            float haz = rf(0.1f, 1.0f);
            float hbx = rf(0.1f, 1.0f);
            float hby = rf(0.1f, 1.0f);
            float hbz = rf(0.1f, 1.0f);
            b3Transform la;
            la.p = rv(0.3f);
            la.q = rq();
            b3Transform lb;
            lb.p = rv(0.3f);
            lb.q = rq();
            b3BoxHull ba = b3MakeTransformedBoxHull(hax, hay, haz, la);
            b3BoxHull bb = b3MakeTransformedBoxHull(hbx, hby, hbz, lb);
            b3Sweep sa = rsweep(0.5f, 0.3f);
            b3Sweep sb = rsweep(3.0f, 0.3f);
            if (i % 2 == 1)
            {
                b3Vec3 d = rv(0.5f);
                sb.c2 = b3Add(b3Neg(sb.c1), d);
            }
            if (i % 5 == 0)
            {
                sa.q2 = sa.q1;
                sb.q2 = sb.q1;
            }
            float ra = rf(0.0f, 0.1f);
            float rb = rf(0.0f, 0.1f);
            float maxFraction = (i % 4 == 3) ? 0.5f : 1.0f;
            b3TOIOutput o = toi_run(b3GetHullPoints(&ba.base), ba.base.vertexCount, ra, b3GetHullPoints(&bb.base), bb.base.vertexCount, rb, sa, sb, maxFraction);
            htoi(o);
        }
        out("distance_toi_boxes");
    }

    if (want("distance_toi_segments")) {
        begin();
        for (int i = 0; i < 300; i++)
        {
            b3Vec3 pa[2], pb[2];
            pa[0] = rv(1.0f); pa[1] = rv(1.0f);
            pb[0] = rv(1.0f); pb[1] = rv(1.0f);
            b3Sweep sa = rsweep(0.5f, 0.2f);
            b3Sweep sb = rsweep(2.0f, 0.2f);
            if (i % 2 == 1)
            {
                b3Vec3 d = rv(0.3f);
                sb.c2 = b3Add(b3Neg(sb.c1), d);
            }
            if (i % 3 == 0)
            {
                sa.q2 = sa.q1;
                sb.q2 = sb.q1;
            }
            float ra = rf(0.0f, 0.1f);
            float rb = rf(0.0f, 0.1f);
            b3TOIOutput o = toi_run(pa, 2, ra, pb, 2, rb, sa, sb, 1.0f);
            htoi(o);
        }
        out("distance_toi_segments");
    }

    if (want("distance_toi_clouds")) {
        begin();
        for (int i = 0; i < 300; i++)
        {
            uint32_t wa = next();
            int na = 1 + (int)(wa % 6);
            uint32_t wb = next();
            int nb = 1 + (int)(wb % 6);
            b3Vec3 pa[8], pb[8];
            for (int k = 0; k < na; k++) pa[k] = rv(1.0f);
            for (int k = 0; k < nb; k++) pb[k] = rv(1.0f);
            b3Sweep sa = rsweep(0.5f, 0.2f);
            b3Sweep sb = rsweep(2.5f, 0.2f);
            if (i % 2 == 1)
            {
                b3Vec3 d = rv(0.3f);
                sb.c2 = b3Add(b3Neg(sb.c1), d);
            }
            if (i % 3 == 0)
            {
                sa.q2 = sa.q1;
                sb.q2 = sb.q1;
            }
            float ra = rf(0.0f, 0.1f);
            float rb = rf(0.0f, 0.1f);
            b3TOIOutput o = toi_run(pa, na, ra, pb, nb, rb, sa, sb, 1.0f);
            htoi(o);
        }
        out("distance_toi_clouds");
    }

    close_tests();
}
