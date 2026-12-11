"""Build the desktop wheel for the current host with uv and GNU Fortran."""

import argparse
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DESKTOP_MODULES = (
    "desktop_calculation", "desktop_version", "map_labels", "molecular_view", "sambvca_desktop", "steric_map",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "dist")
    output = parser.parse_args().out_dir.resolve()
    system = platform.system()
    if system not in ("Windows", "Darwin", "Linux"):
        raise SystemExit(f"Desktop wheels are unavailable on {system}.")

    env = os.environ.copy()
    engine_name = "sambvca21.exe" if system == "Windows" else "sambvca21.x"
    flags = ["-static"] if system == "Windows" else ["-static-libgcc", "-static-libgfortran", "-static-libquadmath"]
    if system == "Darwin":
        # Match the macOS deployment floor on the release runners.
        env["MACOSX_DEPLOYMENT_TARGET"] = "15.0"
        flags.append("-mmacosx-version-min=15.0")

    work = ROOT / "build"
    work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="desktop-wheel-", dir=work) as directory:
        project = Path(directory)
        data = project / "sambvca_desktop_data"
        data.mkdir()
        (data / "__init__.py").write_text('"""Bundled SambVca engine and example."""\n', encoding="utf-8")
        for name in ("pyproject.toml", "setup.py"):
            shutil.copy2(Path(__file__).parent / name, project / name)
        for name in ("LICENSE", "README.md", *(f"{name}.py" for name in DESKTOP_MODULES)):
            shutil.copy2(ROOT / name, project / name)
        shutil.copytree(ROOT / "py2sambvca", project / "py2sambvca", ignore=shutil.ignore_patterns("__pycache__"))
        for path in ("test/data/MeDuPhos.xyz", "test/sambvca21.f", "steric-map-tutorial.txt"):
            shutil.copy2(ROOT / path, data / Path(path).name)

        engine = data / engine_name
        subprocess.run(
            [env.get("FC") or "gfortran", "-O2", *flags, "-o", str(engine), str(data / "sambvca21.f")],
            check=True, env=env,
        )
        if system == "Darwin":
            libraries = subprocess.check_output(["otool", "-L", str(engine)], text=True).splitlines()[1:]
            external = [line.strip() for line in libraries if not line.lstrip().startswith(("/usr/lib/", "/System/Library/"))]
            if external:
                raise RuntimeError(f"The bundled engine still needs external libraries: {external}")

        subprocess.run(
            ["uv", "build", "--wheel", "--python", sys.executable, "--out-dir", str(output), str(project)],
            check=True, env=env,
        )


if __name__ == "__main__":
    main()
