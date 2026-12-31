#!/usr/bin/env python3
"""Tests of lint.py and leaks.py."""
import unittest

import commands
import leaks
import lint
import models
import structure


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


class Structure(unittest.TestCase):
    def package(self, folder, name, deps=(), said="/// What it is.\n", test=True):
        listed = ", ".join(f'Dep {{ name: "{d}", caps: [] }}' for d in deps)
        files = {f"{folder}/package.blood": f'{said}Package {{\n    name: "{name}"\n    deps: [{listed}]\n}}\n'}
        if test:
            files[f"{folder}/a_tests.blood"] = 'test "t" { assert true }\n'
        return files

    def test_a_sound_tree_passes(self):
        files = {**self.package("engine/core", "be.core"), **self.package("engine/a", "be.a", ["be.core"]),
                 **self.package("apps/x", "x", ["be.a"])}
        self.assertEqual(structure.measure(files), ({}, []))

    def test_layers_and_loops(self):
        files = {**self.package("engine/core", "be.core", ["be.a"]), **self.package("engine/a", "be.a", ["x"]),
                 **self.package("apps/x", "x", ["be.a"])}
        faults = structure.measure(files)[1]
        self.assertIn("be.core depends on be.a", faults[1] + faults[0])
        self.assertTrue(any("be.a depends on x" in f for f in faults))
        self.assertTrue(any("loop: be.a -> x -> be.a" in f for f in faults))

    def test_sentence_and_tests_are_asked_for(self):
        files = self.package("engine/a", "be.a", said="/// One. Two.\n", test=False)
        self.assertEqual(structure.measure(files)[0], {("sentence", "engine/a"): 2, ("tests", "engine/a"): 0})
        said = "/// `be.a`: cars, e.g. taxis.\n///\n/// More. And more.\n"
        self.assertEqual(structure.measure(self.package("engine/a", "be.a", said=said))[0], {})

    def test_long_functions_and_files_but_not_tables_or_shader_text(self):
        body = "    let a = 1\n" * 99
        files = self.package("engine/a", "be.a")
        files["engine/a/f.blood"] = 'pub fn A.long(x: str) -> u64 needs { std.sys.Fs } fails { E } {\n%s    "}"\n}\nfn short() { 1 }\n' % body
        files["engine/a/t.blood"] = "const T: [u8] = [\n" + "    0\n" * 900 + "]\n"
        files["engine/a/s.blood"] = 'fn shader() -> str {\n    """\n' + "{ fn x\n" * 900 + '    """\n}\n'
        self.assertEqual(structure.measure(files)[0], {("function", "engine/a/f.blood A.long"): 102})
        files["engine/a/f.blood"] = "fn a() {\n}\n" * 401
        self.assertEqual(structure.measure(files)[0], {("file", "engine/a/f.blood"): 802})

    def test_the_list_only_shrinks(self):
        was = structure.read_list("# why\nfunction 120 a/f.blood f\nfile 900 a/f.blood\n")
        over = {("function", "a/f.blood f"): 121}
        said = structure.judge(over, was)
        self.assertTrue("may not grow" in said[0] and "Delete the line" in said[1])
        self.assertEqual(len(structure.judge({}, was)), 2)
        self.assertEqual(structure.judge(was, was), [])
        self.assertEqual(structure.grown(was, {("function", "b/g.blood f"): 110}), [])
        self.assertEqual(structure.grown(was, {("function", "a/f.blood Town.f"): 120}), [])
        self.assertEqual(len(structure.grown(was, {("function", "a/f.blood f"): 130, ("function", "a/f.blood g"): 101})), 2)


    def test_what_belongs_in_a_list_is_not_left_out_of_it(self):
        head = "fn Script.{0}(mut s: Script, ws: [str]) -> Result<str, str> {{ .Ok(\"\") }}\n"
        files = {
            "apps/town/script/move.blood": head.format("hop") + head.format("skip"),
            "apps/town/script/table.blood": 'fn more_commands() { [Command { name: "hop", does: .Here(Script.hop) }] }\nfn commands() { [] }\n',
            "engine/place/pieces.blood": "priv fn legs(mut out: Vec<Block>) {}\nfn stool(mut out: Vec<Block>) { legs(mut out) }\n// stool(b)\n",
        }
        said = structure.unlisted(files)
        self.assertEqual([f.split(" is ")[0] for f in said],
                         ["apps/town/script/move.blood: skip", "apps/town/script/table.blood: more_commands", "engine/place/pieces.blood: stool"])
        self.assertIn("`Command { .. }`", said[0])
        files["engine/place/furniture.blood"] = 'fn furniture_at() { match k { "stool" => stool(mut b) } }\n'
        files["apps/town/script/table.blood"] += "fn on() { s.skip(ws); all(more_commands()) }\n"
        self.assertEqual(structure.unlisted(files), [])


class Commands(unittest.TestCase):
    def test_the_page_s_table_is_made_from_the_list(self):
        source = 'fn a() { [\n    Command { name: "go", args: "X | Y Z", does: .Here(Script.go), help: "Goes, \\"far\\"." }\n] }\n'
        made = commands.table(source)
        self.assertEqual(made.split("\n")[2], '| `go X`, `go Y Z` | Goes, "far". |')
        page = "before\n" + commands.HEADING + "| `old` | Gone. |\n\nafter\n"
        self.assertEqual(commands.with_table(page, made), "before\n" + made + "\nafter\n")

    def test_a_command_it_cannot_read_is_not_left_out(self):
        with self.assertRaises(ValueError):
            commands.table('    Command { name: "go", args: "",\n does: .Here(Script.go), help: "x" }\n')


if __name__ == "__main__":
    unittest.main()
