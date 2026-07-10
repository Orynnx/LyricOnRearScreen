from __future__ import annotations

from pathlib import Path
from runpy import run_path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parent.parent
CARD_BUILD_SCRIPT = ROOT.parent / "Lyrics-Music" / "source" / "build_card.py"
OUTPUT = ROOT.parent / "Lyrics-Music-Magisk-v1.0.0.zip"
ROOT_FILES = (
    "module.prop",
    "customize.sh",
    "common.sh",
    "service.sh",
    "action.sh",
    "uninstall.sh",
)


def build() -> Path:
    card_package = run_path(str(CARD_BUILD_SCRIPT))["build"]()
    payload = ROOT / "payload" / "music"
    payload.parent.mkdir(parents=True, exist_ok=True)
    payload.write_bytes(card_package.read_bytes())
    with ZipFile(OUTPUT, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for relative_name in ROOT_FILES:
            archive.write(ROOT / relative_name, relative_name)
        archive.write(payload, "payload/music")
    return OUTPUT


if __name__ == "__main__":
    print(build())
