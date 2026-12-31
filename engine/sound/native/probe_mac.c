/* The speaker tests (speaker_tests.blood) look into the Linux mixer; on a Mac there is nothing of it to look into. */
int bs_probe(int what, const int *in, int n, int *out, int m) { (void)what; (void)in; (void)n; (void)out; (void)m; return 0; }
