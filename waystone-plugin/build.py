"""Builds dist/Waystones.jar. Needs what menu-plugin/build.py needs: a JDK (25 or newer), Paper's libraries, which a
Paper test run downloads, and a folder with the Floodgate and EssentialsX jars (tests/.cache/plugins unless you give another).

Run from the project folder: python3 tests/run_tests.py --server paper -k pack_loads   (once)
then: python3 waystone-plugin/build.py [--plugins DIR]
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "menu-plugin"))
from build import build  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--plugins", default=ROOT / "tests/.cache/plugins", help="folder with the Floodgate and EssentialsX jars")
    build(HERE / "src", [HERE / "plugin.yml", HERE / "config.yml"], ROOT / "dist/Waystones.jar", ap.parse_args().plugins)
    print("wrote dist/Waystones.jar")
