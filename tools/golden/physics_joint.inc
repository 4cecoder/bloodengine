// Sections of the joint golden tests, for engine/physics/joint.blood. Chains on spherical joints with cone and twist limits, a
// spring and a motor; hinged doors with limits, a spring and a motor; a hub with more joints than the graph has colours (some
// end up in the overflow colour); joints that do and do not let their bodies collide; and joints between bodies that sleep.
// Each step hashes the bodies and, for every joint, where it is (set and colour), the force and torque it holds
// (b3Joint_GetConstraintForce and ...Torque) and its reaction (b3GetJointReaction). The Blood twin is golden_joint.blood.
// Needs physics_world.inc and physics_sleep.inc.
#include "body.h"
#include "joint.h"
#include "constraint_graph.h"

typedef struct
{
    int limitSteps, springSteps, motorSteps, maxOverflow, merges, wakesByJoint, destroyed, fixedSteps;
} JointStats;

static b3JointId jids[48];
static int jcount;
static JointStats jst;

static b3World* jworld(WScene* s) { return b3GetWorldFromId(s->w); }

static void jstart(void)
{
    jcount = 0;
    memset(&jst, 0, sizeof(jst));
}

static b3BodyId jground(WScene* s)
{
    b3BodyDef bd = b3DefaultBodyDef();
    bd.position = (b3Vec3){ 0.0f, -1.0f, 0.0f };
    b3BodyId g = b3CreateBody(s->w, &bd);
    b3BoxHull gh = b3MakeBoxHull(20.0f, 1.0f, 20.0f);
    b3ShapeDef sd = b3DefaultShapeDef();
    b3CreateHullShape(g, &sd, &gh.base);
    return g;
}

static b3BodyId jstatic_box(WScene* s, b3Vec3 p, float h)
{
    b3BodyDef bd = b3DefaultBodyDef();
    bd.position = p;
    b3BodyId id = b3CreateBody(s->w, &bd);
    b3BoxHull bh = b3MakeBoxHull(h, h, h);
    b3ShapeDef sd = b3DefaultShapeDef();
    b3CreateHullShape(id, &sd, &bh.base);
    return id;
}

static b3JointDef jbase(b3BodyId a, b3Vec3 pa, b3Quat qa, b3BodyId b, b3Vec3 pb, b3Quat qb, bool collide)
{
    b3RevoluteJointDef d = b3DefaultRevoluteJointDef();
    d.base.bodyIdA = a;
    d.base.bodyIdB = b;
    d.base.localFrameA.p = pa;
    d.base.localFrameA.q = qa;
    d.base.localFrameB.p = pb;
    d.base.localFrameB.q = qb;
    d.base.collideConnected = collide;
    return d.base;
}

static b3JointId jnote(b3JointId id)
{
    jids[jcount++] = id;
    return id;
}

static b3RevoluteJointDef jrev_def(b3BodyId a, b3Vec3 pa, b3Quat qa, b3BodyId b, b3Vec3 pb, b3Quat qb, bool collide)
{
    b3RevoluteJointDef d = b3DefaultRevoluteJointDef();
    d.base = jbase(a, pa, qa, b, pb, qb, collide);
    return d;
}

static b3SphericalJointDef jsph_def(b3BodyId a, b3Vec3 pa, b3Quat qa, b3BodyId b, b3Vec3 pb, b3Quat qb, bool collide)
{
    b3SphericalJointDef d = b3DefaultSphericalJointDef();
    d.base = jbase(a, pa, qa, b, pb, qb, collide);
    return d;
}

static float jabs(float x) { return x < 0.0f ? -x : x; }

static bool jnonzero(b3Vec3 v) { return v.x != 0.0f || v.y != 0.0f || v.z != 0.0f; }

static b3Joint* jget(WScene* s, int i)
{
    return b3Array_Get(jworld(s)->joints, jids[i].index1 - 1);
}

static void jhash(WScene* s)
{
    b3World* world = jworld(s);
    for (int i = 0; i < jcount; i++) {
        b3Joint* j = jget(s, i);
        hu((uint32_t)j->setIndex);
        hu((uint32_t)j->colorIndex);
        hv(b3Joint_GetConstraintForce(jids[i]));
        hv(b3Joint_GetConstraintTorque(jids[i]));
        float f, t;
        b3GetJointReaction(world, b3GetJointSim(world, j), world->inv_h, &f, &t);
        hf(f);
        hf(t);
    }
}

