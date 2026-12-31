"""The performance gate: is this build within its budgets, and no slower than the last one accepted?

  tools/build OUT                             first: the game as players get it (tools/lto.py), where the limits were taken from it
  gate.py BINARY [--against ACCEPTED_BINARY]   exits 1 and says why if not
                                              (without --against, a slow card brings in the last build that passed)
  gate.py BINARY --accept "why"                writes what it measured as the new limits
  gate.py --test                               its own rules, on made-up numbers

Counts (draws, triangles, memory, bytes sent) are the same on every run, so they are held to `slack` over the last accepted ones.
`work` is millions of instructions a frame: unlike time, it does not change with how fast or hot the processor runs. Times (the processor's
and the card's) are only judged against the accepted build, run in turns with this one.
Even so the count moves with the state of the machine: one binary took 43 and, some hours later and short of memory, 52. So the last build
that passed is kept, with what it took; when `work` is over, both builds are run again in turns, so that they meet the same machine, and the
limits move by as much as the kept one's own numbers did. (Run one after the other, two builds of the very same files failed, once each.)
A kept build that today's files are too new for is not compared with: this build is judged by the limits alone, and takes its place if it passes.
`goals` are where the numbers have to get to (60 pictures a second); missing one is said, and is not a failure until it is met once.
"""
import json, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))
import lto
# Another card and processor: Linux has limits of its own and keeps its own accepted build.
MAC = sys.platform == "darwin"
FILE = HERE / ("budgets.json" if MAC else "budgets_linux.json")
KEPT = pathlib.Path.home() / ".cache" / ("bloodengine" if MAC else "bloodengine-linux")
COUNTS = ["draws", "triangles", "held_mb", "sent_kb"]
WORK = ["work", "work_slow", "work_worst"]
TIMES = ["cpu_ms", "card_ms"]
# The parts of a frame's work, for saying which grew: told, never judged.
STAGES = [s + "_work" for s in ("simulation", "follow", "rooms", "crowd", "encoding")]
SLACK = {"counts": 1.03, "sent_kb": 1.08, "work": 1.05, "work_slow": 1.1, "work_worst": 1.6, "times": 1.15}
# How far over the accepted card time a build may be before the kept one is run beside it.
CARD_LOOK = 1.05
GOALS = {"card_ms": 12.0, "cpu_ms": 8.0, "cpu_worst_ms": 16.7}


def read(text):
    """What each scene measured, from what the game said."""
    out = {}
    for line in re.findall(r"MEASURE (.*)", text):
        name, *pairs = line.split()
        # The driver goes on making shaders ready on threads of its own for a while after the start: not a cost of the scene.
        if name == "warm":
            continue
        out[name] = {k: float(v) if re.fullmatch(r"-?[\d.]+", v) else v for k, v in (p.split("=", 1) for p in pairs)}
    return out


# Made by tools/human and tools/anim, not kept in git. The town runs without them, only emptier: for a while this gate measured streets with no crowd.
NEEDED = ["assets/human/body.behuman", "assets/human/body_lod.belod", "assets/human/body_throng.belod", "assets/human/faces.benet", "assets/anim/ual.beanim"]


class DidNotFinish(SystemExit):
    """A build that didn't get through the scenes. Uncaught, it ends the gate as any failure does."""


def run(binary):
    missing = [f for f in NEEDED if not (ROOT / f).exists()]
    if missing:
        sys.exit("PERFORMANCE GATE FAILED: the town isn't whole without " + ", ".join(missing))
    args = [str(pathlib.Path(binary).resolve()), "--place", "assets/world/windsor.txt", "--grounds", "assets/world/windsor_graded.txt",
            "--script", str(HERE / "scenes.txt")]
    try:
        done = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise DidNotFinish(f"the game did not finish its scenes: {e}") from e
    seen = read(done.stdout + done.stderr)
    if done.returncode or not seen:
        raise DidNotFinish("the game did not finish its scenes:\n" + (done.stdout + done.stderr)[-1500:])
    return seen


def best(runs):
    """Of several runs of one build: the least of each time, as others only ever add, and the last of the counts."""
    out = {}
    for name in runs[0]:
        out[name] = dict(runs[-1][name])
        for k, v in runs[0][name].items():
            if k.endswith("_ms") or k in WORK or k in STAGES:
                out[name][k] = min(r[name][k] for r in runs)
    return out


