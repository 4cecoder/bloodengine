#!/usr/bin/env python3
"""Tests of check_ffi.py: a small package is written out, right and then wrong in one way at a time."""
import pathlib
import tempfile
import unittest

import check_ffi

MANIFEST = """Package {
    name: "p"
    ffi: Ffi {
        symbols: ["p_*"]
        macos: Link { c_sources: ["native/shim.m"] }
        linux: Link { c_sources: ["native/vk.c"] }
    }
}
"""
BLOOD = """namespace p
extern service Native {
    fn error(@ptr mut out: [u8], n: u64) -> i32 = "p_error"
    fn write(ix: i32, @ptr data: [f32], n: i32) -> i32 = "p_write"
    // @ptr title: NUL-ended.
    fn window(@ptr title: [u8]) = "p_window"
    fn hand(data: [u32], on: bool, mut got: f64) = "p_hand"
}
"""
C = """#include "help.h"
/* int p_error(char *out) { in a comment is nothing } */
int p_error(char *out, size_t n) { return 0; }
void p_window(const unsigned char *title) {}
void p_hand(const uint32_t *data, size_t n, bool on, double *got) {}
"""
NONE = """#include <stddef.h>
int p_error(char *out, size_t n) { return 0; }
int p_write(int ix, const void *data,
            int n) { return 0; }
void p_window(const unsigned char *title) {}
void p_hand(const uint32_t *data, size_t n, bool on, double *got) {}
"""
HELP = "int p_write(int ix, const float *data, int n) { return 0; }\n"
VK = '#if !__has_include(<v.h>)\n#include "none.c"\n#else\n' + C + "#endif\n"


class Check(unittest.TestCase):
    def run_on(self, blood=BLOOD, shim=C, vk=VK, none=NONE, help_=HELP):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "p" / "native").mkdir(parents=True)
            for name, text in [("p/package.blood", MANIFEST), ("p/a.blood", blood), ("p/native/shim.m", shim),
                               ("p/native/vk.c", vk), ("p/native/none.c", none), ("p/native/help.h", help_)]:
                (root / name).write_text(text)
            return check_ffi.check(root)

    def complains(self, about, **files):
        problems, _ = self.run_on(**files)
        self.assertTrue(any(about in p for p in problems), f"nothing said about {about!r}: {problems}")

    def test_what_agrees_passes(self):
        self.assertEqual(self.run_on(), ([], 4))

    def test_a_length_c_wants_and_blood_does_not_pass(self):
        # The fault this check was written for.
        self.complains("takes 2 arguments where Blood passes 1", blood=BLOOD.replace("mut out: [u8], n: u64", "mut out: [u8]"))

    def test_every_backend_is_looked_at(self):
        self.complains("linux with none.c has no definition", none=NONE.replace("void p_window", "void p_other"))
        self.complains("macos has no definition", shim=C.replace("void p_window", "void p_other"))
        self.complains("linux has no definition", help_="")

    def test_types(self):
        self.complains("where data needs f32/void*", help_=HELP.replace("float", "double"))
        self.complains("argument 1 is u32 where ix needs i32", help_=HELP.replace("int ix", "unsigned ix"))
        self.complains("returns void where Blood expects i32", shim=C.replace("int p_error", "void p_error"))
        self.complains("where got needs f64*", shim=C.replace("double *got", "double got"))
        self.complains("where the length of data needs u64", shim=C.replace("size_t n, bool", "int n, bool"))

    def test_const(self):
        self.complains("is read only in Blood but not const in C", help_=HELP.replace("const float", "float"))
        self.complains("is written through in Blood but const in C", shim=C.replace("char *out, size_t", "const char *out, size_t"))

    def test_a_slice_without_its_length_needs_a_reason(self):
        self.complains("@ptr title goes without its length", blood=BLOOD.replace("    // @ptr title: NUL-ended.\n", ""))
        self.complains("which is no bare slice", blood=BLOOD.replace("@ptr title: NUL", "@ptr name: NUL"))
        self.complains("is stale", blood=BLOOD.replace("    fn write(", "    // @ptr data: fixed.\n    fn write("))

    def test_what_cannot_be_checked_fails(self):
        self.complains("a type this check doesn't know", blood=BLOOD.replace("on: bool", "on: Thing"))
        self.complains("no `= \"symbol\"`", blood=BLOOD.replace(' = "p_window"', ""))
        self.complains("is static", help_="static " + HELP)


if __name__ == "__main__":
    unittest.main()
