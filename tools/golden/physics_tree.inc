// Sections of the tree golden tests, for engine/physics/tree.blood. See physics.c; Blood's twin is golden_tree.blood.
// Every scenario hashes what Box3D's dynamic tree does: the ids it hands out, the order queries and casts visit proxies, and
// the whole node array (boxes, links, heights, flags) and proxy array after each batch of changes.
#include "dynamic_tree.h"

static b3AABB tree_rbox(float spread, float lo, float hi)
{
    b3Vec3 c = rv(spread);
    float rx = rf(lo, hi);
    float ry = rf(lo, hi);
    float rz = rf(lo, hi);
    b3AABB a = { { c.x - rx, c.y - ry, c.z - rz }, { c.x + rx, c.y + ry, c.z + rz } };
    return a;
}

static void tree_hash64(uint64_t w)
{
    hu((uint32_t)w);
    hu((uint32_t)(w >> 32));
}

static uint64_t tree_ruser(void)
{
    uint32_t hi = next();
    uint32_t lo = next();
    return ((uint64_t)hi << 32) | lo;
}

static uint64_t tree_rcat(void)
{
    return 1ull << (next() % 4);
}

static void tree_hash(const b3DynamicTree* t)
{
    hu((uint32_t)t->nodeEnd);
    hu((uint32_t)t->nodeCapacity);
    hu((uint32_t)t->pairFreeList);
    hu((uint32_t)t->proxyCount);
    hu((uint32_t)t->proxyCapacity);
    hu((uint32_t)t->proxyFreeList);
    hu(t->dfsOrdered ? 1u : 0u);
    for (int i = 0; i < t->nodeEnd; i++)
    {
        const b3TreeNode* n = t->nodes + i;
        hv(n->aabb.lowerBound);
        hv(n->aabb.upperBound);
        hu(n->flagIndex);
        hu((uint32_t)n->height);
        hu((uint32_t)t->parents[i]);
    }
    for (int i = 0; i < t->proxyCapacity; i++)
    {
        const b3TreeProxy* p = t->proxies + i;
        hu((uint32_t)p->node);
        hu((uint32_t)p->next);
        tree_hash64(p->userData);
        tree_hash64(p->categoryBits);
    }
}

typedef struct { int count; int limit; } TreeQueryCtx;

static bool tree_query_cb(int proxyId, uint64_t userData, void* context)
{
    TreeQueryCtx* c = context;
    hu((uint32_t)proxyId);
    tree_hash64(userData);
    c->count += 1;
    return c->count < c->limit;
}

static void tree_run_queries(const b3DynamicTree* t, int n)
{
    for (int i = 0; i < n; i++)
    {
        b3AABB box = tree_rbox(50.0f, 1.0f, 15.0f);
        uint64_t mask = next() & 15;
        uint32_t flag = next();
        int limit = (flag & 1) ? 1 + (int)(next() % 30) : 100000;
        bool all = (flag & 2) != 0;
        TreeQueryCtx ctx = { 0, limit };
        b3TreeStats s = b3DynamicTree_Query(t, box, mask, all, tree_query_cb, &ctx);
        hu((uint32_t)s.nodeVisits);
        hu((uint32_t)s.leafVisits);
        hu((uint32_t)ctx.count);
    }
}

static float tree_ray_cb(const b3RayCastInput* in, int proxyId, uint64_t userData, void* context)
{
    (void)context;
    hu((uint32_t)proxyId);
    tree_hash64(userData);
    hf(in->maxFraction);
    uint32_t k = (uint32_t)userData % 17;
    if (k == 0) return 0.0f;
    if (k <= 4) return in->maxFraction * 0.75f;
    if (k <= 6) return in->maxFraction;
    return -1.0f;
}

static float tree_box_cb(const b3BoxCastInput* in, int proxyId, uint64_t userData, void* context)
{
    (void)context;
    hu((uint32_t)proxyId);
    tree_hash64(userData);
    hf(in->maxFraction);
    uint32_t k = (uint32_t)userData % 17;
    if (k == 0) return 0.0f;
    if (k <= 4) return in->maxFraction * 0.75f;
    if (k <= 6) return in->maxFraction;
    return -1.0f;
}

typedef struct { const b3DynamicTree* tree; b3Vec3 point; } TreeClosestCtx;

