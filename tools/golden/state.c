// Runs PurrNet Cheetah's own C code for SHA-256, pages and deltas and prints what it gives, as Blood tests.
// The Blood port has to match every value. See tools/golden/state.sh. The worlds' helpers (gen, mutate, ...)
// have twins in engine/state/golden_support.blood: the two must agree.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "purr/delta.h"
#include "purr/net.h"
#include "purr/page.h"
#include "purr/sha256.h"

// Cheetah's memory.c asks for these when memory runs short, which a test never does.
bool purr_scratch_trim(const uint64_t idle_ns)
{
    (void)idle_ns;
    return false;
}

uint64_t purr_time_now_ns(void)
{
    return 0;
}

#define U64(x) (unsigned long long)(x)
#define BOOL(x) ((x) ? "true" : "false")

static void hexs(const uint8_t *p, uint32_t n)
{
    putchar('"');
    for (uint32_t i = 0; i < n; i++) printf("%02x", p[i]);
    putchar('"');
}

static uint64_t fold(const uint64_t h, const uint64_t word)
{
    return purr_hash_add_word(h, word);
}

// ---------------------------------------------------------------------------
// SHA-256

static void sha(void)
{
    puts("test \"sha256 matches Cheetah\" {");
    static uint8_t data[5000];
    for (uint32_t i = 0; i < sizeof data; i++) data[i] = (uint8_t)(i * 31u + 7u);
    const uint32_t sizes[] = {0, 1, 3, 55, 56, 57, 63, 64, 65, 119, 120, 121, 127, 128, 129, 1000, 4096, 5000};
    for (size_t i = 0; i < sizeof sizes / sizeof *sizes; i++) {
        uint8_t out[32];
        purr_sha256_of(data, sizes[i], out);
        printf("    assert hex(be.state.sha256(pattern(%u))) == ", sizes[i]);
        hexs(out, 32);
        putchar('\n');
    }
    uint8_t out[32];
    purr_sha256_of("abc", 3, out);
    printf("    assert hex(be.state.sha256(b\"abc\")) == ");
    hexs(out, 32);
    puts("\n}\n");

    // The same bytes in pieces of every size that matters, one block's worth either side
    puts("test \"sha256 in pieces matches Cheetah\" {");
    const uint32_t cuts[][3] = {{1, 62, 100}, {63, 1, 2}, {64, 64, 64}, {65, 63, 1}, {0, 128, 0}, {10, 200, 790}, {55, 1, 1}, {7, 0, 3000}};
    for (size_t i = 0; i < sizeof cuts / sizeof *cuts; i++) {
        purr_sha256 s;
        purr_sha256_init(&s);
        puts("    let s = be.state.Sha256.new()\n    let p = pattern(5000)");
        uint32_t at = 0;
        for (int k = 0; k < 3; k++) {
            purr_sha256_add(&s, data + at, cuts[i][k]);
            printf("    s.add(p.view_of()[%u..%u])\n", at, at + cuts[i][k]);
            at += cuts[i][k];
        }
        purr_sha256_end(&s, out);
        printf("    assert hex(s.end()) == ");
        hexs(out, 32);
        putchar('\n');
    }
    puts("}\n");
}

// ---------------------------------------------------------------------------
// Pages

static uint32_t page_u32(const uint32_t v)
{
    return v;
}

static void show(const char *name, purr_page *p);
static void show(const char *name, purr_page *p)
{
    printf("    assert ps.slots[%s.index].refs == %u && ps.slots[%s.index].size == %u && ps.slots[%s.index].first == %u\n", name, p->refs, name,
           p->size, name, p->first);
    printf("    assert ps.slots[%s.index].hashed == %u && ps.slots[%s.index].hash == 0x%016llx\n", name, p->hashed, name, U64(p->hash));
    printf("    assert ps.slots[%s.index].was == 0x%016llx && ps.slots[%s.index].written == 0x%016llx\n", name, U64(p->was), name, U64(p->written));
    printf("    assert ps.slots[%s.index].before == 0x%016llx && ps.slots[%s.index].wrote == 0x%016llx\n", name, U64(p->before), name, U64(p->wrote));
    printf("    assert ps.slots[%s.index].grain == %u\n", name, page_u32(p->grain));
    printf("    assert be.core.hash(ps.data(%s)) == 0x%016llx\n", name, U64(purr_hash(purr_page_data(p), p->size)));
    if (p->hashed != UINT32_MAX) printf("    assert ps.slots[%s.index].version == %u && ps.version(%s) == %llu\n", name, p->version, name, U64(purr_page_version(p)));
}

static void fill(purr_page *p, const char *name, const uint32_t from, const uint32_t bytes, const uint32_t seed)
{
    for (uint32_t k = 0; k < bytes; k++) ((uint8_t *)purr_page_data(p))[from + k] = (uint8_t)(k * 31u + seed);
    printf("    be.state.golden.fill(mut ps, %s, %u, %u, %u)\n", name, from, bytes, seed);
}

