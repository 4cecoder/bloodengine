// Sections of the world golden tests, for engine/physics/world.blood. Each scene is built and run with Box3D itself (one worker,
// scalar build) and the body states are hashed at checkpoints; Blood's twin is golden_world.blood and must draw the same numbers
// in the same order.

static float wfric = 0.6f, wrest = 0.0f, wroll = 0.0f;

typedef struct
{
    b3WorldId w;
    b3BodyId ids[64];
    int count;
} WScene;

static WScene wscene_create(float gy)
{
    b3WorldDef wd = b3DefaultWorldDef();
    wd.workerCount = 1;
    wd.enableSleep = false;
    wd.gravity = (b3Vec3){ 0.0f, gy, 0.0f };
    WScene s;
    wfric = 0.6f; wrest = 0.0f; wroll = 0.0f;
    s.w = b3CreateWorld(&wd);
    s.count = 0;
    return s;
}

static void wscene_ground(WScene* s)
{
    b3BodyDef bd = b3DefaultBodyDef();
    bd.position = (b3Vec3){ 0.0f, -1.0f, 0.0f };
    b3BodyId g = b3CreateBody(s->w, &bd);
    b3BoxHull gh = b3MakeBoxHull(20.0f, 1.0f, 20.0f);
    b3ShapeDef sd = b3DefaultShapeDef();
    b3CreateHullShape(g, &sd, &gh.base);
}

static b3BodyId wscene_body(WScene* s, b3Vec3 p, b3Quat q, b3Vec3 v, b3Vec3 w)
{
    b3BodyDef bd = b3DefaultBodyDef();
    bd.type = b3_dynamicBody;
    bd.position = p;
    bd.rotation = q;
    bd.linearVelocity = v;
    bd.angularVelocity = w;
    b3BodyId id = b3CreateBody(s->w, &bd);
    s->ids[s->count++] = id;
    return id;
}

static void wscene_box(WScene* s, b3Vec3 p, b3Quat q, float hx, float hy, float hz, b3Vec3 v, b3Vec3 w)
{
    b3BodyId id = wscene_body(s, p, q, v, w);
    b3BoxHull h = b3MakeBoxHull(hx, hy, hz);
    b3ShapeDef sd = b3DefaultShapeDef();
    sd.baseMaterial.friction = wfric;
    sd.baseMaterial.restitution = wrest;
    sd.baseMaterial.rollingResistance = wroll;
    b3CreateHullShape(id, &sd, &h.base);
}

static void wscene_sphere(WScene* s, b3Vec3 p, b3Quat q, float r, b3Vec3 v, b3Vec3 w)
{
    b3BodyId id = wscene_body(s, p, q, v, w);
    b3Sphere sp = { { 0.0f, 0.0f, 0.0f }, r };
    b3ShapeDef sd = b3DefaultShapeDef();
    sd.baseMaterial.friction = wfric;
    sd.baseMaterial.restitution = wrest;
    sd.baseMaterial.rollingResistance = wroll;
    b3CreateSphereShape(id, &sd, &sp);
}

static void wscene_capsule(WScene* s, b3Vec3 p, b3Quat q, float r, float half, b3Vec3 v, b3Vec3 w)
{
    b3BodyId id = wscene_body(s, p, q, v, w);
    b3Capsule c = { { 0.0f, -half, 0.0f }, { 0.0f, half, 0.0f }, r };
    b3ShapeDef sd = b3DefaultShapeDef();
    sd.baseMaterial.friction = wfric;
    sd.baseMaterial.restitution = wrest;
    sd.baseMaterial.rollingResistance = wroll;
    b3CreateCapsuleShape(id, &sd, &c);
}

static void wscene_hash(WScene* s)
{
    for (int i = 0; i < s->count; i++) {
        b3Vec3 p = b3Body_GetPosition(s->ids[i]);
        b3Quat q = b3Body_GetRotation(s->ids[i]);
        b3Vec3 v = b3Body_GetLinearVelocity(s->ids[i]);
        b3Vec3 w = b3Body_GetAngularVelocity(s->ids[i]);
        hv(p);
        hf(q.v.x); hf(q.v.y); hf(q.v.z); hf(q.s);
        hv(v);
        hv(w);
    }
}

static void wscene_run(WScene* s, int steps, int every)
{
    for (int i = 1; i <= steps; i++) {
        b3World_Step(s->w, 1.0f / 60.0f, 4);
        if (i % every == 0) wscene_hash(s);
    }
    b3DestroyWorld(s->w);
}

