// Sections of the query golden tests, for engine/physics/query.blood. Rays (closest, any, all) and overlaps (sphere, capsule and
// hull proxies, and a box) are cast at worlds of spheres, capsules and box hulls, with query filters against shape categories and
// masks, and every hit is hashed: the shape, the point, the normal, the fraction and how many tree nodes and leaves were visited.
// The Blood twin is golden_query.blood. Needs physics_world.inc.

typedef struct
{
    int closest, any, all, kinds[3], over[3], aabb, rays, overlaps;
} QueryStats;

static QueryStats qst;

typedef struct
{
    b3ShapeId id;
    b3Vec3 point, normal;
    float fraction;
} QHit;

typedef struct
{
    QHit hits[64];
    int n;
} QHits;

static float qfirst_fcn(b3ShapeId id, b3Pos p, b3Vec3 n, float f, uint64_t um, int ti, int ci, void* ctx)
{
    QHits* h = ctx;
    h->hits[0] = (QHit){ id, p, n, f };
    h->n = 1;
    return 0.0f;
}

static float qall_fcn(b3ShapeId id, b3Pos p, b3Vec3 n, float f, uint64_t um, int ti, int ci, void* ctx)
{
    QHits* h = ctx;
    if (h->n < 64) h->hits[h->n] = (QHit){ id, p, n, f };
    h->n++;
    return 1.0f;
}

typedef struct
{
    uint32_t ids[64];
    int n;
} QShapes;

static bool qshapes_fcn(b3ShapeId id, void* ctx)
{
    QShapes* s = ctx;
    if (s->n < 64) s->ids[s->n] = (uint32_t)id.index1;
    s->n++;
    return true;
}

static void qhash_hit(b3ShapeId id, b3Vec3 p, b3Vec3 n, float f)
{
    hu((uint32_t)id.index1);
    hv(p);
    hv(n);
    hf(f);
}

// closest, any and all hits of one ray
static void qray(WScene* s, b3Vec3 origin, b3Vec3 translation, b3QueryFilter filter)
{
    qst.rays++;
    b3RayResult r = b3World_CastRayClosest(s->w, origin, translation, filter);
    hu(r.hit ? 1u : 0u);
    if (r.hit) {
        qhash_hit(r.shapeId, r.point, r.normal, r.fraction);
        qst.closest++;
        b3ShapeType t = b3Shape_GetType(r.shapeId);
        qst.kinds[t == b3_sphereShape ? 0 : (t == b3_capsuleShape ? 1 : 2)]++;
    }
    hu((uint32_t)r.nodeVisits);
    hu((uint32_t)r.leafVisits);

    QHits any = { .n = 0 };
    b3TreeStats st = b3World_CastRay(s->w, origin, translation, filter, qfirst_fcn, &any);
    hu((uint32_t)any.n);
    if (any.n > 0) {
        qhash_hit(any.hits[0].id, any.hits[0].point, any.hits[0].normal, any.hits[0].fraction);
        qst.any++;
    }
    hu((uint32_t)st.nodeVisits);
    hu((uint32_t)st.leafVisits);

    QHits all = { .n = 0 };
    st = b3World_CastRay(s->w, origin, translation, filter, qall_fcn, &all);
    hu((uint32_t)all.n);
    for (int i = 0; i < all.n && i < 64; i++) qhash_hit(all.hits[i].id, all.hits[i].point, all.hits[i].normal, all.hits[i].fraction);
    qst.all += all.n;
    hu((uint32_t)st.nodeVisits);
    hu((uint32_t)st.leafVisits);
}

static void qover(WScene* s, b3Vec3 origin, const b3ShapeProxy* proxy, b3QueryFilter filter, int kind)
{
    QShapes shapes = { .n = 0 };
    b3TreeStats st = b3World_OverlapShape(s->w, origin, proxy, filter, qshapes_fcn, &shapes);
    hu((uint32_t)shapes.n);
    for (int i = 0; i < shapes.n && i < 64; i++) hu(shapes.ids[i]);
    hu((uint32_t)st.nodeVisits);
    hu((uint32_t)st.leafVisits);
    qst.over[kind] += shapes.n;
    qst.overlaps++;
}

