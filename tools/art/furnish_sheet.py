"""Before and after pictures of the furniture, side by side: furnish_sheet.py BEFORE_BINARY AFTER_BINARY OUT_FOLDER
Takes each view of furnish_views.txt at 0.8 m and 2.5 m with both binaries, and makes OUT/sheet.png with ImageMagick's montage:
one row a thing, columns before 0.8, after 0.8, before 2.5, after 2.5. Judge it by eye (docs/art/ART.md)."""
import pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
before, after, out = (pathlib.Path(a).resolve() for a in sys.argv[1:4])
out.mkdir(parents=True, exist_ok=True)
views = [l.split() for l in (HERE / "furnish_views.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]
for tag, binary in (("before", before), ("after", after)):
    for place in ("windsor", "hospital", "mall"):
        lines = ["lasting 1", "clock 12"]
        for name, p, x, y, z, yaw, pitch, bx, bz in views:
            if p != place: continue
            for dist, k in (("0.8", 0.0), ("2.5", 1.7)):
                lines += [f"at {float(x) + k * float(bx)} {y} {float(z) + k * float(bz)}", f"look {yaw} {pitch}", "wait 0.4", f"shot {out}/{name}-{dist}-{tag}.png"]
        if len(lines) == 2: continue
        script = out / f"{place}-{tag}.script"
        script.write_text("\n".join(lines) + "\n")
        args = [str(binary), "--place", f"assets/world/{place}.txt"] + (["--grounds", "assets/world/windsor_graded.txt"] if place == "windsor" else []) + ["--script", str(script)]
        subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=300)
files = []
for name, *_ in views:
    for dist in ("0.8", "2.5"):
        for tag in ("before", "after"): files.append(str(out / f"{name}-{dist}-{tag}.png"))
files = [f for f in files if pathlib.Path(f).exists()]
if len(files) < 4 or subprocess.run(["which", "montage"], capture_output=True).returncode:
    sys.exit("pictures are in the folder; the sheet needs ImageMagick")
# Order the cells by row: name, then before and after at 0.8, then at 2.5.
subprocess.run(["montage", *files, "-tile", "4x", "-geometry", "480x300+3+3", "-background", "#222", str(out / "sheet.png")], check=True)
print(out / "sheet.png")
