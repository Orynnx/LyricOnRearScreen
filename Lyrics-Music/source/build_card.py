from __future__ import annotations

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


CARD_ROOT = Path(__file__).resolve().parent.parent
OUTPUT = CARD_ROOT.parent / "Lyrics-Music.zip"
ROOT_FILES = (
    "manifest.xml",
    "var_config.xml",
    "reareye-card.json",
)
RESOURCE_DIRS = (
    "assets",
    "etc",
    "strings",
)


def build() -> Path:
    with ZipFile(OUTPUT, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for relative_name in ROOT_FILES:
            path = CARD_ROOT / relative_name
            archive.write(path, relative_name)

        for directory_name in RESOURCE_DIRS:
            directory = CARD_ROOT / directory_name
            if not directory.exists():
                continue
            for path in sorted(directory.rglob("*")):
                if path.is_file():
                    archive.write(path, path.relative_to(CARD_ROOT).as_posix())

    return OUTPUT


if __name__ == "__main__":
    print(build())