static void same_since(const char *name, purr_page *p, const uint64_t kept, const char *kept_name)
{
    const uint32_t spans[][2] = {{0, 256}, {0, 64}, {192, 64}, {0, 0}, {200, 10}, {10, 10}, {250, 100}, {300, 4}};
    for (size_t i = 0; i < sizeof spans / sizeof *spans; i++)
        printf("    assert ps.same_since(%s, %s, %u, %u) == %s\n", name, kept_name, spans[i][0], spans[i][1],
               BOOL(purr_page_same_since(p, kept, spans[i][0], spans[i][1])));
}

static void pages(void)
{
    puts("test \"pages match Cheetah\" {\n    let ps = be.state.Pages.new()\n    ps.versions = 0");
    purr_page *a = purr_page_new(256);
    puts("    let a = ps.new_page(256)");
    show("a", a);
    fill(a, "a", 10, 10, 3);
    purr_page_wrote(a, 10, 10);
    puts("    ps.wrote(a, 10, 10)");
    show("a", a);
    uint64_t h1 = purr_page_hash(a, 256);
    printf("    let h1 = ps.hash(a, 256)\n    assert h1 == 0x%016llx\n", U64(h1));
    show("a", a);
    same_since("a", a, h1, "h1");
    fill(a, "a", 200, 10, 9);
    purr_page_wrote(a, 200, 10);
    puts("    ps.wrote(a, 200, 10)");
    show("a", a);
    uint64_t h2 = purr_page_hash(a, 256);
    printf("    let h2 = ps.hash(a, 256)\n    assert h2 == 0x%016llx\n", U64(h2));
    show("a", a);
    same_since("a", a, h2, "h2");
    same_since("a", a, h1, "h1");
    same_since("a", a, 1, "1");
    uint64_t h3 = purr_page_hash(a, 128);
    printf("    let h3 = ps.hash(a, 128)\n    assert h3 == 0x%016llx\n", U64(h3));
    show("a", a);
    purr_page_dirty(a);
    puts("    ps.dirty(a)");
    show("a", a);
    uint64_t h4 = purr_page_hash(a, 256);
    printf("    let h4 = ps.hash(a, 256)\n    assert h4 == 0x%016llx\n", U64(h4));
    show("a", a);
    // A hash out of date with nothing said written
    a->hashed = UINT32_MAX;
    a->written = 0;
    puts("    ps.slots[a.index].hashed = 4294967295\n    ps.slots[a.index].written = 0");
    uint64_t h5 = purr_page_hash(a, 256);
    printf("    let h5 = ps.hash(a, 256)\n    assert h5 == 0x%016llx\n", U64(h5));
    show("a", a);

    // Shared pages, owned
    purr_page_retain_more(a, 2);
    puts("    ps.retain_more(a, 2)");
    purr_page_retain(a);
    puts("    ps.retain(a)");
    printf("    assert ps.refs(a) == %u\n", purr_page_refs(a));
    purr_page_release(a, 1);
    puts("    ps.release(a, 1)");
    purr_page *c = purr_page_own(a, 2, 100);
    puts("    let c = ps.own(a, 2, 100)");
    show("a", a);
    show("c", c);
    purr_page *c2 = purr_page_own(c, 2, 100);
    puts("    let c2 = ps.own(c, 2, 100)\n    assert c2 == c");
    if (c2 != c) abort();
    show("c", c);
    purr_page_retain_more(a, 2);
    puts("    ps.retain_more(a, 2)");
    purr_page *f = purr_page_own_for(a, 2, 256, 64, 32);
    puts("    let f = ps.own_for(a, 2, 256, 64, 32)");
    show("a", a);
    show("f", f);
    purr_page_retain_more(a, 2);
    puts("    ps.retain_more(a, 2)");
    purr_page *around = purr_page_own_copy_around(a, 2, 200, 64, 32);
    puts("    let around = ps.own_copy_around(a, 2, 200, 64, 32)");
    fill(around, "around", 64, 32, 5); // What it leaves of those bytes is whatever was in memory
    show("a", a);
    show("around", around);
    purr_page_retain_more(a, 2);
    puts("    ps.retain_more(a, 2)");
    purr_page *around2 = purr_page_own_copy_around(a, 2, 30, 100, 400);
    puts("    let around2 = ps.own_copy_around(a, 2, 30, 100, 400)");
    fill(around2, "around2", 100, 156, 6);
    show("around2", around2);
    purr_page_retain_more(a, 2);
    puts("    ps.retain_more(a, 2)");
    purr_page *around3 = purr_page_own_copy_around(a, 2, 1000, 20, 0);
    puts("    let around3 = ps.own_copy_around(a, 2, 1000, 20, 0)");
    show("around3", around3);
    purr_page *k1 = purr_page_copy(a, 5, 1000);
    puts("    let k1 = ps.duplicate(a, 5, 1000)");
    show("k1", k1);
    purr_page *k2 = purr_page_copy(a, 1, 0);
    puts("    let k2 = ps.duplicate(a, 1, 0)");
    show("k2", k2);
    purr_page *k3 = purr_page_copy(a, 1, 77);
    puts("    let k3 = ps.duplicate(a, 1, 77)");
    show("k3", k3);

    // A heap's page, a page of a size that isn't a power of two, and where the versions wrap
    purr_page *s = purr_page_take(512);
    memset(purr_page_data(s), 0, 512);
    purr_page_start(s, 2, 512, 7, 99);
    puts("    let s = ps.start(2, 512, 7, 99)");
    s->grain = 3;
    puts("    ps.slots[s.index].grain = 3");
    show("s", s);
    purr_page_versions = 0xfffffffeull;
    puts("    ps.versions = 4294967294");
    purr_page_wrote(s, 100, 3);
    puts("    ps.wrote(s, 100, 3)");
    show("s", s);
    uint64_t hs = purr_page_hash(s, 400);
    printf("    assert ps.hash(s, 400) == 0x%016llx\n", U64(hs));
    show("s", s);
    purr_page *sc = purr_page_copy(s, 1, 500);
    puts("    let sc = ps.duplicate(s, 1, 500)");
    show("sc", sc);
    uint64_t hc = purr_page_hash(sc, 512);
    printf("    assert ps.hash(sc, 512) == 0x%016llx\n", U64(hc));
    show("sc", sc);
    purr_page *odd = purr_page_new(96);
    puts("    let odd = ps.new_page(96)");
    purr_page_wrote(odd, 10, 10);
    puts("    ps.wrote(odd, 10, 10)");
    uint64_t ho = purr_page_hash(odd, 96);
    printf("    let ho = ps.hash(odd, 96)\n    assert ho == 0x%016llx\n", U64(ho));
    show("odd", odd);
    printf("    assert ps.same_since(odd, ho, 0, 96) == %s\n", BOOL(purr_page_same_since(odd, ho, 0, 96)));
    purr_page_wrote(odd, 10, 10);
    puts("    ps.wrote(odd, 10, 10)");
    printf("    assert ps.same_since(odd, ho, 0, 96) == %s\n", BOOL(purr_page_same_since(odd, ho, 0, 96)));
    show("odd", odd);

    // The lines a write is in
    const uint32_t sizes[] = {0, 32, 63, 64, 96, 128, 256, 4096, 16384, 32768};
    const uint32_t spans[][2] = {{0, 0}, {0, 1}, {0, 64}, {1, 63}, {63, 2}, {100, 1000}, {4000, 96}, {16383, 1}, {16384, 1}, {0, 100000}};
    for (size_t i = 0; i < sizeof sizes / sizeof *sizes; i++) {
        for (size_t k = 0; k < sizeof spans / sizeof *spans; k++)
            printf("    assert be.state.page_lines(%u, %u, %u) == 0x%016llx\n", sizes[i], spans[k][0], spans[k][1], U64(purr_page_lines(sizes[i], spans[k][0], spans[k][1])));
    }

    // Saturating counts
    purr_page *t = purr_page_new(64);
    puts("    let t = ps.new_page(64)");
    t->refs = 0xfffffffeu;
    puts("    ps.slots[t.index].refs = 4294967294");
    printf("    assert ps.try_retain(t) == %s\n", BOOL(purr_page_try_retain(t)));
    puts("    ps.slots[t.index].refs = 4294967293");
    t->refs = 0xfffffffdu;
    printf("    assert ps.try_retain(t) == %s\n", BOOL(purr_page_try_retain(t)));
    printf("    assert ps.refs(t) == %u\n", t->refs);

    // What a world sent may take
    puts("    assert ps.budget_take(1000000000000)");
    printf("    assert %s\n", BOOL(purr_budget_take(1000000000000ull)));
    purr_budget_begin(1000);
    puts("    ps.budget_begin(1000)");
    printf("    assert ps.budget_take(600) == %s\n", BOOL(purr_budget_take(600)));
    printf("    assert ps.budget_take(500) == %s\n", BOOL(purr_budget_take(500)));
    printf("    assert ps.budget_take(1) == %s\n", BOOL(purr_budget_take(1)));
    printf("    assert ps.budget_end() == %s\n", BOOL(purr_budget_end()));
    purr_budget_begin(100);
    puts("    ps.budget_begin(100)");
    printf("    assert ps.budget_take(100) == %s\n", BOOL(purr_budget_take(100)));
    printf("    assert ps.budget_end() == %s\n", BOOL(purr_budget_end()));
    puts("}\n");
}