// What the joints did this step, for the report.
static void jnote_step(WScene* s)
{
    b3World* world = jworld(s);
    int overflow = 0;
    for (int i = 0; i < jcount; i++) {
        b3Joint* j = jget(s, i);
        if (j->setIndex != b3_awakeSet) continue;
        if (j->colorIndex == B3_OVERFLOW_INDEX) overflow++;
        b3JointSim* sim = b3GetJointSim(world, j);
        if (sim->fixedRotation) jst.fixedSteps++;
        if (sim->type == b3_revoluteJoint) {
            b3RevoluteJoint* r = &sim->revoluteJoint;
            if (r->lowerImpulse > 0.0f || r->upperImpulse > 0.0f) jst.limitSteps++;
            if (r->enableSpring && r->springImpulse != 0.0f) jst.springSteps++;
            if (r->enableMotor && r->motorImpulse != 0.0f) jst.motorSteps++;
        } else {
            b3SphericalJoint* r = &sim->sphericalJoint;
            if (r->swingImpulse > 0.0f || r->lowerTwistImpulse > 0.0f || r->upperTwistImpulse > 0.0f) jst.limitSteps++;
            if (r->enableSpring && jnonzero(r->springImpulse)) jst.springSteps++;
            if (r->enableMotor && jnonzero(r->motorImpulse)) jst.motorSteps++;
        }
    }
    if (overflow > jst.maxOverflow) jst.maxOverflow = overflow;
}

static void jstep_n(WScene* s, int subSteps)
{
    b3World_Step(s->w, 1.0f / 60.0f, subSteps);
    jnote_step(s);
}

static void jstep(WScene* s) { jstep_n(s, 4); }

static void jreport(const char* name, WScene* s)
{
    fprintf(stderr,
            "%s: %d joints, a limit held in %d joint-steps, a spring pulled in %d, a motor pushed in %d, at most %d in the overflow colour, "
            "%d set merges, %d joints woke a set, %d contacts destroyed by joints, fixed rotation in %d joint-steps\n",
            name, jcount, jst.limitSteps, jst.springSteps, jst.motorSteps, jst.maxOverflow, jst.merges, jst.wakesByJoint, jst.destroyed, jst.fixedSteps);
    b3DestroyWorld(s->w);
}

static b3Quat jquat_x(float turns) { return b3MakeQuatFromAxisAngle((b3Vec3){ 1.0f, 0.0f, 0.0f }, turns); }

