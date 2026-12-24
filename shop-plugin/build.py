"""Builds dist/Shop.jar. Needs a JDK (25 or newer), Paper's libraries, which a Paper test run downloads,
and a folder with the Floodgate jar (tests/.cache/plugins unless you give another).

Run from the project folder: python3 tests/run_tests.py --server paper -k pack_loads   (once)
then: python3 shop-plugin/build.py [--plugins DIR]
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def build(source, jar, plugins):
    """Compiles the .java files under a folder and zips them with its plugin.yml."""
    libraries = next((p for p in sorted((ROOT / "tests/.cache").glob("run-paper*/libraries")) if list(p.rglob("paper-api-*.jar"))), None)
    if not libraries:
        sys.exit("run the Paper tests once first: they download the libraries this needs")
    floodgate = next(iter(sorted(Path(plugins).glob("floodgate*.jar"))), None)
    if not floodgate:
        sys.exit(f"put the Floodgate jar in {plugins}, or give its folder with --plugins")
    jars = ":".join(str(j) for j in [floodgate, *libraries.rglob("*.jar")])
    with tempfile.TemporaryDirectory() as out:
        built = subprocess.run(["javac", "--release", "25", "-Xlint:all,-processing,-classfile", "-cp", jars, "-d", out,
                                *map(str, Path(source).rglob("*.java"))])
        if built.returncode:
            sys.exit("the plugin did not compile")
        shutil.copy(Path(source) / "plugin.yml", out)
        jar.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(jar, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(Path(out).rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(out))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--plugins", default=ROOT / "tests/.cache/plugins", help="folder with the Floodgate jar")
    build(HERE, ROOT / "dist/Shop.jar", ap.parse_args().plugins)
    print("wrote dist/Shop.jar")
