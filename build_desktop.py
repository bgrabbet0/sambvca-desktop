"""Build the Windows installer with python build_desktop.py bdist_msi."""

import subprocess
from pathlib import Path

from cx_Freeze import Executable, setup


from desktop_version import VERSION
ROOT = Path(__file__).resolve().parent
ENGINE = ROOT / "sambvca21.exe"
subprocess.run(
    ["gfortran", "-O2", "-static", "-o", str(ENGINE), "test/sambvca21.f"],
    cwd=ROOT, check=True,
)

setup(
    name="SambVca-Desktop",
    version=VERSION,
    description="Local graphical interface for SambVca buried-volume calculations",
    packages=[],
    options={
        "build_exe": {
            "include_msvcr": True,
            "include_files": [
                (str(ENGINE), ENGINE.name),
                ("test/data/MeDuPhos.xyz", "examples/MeDuPhos.xyz"),
                ("LICENSE", "LICENSE.txt"),
                ("README.md", "README.md"),
                ("steric-map-tutorial.txt", "steric-map-tutorial.txt"),
                ("test/sambvca21.f", "source/test/sambvca21.f"),
                ("desktop_calculation.py", "source/desktop_calculation.py"),
                ("desktop_version.py", "source/desktop_version.py"),
                ("sambvca_desktop.py", "source/sambvca_desktop.py"),
                ("molecular_view.py", "source/molecular_view.py"),
                ("map_labels.py", "source/map_labels.py"),
                ("steric_map.py", "source/steric_map.py"),
                ("build_desktop.py", "source/build_desktop.py"),
                *[(str(path), str(Path("source") / path)) for path in Path("py2sambvca").rglob("*.py")],
            ],
        },
        "bdist_msi": {
            "product_name": "SambVca Desktop",
            "upgrade_code": "{E235367F-A0D0-4077-AE22-07B37ACF3957}",
            "initial_target_dir": r"[LocalAppDataFolder]Programs\SambVca Desktop",
            "directories": [("ProgramMenuFolder", "TARGETDIR", ".")],
            "output_name": f"SambVca-Desktop-{VERSION}-win64.msi",
        },
    },
    executables=[Executable(
        "sambvca_desktop.py", base="gui", target_name="SambVcaDesktop.exe",
        shortcut_name="SambVca Desktop", shortcut_dir="ProgramMenuFolder",
    )],
)
