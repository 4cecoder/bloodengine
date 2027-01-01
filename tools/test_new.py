"""Exercise tools/new in an isolated workspace. Run with python3 tools/test_new.py."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as directory:
    work = Path(directory)
    shutil.copy(root / "workspace.blood", work)
    shutil.copytree(root / "engine", work / "engine")
    shutil.copytree(root / "game", work / "game")
    shutil.copytree(root / "apps/starter", work / "apps/starter")
    (work / "tools").mkdir()
    shutil.copy(root / "tools/new", work / "tools/new")
    shutil.copytree(root / "tools/ci", work / "tools/ci", ignore=shutil.ignore_patterns("__pycache__"))
    command = ["tools/new", "x"]
    assert subprocess.check_output(command, cwd=work).strip() == b"blood run --release x.main"
    for name in ("x", "starter", "if", "../escape", "bad-name", "1"):
        result = subprocess.run(["tools/new", name], cwd=work, stderr=subprocess.PIPE)
        assert result.returncode != 0 and len(result.stderr.splitlines()) == 1
    subprocess.run(["blood", "check", "--all-errors"], cwd=work, check=True)
    command = ["tools/new", "package", "kiosk", "Kiosks and what they sell"]
    assert subprocess.check_output(command, cwd=work).splitlines()[-1] == b"blood test engine/kiosk"
    command = ["tools/new", "package", "rio.kiosk", "The kiosks of this city"]
    assert subprocess.check_output(command, cwd=work).splitlines()[-1] == b"blood test game/kiosk"
    refused = [("kiosk", "Taken."), ("rio.kiosk", "Taken."), ("rio.streets", "Taken."), ("sp.kiosk", "Whose."), ("rio.", "None."), ("core", "Taken."), ("if", "A word."), ("two", "One. Two."), ("none", ""), ("../x", "Out.")]
    for name, sentence in refused:
        result = subprocess.run(["tools/new", "package", name, sentence], cwd=work, stderr=subprocess.PIPE)
        assert result.returncode != 0 and len(result.stderr.splitlines()) == 1, name
    assert not (work / "engine/two").exists() and not (work / "engine/none").exists()
    subprocess.run(["blood", "check", "--all-errors"], cwd=work, check=True)
    for folder in ("engine/kiosk", "game/kiosk"):
        subprocess.run(["blood", "test", folder], cwd=work, check=True)
    # The checks of how code is put together have nothing to say of it.
    sys.path.insert(0, str(work / "tools/ci"))
    import structure
    made = {str(p.relative_to(work)): p.read_text(encoding="utf-8") for f in ("engine/kiosk", "game/kiosk") for p in (work / f).iterdir()}
    made["engine/core/package.blood"] = (work / "engine/core/package.blood").read_text(encoding="utf-8")
    over, faults = structure.measure(made)
    assert not faults and not any("kiosk" in key for _, key in over), (over, faults)
