"""The fixed views as one sheet: views.py BINARY OUT_FOLDER. Judge a change by the sheet before it beside the sheet after it (docs/art/ART.md)."""
import pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
binary, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
script = out / "views.txt"
script.write_text((HERE / "views.txt").read_text().replace("OUT/", f"{out}/"))
done = subprocess.run([str(binary), "--place", "assets/world/windsor.txt", "--grounds", "assets/world/windsor_graded.txt", "--script", str(script)],
                      cwd=HERE.parent.parent, capture_output=True, text=True, timeout=300)
if done.returncode:
    sys.exit((done.stdout + done.stderr)[-600:])
try:
    from PIL import Image
except ImportError:
    sys.exit("pictures are in the folder; the sheet needs Pillow")
all_ = sorted(out.glob("[0-9]-*.png"))
sheet = Image.new("RGB", (3 * 800, (len(all_) + 2) // 3 * 450))
for i, p in enumerate(all_):
    sheet.paste(Image.open(p).convert("RGB").resize((800, 450)), (i % 3 * 800, i // 3 * 450))
sheet.save(out / "sheet.jpg")