static b3QueryFilter qfilter(void)
{
    uint32_t c = next() % 4;
    uint64_t category = c == 0 ? UINT64_MAX : (1ull << (c - 1));
    uint64_t mask = 1 + next() % 7;
    return (b3QueryFilter){ category, mask, 0, NULL };
}

static void qbattery(WScene* s, int rays, int overlaps, float spread, float height)
{
    for (int i = 0; i < rays; i++) {
        float x = rf(-spread, spread);
        float y = rf(0.2f, height);
        float z = rf(-spread, spread);
        b3Vec3 t = { rf(-4.0f, 4.0f), -rf(3.0f, 9.0f), rf(-4.0f, 4.0f) };
        qray(s, (b3Vec3){ x, y, z }, t, qfilter());
    }
    for (int i = 0; i < overlaps; i++) {
        float x = rf(-spread, spread);
        float y = rf(0.2f, 0.5f * height);
        float z = rf(-spread, spread);
        b3Vec3 origin = { x, y, z };
        b3Vec3 pts[8];
        b3ShapeProxy proxy;
        int kind = i % 3;
        if (kind == 0) {
            pts[0] = b3Vec3_zero;
            proxy = (b3ShapeProxy){ pts, 1, rf(0.2f, 1.2f) };
        } else if (kind == 1) {
            pts[0] = rv(0.6f);
            pts[1] = rv(0.6f);
            proxy = (b3ShapeProxy){ pts, 2, rf(0.1f, 0.5f) };
        } else {
            float hx = rf(0.2f, 0.8f), hy = rf(0.2f, 0.8f), hz = rf(0.2f, 0.8f);
            b3Quat q = rq();
            for (int k = 0; k < 8; k++) {
                b3Vec3 c = { (k & 1) ? hx : -hx, (k & 2) ? hy : -hy, (k & 4) ? hz : -hz };
                pts[k] = b3RotateVector(q, c);
            }
            proxy = (b3ShapeProxy){ pts, 8, 0.0f };
        }
        qover(s, origin, &proxy, qfilter(), kind);
    }
    for (int i = 0; i < 6; i++) {
        b3Vec3 lo = { rf(-spread, spread), rf(0.0f, height), rf(-spread, spread) };
        b3Vec3 e = { rf(1.0f, 5.0f), rf(1.0f, 5.0f), rf(1.0f, 5.0f) };
        b3AABB box = { lo, b3Add(lo, e) };
        QShapes shapes = { .n = 0 };
        b3QueryFilter f = qfilter();
        b3TreeStats st = b3World_OverlapAABB(s->w, box, f, qshapes_fcn, &shapes);
        hu((uint32_t)shapes.n);
        for (int k = 0; k < shapes.n && k < 64; k++) hu(shapes.ids[k]);
        hu((uint32_t)st.nodeVisits);
        hu((uint32_t)st.leafVisits);
        qst.aabb += shapes.n;
    }
}

static void qshape_box(WScene* s, b3Vec3 p, b3Quat q, float hx, float hy, float hz, uint64_t cat, uint64_t mask)
{
    b3BodyId id = wscene_body(s, p, q, b3Vec3_zero, b3Vec3_zero);
    b3BoxHull h = b3MakeBoxHull(hx, hy, hz);
    b3ShapeDef sd = b3DefaultShapeDef();
    sd.filter = (b3Filter){ cat, mask, 0 };
    b3CreateHullShape(id, &sd, &h.base);
}

static void qshape_sphere(WScene* s, b3Vec3 p, float r, uint64_t cat, uint64_t mask)
{
    b3BodyId id = wscene_body(s, p, b3Quat_identity, b3Vec3_zero, b3Vec3_zero);
    b3Sphere sp = { { 0.0f, 0.0f, 0.0f }, r };
    b3ShapeDef sd = b3DefaultShapeDef();
    sd.filter = (b3Filter){ cat, mask, 0 };
    b3CreateSphereShape(id, &sd, &sp);
}

