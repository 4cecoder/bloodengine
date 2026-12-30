"""Exercise tools/new in an isolated workspace. Run with python3 tools/test_new.py."""
from pathlib import Path
import shutil
import subprocess
import tempfile


root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as directory:
    work = Path(directory)
    shutil.copy(root / "workspace.blood", work)
    shutil.copytree(root / "engine", work / "engine")
    shutil.copytree(root / "apps/starter", work / "apps/starter")
    (work / "tools").mkdir()
    shutil.copy(root / "tools/new", work / "tools/new")
    command = ["tools/new", "x"]
    assert subprocess.check_output(command, cwd=work).strip() == b"blood run --release x.main"
    for name in ("x", "starter", "if", "../escape", "bad-name", "1"):
        result = subprocess.run(["tools/new", name], cwd=work, stderr=subprocess.PIPE)
        assert result.returncode != 0 and len(result.stderr.splitlines()) == 1
    subprocess.run(["blood", "check", "--all-errors"], cwd=work, check=True)
