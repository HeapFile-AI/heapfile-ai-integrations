#!/usr/bin/env python3
"""Build heapfile.mcpb, byte for byte the same on every machine.

The registry entry carries the file's SHA-256, so the zip must not depend on
file times, line endings or the zlib version: entries are stored uncompressed
with fixed times, and text files are written with LF line endings.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
BUNDLE_NAME = "heapfile.mcpb"
ENTRIES = {
    "LICENSE": REPO / "LICENSE",
    "icon.png": REPO / "assets" / "heapfile.png",
    "manifest.json": ROOT / "manifest.json",
    "server/index.js": ROOT / "server" / "index.js",
    "server/launcher.js": ROOT / "server" / "launcher.js",
}


def bundle_bytes() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        for name, source in sorted(ENTRIES.items()):
            data = source.read_bytes()
            if source.suffix != ".png":
                data = data.replace(b"\r\n", b"\n")
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    return buffer.getvalue()


def build(out_dir: Path) -> str:
    """Write the bundle and its checksum file, and return the SHA-256.

    Upload both files to the release. Gemini CLI installs this repository from
    its latest release and treats a release's only asset as the extension
    archive, so the bundle must never be the only one.
    """
    data = bundle_bytes()
    digest = hashlib.sha256(data).hexdigest()
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / BUNDLE_NAME).write_bytes(data)
    (out_dir / f"{BUNDLE_NAME}.sha256").write_bytes(f"{digest}  {BUNDLE_NAME}\n".encode("ascii"))
    return digest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "dist", help="output folder (default: mcpb/dist)")
    args = parser.parse_args()
    digest = build(args.out)
    print(f"{args.out / BUNDLE_NAME}\nsha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
