"""Builds dist/Priest.jar. Needs a JDK (25 or newer) and Paper's libraries, which a Paper test run downloads.

Run from the project folder: python3 tests/run_tests.py --server paper -k pack_loads   (once)
then: python3 priest-plugin/build.py
"""
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
libraries = next((p for p in sorted((ROOT / "tests/.cache").glob("run-paper*/libraries")) if list(p.rglob("paper-api-*.jar"))), None)
if not libraries:
    sys.exit("run the Paper tests once first: they download the libraries this needs")
jars = ":".join(str(j) for j in libraries.rglob("*.jar"))
with tempfile.TemporaryDirectory() as out:
    built = subprocess.run(["javac", "--release", "25", "-Xlint:all,-processing,-classfile", "-cp", jars, "-d", out,
                    *map(str, (HERE / "src").rglob("*.java"))])
    if built.returncode:
        sys.exit("the plugin did not compile")
    for f in ("plugin.yml", "config.yml"):
        shutil.copy(HERE / f, out)
    (ROOT / "dist").mkdir(exist_ok=True)
    with zipfile.ZipFile(ROOT / "dist/Priest.jar", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(Path(out).rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(out))
print("wrote dist/Priest.jar")
