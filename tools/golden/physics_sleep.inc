// Sections of the sleep golden tests, for engine/physics/solver_set.blood and island.blood. Built on the world scenes
// (physics_world.inc): the same bodies, with sleeping on. Bodies that fall asleep, a touch or a push that wakes them, and islands
// that merge and split are all hashed, with which bodies are awake. The Blood twin is golden_sleep.blood.
#include "physics_world.h"

typedef struct
{
    int sleeps, wakes, splits, maxIslands, minAwake, merges;
    bool was[64];
    int prevIslands;
} SleepStats;

static void sleep_world(WScene* s)
{
    b3World_EnableSleeping(s->w, true);
}

static int sleep_awake_count(WScene* s)
{
    int n = 0;
    for (int i = 0; i < s->count; i++) n += b3Body_IsAwake(s->ids[i]) ? 1 : 0;
    return n;
}

static void sleep_hash(WScene* s)
{
    wscene_hash(s);
    for (int i = 0; i < s->count; i++) hu(b3Body_IsAwake(s->ids[i]) ? 1u : 0u);
    hu((uint32_t)b3World_GetCounters(s->w).islandCount);
}

// One step, with the counts of what changed for the report to stderr.
static void sleep_step(WScene* s, SleepStats* st)
{
    if (b3GetWorldFromId(s->w)->splitIslandId != B3_NULL_INDEX) st->splits++;
    b3World_Step(s->w, 1.0f / 60.0f, 4);
    int islands = b3World_GetCounters(s->w).islandCount;
    if (islands > st->maxIslands) st->maxIslands = islands;
    st->prevIslands = islands;
    for (int i = 0; i < s->count; i++) {
        bool awake = b3Body_IsAwake(s->ids[i]);
        if (st->was[i] && !awake) st->sleeps++;
        if (!st->was[i] && awake) st->wakes++;
        st->was[i] = awake;
    }
}

static void sleep_start(SleepStats* st)
{
    memset(st, 0, sizeof(*st));
    for (int i = 0; i < 64; i++) st->was[i] = true;
    st->minAwake = 1000;
}

static void sleep_note(WScene* s, SleepStats* st)
{
    int a = sleep_awake_count(s);
    if (a < st->minAwake) st->minAwake = a;
}

static void sleep_report(const char* name, WScene* s, SleepStats* st)
{
    fprintf(stderr, "%s: %d fell asleep, %d woke, %d splits, at most %d islands, fewest awake %d of %d, awake at the end %d\n", name,
            st->sleeps, st->wakes, st->splits, st->maxIslands, st->minAwake, s->count, sleep_awake_count(s));
}

static void sleep_finish(const char* name, WScene* s, SleepStats* st)
{
    sleep_report(name, s, st);
    b3DestroyWorld(s->w);
}

