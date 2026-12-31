#!/usr/bin/env python3
"""Tests of lint.py and leaks.py."""
import unittest

import leaks
import lint
import models


def finding(rule, severity, path="a.blood", line=1):
    return {"rule": rule, "severity": severity, "span": {"file": path, "line": line}, "message": "m"}


class Lint(unittest.TestCase):
    def test_any_warning_fails_and_advice_is_counted(self):
        report = {"findings": [finding("unused_local", "warning"), finding("large_copy_struct", "advice"), finding("x", "error")]}
        failing, advice, unused = lint.warnings(report, lint.allowed(""))
        self.assertEqual(len(failing), 2)
        self.assertEqual(advice["large_copy_struct"], 1)
        self.assertFalse(unused)

    def test_pending_lets_by_only_as_many_as_it_says(self):
        pending = lint.allowed("# why\n1 silent_catch a.blood  # two are too many\n")
        report = {"findings": [finding("silent_catch", "warning"), finding("silent_catch", "warning")]}
        self.assertEqual(len(lint.warnings(report, pending)[0]), 1)
        self.assertEqual(len(lint.warnings({"findings": [finding("silent_catch", "warning", "b.blood")]}, pending)[0]), 1)
        self.assertEqual(sum(lint.warnings({"findings": []}, pending)[2].values()), 1)

    def test_dead_code_in_a_program_or_private_fails(self):
        said = """advice
dead (4 definitions, 9 lines):
  town.a  apps/town/a.blood:1 (1 lines)
  be.x.b  engine/x/b.blood:1 (1 lines)
  be.x.c  engine/x/c.blood:1 (1 lines)
  be.x.d  engine/x/d.blood:1 (1 lines) [1 dead use it]
  ([N dead use it] marks an item)
only tests use it (1 definitions, 2 lines):
  town.e  apps/town/e.blood:1 (2 lines)
total: 4 dead
"""
        source = {"engine/x/b.blood": "priv fn b() {}", "engine/x/c.blood": "pub fn c() {}", "engine/x/d.blood": "priv fn d() {}"}
        failing, total = lint.dead(said, lambda path, n: source.get(path, "fn a() {}"))
        self.assertEqual(total, 4)
        self.assertEqual([f.split(":")[0] for f in failing], ["apps/town/a.blood", "engine/x/b.blood"])

    def test_a_report_without_the_list_is_no_pass(self):
        with self.assertRaises(ValueError):
            lint.dead("error: it broke", lambda *_: "")


# The samples are put together here so that this file passes the check it tests.
class Leaks(unittest.TestCase):
    def test_what_is_found(self):
        for line in ["cd /home/" + "alice/src", "C:\\Users\\" + "Alice\\x", "write to alice@" + "mail.net",
                     "-----BEGIN OPENSSH " + "PRIVATE KEY-----", "gh" + "p_" + "a" * 36, "AK" + "IA" + "A" * 16,
                     "pass" + 'word = "hunter2hunter2"']:
            self.assertTrue(leaks.faults("a.md", line), line)

    def test_what_passes(self):
        for line in ["~/.blood/bin", "/home/u/.cache", "/Users/runner/work", "a@example.com", "img@2x.png",
                     "token = self.next()", 'password: "$secret"', "git@github.com:o/r.git"]:
            self.assertEqual(leaks.faults("a.md", line), [], line)
        self.assertEqual(leaks.faults("licenses/x.txt", "Copyright alice@" + "mail.net"), [])

    def test_only_added_lines_are_read_with_their_numbers(self):
        diff = "diff --git a/f b/f\n--- a/f\n+++ b/f\n@@ -3 +7,2 @@\n-old\n+new\n+++ not a header\ndiff --git a/g b/g\n+++ /dev/null\n@@ -1 +0,0 @@\n-x\n"
        self.assertEqual(list(leaks.added(diff)), [("f", 7, "new"), ("f", 8, "++ not a header")])


class Models(unittest.TestCase):
    OPEN = 'std.sys.Fs.read("assets/human/body.behuman")?'
    SKIP = 'if !std.sys.Fs.exists("assets/human/body.behuman")? { std.test.skip("needs assets/human: x") }'

    def found(self, *files):
        return models.faults({f"a{i}_tests.blood": text for i, text in enumerate(files)})

    def test_reading_without_looking_first_is_found(self):
        self.assertEqual(len(self.found('test "t" {\n    let m = %s\n}\n' % self.OPEN)), 1)
        self.assertEqual(len(self.found('@timeout(ms: 1)\ntest "t" {\n    %s\n    %s\n}\n' % (self.OPEN, self.SKIP))), 1)

    def test_looking_first_passes(self):
        self.assertEqual(self.found('test "t" {\n    %s\n    %s\n}\n' % (self.SKIP, self.OPEN)), [])
        self.assertEqual(self.found('test "t" {\n    let p = "assets/human/a.b"\n    if !std.sys.Fs.exists(p)? { return }\n'
                                    '    std.sys.Fs.read(p)?\n}\n'), [])
        self.assertEqual(self.found('test "t" { assert true }\n'), [])

    def test_helpers_and_constants_in_another_file_are_followed(self):
        helper = 'priv const REAL: str = "assets/human/body.behuman"\nfn body() -> u8 {\n    std.sys.Fs.read(REAL)?\n}\n'
        self.assertEqual(len(self.found(helper, 'test "t" {\n    body()?\n}\n')), 1)
        guarded = 'fn body() -> u8 {\n    %s\n    %s\n}\n' % (self.SKIP, self.OPEN)
        self.assertEqual(self.found(guarded, 'test "t" {\n    body()?\n    %s\n}\n' % self.OPEN), [])


if __name__ == "__main__":
    unittest.main()