// ---------------------------------------------------------------------------
// Deltas

typedef struct buf {
    uint8_t *p;
    uint32_t n;
} buf;

static buf gen(const uint32_t kind, const uint32_t n)
{
    buf b = {malloc(n ? n : 1u), n};
    for (uint64_t i = 0; i < n; i++) {
        uint64_t v;
        switch (kind) {
        case 0: v = i % 97 == 0 ? i * 7 + 1 : 0; break;
        case 1: v = (i % 12) * 17 + 3 + i / 12 / 16; break;
        case 2: v = (i * i * 40503 + i * 31 + 7) >> 5; break;
        case 3: v = ((i / 4) * 1000) >> (8 * (i % 4)); break;
        case 4: v = 0; break;
        default: v = 0xab; break;
        }
        b.p[i] = (uint8_t)(v & 255);
    }
    return b;
}

static buf mutate(const buf v)
{
    buf b = {malloc(v.n ? v.n : 1u), v.n};
    for (uint32_t i = 0; i < v.n; i++) b.p[i] = i % 53 == 5 ? (uint8_t)(v.p[i] ^ 0x5a) : v.p[i];
    return b;
}

static buf nanify(const buf v, const uint32_t word)
{
    buf b = {malloc(v.n ? v.n : 1u), v.n};
    memcpy(b.p, v.p, v.n);
    for (uint32_t k = 0; k < v.n / 32; k++) memcpy(b.p + k * 32 + 12, &word, 4);
    return b;
}