def grown(got, kept):
    """Which stages take more work than in the kept build, the most first: "; encoding +0.55". Nothing if either doesn't say."""
    more = sorted(((got[k] - kept[k], k) for k in STAGES if k in got and k in kept), reverse=True)
    said = ", ".join(f"{k.removesuffix('_work')} +{by:.2f}" for by, k in more if by >= 0.05)
    return "; " + said if said else ""


def judge(now, limits, before=None):
    """What is over: a list of sentences. `before` is the accepted build measured beside this one."""
    bad = []
    for name, limit in limits["scenes"].items():
        if name not in now:
            bad.append(f"{name}: not measured")
            continue
        got = now[name]
        for k in COUNTS:
            # What is sent wobbles by some per cent with what happens to be loading: the same build sent 232 and 242 at the beach.
            if got[k] > limit[k] * limits["slack"].get(k, limits["slack"]["counts"]) + 1:
                bad.append(f"{name}: {k} {got[k]:.0f}, limit {limit[k]:.0f}")
        # A system that won't let instructions be counted gives noughts: said by `unmeasured`, not judged.
        for k in WORK if got["work"] and limit["work"] else []:
            if got[k] > limit[k] * limits["slack"][k] + 0.5:
                where = f" (in {got['worst_stage']}, frame {got['worst_frame']:.0f}; the crowd's longest job was {got.get('crowd_job', '?')})" if k == "work_worst" else ""
                stages = grown(got, (before or {}).get(name, {})) if k == "work" else ""
                bad.append(f"{name}: {k} {got[k]:.1f}, limit {limit[k]:.1f}{where}{stages}")
        for k in TIMES if before and name in before else []:
            if got[k] > before[name][k] * limits["slack"]["times"] + 0.5:
                bad.append(f"{name}: {k} {got[k]:.1f}, and {before[name][k]:.1f} for the accepted build beside it")
    return bad


def unmeasured(now):
    """The scenes whose work could not be counted."""
    return [name for name, got in now.items() if not got["work"]]


def drift(then, again):
    """How much more work the same build takes now than when it was kept: by scene and count, never under 1 nor over 1.4."""
    return {n: {k: min(max(again[n][k] / then[n][k], 1.0), 1.4) if then[n][k] else 1.0 for k in WORK} for n in again if n in then}


def card_over(now, limits, then):
    """The scenes whose card time is over what was accepted (the file's, or the kept build's if that was quicker). Alone a time says
    little, as the card may be warm: this only says that the kept build has to be measured beside."""
    bad = []
    for name, limit in limits["scenes"].items():
        if name not in now or "card_ms" not in limit:
            continue
        accepted = min(limit["card_ms"], then.get(name, {}).get("card_ms", limit["card_ms"]))
        if now[name]["card_ms"] > accepted * CARD_LOOK + 0.3:
            bad.append(name)
    return bad


def in_turns(now, then, mine, kept, rounds=2):
    """Both builds again in turns, `rounds` times each: this one with its work as it is now and the quickest of all its times, how much
    more work the kept one takes than it did, and what the kept one measured beside. A card alone gets one round, as every run takes
    most of a minute."""
    ours, theirs = [], []
    for go, into in [(kept, theirs), (mine, ours), (mine, ours), (kept, theirs)][:2 * rounds]:
        into.append(go())
    fresh, beside = best(ours), best(theirs)
    return {n: {**got, **{k: fresh[n][k] for k in WORK + STAGES if k in fresh[n]}, **{k: min(got[k], fresh[n][k]) for k in TIMES}} for n, got in now.items()}, drift(then, beside), beside


def compared(now, then, mine, kept, rounds):
    """`in_turns`, unless the kept build can't run: then that is said, `now` stays as it was and there is nothing beside it. Only scenes the
    kept build was accepted with are compared: an older one doesn't know what a newer scene asks of it."""
    def old():
        try:
            return kept()
        except DidNotFinish as e:
            raise LookupError(str(e)) from e
    try:
        now, slower, beside = in_turns(now, then, mine, old, rounds)
    except LookupError as e:
        print("the last build that passed can't run with today's files, so nothing is compared with it:\n  " + str(e).strip().replace("\n", "\n  ")[-600:])
        return now, {}, None
    return now, slower, {n: v for n, v in beside.items() if n in then}


