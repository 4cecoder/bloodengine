/* Translates the part of the Metal Shading Language that Blood Engine's shaders use into GLSL 4.60 for Vulkan. Original code.
 *
 * It is a small compiler and not a find-and-replace: every expression is given a type, so that what C++ converts quietly and GLSL
 * doesn't (or does differently) is written out. Anything it doesn't know stops it, with the line. Nothing is left out quietly.
 *
 * Choices that matter (docs/engine/VULKAN.md): pointers and `constant T&` of structs that are bound whole are buffer references, so
 * they can be passed to functions; textures and samplers are numbers into two arrays, so that they can sit in structs; structs that
 * come from buffers are padded to Metal's offsets, under the scalar layout. */
#include <ctype.h>
#include <setjmp.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "msl.h"

MslSampler msl_samplers[MSL_SAMPLERS];
int msl_sampler_count;

/* ---- memory: everything of one translation is freed at once ---- */
typedef struct Block { struct Block *next; } Block;
static Block *blocks;
static void *alloc(size_t n) {
    Block *b = calloc(1, sizeof(Block) + n + 8);
    if (!b) abort();
    b->next = blocks; blocks = b;
    return b + 1;
}
static void release(void) { while (blocks) { Block *n = blocks->next; free(blocks); blocks = n; } }
static char *format(const char *f, ...) __attribute__((format(printf, 1, 2)));
static char *format(const char *f, ...) {
    va_list a; va_start(a, f); int n = vsnprintf(NULL, 0, f, a); va_end(a);
    char *s = alloc((size_t)n + 1);
    va_start(a, f); vsnprintf(s, (size_t)n + 1, f, a); va_end(a);
    return s;
}
typedef struct { char *p; size_t len, cap; } Text;
static void put(Text *t, const char *f, ...) __attribute__((format(printf, 2, 3)));
static void put(Text *t, const char *f, ...) {
    va_list a; va_start(a, f); int n = vsnprintf(NULL, 0, f, a); va_end(a);
    if (t->len + (size_t)n + 1 > t->cap) {
        size_t cap = (t->len + (size_t)n + 1) * 2 + 256;
        char *p = alloc(cap);
        if (t->len) memcpy(p, t->p, t->len);
        t->p = p; t->cap = cap;
    }
    va_start(a, f); vsnprintf(t->p + t->len, (size_t)n + 1, f, a); va_end(a);
    t->len += (size_t)n;
}
static const char *text(Text *t) { return t->p ? t->p : ""; }

/* ---- failing ---- */
static jmp_buf failed;
static char *fail_to; static size_t fail_len;
static const char *whole_source;
static _Noreturn void die(int line, const char *f, ...) __attribute__((format(printf, 2, 3)));
static _Noreturn void die(int line, const char *f, ...) {
    char why[512];
    va_list a; va_start(a, f); vsnprintf(why, sizeof why, f, a); va_end(a);
    const char *s = whole_source;
    for (int i = 1; i < line && s; i++) { s = strchr(s, '\n'); if (s) s++; }
    int n = s ? (int)strcspn(s, "\n") : 0;
    snprintf(fail_to, fail_len, "line %d: %s: %.*s", line, why, n > 160 ? 160 : n, s ? s : "");
    longjmp(failed, 1);
}

