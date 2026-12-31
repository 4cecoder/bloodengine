/* Stands in for shim.c where there is no Core Audio: silence. */
int bs_open(void) { return 0; }
int bs_load(const float *data, int n) { (void)data; (void)n; return 0; }
void bs_play(int id, float gain, float pan, float rate) { (void)id; (void)gain; (void)pan; (void)rate; }
void bs_room(float wet, float size) { (void)wet; (void)size; }
int bs_probe(int what, const int *in, int n, int *out, int m) { (void)what; (void)in; (void)n; (void)out; (void)m; return 0; }