def moved(limits, by):
    scenes = {n: {k: v * by.get(n, {}).get(k, 1.0) for k, v in one.items() if not isinstance(v, str)} for n, one in limits["scenes"].items()}
    return {**limits, "scenes": scenes}


def keep(binary, now):
    KEPT.mkdir(parents=True, exist_ok=True)
    shutil.copy2(binary, KEPT / "accepted")
    lto.note_path(KEPT / "accepted").unlink(missing_ok=True)
    if lto.note_path(binary).exists():
        shutil.copy2(lto.note_path(binary), lto.note_path(KEPT / "accepted"))
    (KEPT / "accepted.json").write_text(json.dumps(now))


def kind(binary):
    """What sort of build this is, as a limits file's "built" says it: "lto" for the game as players get it, "plain" for any other."""
    return "lto" if lto.why_not(binary) is None else "plain"


def refused(binaries, built):
    """Why these can't be judged against limits taken from a `built` build, or None. A plain build takes some per cent more work than
    what is shipped, by an amount that moves with any function: neither says anything about the other."""
    if built == "lto" and (why := [w for b in binaries if (w := lto.why_not(b))]):
        return "PERFORMANCE GATE FAILED\n  " + "\n  ".join(why)
    if len({kind(b) for b in binaries}) > 1:
        return "PERFORMANCE GATE FAILED\n  only builds of one kind are compared: " + ", ".join(f"{b} is {kind(b)}" for b in binaries)
    return None


def kept_numbers(binary):
    """What the last build that passed took, if it is still there and is a build of the same kind as this one."""
    build, numbers = KEPT / "accepted", KEPT / "accepted.json"
    if not build.exists() or not numbers.exists():
        return {}
    if kind(build) != kind(binary):
        print(f"the last build that passed is {kind(build)} and this one {kind(binary)}, so they aren't compared")
        return {}
    return json.loads(numbers.read_text())


def accepted(old, now, why, built):
    """The limits file with `now` accepted, saying what kind of build it was taken from."""
    new = {**old, "slack": SLACK, "scenes": {n: {k: got[k] for k in COUNTS + WORK + TIMES} for n, got in now.items()},
           "why": (old.get("why", []) + [why])[-20:]}
    new.pop("built", None)
    if built == "lto":
        new = {"built": built, **new}
    return new


def table(now):
    keys = WORK + ["card_ms", "cpu_ms", "cpu_slow_ms", "cpu_worst_ms", "first_ms", "crowd_job", "crowd_job_ms", "worst_stage", "worst_frame"] + COUNTS + [k + "_ms" for k in ("simulation", "follow", "rooms", "crowd", "encoding")] + STAGES
    rows = [["", *now]] + [[k, *(str(now[n].get(k, "")) for n in now)] for k in keys]
    wide = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    return "\n".join("  ".join(c.ljust(w) for c, w in zip(r, wide)) for r in rows)