static float tree_closest_cb(float minSqr, int proxyId, uint64_t userData, void* context)
{
    TreeClosestCtx* c = context;
    hu((uint32_t)proxyId);
    tree_hash64(userData);
    hf(minSqr);
    b3AABB box = b3DynamicTree_GetAABB(c->tree, proxyId);
    return b3DistanceSquared(b3AABB_Center(box), c->point);
}

static void tree_run_rays(const b3DynamicTree* t, int n)
{
    for (int i = 0; i < n; i++)
    {
        b3RayCastInput in;
        in.origin = rv(50.0f);
        in.translation = rv(70.0f);
        in.maxFraction = 1.0f;
        uint64_t mask = next() & 15;
        b3TreeStats s = b3DynamicTree_RayCast(t, &in, mask, false, tree_ray_cb, NULL);
        hu((uint32_t)s.nodeVisits);
        hu((uint32_t)s.leafVisits);
    }
}

static void tree_run_box_casts(const b3DynamicTree* t, int n)
{
    for (int i = 0; i < n; i++)
    {
        b3BoxCastInput in;
        in.box = tree_rbox(50.0f, 0.2f, 3.0f);
        in.translation = rv(70.0f);
        in.maxFraction = 1.0f;
        uint64_t mask = next() & 15;
        b3TreeStats s = b3DynamicTree_BoxCast(t, &in, mask, false, tree_box_cb, NULL);
        hu((uint32_t)s.nodeVisits);
        hu((uint32_t)s.leafVisits);
    }
}

static void tree_run_closest(const b3DynamicTree* t, int n)
{
    for (int i = 0; i < n; i++)
    {
        TreeClosestCtx ctx;
        ctx.tree = t;
        ctx.point = rv(50.0f);
        float minSqr = rf(1.0f, 4000.0f);
        uint64_t mask = next() & 15;
        b3TreeStats s = b3DynamicTree_QueryClosest(t, ctx.point, mask, (next() & 1) != 0, tree_closest_cb, &ctx, &minSqr);
        hu((uint32_t)s.nodeVisits);
        hu((uint32_t)s.leafVisits);
        hf(minSqr);
    }
}

#define TREE_MAX_LIVE 2048

typedef struct { int ids[TREE_MAX_LIVE]; int count; } TreeLive;

static void tree_fill(b3DynamicTree* t, TreeLive* live, int n, bool markMoved)
{
    for (int i = 0; i < n; i++)
    {
        b3AABB box = tree_rbox(40.0f, 0.2f, 2.5f);
        uint64_t cat = tree_rcat();
        uint64_t ud = tree_ruser();
        int id = b3CreateTreeProxyInternal(t, box, cat, ud, markMoved);
        hu((uint32_t)id);
        live->ids[live->count++] = id;
    }
}

// One random edit of the tree, as the world makes them.
static void tree_churn_step(b3DynamicTree* t, TreeLive* live)
{
    uint32_t r = next() % 100;
    if (r < 20 && live->count < TREE_MAX_LIVE)
    {
        uint32_t m = next();
        b3AABB box = tree_rbox(40.0f, 0.2f, 2.5f);
        uint64_t cat = tree_rcat();
        uint64_t ud = tree_ruser();
        int id = b3CreateTreeProxyInternal(t, box, cat, ud, (m & 1) != 0);
        hu((uint32_t)id);
        live->ids[live->count++] = id;
        return;
    }
    if (live->count == 0) return;
    uint32_t pick = next() % (uint32_t)live->count;
    int id = live->ids[pick];
    if (r < 35)
    {
        b3DynamicTree_DestroyProxy(t, id);
        live->count -= 1;
        live->ids[pick] = live->ids[live->count];
    }
    else if (r < 55)
    {
        uint32_t m = next();
        b3AABB box = tree_rbox(40.0f, 0.2f, 2.5f);
        b3DynamicTree_MoveProxyInternal(t, id, box, (m & 1) != 0);
    }
    else if (r < 90)
    {
        b3AABB extra = tree_rbox(40.0f, 0.2f, 2.5f);
        b3AABB old = b3DynamicTree_GetAABB(t, id);
        b3AABB grown = b3AABB_Union(old, extra);
        if (b3AABB_Contains(old, grown) == false)
        {
            if (r < 75)
            {
                b3DynamicTree_EnlargeProxy(t, id, grown);
            }
            else
            {
                b3DynamicTree_MarkProxyMoved(t, id, grown);
            }
        }
    }
    else if (r < 95)
    {
        uint64_t cat = tree_rcat();
        b3DynamicTree_SetCategoryBits(t, id, cat);
        hu((uint32_t)id);
        tree_hash64(b3DynamicTree_GetCategoryBits(t, id));
    }
    else
    {
        b3DynamicTree_MarkProxyMovedSerial(t, id);
    }
}