typedef struct row {
    uint32_t kind, size, mode, stride;
    bool asked;
} row;

typedef struct part {
    uint32_t small;
    uint64_t big;
    const row *rows;
    uint32_t count;
} part;

typedef struct world {
    bool base;
    const uint8_t *need;
    uint32_t need_size;
    const part *parts;
    uint32_t count;
} world;

#define WORLD_HASH 0x1122334455667788ull

static buf row_now(const row *r)
{
    return r->mode == 6   ? nanify(gen(r->kind, r->size), 0xffc00000u)
           : r->mode == 7 ? nanify(gen(r->kind, r->size), 0xfff80000u)
                          : gen(r->kind, r->size);
}

// The receiver's base for a row: false for none.
static bool row_base(const row *r, buf *b)
{
    switch (r->mode) {
    case 0: return false;
    case 3: *b = mutate(gen(r->kind, r->size)); return true;
    case 4: *b = gen(r->kind, r->size / 2); return true;
    case 5: *b = gen(r->kind, r->size + 17); return true;
    case 6: *b = nanify(gen(r->kind, r->size), 0x7fc00000u); return true;
    case 7: *b = nanify(gen(r->kind, r->size), 0x7ff80000u); return true;
    default: *b = gen(r->kind, r->size); return true;
    }
}

static buf write_world(const world *w)
{
    purr_delta_writer d;
    purr_delta_begin(&d, w->base, w->need, w->need_size, WORLD_HASH);
    for (uint32_t i = 0; i < w->count; i++) {
        const part *p = &w->parts[i];
        purr_delta_number(&d, p->small);
        purr_delta_number64(&d, p->big);
        for (uint32_t k = 0; k < p->count; k++) {
            const row *r = &p->rows[k];
            const buf now = row_now(r);
            buf base = {0};
            const bool has = row_base(r, &base);
            if (r->asked) {
                const bool lacks = purr_delta_lacks(&d);
                purr_delta_asked(&d, now.p, now.n, lacks);
            } else {
                purr_delta_region(&d, now.p, now.n, has ? base.p : NULL, has ? base.n : 0u, r->mode == 1, r->stride);
            }
        }
        purr_delta_close(&d);
    }
    buf out;
    out.p = purr_delta_end(&d, &out.n);
    return out;
}

static uint64_t read_fold(const world *w, const uint8_t *data, const uint32_t size)
{
    uint64_t h = PURR_HASH_START;
    purr_delta_reader d;
    uint64_t hash;
    if (!purr_delta_open(&d, data, size, w->base, &hash)) return fold(h, 0);
    h = fold(fold(h, 1), hash);
    for (uint32_t i = 0; i < w->count; i++) {
        const part *p = &w->parts[i];
        h = fold(h, purr_delta_get_number(&d));
        h = fold(h, purr_delta_get_number64(&d));
        for (uint32_t k = 0; k < p->count; k++) {
            const row *r = &p->rows[k];
            uint8_t *out = calloc(r->size ? r->size : 1u, 1);
            buf base = {0};
            const bool has = row_base(r, &base);
            const bool ok = purr_delta_get(&d, out, r->size, has ? base.p : NULL, has ? base.n : 0u);
            h = fold(h, ok);
            if (!ok) return h;
            h = fold(h, purr_hash(out, r->size));
            free(out);
        }
        h = fold(h, purr_delta_closed(&d));
    }
    return h;
}

