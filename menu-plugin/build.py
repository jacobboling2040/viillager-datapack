"""Builds dist/BedrockMenu.jar. Needs a JDK (25 or newer), Paper's libraries, which a Paper test run downloads,
and a folder with the Floodgate and EssentialsX jars (tests/.cache/plugins unless you give another).

Run from the project folder: python3 tests/run_tests.py --server paper -k pack_loads   (once)
then: python3 menu-plugin/build.py [--plugins DIR]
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


def classpath(plugins):
    libraries = next((p for p in sorted((ROOT / "tests/.cache").glob("run-paper*/libraries")) if list(p.rglob("paper-api-*.jar"))), None)
    if not libraries:
        sys.exit("run the Paper tests once first: they download the libraries this needs")
    needed = [next(iter(sorted(Path(plugins).glob(f"{n}*.jar"))), None) for n in ("floodgate", "EssentialsX")]
    if None in needed:
        sys.exit(f"put the Floodgate and EssentialsX jars in {plugins}, or give their folder with --plugins")
    return ":".join(str(j) for j in [*needed, *libraries.rglob("*.jar")])


def build(sources, files, jar, plugins):
    with tempfile.TemporaryDirectory() as out:
        built = subprocess.run(["javac", "--release", "25", "-Xlint:all,-processing,-classfile", "-cp", classpath(plugins),
                                "-d", out, *map(str, Path(sources).rglob("*.java"))])
        if built.returncode:
            sys.exit("the plugin did not compile")
        for f in files:
            shutil.copy(f, out)
        jar.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(jar, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(Path(out).rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(out))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--plugins", default=ROOT / "tests/.cache/plugins", help="folder with the Floodgate and EssentialsX jars")
    build(HERE / "src", [HERE / "plugin.yml"], ROOT / "dist/BedrockMenu.jar", ap.parse_args().plugins)
    print("wrote dist/BedrockMenu.jar")