static void world(void)
{
    open_tests("world matches Box3D");

    if (want("world_stack")) {
        begin();
        WScene s = wscene_create(-10.0f);
        wscene_ground(&s);
        for (int i = 0; i < 6; i++) {
            float jx = rf(-0.1f, 0.1f);
            float jz = rf(-0.1f, 0.1f);
            wscene_box(&s, (b3Vec3){ jx, 0.5f + i * 1.05f, jz }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        }
        wscene_run(&s, 90, 15);
        out("world_stack");
    }

    if (want("world_pile")) {
        begin();
        WScene s = wscene_create(-10.0f);
        wscene_ground(&s);
        for (int i = 0; i < 24; i++) {
            uint32_t kind = next() % 3;
            float r = rf(0.2f, 0.5f);
            float hy = rf(0.2f, 0.5f);
            float hz = rf(0.2f, 0.5f);
            float x = rf(-2.0f, 2.0f);
            float z = rf(-2.0f, 2.0f);
            b3Quat q = rq();
            wfric = rf(0.1f, 0.9f);
            wrest = rf(0.0f, 0.6f);
            wroll = kind == 0 ? 0.0f : rf(0.0f, 0.1f);
            b3Vec3 p = { x, 1.0f + i * 0.8f, z };
            if (kind == 0) wscene_box(&s, p, q, r, hy, hz, b3Vec3_zero, b3Vec3_zero);
            else if (kind == 1) wscene_sphere(&s, p, q, r, b3Vec3_zero, b3Vec3_zero);
            else wscene_capsule(&s, p, q, 0.5f * r, hy, b3Vec3_zero, b3Vec3_zero);
        }
        wscene_run(&s, 180, 6);
        out("world_pile");
    }

    if (want("world_bounce")) {
        begin();
        WScene s = wscene_create(-10.0f);
        wscene_ground(&s);
        for (int i = 0; i < 6; i++) {
            wfric = 0.6f;
            wrest = rf(0.3f, 0.8f);
            wroll = 0.0f;
            float h = rf(2.0f, 5.0f);
            b3Vec3 p = { -6.0f + 2.5f * i, h, 0.0f };
            if (i % 3 == 0) wscene_box(&s, p, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
            else if (i % 3 == 1) wscene_sphere(&s, p, b3Quat_identity, 0.5f, b3Vec3_zero, b3Vec3_zero);
            else wscene_capsule(&s, p, b3Quat_identity, 0.4f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        }
        wscene_run(&s, 120, 1);
        out("world_bounce");
    }

    if (want("world_ball")) {
        begin();
        WScene s = wscene_create(-10.0f);
        wscene_ground(&s);
        {
            b3BodyDef bd = b3DefaultBodyDef();
            bd.position = (b3Vec3){ 0.0f, 3.0f, 0.0f };
            b3BodyId wall = b3CreateBody(s.w, &bd);
            b3BoxHull wh = b3MakeBoxHull(0.05f, 3.0f, 6.0f);
            b3ShapeDef sd = b3DefaultShapeDef();
            b3CreateHullShape(wall, &sd, &wh.base);
        }
        for (int i = 0; i < 4; i++) {
            float vx = rf(80.0f, 140.0f);
            float y = rf(1.0f, 5.0f);
            float z = rf(-3.0f, 3.0f);
            b3Vec3 w = rv(5.0f);
            b3Vec3 p = { -12.0f, y, z };
            b3Vec3 v = { vx, 0.0f, 0.0f };
            if (i % 2 == 0) wscene_sphere(&s, p, b3Quat_identity, 0.4f, v, b3Vec3_zero);
            else wscene_box(&s, p, b3Quat_identity, 0.3f, 0.3f, 0.3f, v, w);
        }
        wscene_run(&s, 60, 1);
        out("world_ball");
    }

    if (want("world_spin")) {
        begin();
        WScene s = wscene_create(0.0f);
        b3Vec3 w = rv(8.0f);
        wscene_box(&s, b3Vec3_zero, b3Quat_identity, 0.3f, 0.5f, 0.8f, b3Vec3_zero, w);
        wscene_run(&s, 120, 10);
        out("world_spin");
    }

    // a plate with more bodies on it than the graph has colours, so that some contacts overflow
    if (want("world_crowd")) {
        begin();
        WScene s = wscene_create(-10.0f);
        wscene_ground(&s);
        wrest = 0.2f; wroll = 0.05f;
        wscene_box(&s, (b3Vec3){ 0.0f, 0.6f, 0.0f }, b3Quat_identity, 4.0f, 0.25f, 3.0f, b3Vec3_zero, b3Vec3_zero);
        for (int i = 0; i < 40; i++) {
            float y = rf(1.2f, 2.0f);
            b3Quat q = rq();
            b3Vec3 v = rv(2.0f);
            wfric = rf(0.1f, 0.9f);
            wrest = i % 4 == 0 ? 0.0f : rf(0.1f, 0.6f);
            wroll = i % 3 == 0 ? 0.0f : rf(0.01f, 0.1f);
            b3Vec3 p = { -3.5f + (i % 8) * 1.0f, y, -2.0f + (i / 8) * 1.0f };
            if (i % 3 == 0) wscene_box(&s, p, q, 0.3f, 0.25f, 0.2f, v, b3Vec3_zero);
            else if (i % 3 == 1) wscene_sphere(&s, p, q, 0.3f, v, b3Vec3_zero);
            else wscene_capsule(&s, p, q, 0.2f, 0.2f, v, b3Vec3_zero);
        }
        int most = 0;
        for (int i = 1; i <= 120; i++) {
            b3World_Step(s.w, 1.0f / 60.0f, 4);
            int n = b3World_GetCounters(s.w).colorCounts[23];
            if (n > most) most = n;
            hu((uint32_t)n);
            if (i % 5 == 0) wscene_hash(&s);
        }
        fprintf(stderr, "world_crowd: at most %d overflow contacts\n", most);
        b3DestroyWorld(s.w);
        out("world_crowd");
    }

    close_tests();
}