static bool reads_back(const world *w, const buf data)
{
    purr_delta_reader d;
    uint64_t hash;
    if (!purr_delta_open(&d, data.p, data.n, w->base, &hash) || hash != WORLD_HASH) return false;
    for (uint32_t i = 0; i < w->count; i++) {
        const part *p = &w->parts[i];
        if (purr_delta_get_number(&d) != p->small || purr_delta_get_number64(&d) != p->big) return false;
        for (uint32_t k = 0; k < p->count; k++) {
            const row *r = &p->rows[k];
            uint8_t *out = calloc(r->size ? r->size : 1u, 1);
            buf base = {0};
            const bool has = row_base(r, &base);
            if (!purr_delta_get(&d, out, r->size, has ? base.p : NULL, has ? base.n : 0u)) return false;
            const buf now = row_now(r);
            if (memcmp(out, now.p, r->size) != 0) return false;
        }
        if (!purr_delta_closed(&d)) return false;
    }
    return true;
}

static uint64_t truncations_fold(const world *w, const buf data)
{
    uint64_t h = PURR_HASH_START;
    for (uint32_t n = 0; n < data.n; n++) h = fold(h, read_fold(w, data.p, n));
    return h;
}

static uint64_t flips_fold(const world *w, const buf data)
{
    uint64_t h = PURR_HASH_START;
    const uint8_t masks[] = {0x01, 0x80, 0xff};
    for (uint32_t i = 0; i < data.n; i++) {
        for (int m = 0; m < 3; m++) {
            uint8_t *bad = malloc(data.n);
            memcpy(bad, data.p, data.n);
            bad[i] ^= masks[m];
            h = fold(h, read_fold(w, bad, data.n));
            free(bad);
        }
    }
    return h;
}

static void print_world(const world *w, const char *name)
{
    printf("    let %s = be.state.golden.World {\n        base: %s\n        need: ", name, BOOL(w->base));
    if (w->need) {
        printf(".Some(unhex(");
        hexs(w->need, w->need_size);
        printf("))\n");
    } else puts(".None");
    puts("        parts: [");
    for (uint32_t i = 0; i < w->count; i++) {
        const part *p = &w->parts[i];
        printf("            be.state.golden.Part { small: %u, big: %llu, rows: [\n", p->small, U64(p->big));
        for (uint32_t k = 0; k < p->count; k++) {
            const row *r = &p->rows[k];
            printf("                be.state.golden.Row { kind: %u, size: %u, mode: %u, stride: %u, asked: %s }\n", r->kind, r->size, r->mode, r->stride, BOOL(r->asked));
        }
        puts("            ] }");
    }
    puts("        ]\n    }");
}

static void world_test(const char *title, const world *w)
{
    printf("test \"%s matches Cheetah\" {\n", title);
    print_world(w, "w");
    const buf data = write_world(w);
    if (!reads_back(w, data)) {
        fprintf(stderr, "Cheetah doesn't read its own delta of %s\n", title);
        exit(1);
    }
    printf("    let data = be.state.golden.write_world(w)\n    assert hex(data.view_of()) == ");
    hexs(data.p, data.n);
    puts("\n    assert be.state.golden.reads_back(w, data.view_of())");
    printf("    assert be.state.golden.read_fold(w, data.view_of()) == 0x%016llx\n", U64(read_fold(w, data.p, data.n)));
    printf("    assert be.state.golden.truncations_fold(w, data.view_of()) == 0x%016llx\n", U64(truncations_fold(w, data)));
    printf("    assert be.state.golden.flips_fold(w, data.view_of()) == 0x%016llx\n}\n\n", U64(flips_fold(w, data)));
}

