"""Single-structure desktop jobs using the py2sambvca writer and reader."""

import math
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from py2sambvca import p2s
from py2sambvca.radii_tables import table_lookup


FROZEN = getattr(sys, "frozen", False)
ROOT = Path(sys.executable if FROZEN else __file__).resolve().parent
ENGINE_NAME = "sambvca21.exe" if os.name == "nt" else "sambvca21.x"
WHEEL_DATA = ROOT / "sambvca_desktop_data"
if not FROZEN and WHEEL_DATA.is_dir():
    ENGINE = WHEEL_DATA / ENGINE_NAME
    EXAMPLE = WHEEL_DATA / "MeDuPhos.xyz"
else:
    ENGINE = ROOT / ENGINE_NAME
    EXAMPLE = ROOT / ("examples/MeDuPhos.xyz" if FROZEN else "test/data/MeDuPhos.xyz")
ROLES = ("Sphere center", "Z-axis", "XZ-plane", "Exclude from volume")


def read_xyz(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines or not re.fullmatch(r"[0-9]+", lines[0].strip()):
        raise ValueError("The first XYZ line must contain the atom count.")
    count = int(lines[0])
    if count < 1 or len(lines) != count + 2:
        raise ValueError("Open one XYZ frame with an atom count, a comment line "
                         "and one coordinate row per atom.")
    atoms = []
    for row, line in enumerate(lines[2:], 3):
        fields = line.split()
        if len(fields) != 4 or (fields[0].upper() != "X" and fields[0].upper() not in table_lookup["default"]):
            raise ValueError(f"Line {row} needs a supported element symbol and three coordinates.")
        try:
            coords = tuple(float(value) for value in fields[1:])
        except ValueError:
            raise ValueError(f"Line {row} has an invalid coordinate.") from None
        if not all(map(math.isfinite, coords)):
            raise ValueError(f"Line {row} has a non-finite coordinate.")
        atoms.append((fields[0].capitalize(), *coords))
    return atoms


def group_ids(atoms, value, role):
    tokens = value.replace(",", " ").split()
    if not tokens and role != ROLES[-1]:
        raise ValueError(f"Choose at least one atom for {role.lower()}.")
    if not all(token.isascii() and token.isdecimal() for token in tokens):
        raise ValueError(f"Use whole atom numbers separated by spaces or commas for {role.lower()}.")
    ids = [int(token) for token in tokens]
    if any(index < 1 or index > len(atoms) for index in ids) or len(set(ids)) != len(ids):
        raise ValueError(f"For {role.lower()}, choose distinct atom numbers from 1 to {len(atoms)}.")
    return ids


def centroid(atoms, ids):
    return tuple(sum(atoms[i - 1][k] for i in ids) / len(ids) for k in (1, 2, 3))


def selections(atoms, values):
    groups = [group_ids(atoms, value, role) for role, value in zip(ROLES, values)]
    orientation_frame(atoms, groups)
    return groups


def cross(a, b):
    return tuple(a[(i+1) % 3] * b[(i+2) % 3] - a[(i+2) % 3] * b[(i+1) % 3] for i in range(3))


def orientation_frame(atoms, groups, positive_z=True, displacement=0.0):
    """Return the sphere origin and right-handed calculator axes in XYZ coordinates."""
    center, z_point, plane_point = [centroid(atoms, ids) for ids in groups[:3]]
    z = [a - b for a, b in zip(z_point, center)]
    plane = [a - b for a, b in zip(plane_point, center)]
    length = math.hypot(*z)
    if length < 1e-10:
        raise ValueError("The Z-axis group and sphere center must have different centers.")
    forward = tuple(v / length for v in z)
    origin = tuple(c - displacement * f for c, f in zip(center, forward))
    z_axis = forward if positive_z else tuple(-f for f in forward)
    normal = cross(z_axis, plane)
    length = math.hypot(*normal)
    if length <= 1e-10 * math.hypot(*plane):
        raise ValueError("Choose an XZ-plane group whose center lies off the Z-axis.")
    y_axis = tuple(v / length for v in normal)
    return origin, (cross(y_axis, z_axis), y_axis, z_axis)


def grid_settings(radius, mesh, displacement):
    try:
        radius, mesh, displacement = map(float, (radius, mesh, displacement))
    except ValueError:
        raise ValueError("Enter numbers for the sphere radius, mesh and displacement.") from None
    if not all(map(math.isfinite, (radius, mesh, displacement))):
        raise ValueError("The sphere radius, mesh and displacement must be finite.")
    if not 0 < mesh <= radius:
        raise ValueError("Use a positive radius and a positive mesh no larger than the radius.")
    # SambVca counts sphere voxels in a signed 32-bit integer.
    if radius / mesh >= 800:
        raise ValueError("Increase the mesh spacing for this radius to stay within the calculator's voxel limit.")
    return dict(sphere_radius=radius, mesh_size=mesh, displacement=displacement)


class Calculation:
    def __init__(self, atoms, groups, options):
        self.temp = TemporaryDirectory(prefix="sambvca-")
        self.folder = Path(self.temp.name)
        self.process = None
        try:
            radii = options.get("radii_table", "default")
            self.atom_radii = table_lookup[radii] if isinstance(radii, str) else radii
            xyz = self.folder / "structure.xyz"
            # A nonempty title is needed by Fortran's list-directed reader.
            rows = [str(len(atoms)), "Structure"]
            rows.extend(" ".join(map(str, atom)) for atom in atoms)
            xyz.write_text("\n".join(rows) + "\n", encoding="ascii")
            # SambVca constructs the frame before removing excluded atoms.
            dummy_ids = [i for i, atom in enumerate(atoms, 1) if atom[0] == "X"]
            excluded = sorted(set(groups[3]).union(dummy_ids))
            self.wrapper = p2s(str(xyz), *groups[:3], atoms_to_delete_ids=excluded or None,
                               working_dir=str(self.folder), verbose=0, **options)
            self.wrapper.write_input()
            # Fortran stores job names in a fixed-width field. Keep the path out of it.
            with (self.folder / "engine.log").open("wb") as log:
                self.process = subprocess.Popen(
                    [str(ENGINE), "py2sambvca_input"], cwd=self.folder, stdin=subprocess.DEVNULL,
                    stdout=log, stderr=subprocess.STDOUT,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
        except Exception:
            self.close()
            raise

    def results(self):
        report = self.folder / "py2sambvca_input.out"
        content = report.read_text(errors="replace") if report.exists() else ""
        if self.process.poll() != 0 or "Normal termination" not in content:
            log = (self.folder / "engine.log").read_text(errors="replace").strip()
            detail = log or content.strip()
            raise ValueError("The calculator stopped before completing the run.\n" + detail[-500:])
        if re.search(r"\b(?:NaN|Infinity)\b", content, re.I):
            raise ValueError("The calculator produced non-finite values. Check the orientation atoms and grid.")
        return self.wrapper.parse_output()

    def export(self, destination):
        # Replace the destination only after the entire archive is complete.
        with NamedTemporaryFile(dir=destination.parent, delete=False) as handle:
            staging = Path(handle.name)
        try:
            with ZipFile(staging, "w", ZIP_DEFLATED) as archive:
                for file in sorted(self.folder.iterdir()):
                    if file.stat().st_size:
                        archive.write(file, file.name)
            os.replace(staging, destination)
        finally:
            staging.unlink(missing_ok=True)

    def close(self):
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            self.process.wait()
        self.temp.cleanup()
