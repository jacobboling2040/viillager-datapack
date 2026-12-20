"""Zips the datapack and resource pack into dist/ and prints their SHA-1 hashes.

Run: python3 tools/package.py
The resource pack's SHA-1 goes in server.properties as resource-pack-sha1.
"""
import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"


def zip_dir(out: Path, base: Path, members: list[Path]):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for m in members:
            files = [m] if m.is_file() else sorted(p for p in m.rglob("*") if p.is_file())
            for f in files:
                info = zipfile.ZipInfo(str(f.relative_to(base)), date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, f.read_bytes())
    return hashlib.sha1(out.read_bytes()).hexdigest()


def main():
    DIST.mkdir(exist_ok=True)
    rp = ROOT / "resourcepack"
    sha_dp = zip_dir(DIST / "mobnet-datapack.zip", ROOT, [ROOT / "pack.mcmeta", ROOT / "data"])
    sha_rp = zip_dir(DIST / "mobnet-resourcepack.zip", rp, [rp / "pack.mcmeta", rp / "assets"])
    print(f"mobnet-datapack.zip      sha1 {sha_dp}")
    print(f"mobnet-resourcepack.zip  sha1 {sha_rp}")


if __name__ == "__main__":
    main()