static void deltas(void)
{
    // Nothing to go on: every region whole, with the strides the writer picks
    static const row alone[] = {{0, 300, 0, 0, false}, {1, 300, 0, 12, false}, {2, 200, 0, 0, false}, {3, 400, 0, 4, false}, {4, 100, 0, 0, false},
                                {5, 50, 0, 1, false}, {1, 0, 0, 0, false}, {2, 1, 0, 0, false}, {3, 7, 0, 8, false}};
    static const row more[] = {{1, 1500, 0, 12, false}, {0, 2000, 0, 0, false}, {3, 1200, 0, 100, false}, {1, 1200, 0, 200, false}, {2, 300, 0, 3, false}};
    static const part alone_parts[] = {{7, 300, alone, 9}, {0, 0, more, 5}, {0xffffffffu, UINT64_MAX, NULL, 0}};
    world_test("a delta from nothing", &(world){false, NULL, 0, alone_parts, 3});

    // A world both have, as it was
    static const row same[] = {{0, 300, 1, 0, false}, {1, 300, 2, 12, false}, {2, 200, 3, 0, false}, {3, 400, 3, 4, false}, {4, 100, 1, 0, false},
                               {1, 300, 4, 12, false}, {0, 300, 5, 0, false}, {2, 256, 0, 0, false}, {1, 0, 1, 0, false}, {3, 64, 3, 4, false}};
    static const row same_more[] = {{1, 1500, 3, 12, false}, {0, 2000, 3, 0, false}, {3, 1200, 2, 0, false}, {1, 40, 1, 12, false}};
    static const part same_parts[] = {{1, 2, same, 10}, {300, 70000, same_more, 4}};
    world_test("a delta from a base", &(world){true, NULL, 0, same_parts, 2});

    // NaNs the base holds in the other CPU's bits
    static const row nans[] = {{1, 512, 6, 0, false}, {2, 640, 6, 4, false}, {3, 100, 6, 0, false}, {1, 64, 6, 0, false},
                              {2, 640, 7, 0, false}, {3, 512, 7, 4, false}, {1, 100, 7, 12, false}};
    static const part nan_parts[] = {{0, 0, nans, 7}};
    world_test("a delta from a base holding another CPU's NaNs", &(world){true, NULL, 0, nan_parts, 1});

    // By what the receiver said it needs: 2 it has, 1 it lacks, 3 it has, then everything
    static const uint8_t need[] = {2, 1, 3};
    static const row needs[] = {{0, 300, 2, 0, false}, {1, 300, 2, 12, false}, {2, 200, 2, 0, false}, {3, 400, 2, 4, false}, {1, 300, 2, 12, false},
                                {0, 300, 2, 0, false}, {1, 300, 0, 12, false}, {4, 70, 0, 0, false}, {2, 20, 0, 0, false}};
    static const row asked[] = {{1, 300, 2, 12, true}, {0, 300, 2, 0, true}, {3, 128, 0, 0, true}, {1, 300, 2, 12, false}};
    static const part need_parts[] = {{4, 5, needs, 9}, {6, 7, asked, 4}};
    world_test("a delta by what the receiver needs", &(world){false, need, 3, need_parts, 2});
    static const uint8_t need_bad[] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff};
    world_test("a delta by a need that isn't one", &(world){false, need_bad, 6, need_parts, 2});
    static const uint8_t need_none[] = {0};
    world_test("a delta by a need that says nothing", &(world){false, need_none, 0, need_parts, 2});
}

// ---------------------------------------------------------------------------
// What a base lacks

typedef struct need_step {
    bool have;
    uint64_t hash, ours; // The hash listed, and the base's own
} need_step;

static void needs_test(const char *title, const uint8_t *list, const uint32_t size, const uint32_t capacity, const need_step *steps,
                       const uint32_t counts[], const uint32_t parts)
{
    printf("test \"%s matches Cheetah\" {\n", title);
    printf("    let n = be.state.Needs.begin(unhex(");
    hexs(list, size);
    printf(").view_of(), %u)\n", capacity);
    uint8_t out[256];
    purr_needs n;
    purr_needs_begin(&n, list, size, out, capacity);
    uint32_t at = 0;
    for (uint32_t i = 0; i < parts; i++) {
        const uint32_t count = purr_needs_count(&n);
        printf("    assert n.count() == %u\n", count);
        for (uint32_t k = 0; k < counts[i] && k < count; k++, at++) {
            const bool put = purr_needs_put(&n, steps[at].have, steps[at].ours);
            printf("    assert n.put(%s, 0x%016llx) == %s\n", BOOL(steps[at].have), U64(steps[at].ours), BOOL(put));
        }
    }
    const uint32_t end = purr_needs_end(&n);
    printf("    assert n.end() == %u\n    assert hex(n.runs()[0..%u]) == ", end, end);
    hexs(out, end);
    puts("\n}\n");
}

static uint32_t list_varint(uint8_t *at, uint32_t v)
{
    uint32_t n = 0;
    while (v >= 0x80) at[n++] = (uint8_t)(v | 0x80), v >>= 7;
    at[n++] = (uint8_t)v;
    return n;
}