static void tree_hash_moved(const b3DynamicTree* t)
{
    int ids[TREE_MAX_LIVE];
    int n = b3DynamicTree_GatherMovedProxies(t, ids);
    hu((uint32_t)n);
    for (int i = 0; i < n; i++) hu((uint32_t)ids[i]);
}

static void tree(void)
{
    open_tests("tree matches Box3D");

    if (want("tree_build")) {
        begin();
        b3DynamicTree t = b3DynamicTree_Create(8);
        TreeLive live = { { 0 }, 0 };
        tree_fill(&t, &live, 300, false);
        tree_hash(&t);
        hu((uint32_t)b3DynamicTree_GetHeight(&t));
        hf(b3DynamicTree_GetAreaRatio(&t));
        b3AABB rb = b3DynamicTree_GetRootBounds(&t);
        hv(rb.lowerBound);
        hv(rb.upperBound);
        hu((uint32_t)b3DynamicTree_GetProxyCount(&t));
        b3DynamicTree e = b3DynamicTree_Create(1);
        tree_hash(&e);
        rb = b3DynamicTree_GetRootBounds(&e);
        hv(rb.lowerBound);
        b3DynamicTree_Destroy(&e);
        b3DynamicTree_Destroy(&t);
        out("tree_build");
    }

    if (want("tree_queries")) {
        begin();
        b3DynamicTree t = b3DynamicTree_Create(16);
        TreeLive live = { { 0 }, 0 };
        tree_fill(&t, &live, 400, false);
        tree_run_queries(&t, 60);
        b3DynamicTree_Rebuild(&t, true);
        tree_run_queries(&t, 60);
        b3DynamicTree_Destroy(&t);
        out("tree_queries");
    }

    if (want("tree_edit")) {
        begin();
        b3DynamicTree t = b3DynamicTree_Create(4);
        TreeLive live = { { 0 }, 0 };
        tree_fill(&t, &live, 150, false);
        for (int round = 0; round < 6; round++)
        {
            for (int i = 0; i < 80; i++) tree_churn_step(&t, &live);
            tree_hash(&t);
            tree_hash_moved(&t);
            tree_run_queries(&t, 8);
        }
        hf(b3DynamicTree_GetAreaRatio(&t));
        hu((uint32_t)b3DynamicTree_GetHeight(&t));
        b3DynamicTree_Destroy(&t);
        out("tree_edit");
    }

    if (want("tree_drain")) {
        begin();
        b3DynamicTree t = b3DynamicTree_Create(4);
        TreeLive live = { { 0 }, 0 };
        tree_fill(&t, &live, 60, false);
        while (live.count > 0)
        {
            uint32_t pick = next() % (uint32_t)live.count;
            b3DynamicTree_DestroyProxy(&t, live.ids[pick]);
            live.count -= 1;
            live.ids[pick] = live.ids[live.count];
            if (live.count % 7 == 0) tree_hash(&t);
        }
        tree_hash(&t);
        tree_fill(&t, &live, 5, false);
        tree_hash(&t);
        b3DynamicTree_Destroy(&t);
        out("tree_drain");
    }

    if (want("tree_rebuilds")) {
        begin();
        b3DynamicTree t = b3DynamicTree_Create(8);
        TreeLive live = { { 0 }, 0 };
        tree_fill(&t, &live, 250, false);
        hu((uint32_t)b3DynamicTree_Rebuild(&t, false));
        tree_hash(&t);
        hu((uint32_t)b3DynamicTree_Rebuild(&t, true));
        tree_hash(&t);
        tree_run_queries(&t, 20);
        hu((uint32_t)b3DynamicTree_Rebuild(&t, false));
        for (int round = 0; round < 12; round++)
        {
            int steps = 5 + (int)(next() % 60);
            for (int i = 0; i < steps; i++) tree_churn_step(&t, &live);
            tree_hash_moved(&t);
            uint32_t m = next();
            if (m % 5 == 0)
            {
                b3DynamicTree_ClearMoved(&t);
                tree_hash(&t);
            }
            if (m % 3 == 0)
            {
                b3DynamicTree_Refit(&t);
                tree_hash(&t);
            }
            hu(b3NeedsRebuild(&t) ? 1u : 0u);
            hu((uint32_t)b3DynamicTree_Rebuild(&t, (m & 8) != 0));
            tree_hash(&t);
            tree_run_queries(&t, 6);
        }
        b3DynamicTree_Destroy(&t);
        out("tree_rebuilds");
    }

    if (want("tree_refits")) {
        begin();
        b3DynamicTree t = b3DynamicTree_Create(8);
        TreeLive live = { { 0 }, 0 };
        tree_fill(&t, &live, 200, false);
        b3DynamicTree_Rebuild(&t, true);
        for (int round = 0; round < 8; round++)
        {
            for (int i = 0; i < 25; i++)
            {
                uint32_t pick = next() % (uint32_t)live.count;
                int id = live.ids[pick];
                b3AABB extra = tree_rbox(40.0f, 0.2f, 2.5f);
                b3AABB old = b3DynamicTree_GetAABB(&t, id);
                b3AABB grown = b3AABB_Union(old, extra);
                if (b3AABB_Contains(old, grown) == false) b3DynamicTree_MarkProxyMoved(&t, id, grown);
            }
            tree_hash_moved(&t);
            b3DynamicTree_Refit(&t);
            tree_hash(&t);
            if (round % 3 == 2)
            {
                b3DynamicTree_ClearMoved(&t);
                tree_hash(&t);
            }
            else
            {
                hu((uint32_t)b3DynamicTree_Rebuild(&t, false));
                tree_hash(&t);
            }
        }
        // An unordered tree refits through the subtree path.
        tree_fill(&t, &live, 20, false);
        for (int i = 0; i < 10; i++)
        {
            uint32_t pick = next() % (uint32_t)live.count;
            int id = live.ids[pick];
            b3AABB extra = tree_rbox(40.0f, 0.2f, 2.5f);
            b3AABB old = b3DynamicTree_GetAABB(&t, id);
            b3AABB grown = b3AABB_Union(old, extra);
            if (b3AABB_Contains(old, grown) == false) b3DynamicTree_MarkProxyMoved(&t, id, grown);
        }
        b3DynamicTree_Refit(&t);
        tree_hash(&t);
        b3DynamicTree_Destroy(&t);
        out("tree_refits");
    }

    if (want("tree_rays")) {
        begin();
        b3DynamicTree t = b3DynamicTree_Create(16);
        TreeLive live = { { 0 }, 0 };
        tree_fill(&t, &live, 400, false);
        tree_run_rays(&t, 80);
        for (int i = 0; i < 100; i++) tree_churn_step(&t, &live);
        b3DynamicTree_Rebuild(&t, false);
        tree_run_rays(&t, 80);
        b3DynamicTree_Destroy(&t);
        out("tree_rays");
    }

    if (want("tree_boxes")) {
        begin();
        b3DynamicTree t = b3DynamicTree_Create(16);
        TreeLive live = { { 0 }, 0 };
        tree_fill(&t, &live, 400, false);
        tree_run_box_casts(&t, 80);
        for (int i = 0; i < 100; i++) tree_churn_step(&t, &live);
        b3DynamicTree_Rebuild(&t, false);
        tree_run_box_casts(&t, 80);
        b3DynamicTree_Destroy(&t);
        out("tree_boxes");
    }

    if (want("tree_closest")) {
        begin();
        b3DynamicTree t = b3DynamicTree_Create(16);
        TreeLive live = { { 0 }, 0 };
        tree_fill(&t, &live, 300, false);
        tree_run_closest(&t, 60);
        b3DynamicTree_Rebuild(&t, true);
        tree_run_closest(&t, 60);
        b3DynamicTree_Destroy(&t);
        out("tree_closest");
    }

    close_tests();
}
