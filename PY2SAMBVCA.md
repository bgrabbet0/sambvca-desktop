# py2sambvca Python library

[Desktop installation and user guide](README.md) · [Desktop development](DEVELOPMENT.md)

<p align="center">
  <img alt="py2sambvca logo" src="py2sambvca_logo.png">
</p>

<p align="center">
  <img alt="GitHub Repo Stars" src="https://img.shields.io/github/stars/JacksonBurns/py2sambvca?style=social">
  <img alt="PyPI - Downloads" src="https://img.shields.io/pypi/dm/py2sambvca">
  <img alt="Total Downloads" src="https://static.pepy.tech/personalized-badge/py2sambvca?period=total&units=international_system&left_color=grey&right_color=blue&left_text=Downloads">
  <img alt="PyPI" src="https://img.shields.io/pypi/v/py2sambvca">
  <img alt="commits since" src="https://img.shields.io/github/commits-since/JacksonBurns/py2sambvca/latest.svg">
  <img alt="PyPI - Python Version" src="https://img.shields.io/pypi/pyversions/py2sambvca">
  <img alt="PyPI - License" src="https://img.shields.io/pypi/l/py2sambvca">
  <img alt="Test Status" src="https://github.com/JacksonBurns/py2sambvca/actions/workflows/run_tests.yml/badge.svg?branch=main&event=schedule">
</p>

The desktop app already includes [py2sambvca](https://github.com/JacksonBurns/py2sambvca),
the Python interface to the SambVca calculator. Follow this section only to
use the library in your own scripts.

## Install the library

```sh
python -m pip install py2sambvca
```

The [standalone package](https://pypi.org/project/py2sambvca/) has no
external Python dependencies. The example below uses the version in this
checkout and the bundled [MeDuPhos coordinates](test/data/MeDuPhos.xyz).

## Set up the SambVca engine

Reading reports and writing input files only require the Python library.
For calculations, [compile the engine](DEVELOPMENT.md#run-the-gui-from-source)
using GNU Fortran or obtain the source from the
[SambVca download page](https://www.aocdweb.com/OMtools/sambvca2.1/download/download.html).
Pass the executable path explicitly. The wrapper defaults to `sambvca.exe`,
while the desktop build uses `sambvca21.exe` on Windows and `sambvca21.x`
on macOS and Linux.

## Run the MeDuPhos example

Run this script from the repository root with the engine in that folder.
Atom IDs start at 1 in XYZ order.

```python
import os
from pathlib import Path

from py2sambvca import p2s

engine = Path("sambvca21.exe" if os.name == "nt" else "sambvca21.x")
meduphos_p2s = p2s(
    "test/data/MeDuPhos.xyz",
    sphere_center_atom_ids=[1],
    z_ax_atom_ids=[2, 7],
    xz_plane_atoms_ids=[2],
    atoms_to_delete_ids=[1, 22, 23],
    orient_z=0,
    path_to_sambvcax=str(engine.resolve()),
)
total, quadrants, octants = meduphos_p2s.run()
print(meduphos_p2s.get_percent_buried_volume())
print(meduphos_p2s.get_quadrant_percent_buried_volume())
```

Expect **47.0%** buried volume overall, **50.3%** in NE and SW, and
**43.6%** in NW and SE. See the [literature comparison](README.md#compare-with-the-paper)
for the orientation and exclusions.

## Constructor parameters

| Required argument | Type | Meaning |
| --- | --- | --- |
| `xyz_filepath` | str | Path to the XYZ coordinates |
| `sphere_center_atom_ids` | list | Atoms defining the sphere center |
| `z_ax_atom_ids` | list | Atoms defining the Z-axis |
| `xz_plane_atoms_ids` | list | Atoms defining the XZ-plane |

| Optional argument | Type | Default | Meaning |
| --- | --- | --- | --- |
| `atoms_to_delete_ids` | list | `None` | Atom IDs to exclude |
| `sphere_radius` | float | `3.5` | Sphere radius in Å |
| `displacement` | float | `0.0` | Displacement from the sphere center in Å |
| `mesh_size` | float | `0.10` | Integration grid spacing in Å |
| `remove_H` | int | `1` | Omit hydrogens with 1 or keep them with 0 |
| `orient_z` | int | `1` | Use positive Z with 1 or negative Z with 0 |
| `write_surf_files` | int | `1` | Write top and bottom surface files with 1 or skip them with 0 |
| `path_to_sambvcax` | str | `"sambvca.exe"` | Path to the engine used by `calc()` |
| `working_dir` | str | `"py2sambvca_temp_UUID"` | Each instance gets a unique directory by default. Use separate directories for parallel runs. |
| `verbose` | int | `1` | Output level from 0 (silent) to 2 (most detail) |
| `radii_table` | str or dict | `"default"` | Original radii, `"vdw"` for van der Waals radii, or a mapping of symbols to radii in Å |

## Run individual steps

Use these calls in place of `run()` when you need the raw files. For
example, `get_regex(pattern)` searches the output file and returns the first
match object. Call it before cleanup.

```python
meduphos_p2s.write_input()
if not meduphos_p2s.calc():
    raise RuntimeError("SambVca calculation failed")
total, quadrants, octants = meduphos_p2s.parse_output()
# Inspect or copy the raw files here.
meduphos_p2s.clean_files()
```

## Read results

Both `run()` and `parse_output()` return three dictionaries. They are also
available as `total_results`, `quadrant_results` and `octant_results` on
the instance. Retrieve a value by key with `get()`, `get_quadrant_result()`
or `get_octant_result()`, or use the methods below.

| Total Values | Quadrant Values | Octant Values |
| --- | --- | --- |
| `get_free_volume()` | `get_quadrant_free_volume()` | `get_octant_free_volume()` |
| `get_buried_volume()` | `get_quadrant_buried_volume()` | `get_octant_buried_volume()` |
| `get_exact_volume()` | _not available_ | _not available_ |
| `get_total_volume()` | `get_quadrant_total_volume()` | `get_octant_total_volume()` |
| `get_percent_buried_volume()` | `get_quadrant_percent_buried_volume()` | `get_octant_percent_buried_volume()` |
| `get_percent_free_volume()` | `get_quadrant_percent_free_volume()` | `get_octant_percent_free_volume()` |
| `get_percent_total_volume()` | _not available_ | _not available_ |

## Examples and related projects

- [MOF Stability ML by Ruihan Wang](https://github.com/ruihwang/mof-stability-ml)
- ~~[Metal-organic framework stability analysis by Hiu Ki](https://github.com/hiukiwong/mof-stability-ml)~~
- Kjell Jorner's [morfeus](https://github.com/kjelljorner/morfeus) implements the buried volume algorithm in Python.

See the [license](README.md#license) and [citation guidance](README.md#credits-and-citation)
for the library, calculator and coordinate data.
