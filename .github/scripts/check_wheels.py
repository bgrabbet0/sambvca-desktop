"""Verify the four desktop wheels before drafting a release or requesting PyPI approval."""

import hashlib
import re
import sys
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile


def verify(directory, version):
    remaining = {"win_amd64", "macosx_15_0_arm64", "macosx_15_0_x86_64", "manylinux"}
    prefix = f"sambvca_desktop-{version}-py3-none-"
    info = f"sambvca_desktop-{version}.dist-info"
    for path in sorted(directory.glob("*.whl")):
        if not path.name.startswith(prefix):
            raise ValueError(f"Unexpected package or version: {path.name}")
        platform = path.stem[len(prefix):]
        linux = re.fullmatch(r"manylinux_2_\d+_x86_64(?:\.manylinux_2_\d+_x86_64)*", platform)
        target = "manylinux" if linux else platform
        if target not in remaining or (target == "manylinux" and not linux):
            raise ValueError(f"Unexpected or duplicate platform: {platform}")
        remaining.remove(target)
        with ZipFile(path) as wheel:
            metadata = BytesParser().parsebytes(wheel.read(f"{info}/METADATA"))
            tags = BytesParser().parsebytes(wheel.read(f"{info}/WHEEL")).get_all("Tag", [])
            if metadata["Name"] != "sambvca-desktop" or metadata["Version"] != version:
                raise ValueError(f"Unexpected package metadata: {path.name}")
            if set(tags) != {f"py3-none-{part}" for part in platform.split(".")}:
                raise ValueError(f"Platform tag mismatch: {path.name}")
            if wheel.testzip() is not None:
                raise ValueError(f"Damaged wheel: {path.name}")
        print(f"- `{path.name}` SHA-256 `{hashlib.sha256(path.read_bytes()).hexdigest()}`")
    if remaining:
        raise ValueError(f"Missing platforms: {sorted(remaining)}")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), sys.argv[2])