def test():
    one = {"draws": 100, "triangles": 1000, "held_mb": 50, "sent_kb": 10, "work": 50, "work_slow": 60, "work_worst": 90, "cpu_ms": 5, "card_ms": 10,
           "worst_stage": "crowd", "worst_frame": 3}
    limits = {"slack": SLACK, "scenes": {"street": one}}
    assert judge({"street": dict(one)}, limits, {"street": one}) == []
    for k, v in [("draws", 110), ("triangles", 1100), ("held_mb", 60), ("sent_kb", 20), ("work", 56), ("work_slow", 70), ("work_worst", 480), ("cpu_ms", 7), ("card_ms", 13)]:
        found = judge({"street": {**one, k: v}}, limits, {"street": one})
        assert len(found) == 1 and f"street: {k} " in found[0], (k, found)
    assert judge({"street": {**one, "cpu_ms": 9, "card_ms": 20}}, limits) == [], "times alone are not judged"
    assert judge({}, limits) == ["street: not measured"]
    assert read("3: MEASURE beach frames=60 size=1x2 cpu_ms=4.5 worst_stage=crowd\nother") == {"beach": {"frames": 60.0, "size": "1x2", "cpu_ms": 4.5, "worst_stage": "crowd"}}
    assert best([{"a": {"cpu_ms": 3, "draws": 5}}, {"a": {"cpu_ms": 2, "draws": 6}}]) == {"a": {"cpu_ms": 2, "draws": 6}}
    # The same build takes a fifth more than it did: a build as good as it passes, and one a tenth worse does not.
    by = drift({"street": one}, {"street": {**one, "work": 60}})
    assert by["street"] == {"work": 1.2, "work_slow": 1.0, "work_worst": 1.0}
    assert judge({"street": {**one, "work": 61}}, moved(limits, by)) == [] and len(judge({"street": {**one, "work": 67}}, moved(limits, by))) == 1
    assert drift({"street": one}, {"street": {**one, "work": 40}})["street"]["work"] == 1.0
    none = {**one, "work": 0, "work_slow": 0, "work_worst": 0}
    assert unmeasured({"street": none, "beach": one}) == ["street"] and judge({"street": none}, limits) == []
    assert judge({"street": {**one, "work": 61}}, {"slack": SLACK, "scenes": {"street": none}}) == []
    assert drift({"street": none}, {"street": one})["street"]["work"] == 1.0
    # Work that is over says which stage it went to, beside the kept build, the most first.
    was = {**one, "encoding_work": 8.0, "crowd_work": 17.5, "rooms_work": 1.0}
    is_ = {**one, "work": 56, "encoding_work": 8.55, "crowd_work": 17.9, "rooms_work": 1.0}
    assert judge({"street": is_}, limits, {"street": was}) == ["street: work 56.0, limit 50.0; encoding +0.55, crowd +0.40"]
    assert judge({"street": is_}, limits, {"street": one}) == ["street: work 56.0, limit 50.0"], "a kept build from before stages were said"
    assert best([{"a": {"rooms_work": 2.0}}, {"a": {"rooms_work": 3.0}}]) == {"a": {"rooms_work": 2.0}}
    print("ok: the gate's own rules")
    # The machine slows by a sixth after the first look. The same build still passes, measured in turns; one that is a tenth worse still fails.
    def on(slow, own):
        turn = iter(slow)
        return lambda: {"street": {**one, **{k: one[k] * next_ * own for next_ in [next(turn)] for k in WORK}}}
    first = {"street": {**one, "work": 57}}
    for own, wrong in [(1.0, 0), (1.10, 1)]:
        again, by, _ = in_turns(first, {"street": one}, on([1.16, 1.18], own), on([1.17, 1.19], 1.0))
        assert len([b for b in judge(again, moved(limits, by)) if ": work " in b]) == wrong, (own, again, by)

    # A card a quarter slower than accepted is looked into: the kept build beside it says whether it is the build or the machine.
    def card(ms):
        return lambda: {"street": {**one, "card_ms": ms}}
    assert card_over(card(12.5)(), limits, {}) == ["street"] and card_over(card(10.6)(), limits, {}) == []
    assert card_over(card(11)(), limits, {"street": {**one, "card_ms": 9}}) == ["street"], "the kept build was quicker than the file says"
    for theirs, wrong in [(10.0, 1), (12.4, 0)]:
        again, by, beside = in_turns(card(12.5)(), {"street": one}, card(12.5), card(theirs), 1)
        assert len([b for b in judge(again, moved(limits, by), beside) if ": card_ms " in b]) == wrong, (theirs, again, beside)
    # Slow only at the first look: in turns it is as quick as ever, and passes.
    again, by, beside = in_turns(card(12.5)(), {"street": one}, card(10.0), card(10.0), 1)
    assert judge(again, moved(limits, by), beside) == [], (again, beside)
    print("ok: a slower card is judged beside the kept build")
    # A kept build that today's files are too new for gives no comparison, and no end to the gate; this build not finishing still ends it.
    def broken():
        raise DidNotFinish("no surface called Silvered")
    new = {"street": {**one, "work": 57}}
    assert compared(new, {"street": one}, card(10), broken, 2) == (new, {}, None)
    try:
        compared(new, {"street": one}, broken, card(10), 1)
    except DidNotFinish:
        pass
    else:
        raise AssertionError("a build that doesn't finish passed")
    both = lambda: {**card(10)(), "drive": dict(one)}
    assert list(compared(new, {"street": one}, both, both, 1)[2]) == ["street"], "a scene the kept build never had is not compared"
    print("ok: a kept build that can't run is passed over")
    with tempfile.TemporaryDirectory() as folder:
        game, plain = pathlib.Path(folder) / "town", pathlib.Path(folder) / "plain"
        game.write_bytes(b"a game")
        plain.write_bytes(b"a plain game")
        lto.note(game, "a compiler", 3)
        # Limits from plain builds (a file that doesn't say) judge either kind; limits from the optimised game judge only that.
        assert refused([plain], None) is None and refused([game], None) is None
        assert refused([game], "lto") is None
        assert "no note" in refused([plain], "lto") and "tools/build" in refused([plain], "lto")
        assert "one kind" in refused([game, plain], None) and refused([game, plain], "lto")
        assert accepted({"why": []}, {}, "w", kind(game))["built"] == "lto"
        assert "built" not in accepted({"built": "lto", "why": []}, {}, "w", kind(plain))
        game.write_bytes(b"another game")
        assert "not the file" in refused([game], "lto")
        lto.note(game, "a compiler", 0)
        assert "without link-time optimisation" in lto.why_not(game, mac=False) and lto.why_not(game, mac=True)
        lto.note(game, "Apple's", 0, ignored="Apple's ld kept nothing")
        assert lto.why_not(game, mac=True) is None and lto.why_not(game, mac=False)
    print("ok: limits from the optimised game judge only that, and only builds of one kind are compared")


