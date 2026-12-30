// Blood 0.0.28 passes the test profile to the C compiler too.
int props_test_optimized(void) {
#ifdef __OPTIMIZE__
    return 1;
#else
    return 0;
#endif
}
