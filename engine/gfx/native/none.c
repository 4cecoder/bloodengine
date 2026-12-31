/* Stands in for shim.m where there is no Metal: every call fails, so tests that need a graphics card are passed over. */
#include <stddef.h>
#include <string.h>

int bg_error(char *out, size_t n) {
    static const char why[] = "there is no graphics backend for this system yet";
    if (n == 0) return 0;
    size_t k = sizeof why - 1 < n - 1 ? sizeof why - 1 : n - 1;
    memcpy(out, why, k);
    out[k] = 0;
    return (int)k;
}

int bg_init(void) { return 0; }
int bg_window(int w, int h, const unsigned char *title, int flags) { (void)w; (void)h; (void)title; (void)flags; return 0; }
void bg_poll(float *st, unsigned char *keys) { (void)st; (void)keys; }
void bg_close(void) { }
int bg_window_probe(int what, const int *in, int n, int *out, int m) { (void)what; (void)in; (void)n; (void)out; (void)m; return 0; }
void bg_hold_mouse(int on) { (void)on; }
void bg_sharpness(float most) { (void)most; }
int bg_buffer(int size, int dynamic) { (void)size; (void)dynamic; return 0; }
int bg_indices16(const unsigned *data, int n) { (void)data; (void)n; return 0; }
int bg_buffer_write(int ix, int offset, const void *data, int n) { (void)ix; (void)offset; (void)data; (void)n; return 0; }
int bg_texture(int w, int h, int fmt, int usage, int samples) { (void)w; (void)h; (void)fmt; (void)usage; (void)samples; return 0; }
int bg_texture_write(int ix, const void *data, int n) { (void)ix; (void)data; (void)n; return 0; }
int bg_texture_read(int ix, void *out, int n) { (void)ix; (void)out; (void)n; return 0; }
int bg_mipmaps(int ix) { (void)ix; return 0; }
void bg_free(int kind, int ix) { (void)kind; (void)ix; }
int bg_pipeline(const unsigned char *src, const unsigned char *vs, const unsigned char *fs, const int *d, int nd) { (void)src; (void)vs; (void)fs; (void)d; (void)nd; return 0; }
int bg_pass_begin(int color, int resolve, int depth, const float *clear, int flags) { (void)color; (void)resolve; (void)depth; (void)clear; (void)flags; return 0; }
void bg_set_pipeline(int ix) { (void)ix; }
void bg_set_vertices(int idx, int ix, int offset) { (void)idx; (void)ix; (void)offset; }
void bg_set_vertices_before(int idx, int ix, int offset) { (void)idx; (void)ix; (void)offset; }
void bg_set_uniforms(int stage, int idx, const void *data, int n) { (void)stage; (void)idx; (void)data; (void)n; }
void bg_set_texture(int idx, int ix) { (void)idx; (void)ix; }
void bg_set_bias(float constant, float slope) { (void)constant; (void)slope; }
void bg_set_viewport(int x, int y, int w, int h) { (void)x; (void)y; (void)w; (void)h; }
void bg_instances(int index, int count, int copies) { (void)index; (void)count; (void)copies; }
void bg_draw(int index, int first, int count) { (void)index; (void)first; (void)count; }
void bg_pass_end(void) { }
void bg_present(void) { }
void bg_finish(void) { }
int bg_png(const unsigned char *path, const void *rgba, int w, int h) { (void)path; (void)rgba; (void)w; (void)h; return 0; }
int bg_can_steady(void) { return 0; }
int bg_steady(int color, int depth, int motion, int out, float jx, float jy, int reset) { (void)color; (void)depth; (void)motion; (void)out; (void)jx; (void)jy; (void)reset; return 0; }
void bg_stats(double *out) { for (int i = 0; i < 8; i++) out[i] = 0.0; }
void bg_timing(int on) { (void)on; }
void bg_label(const unsigned char *name) { (void)name; }
int bg_report(char *out, int n) { (void)n; out[0] = 0; return 0; }
int bg_heat(void) { return 0; }
double bg_deaf(void) { return 0; }
int bg_fetch(int ix) { (void)ix; return 0; }
int bg_fetched(int ticket, void *out, int n) { (void)ticket; (void)out; (void)n; return 0; }