static void qshape_capsule(WScene* s, b3Vec3 p, b3Quat q, float r, float half, uint64_t cat, uint64_t mask)
{
    b3BodyId id = wscene_body(s, p, q, b3Vec3_zero, b3Vec3_zero);
    b3Capsule c = { { 0.0f, -half, 0.0f }, { 0.0f, half, 0.0f }, r };
    b3ShapeDef sd = b3DefaultShapeDef();
    sd.filter = (b3Filter){ cat, mask, 0 };
    b3CreateCapsuleShape(id, &sd, &c);
}

static void qreport(const char* name)
{
    fprintf(stderr, "%s: %d rays: %d closest hits (%d spheres, %d capsules, %d hulls), %d any hits, %d hits in all; %d overlap queries found "
                    "%d sphere, %d capsule, %d hull proxy hits; %d shapes in boxes\n",
            name, qst.rays, qst.closest, qst.kinds[0], qst.kinds[1], qst.kinds[2], qst.any, qst.all, qst.overlaps, qst.over[0], qst.over[1],
            qst.over[2], qst.aabb);
}

static void query_tests(void)
{
    open_tests("queries match Box3D");

    // 24 shapes of the three kinds, with categories and masks, fall for half a second; then rays and overlaps from random places
    if (want("query_world")) {
        begin();
        memset(&qst, 0, sizeof(qst));
        WScene s = wscene_create(-10.0f);
        wscene_ground(&s);
        for (int i = 0; i < 24; i++) {
            uint32_t kind = next() % 3;
            float r = rf(0.2f, 0.6f);
            float hy = rf(0.2f, 0.6f);
            float hz = rf(0.2f, 0.6f);
            float x = rf(-2.5f, 2.5f);
            float z = rf(-2.5f, 2.5f);
            b3Quat q = rq();
            uint64_t cat = 1ull << (next() % 3);
            uint64_t mask = next() % 4 == 0 ? ~2ull : UINT64_MAX;
            if (i == 5) mask = 0;
            b3Vec3 p = { x, 0.6f + (float)i * 0.15f, z };
            if (kind == 0) qshape_box(&s, p, q, r, hy, hz, cat, mask);
            else if (kind == 1) qshape_sphere(&s, p, r, cat, mask);
            else qshape_capsule(&s, p, q, 0.5f * r, hy, cat, mask);
        }
        for (int i = 1; i <= 30; i++) b3World_Step(s.w, 1.0f / 60.0f, 4);
        qbattery(&s, 120, 60, 3.5f, 6.0f);
        qreport("query_world");
        b3DestroyWorld(s.w);
        out("query_world");
    }

    // static shapes that are not moved: rays through centres, along a capsule's axis, from inside, of zero length, along and
    // beside the faces of a box, and then random ones
    if (want("query_static")) {
        begin();
        memset(&qst, 0, sizeof(qst));
        WScene s = wscene_create(-10.0f);
        b3BodyDef bd = b3DefaultBodyDef();
        b3QueryFilter all = { UINT64_MAX, UINT64_MAX, 0, NULL };
        b3Quat zturn = b3MakeQuatFromAxisAngle((b3Vec3){ 0.0f, 0.0f, 1.0f }, 0.5f * B3_PI);
        b3Quat tilt = rq();
        b3Quat diag = b3MakeQuatFromAxisAngle((b3Vec3){ 0.0f, 0.0f, 1.0f }, 0.25f * B3_PI);
        b3Vec3 daxis = b3RotateVector(diag, (b3Vec3){ 0.0f, 1.0f, 0.0f });
        b3Vec3 dperp = b3RotateVector(diag, (b3Vec3){ 1.0f, 0.0f, 0.0f });
        struct { int kind; b3Vec3 p; b3Quat q; float a, b, c; } shapes[] = {
            { 0, { 0.0f, 1.0f, 0.0f }, { { 0, 0, 0 }, 1 }, 1.0f, 0, 0 },
            { 1, { 4.0f, 1.0f, 0.0f }, { { 0, 0, 0 }, 1 }, 0.4f, 0.8f, 0 },
            { 1, { 8.0f, 1.0f, 0.0f }, zturn, 0.4f, 0.8f, 0 },
            { 2, { 0.0f, 1.0f, 4.0f }, { { 0, 0, 0 }, 1 }, 0.5f, 1.0f, 0.5f },
            { 2, { 4.0f, 1.0f, 4.0f }, tilt, 0.5f, 0.7f, 0.9f },
            { 1, { 12.0f, 1.0f, 0.0f }, diag, 0.4f, 0.8f, 0 },
        };
        for (int i = 0; i < 6; i++) {
            bd.position = shapes[i].p;
            bd.rotation = shapes[i].q;
            b3BodyId id = b3CreateBody(s.w, &bd);
            b3ShapeDef sd = b3DefaultShapeDef();
            if (shapes[i].kind == 0) {
                b3Sphere sp = { { 0, 0, 0 }, shapes[i].a };
                b3CreateSphereShape(id, &sd, &sp);
            } else if (shapes[i].kind == 1) {
                b3Capsule c = { { 0, -shapes[i].b, 0 }, { 0, shapes[i].b, 0 }, shapes[i].a };
                b3CreateCapsuleShape(id, &sd, &c);
            } else {
                b3BoxHull h = b3MakeBoxHull(shapes[i].a, shapes[i].b, shapes[i].c);
                b3CreateHullShape(id, &sd, &h.base);
            }
        }
        b3Vec3 po = b3Add((b3Vec3){ 12.0f, 1.0f, 0.0f }, b3Add(b3MulSV(0.5f, dperp), b3MulSV(-3.0f, daxis)));
        b3Vec3 po2 = b3Add((b3Vec3){ 12.0f, 1.0f, 0.0f }, b3Add(b3MulSV(0.3f, dperp), b3MulSV(-3.0f, daxis)));
        struct { b3Vec3 o, t; } rays[] = {
            { { -3, 1, 0 }, { 6, 0, 0 } },      // through the sphere's centre
            { { 0, 1, 0 }, { 0, 3, 0 } },       // from inside the sphere
            { { 0.1f, 1, 0 }, { 0, 0, 0 } },    // zero length, inside
            { { -3, 1, 0.3f }, { 0, 0, 0 } },   // zero length, outside
            { { 4.6f, -2, 0 }, { 0, 6, 0 } },   // parallel to the capsule's axis, beside it
            { { 4.3f, -2, 0 }, { 0, 6, 0 } },   // parallel, inside its radius: the cap
            { { 4, 1, -3 }, { 0, 0, 6 } },      // across the capsule's side
            { { 4, 1, 0 }, { 0, 3, 0 } },       // from inside the capsule
            { { 8, 1, -3 }, { 0, 0, 6 } },      // across the turned capsule
            { { 5, 1, 0 }, { 5, 0, 0 } },       // onto the turned capsule's end
            { { -3, 1, 4 }, { 6, 0, 0 } },      // into the box, parallel to four faces
            { { -3, 3, 4 }, { 6, 0, 0 } },      // beside the box, parallel to four faces
            { { 0, 1, 4 }, { 0, 0, 3 } },       // from inside the box
            { { 0, 1, 7 }, { 0, 0, -6 } },      // onto a box face
            { { 4, 5, 4 }, { 0, -6, 0.5f } },   // onto the tilted box
            { { 4.5f, 1, 4 }, { -8, 0.3f, 0 } },
            { { 0, 3, 0 }, { 0, -1.5f, 0 } },   // ends short of the sphere
            { { 0, 3, 0 }, { 0, -2.5f, 0 } },   // just reaches it
            { { -3, 2, 4 }, { 6, 0, 0 } },      // along the plane of a box face
            { { 0, 1, 4 }, { 0, 2, 0 } },       // up the inside of a box
            { { 0 }, { 0 } },                   // placeholders, set below
            { { 0 }, { 0 } },
        };
        rays[20].o = po;
        rays[20].t = b3MulSV(6.0f, daxis);
        rays[21].o = po2;
        rays[21].t = b3MulSV(6.0f, daxis);
        for (int i = 0; i < 22; i++) qray(&s, rays[i].o, rays[i].t, all);
        qbattery(&s, 80, 45, 5.0f, 2.5f);
        qreport("query_static");
        b3DestroyWorld(s.w);
        out("query_static");
    }

    close_tests();
}