static void sleep_tests(void)
{
    open_tests("sleep matches Box3D");

    // a stack, a lone box and a lone sphere fall asleep; a ball dropped on the stack wakes it (a touch), an impulse wakes the
    // box and a velocity wakes the sphere (pushes)
    if (want("sleep_stack")) {
        begin();
        WScene s = wscene_create(-10.0f);
        sleep_world(&s);
        wscene_ground(&s);
        SleepStats st;
        sleep_start(&st);
        for (int i = 0; i < 5; i++) {
            float jx = rf(-0.05f, 0.05f);
            float jz = rf(-0.05f, 0.05f);
            wscene_box(&s, (b3Vec3){ jx, 0.5f + i * 1.02f, jz }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        }
        wscene_box(&s, (b3Vec3){ 8.0f, 0.5f, 0.0f }, b3Quat_identity, 0.4f, 0.5f, 0.3f, b3Vec3_zero, b3Vec3_zero);
        wscene_sphere(&s, (b3Vec3){ -8.0f, 0.5f, 0.0f }, b3Quat_identity, 0.5f, b3Vec3_zero, b3Vec3_zero);
        for (int i = 1; i <= 420; i++) {
            if (i == 150) wscene_sphere(&s, (b3Vec3){ 0.0f, 9.0f, 0.0f }, b3Quat_identity, 0.4f, (b3Vec3){ 0.0f, -4.0f, 0.0f }, b3Vec3_zero);
            if (i == 260) b3Body_ApplyLinearImpulseToCenter(s.ids[5], (b3Vec3){ 900.0f, 0.0f, 0.0f }, true);
            if (i == 330) b3Body_SetLinearVelocity(s.ids[6], (b3Vec3){ 0.0f, 5.0f, 0.0f });
            sleep_step(&s, &st);
            sleep_note(&s, &st);
            if (i % 10 == 0) sleep_hash(&s);
        }
        sleep_finish("sleep_stack", &s, &st);
        out("sleep_stack");
    }

    // a pile falls and settles: bodies of one island sleep before the rest, islands split as contacts end, and one body is put
    // to sleep by hand in the air, with the rest of its island
    if (want("sleep_pile")) {
        begin();
        WScene s = wscene_create(-10.0f);
        sleep_world(&s);
        wscene_ground(&s);
        SleepStats st;
        sleep_start(&st);
        for (int i = 0; i < 24; i++) {
            uint32_t kind = next() % 3;
            float r = rf(0.2f, 0.5f);
            float hy = rf(0.2f, 0.5f);
            float hz = rf(0.2f, 0.5f);
            float x = rf(-6.0f, 6.0f);
            float z = rf(-6.0f, 6.0f);
            b3Quat q = rq();
            wfric = rf(0.1f, 0.9f);
            wrest = rf(0.0f, 0.3f);
            wroll = kind == 0 ? 0.0f : rf(0.0f, 0.1f);
            b3Vec3 p = { x, 1.0f + i * 0.8f, z };
            if (kind == 0) wscene_box(&s, p, q, r, hy, hz, b3Vec3_zero, b3Vec3_zero);
            else if (kind == 1) wscene_sphere(&s, p, q, r, b3Vec3_zero, b3Vec3_zero);
            else wscene_capsule(&s, p, q, 0.5f * r, hy, b3Vec3_zero, b3Vec3_zero);
        }
        for (int i = 1; i <= 720; i++) {
            if (i == 20) b3Body_SetAwake(s.ids[20], false);
            sleep_step(&s, &st);
            sleep_note(&s, &st);
            if (i % 20 == 0) sleep_hash(&s);
        }
        sleep_finish("sleep_pile", &s, &st);
        out("sleep_pile");
    }

    // two stacks sleep, a plank dropped across both wakes them and joins their islands; the plank is then kicked off one stack,
    // the island loses contacts and has to be split before the stacks sleep again
    if (want("sleep_bridge")) {
        begin();
        WScene s = wscene_create(-10.0f);
        sleep_world(&s);
        wscene_ground(&s);
        SleepStats st;
        sleep_start(&st);
        for (int c = 0; c < 2; c++) {
            for (int i = 0; i < 2; i++) {
                float jx = rf(-0.02f, 0.02f);
                wscene_box(&s, (b3Vec3){ (c == 0 ? -3.0f : 3.0f) + jx, 0.5f + i * 1.01f, 0.0f }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
            }
        }
        wscene_box(&s, (b3Vec3){ 0.0f, 0.5f, 5.0f }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        for (int i = 1; i <= 600; i++) {
            if (i == 150) wscene_box(&s, (b3Vec3){ 0.0f, 3.2f, 0.0f }, b3Quat_identity, 4.5f, 0.15f, 0.5f, b3Vec3_zero, b3Vec3_zero);
            if (i == 330) b3Body_SetLinearVelocity(s.ids[5], (b3Vec3){ 4.0f, 3.0f, 0.0f });
            if (i == 450) b3Body_SetAwake(s.ids[4], true);
            sleep_step(&s, &st);
            sleep_note(&s, &st);
            if (i % 10 == 0) sleep_hash(&s);
        }
        sleep_finish("sleep_bridge", &s, &st);
        out("sleep_bridge");
    }

    // a kinematic box moves away from a box that sleeps, close enough to share a contact with it, and a ball that lands on the
    // box wakes it: the contact the two have must follow the box to its new place in the awake set
    if (want("sleep_kinematic")) {
        begin();
        WScene s = wscene_create(-10.0f);
        sleep_world(&s);
        wscene_ground(&s);
        SleepStats st;
        sleep_start(&st);
        wscene_box(&s, (b3Vec3){ 0.0f, 0.5f, 0.0f }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        {
            b3BodyDef bd = b3DefaultBodyDef();
            bd.type = b3_kinematicBody;
            bd.position = (b3Vec3){ 1.04f, 0.5f, 0.0f };
            bd.linearVelocity = (b3Vec3){ 0.06f + rf(0.0f, 0.01f), 0.0f, 0.0f };
            b3BodyId id = b3CreateBody(s.w, &bd);
            b3BoxHull h = b3MakeBoxHull(0.5f, 0.5f, 0.5f);
            b3ShapeDef sd = b3DefaultShapeDef();
            b3CreateHullShape(id, &sd, &h.base);
            s.ids[s.count++] = id;
        }
        for (int i = 1; i <= 150; i++) {
            if (i == 40) wscene_sphere(&s, (b3Vec3){ 0.1f, 1.7f, 0.0f }, b3Quat_identity, 0.3f, (b3Vec3){ 0.0f, -3.0f, 0.0f }, b3Vec3_zero);
            sleep_step(&s, &st);
            sleep_note(&s, &st);
            if (i % 5 == 0) sleep_hash(&s);
        }
        sleep_finish("sleep_kinematic", &s, &st);
        out("sleep_kinematic");
    }

    close_tests();
}