def main(args):
    if "--test" in args:
        return test()
    old = json.loads(FILE.read_text()) if FILE.exists() else {}
    # --accept takes what it is given and writes down its kind.
    built = None if "--accept" in args else old.get("built")
    if why := refused([args[0]] + ([args[args.index("--against") + 1]] if "--against" in args else []), built):
        sys.exit(why)
    if "--accept" not in args and built != "lto":
        print("these limits were taken from plain builds; make it with tools/build and --accept to move on")
    if "--accept" in args:
        why = args[args.index("--accept") + 1]
        now = best([run(args[0]), run(args[0])])
        FILE.write_text(json.dumps(accepted(old, now, why, kind(args[0])), indent=2) + "\n")
        print(table(now))
        return print("accepted:", why)
    limits = json.loads(FILE.read_text())
    before = None
    if "--against" in args:
        other = args[args.index("--against") + 1]
        mine, theirs = [], []
        for binary, into in [(other, theirs), (args[0], mine), (args[0], mine), (other, theirs)]:
            into.append(run(binary))
        now, before = best(mine), best(theirs)
    else:
        now = best([run(args[0]), run(args[0])])
    print(table(now))
    if unmeasured(now):
        print("work was not measured (instructions can't be counted here): " + ", ".join(unmeasured(now)))
    for name, got in now.items():
        for k, goal in GOALS.items():
            if got[k] > goal:
                print(f"goal not met yet: {name} {k} {got[k]:.1f}, goal {goal}")
    bad = judge(now, limits, before)
    slower = {}
    then = kept_numbers(args[0])
    warm = card_over(now, limits, then) if not before else []
    if warm:
        print("card over what was accepted, so the last build that passed is run beside: " + ", ".join(warm))
    worked = any(f": {k} " in b for b in bad for k in WORK)
    if then and (warm or worked):
        now, slower, beside = compared(now, then, lambda: run(args[0]), lambda: run(KEPT / "accepted"), 2 if worked else 1)
        before = before or beside
        if beside:
            print("work, both builds in turns:", ", ".join(f"{n} {got['work']:.1f}" for n, got in now.items()))
            print("the machine, by the last build that passed:", ", ".join(f"{n} x{v['work']:.2f}" for n, v in slower.items()))
            print("card, both builds in turns:", ", ".join(f"{n} {got['card_ms']:.1f} and {before[n]['card_ms']:.1f}" for n, got in now.items() if n in before))
        bad = judge(now, moved(limits, slower), before)
    if bad:
        sys.exit("PERFORMANCE GATE FAILED\n  " + "\n  ".join(bad))
    if not slower and not before:
        keep(args[0], now)
    print("performance gate passed")


if __name__ == "__main__":
    main(sys.argv[1:])