static void needs(void)
{
    // Parts of 3, 0, 200 and 2 regions
    static need_step steps[205];
    uint8_t list[2048];
    uint32_t n = 0, s = 0;
    const uint32_t counts[] = {3, 0, 200, 2};
    for (int i = 0; i < 4; i++) {
        n += list_varint(list + n, counts[i]);
        for (uint32_t k = 0; k < counts[i]; k++, s++) {
            const uint64_t h = 0x1000 + s * 77;
            memcpy(list + n, &h, 8); // Little-endian here too
            n += 8;
            steps[s] = (need_step){s % 7 != 3, h, s % 5 == 2 ? h + 1 : h};
        }
    }
    needs_test("what a base lacks", list, n, 256, steps, counts, 4);
    needs_test("what a base lacks, with room for little", list, n, 3, steps, counts, 4);
    needs_test("what a base lacks, with room for none", list, n, 0, steps, counts, 4);
    uint8_t cut[2048];
    memcpy(cut, list, n);
    needs_test("what a base lacks from a list that stops short", cut, n - 5, 256, steps, counts, 4);
    cut[n] = 1;
    needs_test("what a base lacks from a list with more after it", cut, n + 1, 256, steps, counts, 4);
    const uint8_t huge[] = {0xff, 0xff, 0xff, 0xff, 0x0f, 1, 2, 3};
    needs_test("what a base lacks from a count past the list", huge, sizeof huge, 256, steps, counts, 4);
    const uint8_t empty[] = {0};
    needs_test("what a base lacks from nothing", empty, 1, 256, steps, counts, 1);

    puts("test \"needs of a single region, and of regions skipped, match Cheetah\" {");
    uint8_t one[64];
    uint8_t region[40];
    for (uint32_t i = 0; i < sizeof region; i++) region[i] = (uint8_t)(i * 31u + 7u);
    uint32_t m = list_varint(one, 1);
    const uint64_t listed = purr_hash(region, sizeof region);
    memcpy(one + m, &listed, 8);
    m += 8;
    m += list_varint(one + m, 3);
    for (int i = 0; i < 3; i++) {
        const uint64_t h = 5 + (uint64_t)i;
        memcpy(one + m, &h, 8);
        m += 8;
    }
    uint8_t out[64];
    purr_needs nd;
    purr_needs_begin(&nd, one, m, out, sizeof out);
    printf("    let n = be.state.Needs.begin(unhex(");
    hexs(one, m);
    puts(").view_of(), 64)");
    purr_needs_one(&nd, region, sizeof region);
    puts("    let bytes: Vec<u8> = []\n    for i in 0..40u64 { bytes.push((i * 31 + 7).to_u8()) }\n    n.one(bytes.view_of())");
    printf("    assert n.count() == %u\n", purr_needs_count(&nd));
    purr_needs_skip(&nd);
    puts("    n.skip()");
    printf("    assert n.put(true, 6) == %s\n", BOOL(purr_needs_put(&nd, true, 6)));
    printf("    assert n.put(true, 6) == %s\n", BOOL(purr_needs_put(&nd, true, 9)));
    const uint32_t e = purr_needs_end(&nd);
    printf("    assert n.end() == %u\n    assert hex(n.runs()[0..%u]) == ", e, e);
    hexs(out, e);
    puts("\n}\n");
}

// ---------------------------------------------------------------------------
// Deltas that make pages

static uint64_t page_fold(const uint64_t h, purr_page *p)
{
    return p ? fold(fold(h, 1), purr_hash(purr_page_data(p), p->size)) : fold(h, 0);
}

// The delta of three regions: the first changed from the base's, the second the same, the third with no base.
// The bases hold gen(1, 300) in 512 bytes.
static buf page_delta(const bool xor)
{
    const buf a = gen(1, 300), b = mutate(a), c = gen(2, 100);
    purr_delta_writer d;
    purr_delta_begin(&d, xor, NULL, 0, 5);
    purr_delta_region(&d, b.p, 300, xor ? a.p : NULL, xor ? 300u : 0u, false, 12);
    purr_delta_region(&d, a.p, 300, xor ? a.p : NULL, xor ? 300u : 0u, xor, 12);
    purr_delta_region(&d, c.p, 100, NULL, 0, false, 0);
    purr_delta_close(&d);
    buf out;
    out.p = purr_delta_end(&d, &out.n);
    return out;
}

static purr_page *base_page(void)
{
    purr_page *p = purr_page_new(512);
    const buf a = gen(1, 300);
    memcpy(purr_page_data(p), a.p, 300);
    return p;
}

// Reads the three regions as pages. `made[i]` is NULL where it made none.
static bool read_pages(purr_page *made[3], bool *closed, const buf data, const bool xor, purr_page *bases[2], const bool share,
                       const uint32_t refs, const uint64_t budget, uint64_t *folded, bool *refused)
{
    purr_delta_reader d;
    uint64_t hash;
    if (budget) purr_budget_begin(budget);
    const bool opened = purr_delta_open(&d, data.p, data.n, xor, &hash);
    uint64_t h = PURR_HASH_START;
    if (opened) {
        for (int i = 0; i < 3; i++) {
            made[i] = purr_delta_page(&d, i == 2 ? 100 : 300, 512, refs, i == 2 ? NULL : bases[i], i == 2 ? 0u : 300u, share);
            h = page_fold(h, made[i]);
        }
        *closed = purr_delta_closed(&d);
        h = fold(h, *closed);
    } else h = fold(h, 0);
    *refused = budget && purr_budget_end();
    if (folded) *folded = h;
    return opened;
}

static void let_go(purr_page *made[3], const uint32_t refs)
{
    for (int i = 0; i < 3; i++) purr_page_release(made[i], refs);
}