static void joint_tests(void)
{
    open_tests("joints match Box3D");

    // A chain hangs from a static anchor on spherical joints: every link has a cone limit, then in turn a twist limit, a spring
    // to a target rotation, and a motor. Two balls hit it; the lowest link rests on the ground.
    if (want("joint_chain")) {
        begin();
        WScene s = wscene_create(-10.0f);
        jstart();
        jground(&s);
        b3BodyId anchor = jstatic_box(&s, (b3Vec3){ 0.0f, 6.0f, 0.0f }, 0.2f);
        b3BodyId prev = anchor;
        b3Quat down = jquat_x(0.5f * B3_PI);
        for (int i = 0; i < 6; i++) {
            b3Vec3 w = rv(0.5f);
            wscene_capsule(&s, (b3Vec3){ 0.0f, 5.5f - (float)i, 0.0f }, b3Quat_identity, 0.15f, 0.35f, b3Vec3_zero, w);
            b3BodyId link = s.ids[s.count - 1];
            b3SphericalJointDef d = jsph_def(prev, i == 0 ? b3Vec3_zero : (b3Vec3){ 0.0f, -0.5f, 0.0f }, down, link, (b3Vec3){ 0.0f, 0.5f, 0.0f }, down, false);
            d.enableConeLimit = true;
            d.coneAngle = rf(0.3f, 1.0f);
            if (i % 3 == 0) {
                d.enableTwistLimit = true;
                d.lowerTwistAngle = -rf(0.2f, 0.6f);
                d.upperTwistAngle = rf(0.2f, 0.6f);
            } else if (i % 3 == 1) {
                d.enableSpring = true;
                d.hertz = rf(2.0f, 8.0f);
                d.dampingRatio = 0.3f;
                d.targetRotation = b3MakeQuatFromAxisAngle((b3Vec3){ 0.0f, 1.0f, 0.0f }, rf(-0.4f, 0.4f));
            } else {
                d.enableMotor = true;
                d.maxMotorTorque = rf(1.0f, 4.0f);
                d.motorVelocity = rv(0.5f);
            }
            jnote(b3CreateSphericalJoint(s.w, &d));
            prev = link;
        }
        for (int i = 1; i <= 300; i++) {
            if (i == 25) wscene_sphere(&s, (b3Vec3){ -6.0f, 2.5f, 0.3f }, b3Quat_identity, 0.5f, (b3Vec3){ 14.0f, 0.0f, 0.0f }, b3Vec3_zero);
            if (i == 120) wscene_sphere(&s, (b3Vec3){ 6.0f, 4.0f, 0.0f }, b3Quat_identity, 0.5f, (b3Vec3){ -12.0f, 0.0f, rf(0.0f, 1.0f) }, b3Vec3_zero);
            jstep(&s);
            if (i % 5 == 0) {
                wscene_hash(&s);
                jhash(&s);
            }
        }
        jreport("joint_chain", &s);
        out("joint_chain");
    }

    // Three doors hinge on the ground (a static body) with limits; one has a spring to a target angle, one a motor that drives
    // it against its limit. A panel hangs on the first door's edge, a joint between two dynamic bodies.
    if (want("joint_door")) {
        begin();
        WScene s = wscene_create(-10.0f);
        jstart();
        b3BodyId ground = jground(&s);
        b3Quat up = jquat_x(-0.5f * B3_PI);
        for (int d = 0; d < 3; d++) {
            float x0 = 5.0f * (float)d;
            wscene_box(&s, (b3Vec3){ x0 + 0.6f, 1.0f, 0.0f }, b3Quat_identity, 0.6f, 1.0f, 0.08f, b3Vec3_zero, b3Vec3_zero);
            b3BodyId door = s.ids[s.count - 1];
            b3RevoluteJointDef jd = jrev_def(ground, (b3Vec3){ x0, 2.0f, 0.0f }, up, door, (b3Vec3){ -0.6f, 0.0f, 0.0f }, up, false);
            jd.enableLimit = true;
            if (d == 0) {
                jd.lowerAngle = -rf(0.3f, 0.5f);
                jd.upperAngle = rf(0.8f, 1.2f);
            } else if (d == 1) {
                jd.lowerAngle = -rf(0.3f, 0.5f);
                jd.upperAngle = rf(0.8f, 1.2f);
                jd.enableSpring = true;
                jd.hertz = rf(2.0f, 5.0f);
                jd.dampingRatio = 0.4f;
                jd.targetAngle = rf(0.3f, 0.7f);
            } else {
                jd.lowerAngle = -0.2f;
                jd.upperAngle = rf(0.5f, 0.9f);
                jd.enableMotor = true;
                jd.motorSpeed = rf(1.0f, 2.0f);
                jd.maxMotorTorque = rf(50.0f, 150.0f);
            }
            jnote(b3CreateRevoluteJoint(s.w, &jd));
        }
        wscene_box(&s, (b3Vec3){ 1.6f, 1.0f, 0.0f }, b3Quat_identity, 0.4f, 0.5f, 0.06f, b3Vec3_zero, b3Vec3_zero);
        {
            b3RevoluteJointDef jd = jrev_def(s.ids[0], (b3Vec3){ 0.6f, 0.0f, 0.0f }, up, s.ids[3], (b3Vec3){ -0.4f, 0.0f, 0.0f }, up, false);
            jd.enableLimit = true;
            jd.lowerAngle = -1.0f;
            jd.upperAngle = 1.0f;
            jd.enableSpring = true;
            jd.hertz = 1.5f;
            jd.dampingRatio = 0.5f;
            jnote(b3CreateRevoluteJoint(s.w, &jd));
        }
        for (int i = 1; i <= 300; i++) {
            if (i == 15) wscene_sphere(&s, (b3Vec3){ 0.8f, 1.0f, 5.0f }, b3Quat_identity, 0.4f, (b3Vec3){ 0.0f, 0.0f, -(8.0f + rf(0.0f, 2.0f)) }, b3Vec3_zero);
            if (i == 60) wscene_sphere(&s, (b3Vec3){ 5.8f, 1.0f, -5.0f }, b3Quat_identity, 0.4f, (b3Vec3){ 0.0f, 0.0f, 9.0f + rf(0.0f, 2.0f) }, b3Vec3_zero);
            if (i == 140) wscene_sphere(&s, (b3Vec3){ 0.8f, 1.0f, 5.0f }, b3Quat_identity, 0.4f, (b3Vec3){ 0.0f, 0.0f, -(10.0f + rf(0.0f, 2.0f)) }, b3Vec3_zero);
            jstep_n(&s, 2);
            if (i % 5 == 0) {
                wscene_hash(&s);
                jhash(&s);
            }
        }
        jreport("joint_door", &s);
        out("joint_door");
    }

    // A hub with 24 joints to bodies around it: the hub is in the first colours one after the other, so the last four joints do
    // not fit the 20 colours for joints between dynamic bodies and go to the overflow colour, with the hub's contacts, while
    // boxes dropped on the whole fall around. Every third joint is a hinge, the rest spherical with limits on some.
    if (want("joint_hub")) {
        begin();
        WScene s = wscene_create(-10.0f);
        jstart();
        jground(&s);
        wscene_sphere(&s, (b3Vec3){ 0.0f, 4.0f, 0.0f }, b3Quat_identity, 0.6f, b3Vec3_zero, b3Vec3_zero);
        b3BodyId hub = s.ids[0];
        for (int i = 0; i < 24; i++) {
            b3CosSin cs = b3ComputeCosSin(2.0f * B3_PI * (float)i / 24.0f);
            b3Vec3 dir = { cs.cosine, 0.0f, cs.sine };
            b3Vec3 w = rv(0.3f);
            wscene_box(&s, (b3Vec3){ 2.6f * dir.x, 4.0f, 2.6f * dir.z }, b3Quat_identity, 0.25f, 0.25f, 0.25f, b3Vec3_zero, w);
            b3BodyId sat = s.ids[s.count - 1];
            b3Vec3 pa = b3MulSV(1.3f, dir);
            b3Vec3 pb = b3Neg(pa);
            if (i % 3 == 0) {
                b3RevoluteJointDef d = jrev_def(hub, pa, b3Quat_identity, sat, pb, b3Quat_identity, false);
                d.enableLimit = true;
                d.lowerAngle = -0.5f;
                d.upperAngle = 0.5f;
                jnote(b3CreateRevoluteJoint(s.w, &d));
            } else {
                b3SphericalJointDef d = jsph_def(hub, pa, b3Quat_identity, sat, pb, b3Quat_identity, false);
                d.enableConeLimit = i % 2 == 0;
                d.coneAngle = 0.8f;
                d.enableTwistLimit = i % 4 == 1;
                d.lowerTwistAngle = -0.5f;
                d.upperTwistAngle = 0.5f;
                jnote(b3CreateSphericalJoint(s.w, &d));
            }
        }
        for (int i = 1; i <= 240; i++) {
            if (i == 40) {
                for (int k = 0; k < 6; k++) {
                    float x = rf(-1.0f, 1.0f);
                    float z = rf(-1.0f, 1.0f);
                    wscene_box(&s, (b3Vec3){ x, 7.0f + (float)k, z }, b3Quat_identity, 0.3f, 0.3f, 0.3f, b3Vec3_zero, b3Vec3_zero);
                }
            }
            jstep(&s);
            if (i % 6 == 0) {
                wscene_hash(&s);
                jhash(&s);
            }
        }
        jreport("joint_hub", &s);
        out("joint_hub");
    }

    // Boxes that already touch get a joint made after a few steps: one that keeps them from colliding destroys their contact,
    // one that does not leaves it. A box is joined to the ground and so loses its contact with it, and a ball lands on a hinged
    // stack.
    if (want("joint_collide")) {
        begin();
        WScene s = wscene_create(-10.0f);
        jstart();
        b3BodyId ground = jground(&s);
        wscene_box(&s, (b3Vec3){ -3.0f, 0.5f, 0.0f }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        wscene_box(&s, (b3Vec3){ -2.5f, 0.5f, 0.0f }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        wscene_box(&s, (b3Vec3){ 3.0f, 0.5f, 0.0f }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        wscene_box(&s, (b3Vec3){ 3.5f, 0.5f, 0.0f }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        wscene_box(&s, (b3Vec3){ 0.0f, 0.5f, 3.0f }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        wscene_box(&s, (b3Vec3){ 0.0f, 1.5f, 3.0f }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        wscene_box(&s, (b3Vec3){ 0.0f, 0.5f, -4.0f }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        {
            // a box that cannot turn, hung from the ground: the joint finds no rotation to hold (fixedRotation)
            b3BodyDef bd = b3DefaultBodyDef();
            bd.type = b3_dynamicBody;
            bd.position = (b3Vec3){ -6.0f, 2.0f, -2.0f };
            bd.motionLocks.angularX = true;
            bd.motionLocks.angularY = true;
            bd.motionLocks.angularZ = true;
            b3BodyId id = b3CreateBody(s.w, &bd);
            b3BoxHull h = b3MakeBoxHull(0.5f, 0.5f, 0.5f);
            b3ShapeDef sd = b3DefaultShapeDef();
            b3CreateHullShape(id, &sd, &h.base);
            s.ids[s.count++] = id;
        }
        for (int i = 1; i <= 150; i++) {
            if (i == 4) {
                int before = b3World_GetCounters(s.w).contactCount;
                { b3RevoluteJointDef d_ = jrev_def(s.ids[0], (b3Vec3){ 0.25f, 0.0f, 0.0f }, b3Quat_identity, s.ids[1], (b3Vec3){ -0.25f, 0.0f, 0.0f }, b3Quat_identity, false); jnote(b3CreateRevoluteJoint(s.w, &d_)); }
                { b3SphericalJointDef d_ = jsph_def(s.ids[2], (b3Vec3){ 0.25f, 0.0f, 0.0f }, b3Quat_identity, s.ids[3], (b3Vec3){ -0.25f, 0.0f, 0.0f }, b3Quat_identity, true); jnote(b3CreateSphericalJoint(s.w, &d_)); }
                {
                    b3RevoluteJointDef d = jrev_def(s.ids[4], (b3Vec3){ 0.0f, 0.5f, 0.0f }, b3Quat_identity, s.ids[5], (b3Vec3){ 0.0f, -0.5f, 0.0f }, b3Quat_identity, false);
                    d.enableLimit = true;
                    d.lowerAngle = -0.3f;
                    d.upperAngle = 0.3f;
                    jnote(b3CreateRevoluteJoint(s.w, &d));
                }
                { b3SphericalJointDef d_ = jsph_def(ground, (b3Vec3){ 0.0f, 1.0f, -4.0f }, b3Quat_identity, s.ids[6], (b3Vec3){ 0.0f, -0.5f, 0.0f }, b3Quat_identity, false); jnote(b3CreateSphericalJoint(s.w, &d_)); }
                {
                    b3RevoluteJointDef d_ = jrev_def(ground, (b3Vec3){ -6.0f, 4.0f, -2.0f }, b3Quat_identity, s.ids[7], (b3Vec3){ 0.0f, 1.0f, 0.0f }, b3Quat_identity, false);
                    jnote(b3CreateRevoluteJoint(s.w, &d_));
                }
                int after = b3World_GetCounters(s.w).contactCount;
                jst.destroyed = before - after;
            }
            if (i == 80) wscene_sphere(&s, (b3Vec3){ 0.1f, 4.0f, 3.0f }, b3Quat_identity, 0.4f, (b3Vec3){ rf(-1.0f, 1.0f), -3.0f, 0.0f }, b3Vec3_zero);
            jstep(&s);
            if (i % 5 == 0) {
                wscene_hash(&s);
                jhash(&s);
            }
        }
        jreport("joint_collide", &s);
        out("joint_collide");
    }

    // Joints and sleep: a chain hanging from the world and a hinged door come to rest and sleep with their joints; a ball wakes
    // the door; a joint made between two boxes that sleep in different sets merges the sets; a ball that hits one wakes both;
    // a joint made to a falling ball wakes a sleeping box.
    if (want("joint_sleep")) {
        begin();
        WScene s = wscene_create(-10.0f);
        sleep_world(&s);
        jstart();
        SleepStats st;
        sleep_start(&st);
        b3BodyId ground = jground(&s);
        b3BodyId anchor = jstatic_box(&s, (b3Vec3){ -5.0f, 4.0f, 0.0f }, 0.2f);
        b3BodyId prev = anchor;
        b3Quat down = jquat_x(0.5f * B3_PI);
        for (int i = 0; i < 3; i++) {
            b3Vec3 w = rv(0.5f);
            wscene_capsule(&s, (b3Vec3){ -5.0f, 3.5f - (float)i, 0.0f }, b3Quat_identity, 0.15f, 0.35f, b3Vec3_zero, w);
            b3BodyId link = s.ids[s.count - 1];
            b3SphericalJointDef d = jsph_def(prev, i == 0 ? b3Vec3_zero : (b3Vec3){ 0.0f, -0.5f, 0.0f }, down, link, (b3Vec3){ 0.0f, 0.5f, 0.0f }, down, false);
            d.enableConeLimit = true;
            d.coneAngle = 0.6f;
            jnote(b3CreateSphericalJoint(s.w, &d));
            prev = link;
        }
        b3Quat up = jquat_x(-0.5f * B3_PI);
        wscene_box(&s, (b3Vec3){ 3.6f, 1.0f, 0.0f }, b3Quat_identity, 0.6f, 1.0f, 0.08f, b3Vec3_zero, (b3Vec3){ 0.0f, rf(1.5f, 2.5f), 0.0f });
        b3BodyId door = s.ids[s.count - 1];
        {
            b3RevoluteJointDef d = jrev_def(ground, (b3Vec3){ 3.0f, 2.0f, 0.0f }, up, door, (b3Vec3){ -0.6f, 0.0f, 0.0f }, up, false);
            d.enableLimit = true;
            d.lowerAngle = -0.8f;
            d.upperAngle = 0.8f;
            d.enableSpring = true;
            d.hertz = 3.0f;
            d.dampingRatio = 1.0f;
            jnote(b3CreateRevoluteJoint(s.w, &d));
        }
        wscene_box(&s, (b3Vec3){ -1.0f, 0.5f, 0.0f }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        int left = s.count - 1;
        wscene_box(&s, (b3Vec3){ 1.0f, 0.5f, 0.0f }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        int right = s.count - 1;
        wscene_box(&s, (b3Vec3){ 7.0f, 0.5f, 0.0f }, b3Quat_identity, 0.5f, 0.5f, 0.5f, b3Vec3_zero, b3Vec3_zero);
        int far = s.count - 1;
        int ball = -1;
        for (int i = 1; i <= 700; i++) {
            if (i == 400) wscene_sphere(&s, (b3Vec3){ 3.7f, 1.0f, 5.0f }, b3Quat_identity, 0.4f, (b3Vec3){ 0.0f, 0.0f, -9.0f }, b3Vec3_zero);
            if (i == 300) {
                b3World* world = jworld(&s);
                int sa = b3Array_Get(world->bodies, s.ids[left].index1 - 1)->setIndex;
                int sb = b3Array_Get(world->bodies, s.ids[right].index1 - 1)->setIndex;
                if (sa != sb && sa >= b3_firstSleepingSet && sb >= b3_firstSleepingSet) jst.merges++;
                { b3SphericalJointDef d_ = jsph_def(s.ids[left], (b3Vec3){ 0.5f, 0.0f, 0.0f }, b3Quat_identity, s.ids[right], (b3Vec3){ -0.5f, 0.0f, 0.0f }, b3Quat_identity, true); jnote(b3CreateSphericalJoint(s.w, &d_)); }
            }
            if (i == 480) wscene_sphere(&s, (b3Vec3){ 1.2f, 3.0f, 0.1f }, b3Quat_identity, 0.4f, (b3Vec3){ 0.0f, -2.0f, 0.0f }, b3Vec3_zero);
            if (i == 580) {
                wscene_sphere(&s, (b3Vec3){ 7.4f, 3.0f, 0.0f }, b3Quat_identity, 0.3f, (b3Vec3){ 0.0f, -1.0f, 0.0f }, b3Vec3_zero);
                ball = s.count - 1;
            }
            if (i == 581) {
                b3World* world = jworld(&s);
                if (b3Array_Get(world->bodies, s.ids[far].index1 - 1)->setIndex >= b3_firstSleepingSet) jst.wakesByJoint++;
                { b3SphericalJointDef d_ = jsph_def(s.ids[far], (b3Vec3){ 0.0f, 0.5f, 0.0f }, b3Quat_identity, s.ids[ball], (b3Vec3){ 0.0f, -0.9f, 0.0f }, b3Quat_identity, false); jnote(b3CreateSphericalJoint(s.w, &d_)); }
            }
            sleep_step(&s, &st);
            jnote_step(&s);
            sleep_note(&s, &st);
            if (i % 10 == 0) {
                sleep_hash(&s);
                jhash(&s);
            }
        }
        sleep_report("joint_sleep", &s, &st);
        jreport("joint_sleep", &s);
        out("joint_sleep");
    }

    close_tests();
}