/* ---- tokens ---- */
typedef struct { const char *s; int line; char kind; /* 'i' name, 'n' number, 'p' mark, 0 end */ } Tok;
typedef struct { Tok *t; int n, cap; } Toks;
static void push(Toks *k, Tok t) {
    if (k->n == k->cap) {
        int cap = k->cap * 2 + 64;
        Tok *p = alloc((size_t)cap * sizeof *p);
        if (k->n) memcpy(p, k->t, (size_t)k->n * sizeof *p);
        k->t = p; k->cap = cap;
    }
    k->t[k->n++] = t;
}
static char *slice(const char *a, const char *b) { char *s = alloc((size_t)(b - a) + 1); memcpy(s, a, (size_t)(b - a)); return s; }
static const char *const MARKS[] = { "<<=", ">>=", "...", "::", "[[", "]]", "->", "++", "--", "<<", ">>", "<=", ">=", "==", "!=", "&&", "||",
    "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "##" };

/* Lexes one logical line into `out`. Returns where it stopped. */
static const char *lex_line(const char *p, int *line, Toks *out) {
    for (;;) {
        if (!*p) return p;
        if (*p == '\n') { (*line)++; return p + 1; }
        if (*p == '\\' && p[1] == '\n') { p += 2; (*line)++; continue; }
        if (isspace((unsigned char)*p)) { p++; continue; }
        if (p[0] == '/' && p[1] == '/') { while (*p && *p != '\n') p++; continue; }
        if (p[0] == '/' && p[1] == '*') {
            p += 2;
            while (*p && !(p[0] == '*' && p[1] == '/')) { if (*p == '\n') (*line)++; p++; }
            if (*p) p += 2;
            continue;
        }
        Tok t = { 0, *line, 'p' };
        const char *a = p;
        if (isalpha((unsigned char)*p) || *p == '_') { while (isalnum((unsigned char)*p) || *p == '_') p++; t.kind = 'i'; }
        else if (isdigit((unsigned char)*p) || (*p == '.' && isdigit((unsigned char)p[1]))) {
            t.kind = 'n';
            if (p[0] == '0' && (p[1] == 'x' || p[1] == 'X')) { p += 2; while (isxdigit((unsigned char)*p)) p++; }
            else {
                while (isdigit((unsigned char)*p) || *p == '.') p++;
                if (*p == 'e' || *p == 'E') { p++; if (*p == '+' || *p == '-') p++; while (isdigit((unsigned char)*p)) p++; }
            }
            while (*p == 'u' || *p == 'U' || *p == 'f' || *p == 'F' || *p == 'h') p++;
        } else {
            int len = 1;
            for (size_t i = 0; i < sizeof MARKS / sizeof *MARKS; i++) {
                int n = (int)strlen(MARKS[i]);
                if (!strncmp(p, MARKS[i], (size_t)n)) { len = n; break; }
            }
            p += len;
        }
        t.s = slice(a, p);
        push(out, t);
    }
}

/* ---- the preprocessor: #define, #if and their kin, as far as the shaders use them ---- */
typedef struct Macro { const char *name; int nargs; /* -1: no list */ const char **args; Toks body; int gone, busy; struct Macro *next; } Macro;
static Macro *macros;
static Macro *macro(const char *name) {
    for (Macro *m = macros; m; m = m->next) if (!strcmp(m->name, name)) return m->gone ? NULL : m;
    return NULL;
}
static int is(Tok t, const char *s) { return t.s && !strcmp(t.s, s); }

static void expand(Tok *t, int n, int line, Toks *out);
static void expand_one(Tok *t, int n, int *i, int line, Toks *out) {
    Tok k = t[*i];
    if (line) k.line = line;
    Macro *m = k.kind == 'i' ? macro(k.s) : NULL;
    if (!m || m->busy) { push(out, k); (*i)++; return; }
    if (m->nargs < 0) {
        m->busy = 1; expand(m->body.t, m->body.n, k.line, out); m->busy = 0;
        (*i)++; return;
    }
    if (*i + 1 >= n || !is(t[*i + 1], "(")) { push(out, k); (*i)++; return; }
    Toks args[8] = { 0 };
    int j = *i + 2, depth = 0, na = 0;
    for (; j < n; j++) {
        if (is(t[j], "(") || is(t[j], "[")) depth++;
        if (depth == 0 && is(t[j], ")")) break;
        if (is(t[j], ")") || is(t[j], "]")) depth--;
        if (depth == 0 && is(t[j], ",")) { if (++na >= 8) die(k.line, "a macro with too many arguments"); continue; }
        push(&args[na], t[j]);
    }
    if (j >= n) die(k.line, "a macro's arguments must be on one line");
    Toks body = { 0 };
    for (int b = 0; b < m->body.n; b++) {
        int a = -1;
        for (int x = 0; x < m->nargs; x++) if (!strcmp(m->body.t[b].s, m->args[x])) a = x;
        if (a < 0) push(&body, m->body.t[b]);
        else expand(args[a].t, args[a].n, 0, &body);
    }
    m->busy = 1; expand(body.t, body.n, k.line, out); m->busy = 0;
    *i = j + 1;
}
static void expand(Tok *t, int n, int line, Toks *out) { for (int i = 0; i < n;) expand_one(t, n, &i, line, out); }

/* The value of an #if line: numbers, names (macros, or 0), ! && || == != < > <= >= + - and brackets. */
static long cond_or(Tok *t, int n, int *i);
static long cond_unary(Tok *t, int n, int *i) {
    if (*i >= n) return 0;
    Tok k = t[(*i)++];
    if (is(k, "!")) return !cond_unary(t, n, i);
    if (is(k, "-")) return -cond_unary(t, n, i);
    if (is(k, "(")) { long v = cond_or(t, n, i); (*i)++; return v; }
    if (k.kind == 'n') return strtol(k.s, NULL, 0);
    if (k.kind == 'i') return 0;
    die(k.line, "an #if this translator can't work out");
}
static long cond_sum(Tok *t, int n, int *i) {
    long v = cond_unary(t, n, i);
    while (*i < n && (is(t[*i], "+") || is(t[*i], "-"))) { int minus = is(t[(*i)++], "-"); long w = cond_unary(t, n, i); v += minus ? -w : w; }
    return v;
}
static long cond_cmp(Tok *t, int n, int *i) {
    long v = cond_sum(t, n, i);
    while (*i < n) {
        const char *o = t[*i].s;
        if (strcmp(o, "==") && strcmp(o, "!=") && strcmp(o, "<") && strcmp(o, ">") && strcmp(o, "<=") && strcmp(o, ">=")) break;
        (*i)++;
        long w = cond_sum(t, n, i);
        v = !strcmp(o, "==") ? v == w : !strcmp(o, "!=") ? v != w : !strcmp(o, "<") ? v < w : !strcmp(o, ">") ? v > w : !strcmp(o, "<=") ? v <= w : v >= w;
    }
    return v;
}
static long cond_and(Tok *t, int n, int *i) {
    long v = cond_cmp(t, n, i);
    while (*i < n && is(t[*i], "&&")) { (*i)++; long w = cond_cmp(t, n, i); v = v && w; }
    return v;
}
static long cond_or(Tok *t, int n, int *i) {
    long v = cond_and(t, n, i);
    while (*i < n && is(t[*i], "||")) { (*i)++; long w = cond_and(t, n, i); v = v || w; }
    return v;
}

static Toks preprocess(const char *p) {
    Toks out = { 0 };
    int line = 1;
    struct { int on, taken, outer; } ifs[16];
    int depth = 0, on = 1;
    macros = NULL;
    Toks pending = { 0 };   /* code lines since the last directive, expanded together so a macro's call may span them */
    while (*p) {
        const char *q = p;
        while (*q == ' ' || *q == '\t') q++;
        if (*q != '#') {
            Toks one = { 0 };
            p = lex_line(p, &line, &one);
            if (on) for (int i = 0; i < one.n; i++) push(&pending, one.t[i]);
            continue;
        }
        expand(pending.t, pending.n, 0, &out);
        pending = (Toks){ 0 };
        Toks d = { 0 };
        int at = line;
        p = lex_line(q + 1, &line, &d);
        if (!d.n) continue;
        const char *word = d.t[0].s;
        if (!strcmp(word, "include")) continue;
        if (!strcmp(word, "if") || !strcmp(word, "ifdef") || !strcmp(word, "ifndef")) {
            if (depth == 16) die(at, "#if nested too deep");
            int yes = 0, i = 1;
            if (on) {
                if (!strcmp(word, "if")) { Toks e = { 0 }; expand(d.t + 1, d.n - 1, 0, &e); int j = 0; yes = e.t && cond_or(e.t, e.n, &j) != 0; }
                else yes = (d.n > i && macro(d.t[i].s) != NULL) == !strcmp(word, "ifdef");
            }
            ifs[depth].outer = on; ifs[depth].taken = yes; depth++;
            on = on && yes;
        } else if (!strcmp(word, "elif") || !strcmp(word, "else")) {
            if (!depth) die(at, "#else without #if");
            int yes = 0;
            if (ifs[depth - 1].outer && !ifs[depth - 1].taken) {
                if (!strcmp(word, "else")) yes = 1;
                else { Toks e = { 0 }; expand(d.t + 1, d.n - 1, 0, &e); int j = 0; yes = e.t && cond_or(e.t, e.n, &j) != 0; }
            }
            ifs[depth - 1].taken |= yes;
            on = ifs[depth - 1].outer && yes;
        } else if (!strcmp(word, "endif")) {
            if (!depth) die(at, "#endif without #if");
            on = ifs[--depth].outer;
        } else if (!on) {
            continue;
        } else if (!strcmp(word, "define") && d.n > 1) {
            Macro *m = alloc(sizeof *m);
            m->name = d.t[1].s; m->nargs = -1;
            int i = 2;
            /* A list of arguments only if the bracket touches the name. */
            const char *after = strstr(q, m->name);
            if (i < d.n && is(d.t[i], "(") && after && after[strlen(m->name)] == '(') {
                m->nargs = 0;
                m->args = alloc(8 * sizeof *m->args);
                for (i++; i < d.n && !is(d.t[i], ")"); i++) if (!is(d.t[i], ",")) { if (m->nargs == 8) die(at, "too many macro arguments"); m->args[m->nargs++] = d.t[i].s; }
                i++;
            }
            for (; i < d.n; i++) push(&m->body, d.t[i]);
            m->next = macros; macros = m;
        } else if (!strcmp(word, "undef") && d.n > 1) {
            Macro *m = macro(d.t[1].s);
            if (m) m->gone = 1;
        } else die(at, "a preprocessor line this translator doesn't know");
    }
    expand(pending.t, pending.n, 0, &out);
    push(&out, (Tok){ "", line, 0 });
    return out;
}

/* ---- types ---- */
enum { T_VOID, T_SCALAR, T_VEC, T_MAT, T_STRUCT, T_ARRAY, T_PTR, T_REF, T_TEX, T_DEPTH, T_SAMPLER, T_LEVEL, T_GRADIENT, T_BIAS };
enum { B_BOOL, B_INT, B_UINT, B_FLOAT };
typedef struct Type Type;
typedef struct Struct Struct;
struct Type { int kind, base, n /* vector size or matrix rows */, cols, len; Type *elem; Struct *s; int packed; };
typedef struct { const char *name; Type *type; const char *attr; int attr_n, attr_index, line; const char *init; } Field;
struct Struct {
    const char *name; Field *f; int nf; int line;
    int in_struct;   /* a member of another struct */
    int bound;       /* bound whole, as `constant S&`: passed about as a reference */
    int padded;      /* comes from a buffer: laid out at Metal's offsets */
    Struct *next;
};
static Struct *structs, **struct_end;

static Type *type_new(int kind, int base, int n) { Type *t = alloc(sizeof *t); t->kind = kind; t->base = base; t->n = n; return t; }
static Type *scalar(int base) { static Type s[4]; s[base] = (Type){ .kind = T_SCALAR, .base = base, .n = 1 }; return &s[base]; }
static Type *vec(int base, int n) {
    static Type v[4][5];
    if (n == 1) return scalar(base);
    v[base][n] = (Type){ .kind = T_VEC, .base = base, .n = n };
    return &v[base][n];
}
static Type *mat(int cols, int rows) { Type *t = type_new(T_MAT, B_FLOAT, rows); t->cols = cols; return t; }
static Type *of_struct(Struct *s) { Type *t = type_new(T_STRUCT, 0, 0); t->s = s; return t; }
static Type *of_elem(int kind, Type *elem) { Type *t = type_new(kind, 0, 0); t->elem = elem; return t; }
static Struct *find_struct(const char *name) { for (Struct *s = structs; s; s = s->next) if (!strcmp(s->name, name)) return s; return NULL; }

/* Names that are Metal's to us and GLSL's too, or GLSL's alone and so must change. */
static const char *const RESERVED[] = { "in", "out", "inout", "input", "output", "sample", "common", "partition", "active", "filter", "patch", "resource",
    "noise", "noise1", "noise2", "noise3", "noise4", "half", "fixed", "superp", "texture", "buffer", "shared", "coherent", "flat", "smooth", "precision",
    "lowp", "mediump", "highp", "cast", "class", "union", "this", "long", "short", "external", "interface", "unsigned", "template", "asm", "goto",
    "inline", "volatile", "public", "static", "extern", "using", "namespace", "sizeof", "main", "layout", "uniform", "varying", "attribute", "centroid",
    "readonly", "writeonly", "restrict", "subroutine", "invariant", "precise", "demote", "vec2", "vec3", "vec4", "ivec2", "uvec2", "mat2", "mat3",
    "mat4", "sampler2D", "texture2D", "samplerShadow", "sampler", "image2D", "atomic_uint", "hvec2", "fvec2", "dvec2", "double", "enum", "typedef",
    "switch", "default", "length", "mod", "mix", "step", "T", "D", "S", "SS", "pc", "PC" };
static const char *ident(const char *s) {
    if (!strncmp(s, "gl_", 3) || strstr(s, "__")) return format("m%s_m", s);
    for (size_t i = 0; i < sizeof RESERVED / sizeof *RESERVED; i++) if (!strcmp(s, RESERVED[i])) return format("%s_m", s);
    return s;
}

static const char *glsl(Type *t) {
    static const char *const S[] = { "bool", "int", "uint", "float" }, *const V[] = { "bvec", "ivec", "uvec", "vec" };
    switch (t->kind) {
    case T_VOID: return "void";
    case T_SCALAR: return S[t->base];
    case T_VEC: return format("%s%d", V[t->base], t->n);
    case T_MAT: return t->cols == t->n ? format("mat%d", t->n) : format("mat%dx%d", t->cols, t->n);
    case T_STRUCT: return ident(t->s->name);
    case T_ARRAY: return format("%s[%d]", glsl(t->elem), t->len);
    case T_TEX: return "Tex2D";
    case T_DEPTH: return "Depth2D";
    case T_SAMPLER: return "Sam";
    default: break;
    }
    return "?";
}
static int same(Type *a, Type *b) {
    if (a == b) return 1;
    if (a->kind != b->kind) return 0;
    switch (a->kind) {
    case T_SCALAR: case T_VEC: return a->base == b->base && a->n == b->n;
    case T_MAT: return a->cols == b->cols && a->n == b->n;
    case T_STRUCT: return a->s == b->s;
    case T_ARRAY: return a->len == b->len && same(a->elem, b->elem);
    case T_PTR: case T_REF: return same(a->elem, b->elem);
    default: return 1;
    }
}

/* ---- the parser's state ---- */
static Tok *T_;
static int at;
static Tok peek(int k) { return T_[at + k]; }
static int look(const char *s) { return T_[at].s && !strcmp(T_[at].s, s); }
static int accept(const char *s) { if (look(s)) { at++; return 1; } return 0; }
static Tok next(void) { Tok t = T_[at]; if (t.kind) at++; return t; }
static void expect(const char *s) { if (!accept(s)) die(T_[at].line, "expected '%s' before '%s'", s, T_[at].s); }
static const char *name_here(void) { if (T_[at].kind != 'i') die(T_[at].line, "expected a name, not '%s'", T_[at].s); return next().s; }

/* Past a bracketed stretch that starts here. */
static void skip_group(void) {
    int depth = 0;
    do {
        Tok t = next();
        if (!t.kind) die(t.line, "unclosed bracket");
        if (is(t, "(") || is(t, "{") || is(t, "[") || is(t, "[[")) depth++;
        if (is(t, ")") || is(t, "}") || is(t, "]") || is(t, "]]")) depth--;
    } while (depth > 0);
}

static Type *builtin_type(const char *s) {
    static const struct { const char *name; int base; } S[] = { { "float", B_FLOAT }, { "half", B_FLOAT }, { "int", B_INT }, { "uint", B_UINT }, { "bool", B_BOOL } };
    if (!strcmp(s, "void")) return type_new(T_VOID, 0, 0);
    if (!strcmp(s, "sampler")) return type_new(T_SAMPLER, 0, 0);
    if (!strncmp(s, "packed_float3", 13)) { Type *t = type_new(T_VEC, B_FLOAT, 3); t->packed = 1; return t; }
    for (size_t i = 0; i < sizeof S / sizeof *S; i++) {
        size_t n = strlen(S[i].name);
        if (strncmp(s, S[i].name, n)) continue;
        const char *r = s + n;
        if (!*r) return scalar(S[i].base);
        if (r[0] >= '2' && r[0] <= '4' && !r[1]) return vec(S[i].base, r[0] - '0');
        if (S[i].base == B_FLOAT && r[0] >= '2' && r[0] <= '4' && r[1] == 'x' && r[2] >= '2' && r[2] <= '4' && !r[3]) return mat(r[0] - '0', r[2] - '0');
    }
    return NULL;
}
static int starts_type(int k) {
    Tok t = T_[at + k];
    if (t.kind != 'i') return 0;
    return builtin_type(t.s) || find_struct(t.s) || !strcmp(t.s, "texture2d") || !strcmp(t.s, "depth2d") || !strcmp(t.s, "auto");
}
/* A type's name; NULL for `auto`. */
static Type *parse_type(void) {
    Tok t = next();
    if (!strcmp(t.s, "auto")) return NULL;
    if (!strcmp(t.s, "texture2d") || !strcmp(t.s, "depth2d")) {
        expect("<");
        const char *e = name_here();
        if (strcmp(e, "float")) die(t.line, "only float textures are known");
        expect(">");
        return type_new(t.s[0] == 't' ? T_TEX : T_DEPTH, 0, 0);
    }
    Type *b = builtin_type(t.s);
    if (b) return b;
    Struct *s = find_struct(t.s);
    if (s) return of_struct(s);
    die(t.line, "a type this translator doesn't know: '%s'", t.s);
}

/* ---- expressions: each gives its type and its GLSL ---- */
typedef struct {
    Type *type; const char *code;
    int lvalue;
    int int_lit;   /* a literal whole number, which may stand for any number type */
} Val;
typedef struct Var { const char *name, *code; Type *type; struct Var *next; } Var;
static Var *vars;   /* innermost first */
static Var *global_vars;
static void declare(const char *name, const char *code, Type *t) {
    Var *v = alloc(sizeof *v); v->name = name; v->code = code; v->type = t; v->next = vars; vars = v;
}
static Var *find_var(const char *name) { for (Var *v = vars; v; v = v->next) if (!strcmp(v->name, name)) return v; return NULL; }

typedef struct { const char *name; Type *type; int inout; const char *attr; int attr_n; int line; } Param;
typedef struct Fn {
    const char *name; const char *stage; /* "vertex", "fragment" or NULL */
    Type *ret; Param *p; int np; int body; /* token of '{', or -1 */ int line, order;
    int used; const char *out; Var *before; /* the constants and samplers above it, all it may name: Metal reads from the top */ struct Fn *next;
} Fn;
static Fn *fns, **fn_end;
static Type *ret_type;   /* of the function being written */
static Val expr(void);
static Val assign_expr(void);

static int need_demote;
static int is_num(Type *t) { return t->kind == T_SCALAR || t->kind == T_VEC; }

/* The value written as `want`, where C++ would convert it by itself. */
static const char *convert(Val v, Type *want, int line) {
    Type *h = v.type;
    if (h->kind == T_REF) {
        if (want->kind == T_REF && same(h->elem, want->elem)) return v.code;
        if (want->kind == T_PTR && same(h->elem, want->elem)) return v.code;
        Val d = { h->elem, format("%s.v", v.code), 0, 0 };
        return convert(d, want, line);
    }
    if (want->kind == T_REF) die(line, "only a bound struct itself can be passed where a reference to one is wanted");
    if (same(h, want)) return v.code;
    if (is_num(h) && is_num(want) && (h->kind == T_SCALAR || h->n == want->n)) {
        if (h->kind == T_SCALAR && h->base == want->base && want->kind == T_SCALAR) return v.code;
        return format("%s(%s)", glsl(want), v.code);
    }
    die(line, "can't turn %s into %s", glsl(h), glsl(want));
}
/* A reference used as a value is what it points at. */
static Val value(Val v) {
    if (v.type->kind == T_REF) { v.code = format("%s.v", v.code); v.type = v.type->elem; }
    return v;
}
static int rank(int base) { return base == B_FLOAT ? 3 : base == B_UINT ? 2 : base == B_INT ? 1 : 0; }

static Val arithmetic(Val a, const char *op, Val b, int line) {
    a = value(a); b = value(b);
    Type *x = a.type, *y = b.type;
    if (x->kind == T_PTR && (!strcmp(op, "+") || !strcmp(op, "-"))) {
        if (y->kind != T_SCALAR) die(line, "a pointer plus something that isn't a number");
        return (Val){ x, format("(%s %s int(%s))", a.code, op, b.code), 0, 0 };
    }
    if (x->kind == T_MAT || y->kind == T_MAT) {
        Type *r = NULL;
        if (!strcmp(op, "*")) {
            if (x->kind == T_MAT && y->kind == T_MAT && x->cols == y->n) r = mat(y->cols, x->n);
            else if (x->kind == T_MAT && y->kind == T_VEC && y->n == x->cols) r = vec(B_FLOAT, x->n);
            else if (y->kind == T_MAT && x->kind == T_VEC && x->n == y->n) r = vec(B_FLOAT, y->cols);
            else if (x->kind == T_MAT && y->kind == T_SCALAR) r = x;
            else if (y->kind == T_MAT && x->kind == T_SCALAR) r = y;
        } else if (!strcmp(op, "+") || !strcmp(op, "-")) {
            if (same(x, y)) r = x;
        } else if (!strcmp(op, "/") && x->kind == T_MAT && y->kind == T_SCALAR) r = x;
        if (!r) die(line, "a matrix operation this translator doesn't know");
        const char *ac = x->kind == T_SCALAR ? convert(a, scalar(B_FLOAT), line) : a.code, *bc = y->kind == T_SCALAR ? convert(b, scalar(B_FLOAT), line) : b.code;
        return (Val){ r, format("(%s %s %s)", ac, op, bc), 0, 0 };
    }
    if (!is_num(x) || !is_num(y)) die(line, "'%s' on %s and %s", op, glsl(x), glsl(y));
    if (x->kind == T_VEC && y->kind == T_VEC && x->n != y->n) die(line, "vectors of different sizes");
    int n = x->n > y->n ? x->n : y->n;
    int base = rank(x->base) > rank(y->base) ? x->base : y->base;
    if (base == B_BOOL) base = B_INT;
    int bits = !strcmp(op, "&") || !strcmp(op, "|") || !strcmp(op, "^"), shift = !strcmp(op, "<<") || !strcmp(op, ">>");
    if ((bits || shift || !strcmp(op, "%")) && base == B_FLOAT) die(line, "'%s' on floats", op);
    if (shift) base = x->base == B_BOOL ? B_INT : x->base;
    const char *ac = convert(a, vec(base, x->n), line), *bc = convert(b, vec(shift ? (y->base == B_BOOL ? B_INT : y->base) : base, y->n), line);
    Type *r = vec(base, n);
    /* GLSL leaves % of a negative number undefined; C++ cuts toward zero. */
    if (!strcmp(op, "%") && base == B_INT) return (Val){ r, format("m_imod(%s, %s)", convert(a, r, line), convert(b, r, line)), 0, 0 };
    return (Val){ r, format("(%s %s %s)", ac, op, bc), 0, 0 };
}

static Val compare(Val a, const char *op, Val b, int line) {
    a = value(a); b = value(b);
    if (!is_num(a.type) || !is_num(b.type)) die(line, "comparing %s with %s", glsl(a.type), glsl(b.type));
    int n = a.type->n > b.type->n ? a.type->n : b.type->n;
    int base = rank(a.type->base) > rank(b.type->base) ? a.type->base : b.type->base;
    const char *ac = convert(a, vec(base, n), line), *bc = convert(b, vec(base, n), line);
    if (n == 1) return (Val){ scalar(B_BOOL), format("(%s %s %s)", ac, op, bc), 0, 0 };
    const char *f = !strcmp(op, "<") ? "lessThan" : !strcmp(op, ">") ? "greaterThan" : !strcmp(op, "<=") ? "lessThanEqual"
        : !strcmp(op, ">=") ? "greaterThanEqual" : !strcmp(op, "==") ? "equal" : "notEqual";
    return (Val){ vec(B_BOOL, n), format("%s(%s, %s)", f, ac, bc), 0, 0 };
}

static const char *condition(Val v, int line) {
    v = value(v);
    if (v.type->kind != T_SCALAR) die(line, "a condition that is %s", glsl(v.type));
    if (v.type->base == B_BOOL) return v.code;
    return format("(%s != %s)", v.code, v.type->base == B_FLOAT ? "0.0" : v.type->base == B_UINT ? "0u" : "0");
}

/* ---- the Metal library ---- */
static int common_n(Val *a, int n, int line) {
    int size = 1;
    for (int i = 0; i < n; i++) {
        if (!is_num(a[i].type)) die(line, "a number or vector is wanted, not %s", glsl(a[i].type));
        if (a[i].type->n > 1) { if (size > 1 && size != a[i].type->n) die(line, "vectors of different sizes"); size = a[i].type->n; }
    }
    return size;
}
static const char *args_as(Val *a, int n, Type *t, int line) {
    Text s = { 0 };
    for (int i = 0; i < n; i++) put(&s, "%s%s", i ? ", " : "", convert(a[i], t, line));
    return text(&s);
}
static int library(const char *name, Val *a, int n, int line, Val *r) {
    static const struct { const char *msl, *gl; int args; char ret; /* g same as arguments, s scalar, b booleans */ } F[] = {
        { "sin", "sin", 1, 'g' }, { "cos", "cos", 1, 'g' }, { "tan", "tan", 1, 'g' }, { "asin", "asin", 1, 'g' }, { "acos", "acos", 1, 'g' },
        { "atan", "atan", 1, 'g' }, { "tanh", "tanh", 1, 'g' }, { "sinh", "sinh", 1, 'g' },
        { "cosh", "cosh", 1, 'g' }, { "asinh", "asinh", 1, 'g' }, { "acosh", "acosh", 1, 'g' }, { "atanh", "atanh", 1, 'g' }, { "exp", "exp", 1, 'g' }, { "exp2", "exp2", 1, 'g' }, { "log", "log", 1, 'g' },
        { "log2", "log2", 1, 'g' }, { "sqrt", "sqrt", 1, 'g' }, { "rsqrt", "inversesqrt", 1, 'g' }, { "floor", "floor", 1, 'g' },
        { "ceil", "ceil", 1, 'g' }, { "trunc", "trunc", 1, 'g' }, { "fract", "fract", 1, 'g' }, { "sign", "sign", 1, 'g' },
        { "dfdx", "dFdx", 1, 'g' }, { "dfdy", "dFdy", 1, 'g' }, { "fwidth", "fwidth", 1, 'g' }, { "normalize", "m_normalize", 1, 'g' },
        { "pow", "m_pow", 2, 'g' }, { "atan2", "atan", 2, 'g' }, { "step", "step", 2, 'g' }, { "mix", "mix", 3, 'g' }, { "reflect", "reflect", 2, 'g' },
        { "round", "m_round", 1, 'g' }, { "fmod", "m_fmod", 2, 'g' }, { "smoothstep", "m_smoothstep", 3, 'g' },
        { "length", "length", 1, 's' }, { "distance", "distance", 2, 's' }, { "dot", "dot", 2, 's' } };
    for (size_t i = 0; i < sizeof F / sizeof *F; i++) {
        if (strcmp(name, F[i].msl)) continue;
        if (n != F[i].args) die(line, "%s takes %d arguments", name, F[i].args);
        for (int k = 0; k < n; k++) a[k] = value(a[k]);
        Type *t = vec(B_FLOAT, common_n(a, n, line));
        *r = (Val){ F[i].ret == 's' ? scalar(B_FLOAT) : t, format("%s(%s)", F[i].gl, args_as(a, n, t, line)), 0, 0 };
        return 1;
    }
    for (int k = 0; k < n; k++) a[k] = value(a[k]);
    if (!strcmp(name, "min") || !strcmp(name, "max") || !strcmp(name, "clamp") || !strcmp(name, "abs") || !strcmp(name, "saturate")) {
        int want = !strcmp(name, "clamp") ? 3 : !strcmp(name, "abs") || !strcmp(name, "saturate") ? 1 : 2;
        if (n != want) die(line, "%s takes %d arguments", name, want);
        int size = common_n(a, n, line), base = B_INT;
        for (int k = 0; k < n; k++) if (rank(a[k].type->base) > rank(base)) base = a[k].type->base;
        if (!strcmp(name, "saturate")) base = B_FLOAT;
        Type *t = vec(base, size);
        /* clamp and saturate as min of max, which is what Metal does with a NaN and with bounds the wrong way round. */
        const char *c = !strcmp(name, "clamp") ? format("min(max(%s, %s), %s)", convert(a[0], t, line), convert(a[1], t, line), convert(a[2], t, line))
            : !strcmp(name, "saturate") ? format("min(max(%s, %s(0.0)), %s(1.0))", convert(a[0], t, line), glsl(t), glsl(t))
            : format("%s(%s)", name, args_as(a, n, t, line));
        *r = (Val){ t, c, 0, 0 };
        return 1;
    }
    if (!strcmp(name, "cross") && n == 2) { *r = (Val){ vec(B_FLOAT, 3), format("cross(%s)", args_as(a, n, vec(B_FLOAT, 3), line)), 0, 0 }; return 1; }
    if (!strcmp(name, "refract") && n == 3) {
        Type *t = vec(B_FLOAT, common_n(a, 2, line));
        *r = (Val){ t, format("refract(%s, %s)", args_as(a, 2, t, line), convert(a[2], scalar(B_FLOAT), line)), 0, 0 };
        return 1;
    }
    if ((!strcmp(name, "any") || !strcmp(name, "all")) && n == 1) {
        if (a[0].type->base != B_BOOL) die(line, "%s of something that isn't booleans", name);
        *r = (Val){ scalar(B_BOOL), a[0].type->n == 1 ? a[0].code : format("%s(%s)", name, a[0].code), 0, 0 };
        return 1;
    }
    if ((!strcmp(name, "isnan") || !strcmp(name, "isinf")) && n == 1) {
        *r = (Val){ vec(B_BOOL, a[0].type->n), format("%s(%s)", name, convert(a[0], vec(B_FLOAT, a[0].type->n), line)), 0, 0 };
        return 1;
    }
    if (!strcmp(name, "select") && n == 3) {
        int size = common_n(a, 2, line);
        Type *t = vec(rank(a[0].type->base) > rank(a[1].type->base) ? a[0].type->base : a[1].type->base, size);
        const char *c = a[2].type->n == 1 ? format("(%s ? %s : %s)", condition(a[2], line), convert(a[1], t, line), convert(a[0], t, line))
            : format("mix(%s, %s, %s)", convert(a[0], t, line), convert(a[1], t, line), a[2].code);
        *r = (Val){ t, c, 0, 0 };
        return 1;
    }
    if (!strcmp(name, "discard_fragment") && n == 0) { need_demote = 1; *r = (Val){ type_new(T_VOID, 0, 0), "demote", 0, 0 }; return 1; }
    return 0;
}

static int arguments(Val *a, int max, const char *close) {
    int n = 0;
    if (accept(close)) return 0;
    do {
        if (look(close)) break;
        if (n == max) die(peek(0).line, "too many arguments");
        a[n++] = assign_expr();
    } while (accept(","));
    expect(close);
    return n;
}

/* What a part that braces leave out is: its own default, or nought as in C++. */
static const char *nought(Type *t, int line) {
    if (t->kind == T_SCALAR) return t->base == B_FLOAT ? "0.0" : t->base == B_UINT ? "0u" : t->base == B_INT ? "0" : "false";
    if (t->kind == T_VEC || t->kind == T_MAT) return format("%s(%s)", glsl(t), t->base == B_BOOL ? "false" : "0");
    Text s = { 0 };
    if (t->kind == T_STRUCT) {
        put(&s, "%s(", glsl(t));
        for (int i = 0; i < t->s->nf; i++) put(&s, "%s%s", i ? ", " : "", t->s->f[i].init ? t->s->f[i].init : nought(t->s->f[i].type, line));
    } else if (t->kind == T_ARRAY) {
        put(&s, "%s[%d](", glsl(t->elem), t->len);
        for (int i = 0; i < t->len; i++) put(&s, "%s%s", i ? ", " : "", nought(t->elem, line));
    } else die(line, "no empty value of %s", glsl(t));
    put(&s, ")");
    return text(&s);
}
/* The members' own defaults, for a variable declared with none of its own. */
static void defaults(Text *out, const char *code, Type *t) {
    if (t->kind != T_STRUCT) return;
    for (int i = 0; i < t->s->nf; i++) {
        Field *f = &t->s->f[i];
        const char *m = format("%s.%s", code, ident(f->name));
        if (f->init) put(out, " %s = %s;", m, f->init);
        else defaults(out, m, f->type);
    }
}

/* `{ ... }` for a value of type `want`; the `{` has been taken. */
static const char *braced(Type *want, int line);
static const char *element(Type *want) {
    int line = peek(0).line;
    if (accept("{")) return braced(want, line);
    return convert(assign_expr(), want, line);
}
static const char *braced(Type *want, int line) {
    Text s = { 0 };
    int n = 0;
    if (want->kind == T_ARRAY) put(&s, "%s[%d](", glsl(want->elem), want->len);
    else if (want->kind == T_STRUCT) put(&s, "%s(", glsl(want));
    else die(line, "braces for something that isn't a struct or an array");
    if (want->kind == T_STRUCT && want->s->padded) die(line, "building a struct that comes from a buffer");
    while (!accept("}")) {
        Type *t = want->kind == T_ARRAY ? want->elem : n < want->s->nf ? want->s->f[n].type : NULL;
        if (!t) die(line, "too many values in braces");
        put(&s, "%s%s", n ? ", " : "", element(t));
        n++;
        if (!accept(",") && !look("}")) die(peek(0).line, "expected ',' or '}'");
    }
    for (; n < (want->kind == T_ARRAY ? want->len : want->s->nf); n++) {
        Type *t = want->kind == T_ARRAY ? want->elem : want->s->f[n].type;
        const char *d = want->kind == T_STRUCT && want->s->f[n].init ? want->s->f[n].init : nought(t, line);
        put(&s, "%s%s", n ? ", " : "", d);
    }
    put(&s, ")");
    return text(&s);
}

static Val construct(Type *t, int line) {
    Val a[17];
    int n = arguments(a, 17, ")");
    Text s = { 0 };
    put(&s, "%s(", glsl(t));
    for (int i = 0; i < n; i++) {
        Val v = value(a[i]);
        if (!is_num(v.type) && v.type->kind != T_MAT) die(line, "%s made out of %s", glsl(t), glsl(v.type));
        put(&s, "%s%s", i ? ", " : "", v.code);
    }
    put(&s, ")");
    return (Val){ t, text(&s), 0, 0 };
}

/* The method after a '.' on a texture. */
static Val texture_call(Val tex, const char *m, int line) {
    int depth = tex.type->kind == T_DEPTH;
    Val a[6];
    expect("(");
    int n = arguments(a, 6, ")");
    for (int i = 0; i < n; i++) if (a[i].type->kind != T_SAMPLER && a[i].type->kind != T_LEVEL && a[i].type->kind != T_BIAS && a[i].type->kind != T_GRADIENT) a[i] = value(a[i]);
    Type *out = depth ? scalar(B_FLOAT) : vec(B_FLOAT, 4);
    if (!strcmp(m, "sample") && (n == 2 || n == 3) && a[0].type->kind == T_SAMPLER) {
        const char *uv = convert(a[1], vec(B_FLOAT, 2), line);
        if (n == 2) return (Val){ out, format("m_sample(%s, %s, %s)", tex.code, a[0].code, uv), 0, 0 };
        if (a[2].type->kind == T_GRADIENT) return (Val){ out, format("m_sample_grad(%s, %s, %s, %s)", tex.code, a[0].code, uv, a[2].code), 0, 0 };
        if (a[2].type->kind == T_BIAS) return (Val){ out, format("m_sample_bias(%s, %s, %s, %s)", tex.code, a[0].code, uv, a[2].code), 0, 0 };
        if (a[2].type->kind != T_LEVEL) die(line, "only level() and gradient2d() are known as a third argument of sample");
        return (Val){ out, format("m_sample_lod(%s, %s, %s, %s)", tex.code, a[0].code, uv, a[2].code), 0, 0 };
    }
    if (!strcmp(m, "sample") && n == 3) die(line, "a sample call this translator doesn't know");
    if (!strcmp(m, "sample") && n == 4 && a[2].type->kind != T_SAMPLER) die(line, "offsets in sample are not known");
    if (!strcmp(m, "sample_compare") && n == 3 && depth && a[0].type->kind == T_SAMPLER)
        return (Val){ out, format("m_compare(%s, %s, %s, %s)", tex.code, a[0].code, convert(a[1], vec(B_FLOAT, 2), line), convert(a[2], scalar(B_FLOAT), line)), 0, 0 };
    if (!strcmp(m, "read") && (n == 1 || n == 2))
        return (Val){ out, format("m_read(%s, %s, %s)", tex.code, convert(a[0], vec(B_UINT, 2), line), n == 2 ? convert(a[1], scalar(B_UINT), line) : "0u"), 0, 0 };
    if ((!strcmp(m, "get_width") || !strcmp(m, "get_height")) && n <= 1)
        return (Val){ scalar(B_UINT), format("m_size(%s, %s).%c", tex.code, n ? convert(a[0], scalar(B_UINT), line) : "0u", m[4] == 'w' ? 'x' : 'y'), 0, 0 };
    if (!strcmp(m, "get_num_mip_levels") && n == 0) return (Val){ scalar(B_UINT), format("m_levels(%s)", tex.code), 0, 0 };
    die(line, "a texture method this translator doesn't know: '%s'", m);
}

static void use_fn(Fn *f) { f->used = 1; }

/* The cost of passing `v` where `want` is asked, or -1. */
static int cost(Val v, Type *want) {
    Type *h = v.type;
    if (want->kind == T_REF) return h->kind == T_REF && same(h->elem, want->elem) ? 0 : -1;
    if (h->kind == T_REF) h = h->elem;
    if (same(h, want)) return 0;
    if (!is_num(h) || !is_num(want) || (h->kind == T_VEC && h->n != want->n)) return -1;
    int c = h->n != want->n ? 4 : 0;
    if (h->base != want->base) c += v.int_lit || (want->base == B_FLOAT && h->base != B_FLOAT) ? 1 : h->base == B_FLOAT ? 3 : 2;
    return c;
}

static Val call(const char *name, int line) {
    Val a[32];
    int n = arguments(a, 32, ")");
    Fn *best = NULL;
    int best_cost = 1 << 20, ties = 0, named = 0;
    for (Fn *f = fns; f; f = f->next) {
        if (strcmp(f->name, name) || f->stage) continue;
        named = 1;
        if (f->np != n) continue;
        int total = 0;
        for (int i = 0; i < n && total >= 0; i++) {
            int c = cost(a[i], f->p[i].type);
            total = c < 0 ? -1 : total + c;
        }
        if (total < 0) continue;
        if (total < best_cost) { best = f; best_cost = total; ties = 0; }
        else if (best && total == best_cost && f->body != best->body) ties = 1;
    }
    if (best) {
        if (ties) die(line, "two of '%s' fit equally well", name);
        use_fn(best);
        Text s = { 0 };
        put(&s, "%s(", best->out);
        for (int i = 0; i < n; i++) {
            if (best->p[i].inout && (!a[i].lvalue || !same(a[i].type, best->p[i].type))) die(line, "argument %d of '%s' must be a variable of its own type", i + 1, name);
            /* GLSL copies in and back out, so two that change the same thing would not see each other's changes. */
            for (int k = 0; k < i; k++) if (best->p[i].inout && best->p[k].inout && !strcmp(a[i].code, a[k].code)) die(line, "one variable for two references of '%s'", name);
            put(&s, "%s%s", i ? ", " : "", convert(a[i], best->p[i].type, line));
        }
        put(&s, ")");
        return (Val){ best->ret, text(&s), 0, 0 };
    }
    Val r;
    if (!named && library(name, a, n, line, &r)) return r;
    die(line, named ? "no '%s' takes these arguments" : "a function this translator doesn't know: '%s'", name);
}

static Val primary(void) {
    Tok t = peek(0);
    if (t.kind == 'n') {
        at++;
        const char *s = t.s;
        size_t n = strlen(s);
        int hex = s[0] == '0' && (s[1] == 'x' || s[1] == 'X');
        if (s[n - 1] == 'u' || s[n - 1] == 'U') return (Val){ scalar(B_UINT), s, 0, 0 };
        if (!hex && (strpbrk(s, ".eE") || s[n - 1] == 'f' || s[n - 1] == 'h')) {
            char *c = format("%s", s);
            while (*c && strchr("fFh", c[strlen(c) - 1])) c[strlen(c) - 1] = 0;
            if (!strpbrk(c, ".eE")) c = format("%s.0", c);
            return (Val){ scalar(B_FLOAT), c, 0, 0 };
        }
        unsigned long long v = strtoull(s, NULL, 0);
        if (v > 0x7fffffffULL) return (Val){ scalar(B_UINT), format("%su", s), 0, 0 };
        return (Val){ scalar(B_INT), s, 0, 1 };
    }
    if (accept("(")) {
        /* `(float)x` */
        if (starts_type(0) && is(peek(1), ")")) {
            Type *to = parse_type();
            expect(")");
            Val v = value(primary());
            return (Val){ to, format("%s(%s)", glsl(to), v.code), 0, 0 };
        }
        Val v = expr();
        expect(")");
        v.code = format("(%s)", v.code);
        v.int_lit = 0;
        return v;
    }
    if (t.kind != 'i') die(t.line, "expected a value, not '%s'", t.s);
    at++;
    if (!strcmp(t.s, "true") || !strcmp(t.s, "false")) return (Val){ scalar(B_BOOL), t.s, 0, 0 };
    if (!strcmp(t.s, "as_type")) {
        expect("<");
        Type *to = parse_type();
        expect(">"); expect("(");
        Val v = value(expr());
        expect(")");
        if (!is_num(to) || !is_num(v.type) || to->n != v.type->n) die(t.line, "as_type between sizes");
        const char *f = v.type->base == B_FLOAT && to->base == B_UINT ? "floatBitsToUint" : v.type->base == B_FLOAT && to->base == B_INT ? "floatBitsToInt"
            : v.type->base == B_INT && to->base == B_FLOAT ? "intBitsToFloat" : v.type->base == B_UINT && to->base == B_FLOAT ? "uintBitsToFloat" : NULL;
        if (!f) f = glsl(to);
        return (Val){ to, format("%s(%s)", f, v.code), 0, 0 };
    }
    if ((!strcmp(t.s, "level") || !strcmp(t.s, "bias")) && look("(")) {
        at++;
        Val v = value(expr());
        expect(")");
        return (Val){ type_new(t.s[0] == 'l' ? T_LEVEL : T_BIAS, 0, 0), convert(v, scalar(B_FLOAT), t.line), 0, 0 };
    }
    if (!strcmp(t.s, "gradient2d") && look("(")) {
        at++;
        Val x = value(assign_expr());
        expect(",");
        Val y = value(assign_expr());
        expect(")");
        return (Val){ type_new(T_GRADIENT, 0, 0), format("%s, %s", convert(x, vec(B_FLOAT, 2), t.line), convert(y, vec(B_FLOAT, 2), t.line)), 0, 0 };
    }
    Var *v = find_var(t.s);
    if (look("(") && !v) {
        at++;
        Type *b = builtin_type(t.s);
        if (b) return construct(b, t.line);
        return call(t.s, t.line);
    }
    if (look("{")) {
        Struct *s = find_struct(t.s);
        if (s) { at++; Type *st = of_struct(s); return (Val){ st, braced(st, t.line), 0, 0 }; }
    }
    if (!v) die(t.line, "a name this translator doesn't know: '%s'", t.s);
    return (Val){ v->type, v->code, 1, 0 };
}

static int swizzle_index(char c) {
    const char *a = "xyzw", *b = "rgba", *p;
    if ((p = strchr(a, c))) return (int)(p - a);
    if ((p = strchr(b, c))) return (int)(p - b);
    return -1;
}

static Val postfix(void) {
    Val v = primary();
    for (;;) {
        int line = peek(0).line;
        if (accept(".")) {
            const char *m = name_here();
            Type *t = v.type;
            if (t->kind == T_REF) { v.code = format("%s.v", v.code); t = t->elem; v.type = t; }
            if (t->kind == T_TEX || t->kind == T_DEPTH) { v = texture_call(v, m, line); continue; }
            if (t->kind == T_STRUCT) {
                Field *f = NULL;
                for (int i = 0; i < t->s->nf; i++) if (!strcmp(t->s->f[i].name, m)) f = &t->s->f[i];
                if (!f) die(line, "%s has no '%s'", t->s->name, m);
                v.code = format("%s.%s", v.code, ident(m));
                v.type = f->type;
                continue;
            }
            if (is_num(t)) {
                int n = (int)strlen(m), seen = 0, twice = 0;
                if (n > 4) die(line, "a swizzle too long");
                for (int i = 0; i < n; i++) {
                    int k = swizzle_index(m[i]);
                    if (k < 0 || k >= t->n) die(line, "no '%s' in %s", m, glsl(t));
                    twice |= seen & (1 << k); seen |= 1 << k;
                }
                v.code = format("%s.%s", v.code, m);
                v.type = vec(t->base, n);
                v.lvalue = v.lvalue && !twice;
                continue;
            }
            die(line, "'.' on %s", glsl(t));
        }
        if (accept("[")) {
            Val i = value(expr());
            expect("]");
            if (i.type->kind != T_SCALAR) die(line, "an index that isn't a number");
            const char *ic = convert(i, scalar(i.type->base == B_UINT ? B_UINT : B_INT), line);
            Type *t = v.type;
            if (t->kind == T_REF) die(line, "a reference used as a list");
            if (t->kind == T_PTR) { v = (Val){ t->elem, format("(%s + int(%s)).v", v.code, i.code), 0, 0 }; continue; }
            if (t->kind == T_ARRAY) v.type = t->elem;
            else if (t->kind == T_VEC) v.type = scalar(t->base);
            else if (t->kind == T_MAT) v.type = vec(B_FLOAT, t->n);
            else die(line, "'[' on %s", glsl(t));
            v.code = format("%s[%s]", v.code, ic);
            continue;
        }
        if (look("++") || look("--")) {
            const char *op = next().s;
            if (!v.lvalue) die(line, "%s of something that can't change", op);
            v = (Val){ v.type, format("%s%s", v.code, op), 0, 0 };
            continue;
        }
        return v;
    }
}

static Val unary(void) {
    int line = peek(0).line;
    if (accept("-")) {
        Val v = value(unary());
        if (v.int_lit) return (Val){ v.type, format("(-%s)", v.code), 0, 1 };
        if (v.type->kind == T_SCALAR && v.type->base == B_BOOL) v = (Val){ scalar(B_INT), format("int(%s)", v.code), 0, 0 };
        return (Val){ v.type, format("(-%s)", v.code), 0, 0 };
    }
    if (accept("+")) return unary();
    if (accept("!")) {
        Val v = value(unary());
        if (v.type->kind == T_VEC) {
            if (v.type->base != B_BOOL) die(line, "! of a vector of numbers");
            return (Val){ v.type, format("not(%s)", v.code), 0, 0 };
        }
        return (Val){ scalar(B_BOOL), format("(!%s)", condition(v, line)), 0, 0 };
    }
    if (accept("~")) { Val v = value(unary()); return (Val){ v.type, format("(~%s)", v.code), 0, 0 }; }
    if (look("++") || look("--")) {
        const char *op = next().s;
        Val v = unary();
        return (Val){ v.type, format("%s%s", op, v.code), 0, 0 };
    }
    if (look("*") || look("&")) die(line, "'%s' of a pointer is not known", peek(0).s);
    return postfix();
}

static int precedence(const char *s) {
    static const struct { const char *op; int p; } P[] = { { "*", 10 }, { "/", 10 }, { "%", 10 }, { "+", 9 }, { "-", 9 }, { "<<", 8 }, { ">>", 8 },
        { "<", 7 }, { ">", 7 }, { "<=", 7 }, { ">=", 7 }, { "==", 6 }, { "!=", 6 }, { "&", 5 }, { "^", 4 }, { "|", 3 }, { "&&", 2 }, { "||", 1 } };
    for (size_t i = 0; i < sizeof P / sizeof *P; i++) if (!strcmp(P[i].op, s)) return P[i].p;
    return 0;
}

static Val binary(int min) {
    Val a = unary();
    for (;;) {
        Tok t = peek(0);
        int p = t.kind == 'p' ? precedence(t.s) : 0;
        if (!p || p < min) return a;
        at++;
        Val b = binary(p + 1);
        if (p == 1 || p == 2) {
            a = (Val){ scalar(B_BOOL), format("(%s %s %s)", condition(a, t.line), t.s, condition(b, t.line)), 0, 0 };
        } else if (p == 6 || p == 7) a = compare(a, t.s, b, t.line);
        else a = arithmetic(a, t.s, b, t.line);
    }
}

static Val ternary(void) {
    Val c = binary(1);
    int line = peek(0).line;
    if (!accept("?")) return c;
    Val a = value(assign_expr());
    expect(":");
    Val b = value(assign_expr());
    c = value(c);
    Type *t = a.type;
    if (is_num(a.type) && is_num(b.type)) {
        int n = a.type->n > b.type->n ? a.type->n : b.type->n;
        int base = rank(a.type->base) > rank(b.type->base) ? a.type->base : b.type->base;
        t = vec(base, n);
    }
    const char *ac = convert(a, t, line), *bc = convert(b, t, line);
    if (c.type->kind == T_VEC) {
        if (c.type->base != B_BOOL || t->n != c.type->n) die(line, "a vector condition that doesn't match");
        return (Val){ t, format("mix(%s, %s, %s)", bc, ac, c.code), 0, 0 };
    }
    return (Val){ t, format("(%s ? %s : %s)", condition(c, line), ac, bc), 0, 0 };
}

static Val assign_expr(void) {
    Val a = ternary();
    Tok t = peek(0);
    if (!(is(t, "=") || is(t, "+=") || is(t, "-=") || is(t, "*=") || is(t, "/=") || is(t, "%=") || is(t, "&=") || is(t, "|=") || is(t, "^=")
          || is(t, "<<=") || is(t, ">>="))) return a;
    at++;
    if (!a.lvalue) die(t.line, "assigning to something that can't change");
    if (is(t, "=")) {
        int line = peek(0).line;
        const char *b = accept("{") ? braced(a.type, line) : convert(assign_expr(), a.type, line);
        return (Val){ a.type, format("%s = %s", a.code, b), 0, 0 };
    }
    Val b = assign_expr();
    char *op = format("%.*s", (int)strlen(t.s) - 1, t.s);
    Val r = arithmetic(a, op, b, t.line);
    /* Where the sum is of the same type, GLSL's own compound assignment does; else it is written out and converted back. */
    if (same(r.type, a.type) && strcmp(op, "%")) {
        const char *bc = b.type->kind == T_MAT ? b.code : convert(value(b), a.type->kind == T_MAT ? (b.type->kind == T_SCALAR ? scalar(B_FLOAT) : b.type) : vec(a.type->base, value(b).type->n), t.line);
        return (Val){ a.type, format("%s %s %s", a.code, t.s, bc), 0, 0 };
    }
    return (Val){ a.type, format("%s = %s", a.code, convert(r, a.type, t.line)), 0, 0 };
}

static Val expr(void) { return assign_expr(); }

/* ---- statements ---- */
static void statement(Text *out);

static int sampler_index(int line) {
    MslSampler s = { .aniso = 1, .lod_max = 1000.0f };
    expect("(");
    while (!accept(")")) {
        const char *key = name_here();
        if (accept("::")) {
            const char *v = name_here();
            if (!strcmp(key, "filter")) s.linear = !strcmp(v, "linear");
            else if (!strcmp(key, "mip_filter")) s.mip = !strcmp(v, "linear") ? 2 : !strcmp(v, "nearest") ? 1 : 0;
            else if (!strcmp(key, "address")) {
                if (!strcmp(v, "clamp_to_edge")) s.address = 0; else if (!strcmp(v, "repeat")) s.address = 1; else if (!strcmp(v, "mirrored_repeat")) s.address = 2;
                else die(line, "an address mode this translator doesn't know");
            } else if (!strcmp(key, "compare_func")) {
                if (strcmp(v, "less_equal")) die(line, "only less_equal comparison is known");
                s.compare = 1;
            } else die(line, "a sampler setting this translator doesn't know: '%s'", key);
        } else {
            expect("(");
            float x = strtof(next().s, NULL);
            if (!strcmp(key, "max_anisotropy")) s.aniso = (int)x;
            else if (!strcmp(key, "lod_clamp")) { s.lod_min = x; expect(","); s.lod_max = strtof(next().s, NULL); }
            else die(line, "a sampler setting this translator doesn't know: '%s'", key);
            expect(")");
        }
        accept(",");
    }
    for (int i = 0; i < msl_sampler_count; i++) if (!memcmp(&msl_samplers[i], &s, sizeof s)) return i;
    if (msl_sampler_count == MSL_SAMPLERS) die(line, "too many different samplers");
    msl_samplers[msl_sampler_count] = s;
    return msl_sampler_count++;
}

/* A declaration, from its qualifiers to the ';'. At the top level `out` gets `const` lines. */
static void declaration(Text *out, int global) {
    int is_const = 0, line = peek(0).line;
    for (;;) {
        if (accept("const") || accept("constexpr") || accept("constant")) is_const = 1;
        else if (!(accept("thread") || accept("static") || accept("device") || accept("inline"))) break;
    }
    Type *base = parse_type();
    for (;;) {
        if (accept("const")) is_const = 1;
        int pointer = accept("*");
        /* A reference to what can't change is as good as a copy of it. */
        if (accept("&") && !is_const) die(line, "a local reference to something that can change");
        const char *name = name_here();
        if (base && base->kind == T_SAMPLER) {
            int i = sampler_index(line);
            declare(name, format("Sam(%du)", i), base);
        } else {
            Type *t = base;
            if (pointer) t = of_elem(T_PTR, base);
            if (accept("[")) {
                Val len = expr();
                expect("]");
                Type *a = of_elem(T_ARRAY, t);
                a->len = (int)strtol(len.code, NULL, 0);
                if (a->len <= 0) die(line, "an array's size must be a number");
                t = a;
            }
            const char *init = NULL;
            if (accept("=")) {
                if (!t) {
                    Val v = value(assign_expr());
                    t = v.type;
                    init = v.code;
                } else if (accept("{")) init = braced(t, line);
                else init = convert(assign_expr(), t, line);
            } else if (look("(")) die(line, "constructing with brackets after a name");
            if (!t) die(line, "auto without a value");
            const char *code = ident(name);
            const char *type = t->kind == T_PTR ? format("P_%s", glsl(t->elem)) : glsl(t);
            if (out->len && !global) put(out, " ");
            put(out, "%s%s %s%s%s;", is_const && (global || t->kind == T_ARRAY) && init ? "const " : "", type, code, init ? " = " : "", init ? init : "");
            if (global) put(out, "\n");
            if (!init) defaults(out, code, t);
            declare(name, code, t);
        }
        if (!accept(",")) break;
    }
}

static int at_declaration(void) {
    if (look("const") || look("constexpr") || look("thread") || look("constant") || look("static") || look("device")) return 1;
    return starts_type(0) && peek(1).kind == 'i' ? 1 : starts_type(0) && (is(peek(1), "<") || is(peek(1), "*"));
}

static void block(Text *out) {
    Var *mark = vars;
    put(out, "{\n");
    while (!accept("}")) { if (!peek(0).kind) die(peek(0).line, "unclosed block"); statement(out); }
    put(out, "}\n");
    vars = mark;
}
static void body_of(Text *out) {
    Var *mark = vars;
    if (accept("{")) block(out);
    else { put(out, "{\n"); statement(out); put(out, "}\n"); }
    vars = mark;
}

static void statement(Text *out) {
    Tok t = peek(0);
    put(out, "#line %d\n", t.line);
    if (accept("{")) { block(out); return; }
    if (accept(";")) return;
    if (accept("if")) {
        expect("(");
        Val c = expr();
        expect(")");
        put(out, "if (%s) ", condition(c, t.line));
        body_of(out);
        if (accept("else")) { put(out, "else "); body_of(out); }
        return;
    }
    if (accept("for")) {
        Var *mark = vars;
        expect("(");
        Text init = { 0 };
        if (accept(";")) put(&init, ";");
        else if (at_declaration()) { declaration(&init, 0); expect(";"); }
        else { Val v = expr(); put(&init, "%s;", v.code); expect(";"); }
        const char *c = "";
        if (!look(";")) c = condition(expr(), t.line);
        expect(";");
        Text step = { 0 };
        while (!look(")")) { Val v = expr(); put(&step, "%s%s", step.len ? ", " : "", v.code); if (!accept(",")) break; }
        expect(")");
        put(out, "for (%s %s; %s) ", text(&init), c, text(&step));
        body_of(out);
        vars = mark;
        return;
    }
    if (accept("while")) {
        expect("(");
        Val c = expr();
        expect(")");
        put(out, "while (%s) ", condition(c, t.line));
        body_of(out);
        return;
    }
    if (accept("do")) {
        put(out, "do ");
        body_of(out);
        expect("while"); expect("(");
        Val c = expr();
        expect(")"); expect(";");
        put(out, "while (%s);\n", condition(c, t.line));
        return;
    }
    if (accept("switch")) {
        expect("(");
        Val c = value(expr());
        expect(")"); expect("{");
        if (c.type->kind != T_SCALAR || c.type->base == B_FLOAT) die(t.line, "a switch on something that isn't whole");
        put(out, "switch (%s) {\n", c.code);
        Var *mark = vars;
        while (!accept("}")) {
            if (accept("case")) { Val v = ternary(); expect(":"); put(out, "case %s:\n", convert(v, c.type, t.line)); }
            else if (accept("default")) { expect(":"); put(out, "default:\n"); }
            else statement(out);
        }
        put(out, "}\n");
        vars = mark;
        return;
    }
    if (accept("return")) {
        if (accept(";")) { put(out, "return;\n"); return; }
        const char *c = accept("{") ? braced(ret_type, t.line) : convert(expr(), ret_type, t.line);
        expect(";");
        put(out, "return %s;\n", c);
        return;
    }
    if (accept("break")) { expect(";"); put(out, "break;\n"); return; }
    if (accept("continue")) { expect(";"); put(out, "continue;\n"); return; }
    if (at_declaration()) { Text d = { 0 }; declaration(&d, 0); expect(";"); put(out, "%s\n", text(&d)); return; }
    do {
        Val v = expr();
        put(out, "%s;\n", v.code);
    } while (accept(","));
    expect(";");
}

/* ---- the top level ---- */
static void attribute(const char **name, int *n, int *index) {
    *name = name_here();
    *n = 0; if (index) *index = -1;
    if (accept("(")) {
        *n = (int)strtol(next().s, NULL, 0);
        expect(")");
    }
    if (accept(",")) {
        if (strcmp(name_here(), "index")) die(peek(0).line, "an attribute this translator doesn't know");
        expect("(");
        int i = (int)strtol(next().s, NULL, 0);
        if (index) *index = i;
        expect(")");
    }
    expect("]]");
}

static void parse_struct(void) {
    vars = global_vars;
    int line = peek(0).line;
    Struct *s = alloc(sizeof *s);
    s->name = name_here(); s->line = line;
    expect("{");
    int cap = 128;
    s->f = alloc((size_t)cap * sizeof *s->f);
    while (!accept("}")) {
        accept("const");
        Type *base = parse_type();
        do {
            Field *f = &s->f[s->nf];
            if (++s->nf == cap) die(line, "a struct with too many members");
            f->line = peek(0).line;
            if (!base) die(f->line, "auto in a struct");
            f->name = name_here();
            f->type = base;
            f->attr_index = -1;
            if (accept("[")) {
                Val len = expr();
                expect("]");
                f->type = of_elem(T_ARRAY, base);
                f->type->len = (int)strtol(len.code, NULL, 0);
            }
            if (accept("[[")) attribute(&f->attr, &f->attr_n, &f->attr_index);
            if (accept("=")) f->init = convert(assign_expr(), f->type, f->line);
        } while (accept(","));
        expect(";");
    }
    expect(";");
    for (int i = 0; i < s->nf; i++) {
        Type *t = s->f[i].type;
        if (t->kind == T_ARRAY) t = t->elem;
        if (t->kind == T_STRUCT) t->s->in_struct = 1;
    }
    *struct_end = s; struct_end = &s->next;
}

static void parse_params(Fn *f) {
    int cap = 80;
    f->p = alloc((size_t)cap * sizeof *f->p);
    if (accept(")")) return;
    do {
        if (f->np == cap) die(f->line, "too many parameters");
        Param *p = &f->p[f->np++];
        p->line = peek(0).line;
        int space = 0, is_const = 0; /* 1 thread, 2 constant or device */
        for (;;) {
            if (accept("thread")) space = 1;
            else if (accept("constant") || accept("device")) space = 2;
            else if (accept("const")) is_const = 1;
            else break;
        }
        p->type = parse_type();
        if (!p->type) die(p->line, "auto as a parameter");
        if (accept("const")) is_const = 1;
        int pointer = accept("*"), ref = !pointer && accept("&");
        p->name = name_here();
        if (accept("[[")) attribute(&p->attr, &p->attr_n, NULL);
        if (pointer) {
            if (space != 2) die(p->line, "a pointer that is not device or constant");
            p->type = of_elem(T_PTR, p->type);
        } else if (ref && space == 2) {
            if (p->type->kind == T_STRUCT && f->stage) p->type->s->bound = 1;
        } else if (ref && !is_const) p->inout = 1;
        /* Remember that this one was written `constant X&`; it becomes a reference if the struct is one that is bound whole. */
        if (ref && space == 2 && p->type->kind == T_STRUCT) p->type = of_elem(T_REF, p->type);
    } while (accept(","));
    expect(")");
}

static void parse_top(Text *globals) {
    int order = 0;
    while (peek(0).kind) {
        int line = peek(0).line;
        if (accept(";")) continue;
        if (accept("using")) { while (peek(0).kind && !accept(";")) at++; continue; }
        if (accept("struct")) { parse_struct(); continue; }
        const char *stage = look("vertex") || look("fragment") ? next().s : NULL;
        while (look("static") || look("inline")) at++;
        /* A function is a type, a name and a bracket; anything else is a constant. */
        int k = 0;
        while (is(peek(k), "const") || is(peek(k), "constant") || is(peek(k), "constexpr")) k++;
        if (k == 0 && starts_type(0) && peek(1).kind == 'i' && is(peek(2), "(") && !is(peek(0), "sampler")) {
            Fn *f = alloc(sizeof *f);
            f->stage = stage; f->line = line; f->order = order++; f->before = global_vars;
            f->ret = parse_type();
            if (!f->ret) die(line, "auto as a return type");
            f->name = name_here();
            expect("(");
            parse_params(f);
            if (accept(";")) continue;   /* a promise of one further down */
            if (!look("{")) die(peek(0).line, "expected a function's body");
            f->body = at;
            skip_group();
            f->out = ident(f->name);
            *fn_end = f; fn_end = &f->next;
            continue;
        }
        if (stage) die(line, "an entry point this translator can't read");
        put(globals, "#line %d\n", line);
        declaration(globals, 1);
        expect(";");
        global_vars = vars;
    }
}

/* `constant S&` of a struct that is bound whole stays a reference; of any other it is the value. */
static void settle_refs(void) {
    for (Struct *s = structs; s; s = s->next) if (s->in_struct) s->bound = 0;
    for (Fn *f = fns; f; f = f->next)
        for (int i = 0; i < f->np; i++) {
            Type *t = f->p[i].type;
            if (t->kind == T_REF && !t->elem->s->bound) f->p[i].type = t->elem;
        }
}

/* ---- layout: Metal's sizes and alignments, against GLSL's scalar ones ---- */
static void metal_size(Type *t, int *size, int *align, int line) {
    if (t->kind == T_SCALAR) { *size = *align = t->base == B_BOOL ? 1 : 4; return; }
    if (t->kind == T_VEC) {
        if (t->packed) { *size = t->n * 4; *align = 4; return; }
        *size = *align = (t->n == 2 ? 8 : 16);
        return;
    }
    if (t->kind == T_MAT) {
        int column = t->n == 2 ? 8 : 16;
        *align = column; *size = column * t->cols; return;
    }
    if (t->kind == T_ARRAY) { metal_size(t->elem, size, align, line); *size *= t->len; return; }
    if (t->kind == T_STRUCT) {
        int off = 0, most = 4;
        for (int i = 0; i < t->s->nf; i++) {
            int s, a;
            metal_size(t->s->f[i].type, &s, &a, line);
            off = (off + a - 1) / a * a + s;
            if (a > most) most = a;
        }
        *align = most; *size = (off + most - 1) / most * most; return;
    }
    die(line, "%s can't be in a buffer", glsl(t));
}
/* GLSL's scalar layout has no gaps inside a value, so what Metal pads inside one can't be given. */
static void packable(Type *t, int line) {
    if (t->kind == T_VEC && t->base == B_BOOL) die(line, "booleans in a buffer");
    if (t->kind == T_SCALAR && t->base == B_BOOL) die(line, "booleans in a buffer");
    if (t->kind == T_MAT && t->n == 3) die(line, "a matrix of three rows in a buffer is laid out differently here");
    if (t->kind == T_ARRAY) {
        packable(t->elem, line);
        if (t->elem->kind == T_VEC && t->elem->n == 3 && !t->elem->packed) die(line, "an array of float3 in a buffer is laid out differently here");
    }
}
static void pad(Type *t) {
    if (t->kind == T_ARRAY) t = t->elem;
    if (t->kind != T_STRUCT || t->s->padded) return;
    t->s->padded = 1;
    for (int i = 0; i < t->s->nf; i++) pad(t->s->f[i].type);
}

static void emit_structs(Text *out, int line) {
    for (Struct *s = structs; s; s = s->next) {
        /* Structs with stage attributes are never in buffers. */
        put(out, "struct %s {\n", ident(s->name));
        int off = 0, pads = 0;
        for (int i = 0; i < s->nf; i++) {
            Field *f = &s->f[i];
            if (s->padded) {
                packable(f->type, f->line);
                int size, align;
                metal_size(f->type, &size, &align, f->line);
                int want = (off + align - 1) / align * align;
                for (; off < want; off += 4) put(out, "    float pad%d_;\n", pads++);
                off += size;
                if (f->type->kind == T_VEC && f->type->n == 3 && !f->type->packed) {
                    put(out, "    %s %s;\n    float pad%d_;\n", glsl(f->type), ident(f->name), pads++);
                    continue;
                }
            }
            if (f->type->kind == T_ARRAY) put(out, "    %s %s[%d];\n", glsl(f->type->elem), ident(f->name), f->type->len);
            else put(out, "    %s %s;\n", glsl(f->type), ident(f->name));
        }
        if (s->padded) {
            int size, align;
            metal_size(of_struct(s), &size, &align, s->line ? s->line : line);
            for (; off < size; off += 4) put(out, "    float pad%d_;\n", pads++);
        }
        put(out, "};\n");
    }
}

/* The buffer references: one for each type that something points at. */
typedef struct Ref { Type *t; struct Ref *next; } Ref;
static Ref *refs;
static const char *ref_name(Type *t) {
    for (Ref *r = refs; r; r = r->next) if (same(r->t, t)) return format("P_%s", glsl(t));
    Ref *r = alloc(sizeof *r); r->t = t; r->next = refs; refs = r;
    pad(t);
    return format("P_%s", glsl(t));
}

static const char *const PRELUDE =
    "layout(set = 0, binding = 0) uniform texture2D T[" "64" "];\n"
    "layout(set = 0, binding = 1) uniform sampler S[" "32" "];\n"
    "layout(set = 0, binding = 1) uniform samplerShadow SS[" "32" "];\n"
    /* Depth textures apart: only they may be compared. */
    "layout(set = 0, binding = 2) uniform texture2D D[" "64" "];\n"
    "struct Tex2D { uint i; };\n"
    "struct Depth2D { uint i; };\n"
    "struct Sam { uint i; };\n"
    "vec4 m_sample(Tex2D t, Sam s, vec2 uv) { return texture(sampler2D(T[t.i], S[s.i]), uv); }\n"
    "float m_sample(Depth2D t, Sam s, vec2 uv) { return texture(sampler2D(D[t.i], S[s.i]), uv).x; }\n"
    "vec4 m_sample_lod(Tex2D t, Sam s, vec2 uv, float l) { return textureLod(sampler2D(T[t.i], S[s.i]), uv, l); }\n"
    "float m_sample_lod(Depth2D t, Sam s, vec2 uv, float l) { return textureLod(sampler2D(D[t.i], S[s.i]), uv, l).x; }\n"
    "vec4 m_sample_grad(Tex2D t, Sam s, vec2 uv, vec2 x, vec2 y) { return textureGrad(sampler2D(T[t.i], S[s.i]), uv, x, y); }\n"
    "float m_sample_grad(Depth2D t, Sam s, vec2 uv, vec2 x, vec2 y) { return textureGrad(sampler2D(D[t.i], S[s.i]), uv, x, y).x; }\n"
    "float m_compare(Depth2D t, Sam s, vec2 uv, float z) { return textureLod(sampler2DShadow(D[t.i], SS[s.i]), vec3(uv, z), 0.0); }\n"
    "vec4 m_read(Tex2D t, uvec2 p, uint l) { return texelFetch(sampler2D(T[t.i], S[0]), ivec2(p), int(l)); }\n"
    "float m_read(Depth2D t, uvec2 p, uint l) { return texelFetch(sampler2D(D[t.i], S[0]), ivec2(p), int(l)).x; }\n"
    "uvec2 m_size(Tex2D t, uint l) { return uvec2(textureSize(sampler2D(T[t.i], S[0]), int(l))); }\n"
    "uvec2 m_size(Depth2D t, uint l) { return uvec2(textureSize(sampler2D(D[t.i], S[0]), int(l))); }\n"
    "uint m_levels(Tex2D t) { return uint(textureQueryLevels(sampler2D(T[t.i], S[0]))); }\n"
    "uint m_levels(Depth2D t) { return uint(textureQueryLevels(sampler2D(D[t.i], S[0]))); }\n";

/* Metal's own where GLSL's differ: round goes away from nought, fmod keeps the sign of the first, smoothstep works with its edges
 * either way round. */
static void helpers(Text *out, int stage) {
    /* A bias to the level means nothing outside a fragment shader, and GLSL refuses it there. */
    put(out, "vec4 m_sample_bias(Tex2D t, Sam s, vec2 uv, float b) { return %s; }\n", stage ? "texture(sampler2D(T[t.i], S[s.i]), uv, b)" : "textureLod(sampler2D(T[t.i], S[s.i]), uv, 0.0)");
    put(out, "float m_sample_bias(Depth2D t, Sam s, vec2 uv, float b) { return %s; }\n", stage ? "texture(sampler2D(D[t.i], S[s.i]), uv, b).x" : "textureLod(sampler2D(D[t.i], S[s.i]), uv, 0.0).x");
    static const char *const V[] = { "float", "vec2", "vec3", "vec4" }, *const I[] = { "int", "ivec2", "ivec3", "ivec4" };
    for (int i = 0; i < 4; i++) {
        const char *t = V[i];
        put(out, "%s m_round(%s x) { return sign(x) * floor(abs(x) + 0.5); }\n", t, t);
        put(out, "%s m_fmod(%s x, %s y) { return x - y * trunc(x / y); }\n", t, t, t);
        put(out, "%s m_smoothstep(%s a, %s b, %s x) { %s t = min(max((x - a) / (b - a), %s(0.0)), %s(1.0)); return t * t * (3.0 - 2.0 * t); }\n", t, t, t, t, t, t, t);
        /* Nought stays nought: a NaN here would be spread by the picture's smaller sizes over everything that shines. */
        put(out, "%s m_normalize(%s x) { float d = dot(x, x); return d > 0.0 ? x * inversesqrt(d) : %s(0.0); }\n", t, t, t);
        put(out, "%s m_imod(%s a, %s b) { return a - (a / b) * b; }\n", I[i], I[i], I[i]);
        /* A negative number to a whole power, which Metal gives and GLSL leaves undefined (a NaN on NVIDIA). */
        if (i == 0) put(out, "float m_pow(float x, float y) { float r = pow(abs(x), y); if (x >= 0.0) return r; if (y != floor(y)) return uintBitsToFloat(0x7fc00000u); return mod(y, 2.0) == 0.0 ? r : -r; }\n");
        else {
            put(out, "%s m_pow(%s x, %s y) { return %s(", t, t, t, t);
            for (int k = 0; k <= i; k++) put(out, "%sm_pow(x[%d], y[%d])", k ? ", " : "", k, k);
            put(out, "); }\n");
        }
    }
}

static int integral(Type *t) { return is_num(t) && t->base != B_FLOAT; }

static char *translate(const char *vertex, const char *fragment, int stage) {
    Text globals = { 0 };
    parse_top(&globals);
    settle_refs();
    const char *entry = stage == 0 ? vertex : fragment, *kind = stage == 0 ? "vertex" : "fragment";
    Fn *e = NULL, *vs = NULL;
    for (Fn *f = fns; f; f = f->next) {
        if (f->stage && !strcmp(f->name, entry) && !strcmp(f->stage, kind)) e = f;
        if (f->stage && vertex && !strcmp(f->name, vertex) && !strcmp(f->stage, "vertex")) vs = f;
    }
    if (!e) die(1, "no %s shader called '%s'", kind, entry);

    /* What the entry takes. */
    Text decls = { 0 }, main_ = { 0 }, call_ = { 0 };
    for (int i = 0; i < e->np; i++) {
        Param *p = &e->p[i];
        const char *arg = NULL;
        if (!p->attr) die(p->line, "an entry's parameter without an attribute");
        if (!strcmp(p->attr, "stage_in")) {
            if (p->type->kind != T_STRUCT) die(p->line, "stage_in that isn't a struct");
            Struct *s = p->type->s;
            put(&main_, "    %s si_%d;\n", ident(s->name), i);
            for (int k = 0; k < s->nf; k++) {
                Field *f = &s->f[k];
                const char *m = ident(f->name);
                if (stage == 0) {
                    if (!f->attr || strcmp(f->attr, "attribute")) die(f->line, "a vertex input without [[attribute]]");
                    put(&decls, "layout(location = %d) in %s a_%s;\n", f->attr_n, glsl(f->type), f->name);
                    put(&main_, "    si_%d.%s = a_%s;\n", i, m, f->name);
                    continue;
                }
                if (f->attr && !strcmp(f->attr, "position")) { put(&main_, "    si_%d.%s = gl_FragCoord;\n", i, m); continue; }
                /* The fragment finds what the vertex sent by name. */
                if (!vs || vs->ret->kind != T_STRUCT) die(f->line, "the vertex shader sends no struct");
                int loc = 0, found = -1;
                Field *sent = NULL;
                for (int v = 0; v < vs->ret->s->nf; v++) {
                    Field *o = &vs->ret->s->f[v];
                    if (o->attr && !strcmp(o->attr, "position")) continue;
                    if (!strcmp(o->name, f->name)) { found = loc; sent = o; }
                    loc++;
                }
                if (found < 0 || !same(sent->type, f->type)) die(f->line, "'%s' is not sent by the vertex shader", f->name);
                int flat = integral(f->type) || (f->attr && !strcmp(f->attr, "flat")) || (sent->attr && !strcmp(sent->attr, "flat"));
                put(&decls, "layout(location = %d) %sin %s v_%s;\n", found, flat ? "flat " : "", glsl(f->type), f->name);
                put(&main_, "    si_%d.%s = v_%s;\n", i, m, f->name);
            }
            arg = format("si_%d", i);
        } else if (!strcmp(p->attr, "vertex_id")) arg = "uint(gl_VertexIndex)";
        else if (!strcmp(p->attr, "instance_id")) arg = "uint(gl_InstanceIndex)";
        else if (!strcmp(p->attr, "position")) arg = "gl_FragCoord";
        else if (!strcmp(p->attr, "front_facing")) arg = "gl_FrontFacing";
        else if (!strcmp(p->attr, "texture")) {
            if (p->type->kind != T_TEX && p->type->kind != T_DEPTH) die(p->line, "[[texture]] on something else");
            if (p->attr_n >= MSL_TEXTURES) die(p->line, "too high a texture slot");
            arg = format("%s(%du)", glsl(p->type), p->attr_n);
        } else if (!strcmp(p->attr, "buffer")) {
            int n = p->attr_n, limit = stage == 0 ? MSL_VERTEX_ADDRS : MSL_FRAGMENT_ADDRS;
            if (n < 0 || n >= limit) die(p->line, "too high a buffer slot");
            const char *where = format("pc.a[%d]", stage == 0 ? n : MSL_VERTEX_ADDRS + n);
            if (p->type->kind == T_PTR || p->type->kind == T_REF) arg = format("%s(%s)", ref_name(p->type->elem), where);
            else arg = format("%s(%s).v", ref_name(p->type), where);
        } else die(p->line, "an attribute this translator doesn't know: '%s'", p->attr);
        put(&call_, "%s%s", i ? ", " : "", arg);
    }

    /* What it gives back. */
    e->used = 1;
    e->out = ident(e->name);
    if (e->ret->kind == T_VOID) put(&main_, "    %s(%s);\n", e->out, text(&call_));
    else put(&main_, "    %s r = %s(%s);\n", glsl(e->ret), e->out, text(&call_));
    if (e->ret->kind == T_VEC || e->ret->kind == T_SCALAR) {
        if (stage == 0) put(&main_, "    gl_Position = r;\n");
        else { put(&decls, "layout(location = 0) out %s o_color;\n", glsl(e->ret)); put(&main_, "    o_color = r;\n"); }
    } else if (e->ret->kind == T_STRUCT) {
        Struct *s = e->ret->s;
        int loc = 0;
        for (int k = 0; k < s->nf; k++) {
            Field *f = &s->f[k];
            const char *m = ident(f->name);
            if (stage == 0) {
                if (f->attr && !strcmp(f->attr, "position")) { put(&main_, "    gl_Position = r.%s;\n", m); continue; }
                int flat = integral(f->type) || (f->attr && !strcmp(f->attr, "flat"));
                put(&decls, "layout(location = %d) %sout %s v_%s;\n", loc++, flat ? "flat " : "", glsl(f->type), f->name);
                put(&main_, "    v_%s = r.%s;\n", f->name, m);
            } else if (f->attr && !strcmp(f->attr, "color")) {
                int index = f->attr_index < 0 ? 0 : f->attr_index;
                put(&decls, "layout(location = %d, index = %d) out %s o_%s;\n", f->attr_n, index, glsl(f->type), f->name);
                put(&main_, "    o_%s = r.%s;\n", f->name, m);
            } else if (f->attr && !strcmp(f->attr, "sample_mask")) put(&main_, "    gl_SampleMask[0] = int(r.%s);\n", m);
            else die(f->line, "a fragment output this translator doesn't know");
        }
    } else if (e->ret->kind != T_VOID) die(e->line, "an entry that returns %s", glsl(e->ret));

    /* The functions it reaches, and those they reach. */
    int count = 0;
    for (Fn *f = fns; f; f = f->next) count++;
    Fn **in_order = alloc((size_t)count * sizeof *in_order);
    const char **code = alloc((size_t)count * sizeof *code);
    char *done = alloc((size_t)count);
    for (Fn *f = fns; f; f = f->next) in_order[f->order < count ? f->order : 0] = NULL;
    int k = 0;
    for (Fn *f = fns; f; f = f->next) in_order[k++] = f;
    for (int again = 1; again;) {
        again = 0;
        for (int i = 0; i < count; i++) {
            Fn *f = in_order[i];
            if (!f->used || done[i]) continue;
            done[i] = 1; again = 1;
            vars = f->before;
            ret_type = f->ret;
            Text out = { 0 };
            put(&out, "#line %d\n%s %s(", f->line, glsl(f->ret), f->out);
            for (int a = 0; a < f->np; a++) {
                Param *p = &f->p[a];
                const char *type = p->type->kind == T_PTR || p->type->kind == T_REF ? ref_name(p->type->elem) : glsl(p->type);
                if (f == e && p->type->kind != T_PTR && p->type->kind != T_REF && p->attr && !strcmp(p->attr, "buffer")) type = glsl(p->type);
                put(&out, "%s%s%s %s", a ? ", " : "", p->inout ? "inout " : "", type, ident(p->name));
                declare(p->name, ident(p->name), p->type);
            }
            put(&out, ") ");
            at = f->body;
            expect("{");
            block(&out);
            code[i] = text(&out);
        }
    }

    Text all = { 0 };
    Text structs_out = { 0 };
    emit_structs(&structs_out, 1);
    put(&all, "#version 460\n#extension GL_EXT_scalar_block_layout : require\n#extension GL_EXT_buffer_reference : require\n");
    put(&all, "#extension GL_EXT_buffer_reference2 : require\n#extension GL_EXT_shader_explicit_arithmetic_types_int64 : require\n");
    if (need_demote) put(&all, "#extension GL_EXT_demote_to_helper_invocation : require\n");
    put(&all, "layout(push_constant, scalar) uniform PC { uint64_t a[%d]; } pc;\n%s", MSL_ADDRS, PRELUDE);
    helpers(&all, stage);
    put(&all, "%s", text(&structs_out));
    for (Ref *r = refs; r; r = r->next) {
        int size = 16, align = 4;
        metal_size(r->t, &size, &align, 1);
        if (r->t->kind == T_VEC && r->t->n == 3 && !r->t->packed) die(1, "a pointer to float3 is laid out differently here");
        put(&all, "layout(buffer_reference, scalar, buffer_reference_align = %d) readonly buffer P_%s { %s v; };\n", align, glsl(r->t), glsl(r->t));
    }
    put(&all, "%s", text(&globals));
    /* Names first, for Metal's promises of functions written further down. */
    for (int i = 0; i < count; i++) {
        if (!done[i]) continue;
        const char *brace = strstr(code[i], ") {");
        const char *head = strchr(code[i], '\n') + 1;
        put(&all, "%.*s);\n", (int)(brace - head), head);
    }
    for (int i = 0; i < count; i++) if (done[i]) put(&all, "%s", code[i]);
    put(&all, "%svoid main() {\n%s}\n", text(&decls), text(&main_));
    return strdup(text(&all));
}

char *msl_to_glsl(const char *source, const char *vertex, const char *fragment, int stage, char *err, size_t errlen) {
    fail_to = err; fail_len = errlen; whole_source = source;
    structs = NULL; struct_end = &structs; fns = NULL; fn_end = &fns; vars = NULL; global_vars = NULL; refs = NULL; need_demote = 0;
    if (setjmp(failed)) { release(); return NULL; }
    Toks t = preprocess(source);
    T_ = t.t; at = 0;
    char *out = translate(vertex, fragment, stage);
    release();
    return out;
}