static uint64_t pages_fold(const buf data, const bool xor, purr_page *bases[2], const bool share)
{
    purr_page *made[3] = {0};
    bool closed, refused;
    uint64_t h;
    read_pages(made, &closed, data, xor, bases, share, 3, 0, &h, &refused);
    let_go(made, 3);
    return h;
}

static void page_read_test(const char *title, const bool xor, const bool share, const uint64_t budget, const bool sweeps)
{
    printf("test \"%s matches Cheetah\" {\n    let ps = be.state.Pages.new()\n", title);
    purr_page *bases[2] = {base_page(), base_page()};
    puts("    let b0 = ps.new_page(512)\n    let b1 = ps.new_page(512)\n    be.state.golden.load(mut ps, b0, gen(1, 300))\n    be.state.golden.load(mut ps, b1, gen(1, 300))");
    const buf data = page_delta(xor);
    printf("    let data = be.state.golden.page_delta(%s)\n    assert hex(data.view_of()) == ", BOOL(xor));
    hexs(data.p, data.n);
    purr_page *made[3] = {0};
    bool closed, refused;
    const bool opened = read_pages(made, &closed, data, xor, bases, share, 3, budget, NULL, &refused);
    printf("\n    let mode = be.state.golden.PageMode { xor: %s, share: %s }\n    let r = be.state.golden.read_pages(mut ps, data.view_of(), mode, b0, b1, 3, %llu)\n", BOOL(xor), BOOL(share), U64(budget));
    printf("    assert r.opened == %s && r.closed == %s && r.refused == %s\n", BOOL(opened), BOOL(closed), BOOL(refused));
    for (int i = 0; i < 3; i++) {
        if (!made[i]) {
            printf("    assert r.made[%d] is .None\n", i);
            continue;
        }
        printf("    let m%d = r.made[%d] ?? b0\n    assert r.made[%d] is .Some(_)\n", i, i, i);
        if (i < 2 && made[i] == bases[i]) printf("    assert m%d == b%d\n", i, i);
        else printf("    assert m%d != b0 && m%d != b1\n", i, i);
        char name[8];
        snprintf(name, sizeof name, "m%d", i);
        show(name, made[i]);
    }
    puts("    assert ps.refs(b0) >= 1");
    // Letting go leaves the bases as they were
    let_go(made, 3);
    puts("    be.state.golden.let_go(mut ps, r, 3)");
    for (int i = 0; i < 2; i++) printf("    assert ps.refs(b%d) == %u\n", i, purr_page_refs(bases[i]));
    if (sweeps) {
        printf("    assert be.state.golden.pages_fold(mut ps, data.view_of(), mode, b0, b1) == 0x%016llx\n", U64(pages_fold(data, xor, bases, share)));
        uint64_t h = PURR_HASH_START;
        for (uint32_t n = 0; n < data.n; n++) h = fold(h, pages_fold((buf){data.p, n}, xor, bases, share));
        printf("    assert be.state.golden.pages_truncations_fold(mut ps, data.view_of(), mode, b0, b1) == 0x%016llx\n", U64(h));
        h = PURR_HASH_START;
        const uint8_t masks[] = {0x01, 0x80, 0xff};
        for (uint32_t i = 0; i < data.n; i++) {
            for (int m = 0; m < 3; m++) {
                uint8_t *bad = malloc(data.n);
                memcpy(bad, data.p, data.n);
                bad[i] ^= masks[m];
                h = fold(h, pages_fold((buf){bad, data.n}, xor, bases, share));
                free(bad);
            }
        }
        printf("    assert be.state.golden.pages_flips_fold(mut ps, data.view_of(), mode, b0, b1) == 0x%016llx\n", U64(h));
    }
    puts("}\n");
}

static void deltas_pages(void)
{
    page_read_test("a delta read as pages, sharing the base's", true, true, 0, true);
    page_read_test("a delta read as pages, without sharing", true, false, 0, true);
    page_read_test("a delta of nothing read as pages", false, true, 0, true);
    page_read_test("a delta read as pages under a budget that fits two", true, false, 2 * (sizeof(purr_page) + 512) + 5, false);
    page_read_test("a delta read as pages under a budget that fits one", true, true, sizeof(purr_page) + 512, false);
    page_read_test("a delta read as pages under a budget that fits none", true, false, 100, false);
}

int main(int argc, char **argv)
{
    (void)argc;
    (void)argv;
    puts("/// Generated by tools/golden/state.sh from PurrNet Cheetah's C code. Do not edit.");
    puts("namespace be.state.golden\n");
    puts("priv fn pattern(n: u64) -> Vec<u8> {\n    let out: Vec<u8> = []\n    for i in 0..n { out.push((i * 31 + 7).to_u8()) }\n    out\n}\n");
    sha();
    pages();
    deltas();
    needs();
    deltas_pages();
    return 0;
}
