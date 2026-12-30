# SambVca Desktop

Open an XYZ structure, choose the orientation in the molecular viewer, and
calculate buried volumes and steric maps locally. The app includes the
SambVca Fortran engine and a MeDuPhos example.

## Quick start

[Install uv][uv-install] once. Open a new PowerShell window on Windows or a
terminal on macOS or Linux, then run

```sh
uvx sambvca-desktop
```

On first launch, uv downloads the [desktop app from PyPI][desktop-pypi] and
its dependencies. It selects the package for your computer automatically.
Run the same command whenever you want to open the GUI.

Supported systems are Windows x64, macOS 15 or later on Apple silicon or
Intel, and Linux x86-64 with glibc. Use a graphical desktop session.

**Using Homebrew Python or seeing an `_tkinter` error?**

The GUI needs Python 3.13 or later with Tk. Some Python installations omit
Tk. If you use Homebrew Python on either type of Mac, start with the command
below. It tells uv to use its own Python 3.13 build with Tk on any supported
platform.

```sh
uvx --managed-python --python 3.13 sambvca-desktop
```

**Windows installer**

To launch from the Start menu without uv, download
and run the [Windows x64 installer][windows-msi]. It includes Python, Tk,
the calculator and a text tutorial in the installation folder.

### Manual downloads

The [1.1.2 release][desktop-release] also includes individual wheels.

| Platform | Download |
| --- | --- |
| Windows x64 | [MSI installer][windows-msi] or [wheel][windows-wheel] |
| macOS 15+ (Apple silicon) | [ARM64 wheel][mac-arm-wheel] |
| macOS 15+ (Intel) | [x86-64 wheel][mac-intel-wheel] |
| Linux x86-64 (glibc) | [manylinux wheel][linux-wheel] |

To use a downloaded wheel, open a terminal in its folder and replace
`FILE.whl` with the full filename.

```sh
uvx --managed-python --python 3.13 --from ./FILE.whl sambvca-desktop
```

[desktop-pypi]: https://pypi.org/project/sambvca-desktop/
[desktop-release]: https://github.com/bgrabbet0/sambvca-desktop/releases/tag/v1.1.2
[windows-msi]: https://github.com/bgrabbet0/sambvca-desktop/releases/download/v1.1.2/SambVca-Desktop-1.1.2-win64.msi
[windows-wheel]: https://github.com/bgrabbet0/sambvca-desktop/releases/download/v1.1.2/sambvca_desktop-1.1.2-py3-none-win_amd64.whl
[mac-arm-wheel]: https://github.com/bgrabbet0/sambvca-desktop/releases/download/v1.1.2/sambvca_desktop-1.1.2-py3-none-macosx_15_0_arm64.whl
[mac-intel-wheel]: https://github.com/bgrabbet0/sambvca-desktop/releases/download/v1.1.2/sambvca_desktop-1.1.2-py3-none-macosx_15_0_x86_64.whl
[linux-wheel]: https://github.com/bgrabbet0/sambvca-desktop/releases/download/v1.1.2/sambvca_desktop-1.1.2-py3-none-manylinux_2_26_x86_64.manylinux_2_28_x86_64.whl
[uv-install]: https://docs.astral.sh/uv/getting-started/installation/

## First run

1. Select **Literature example**, then **Calculate volume**. The MeDuPhos complex
   gives **47.0% buried volume** with the published orientation and exclusions.
2. For your own structure, select **Open XYZ** and choose a single-frame XYZ
   file with coordinates in ångströms. In **Molecule**, choose a role and click
   an atom. Ctrl-click adds or removes individual atoms from that group.
   Drag to rotate and use the scroll wheel to zoom. Hover over an atom to see
   its element, number and coordinates. The molecule viewer uses
   [Jmol element colours](https://jmol.sourceforge.net/jscolors/). Atom numbers
   identify individual sites of the same element. You can type atom numbers directly
   or assign selected rows from **Atom coordinates**.
   The sphere center and Z-axis groups define the axis. Choose an off-axis
   group for the XZ-plane. Each group uses the mean coordinates of its atoms.
   To create a reusable reference point, choose **Sphere center**, **Z-axis** or
   **XZ-plane** under **Orientation**, click the first atom, then Ctrl-click the
   others. You can also enter their atom numbers in the role field. Click
   **Place centroid dummy**. Two ethylene carbons give the bond midpoint. Picking
   every atom in a ring gives its geometric center with equal weight per atom.
   The purple diamond (`X` plus its atom number) becomes the selected role and
   can be picked or entered again. Dummies appear in the exported XYZ and
   calculator exclusions and contribute no steric volume.
   Use **Edit / remove…** to select a dummy placed on the current structure,
   change its defining atom numbers, or remove it. Editing also updates any
   centroids defined from that point. Removing a dummy updates the numbering
   and selections of later dummies. Recalculate to update the map.
   Enter any atoms to exclude explicitly, including the metal if appropriate.
3. Use **Settings** to adjust the sphere radius, mesh spacing, displacement,
   atomic radii, hydrogen exclusion, orientation and surface output.
4. The viewer draws the oriented axes and the XY and XZ circles through the
   integration sphere. **Look down Z** shows the map orientation with positive X
   to the right and positive Y up. Camera rotation only changes the view.
   Change the atom groups and calculate again to use another orientation.
   Bonds are inferred for display from distances in the XYZ file.
5. In **Steric map**, switch between top and bottom surfaces. The color scale
   shows signed Z heights in ångströms. Contours use 0.5 Å intervals for the
   standard 3.5 Å sphere. The four corner percentages give the buried fraction
   of each quadrant. **Show raw grid** displays individual voxel columns.
   **Palette** changes the colors of the surface and its height scale.
   **Calculation sphere** toggles the outline of the integration disk.
   **Atom spheres** draws projected atomic radii from the calculation's radii
   table, clipped to that disk. Dashed rings identify excluded atoms.
   **Element symbols** labels projected atom centers with the element and original
   XYZ number, including excluded metals. Choose **Frame atoms**, **Heavy atoms**
   (all elements except H), **All atoms**, or enter IDs or elements such as
   `Pd, P` and press Enter. **Save map PNG** includes the selected colors and overlays.
   To pick directly in the molecule, open **Structure → Map overlays** or click
   **Pick in molecule** on the current structure's map. Choose **Symbols**,
   **Atom spheres**, or **Both** and click atoms to toggle them. The viewer marks
   symbol picks in mint and sphere picks in orange. **Undo** reverses the last
   selection change. **View steric map** returns to the existing result. Picks
   made before a run are applied when its map is ready. The **Viewer picks**
   option recalls these sets after using a different atom filter on the map.
   With **Element symbols** and **Linked molecule** enabled, hover over a map
   label to highlight its atom in the rotatable molecule beside the plot.
   Drag individual labels to separate them. Leader lines connect moved labels
   to their projected atom centers, including in the exported PNG.
   **Reset label positions** restores the current surface's layout.
   **Save preset** writes a reusable JSON file. **Load preset** applies its
   palette, surface, grid mode, sphere and symbol visibility, and linked view.
   Atom selections and label positions belong to each complex. Use the same
   calculation sphere radius when comparing absolute heights by color.
6. Read the sphere, quadrant and octant values in **Volumes**. **Save results ZIP**
   keeps the calculator input, report, oriented coordinates and data files.
   Save a run before replacing it with another result or closing the app.

### Compare with the paper

Select **Literature example → Calculate volume → Top surface** for complex 4
of Falivene et al., Figure 6. The example uses Pd (1) as the center, the
midpoint of P atoms 2 and 7 along negative Z, and P atom 2 in the XZ-plane.
The calculation excludes Pd and both chlorides (22 and 23) and omits H.
The total is 47.0% buried, with the higher quadrant values in NE and SW.
The bundled coordinates are the single complex 4 frame extracted from the
authors' supplementary XYZ file. [Paper](https://doi.org/10.1021/acs.organomet.6b00371)
· [Falivene et al., supplementary coordinates](https://doi.org/10.1021/acs.organomet.6b00371.s002)
· [Coordinate dataset license, CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)

For another ligand, place its coordinating atom or donor midpoint toward
negative Z in **Settings** when that group defines the Z-axis. Choose the same
XZ-plane reference and exclusions as the reference figure. The top surface
then shows the first occupied height seen from the substrate side.

## Desktop development

### Build a wheel from source

The build targets are 64-bit Windows, macOS 15 or later on Apple silicon and
Intel, and 64-bit Linux on x86-64. To build a wheel for the current host,
install GNU Fortran and run this command from the repository folder.

```sh
uv run --python 3.13 python packaging/desktop/build_wheel.py
```

The `Verify Desktop Release` workflow builds the Linux wheel with manylinux
and auditwheel. On each platform it checks the package metadata, tests
`uvx sambvca-desktop` against local packages, and verifies Jmol colours,
the MeDuPhos calculation and PNG export in a fresh installation.

### Preparing a desktop release

Update `VERSION` in `desktop_version.py` and the download links above. Optionally
add release notes in `packaging/desktop/notes/vX.Y.Z.md`. Commit the changes
and push a matching `vX.Y.Z` tag. The tag is public immediately. After all
four platforms pass, the workflow creates a GitHub draft with the Windows
installer and four wheels. Review the draft and publish it manually.
Pull requests and manual workflow runs only build and test the packages.

### Publishing the desktop wheels to PyPI

Publishing a stable GitHub release starts **Publish SambVca Desktop to PyPI**.
It checks the four attached wheels against the tagged version and records
their SHA-256 hashes. Compare them with the tag build's summary, then use
**Review deployments** in GitHub Actions to approve the `pypi` job when ready.
Only that job can request a PyPI publishing token. The MSI stays on GitHub.
Drafts and prereleases do not upload packages.

### Launch the GUI from Python

On Windows, open PowerShell in the repository folder and use 64-bit Python
3.13 with Tk. Install the GUI dependencies and launch the app.

```powershell
python -m pip install numpy matplotlib==3.10.9
python .\sambvca_desktop.py
```

Place `sambvca21.exe` next to `sambvca_desktop.py` so the app can run calculations.
You can copy the engine from an existing SambVca Desktop installation. To
build it from the bundled source, run this command with `gfortran` on PATH.

```powershell
gfortran -O2 -static -o sambvca21.exe test/sambvca21.f
```

### Rebuild the desktop installer

On 64-bit Windows, use 64-bit Python 3.13 with Tk, cx-Freeze 8.7.4 and a
MinGW-w64 `gfortran` toolchain on PATH. From this directory in a build environment, run

```powershell
python -m pip install cx-Freeze==8.7.4 matplotlib==3.10.9 numpy
python build_desktop.py bdist_msi
```

The build compiles the bundled Fortran source and creates the MSI in `dist`.
The desktop edition handles parallel and antiparallel axes in the rotation routine
and keeps quadrant and octant results in independent dictionaries.

## Python library installation

<p align="center">
  <img alt="py2sambvca logo" src="https://github.com/JacksonBurns/py2sambvca/blob/main/py2sambvca_logo.png">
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

`py2sambvca` is available on PyPI and can be installed like so:
```python
pip install py2sambvca
```

`py2sambvca` has __zero__ external dependencies.

### Downloading and Compiling `SambVca`
`py2sambvca` can read and write input and output files for `SambVca` without the actual program in place, but in order to run input files you must have an executable `sambvca21.exe` (or similar) somewhere on your machine.

You can download the source code [on the `SambVca` webserver](https://www.aocdweb.com/OMtools/sambvca2.1/download/download.html) and compile it using [`gfortran`](https://gcc.gnu.org/wiki/GFortranBinaries).

By default, `py2sambvca` expects the executable to be present in the `cwd` and named `sambvca21.exe` on Windows or `sambvca21.x` on Unix-based systems. optionally, the filepath to your executable can be specified as shown below.

## Usage
After installation, `py2sambvca` can be added to a Python script via `import` and instantiated:
```python
from py2sambvca import p2s

meduphos_p2s = p2s(
    "test/data/MeDuPhos.xyz",
    [1],
    [2, 7],
    [2],
    atoms_to_delete_ids=[1, 22, 23],
    orient_z=0,
    path_to_sambvcax="sambvca21.exe",
)
```

The required input parameters are shown below:
 - `xyz_filepath` (str): Location of .xyz molecular coordinates file for writing input data
 - `sphere_center_atom_ids` (list): ID of atoms defining the sphere center
 - `z_ax_atom_ids` (list): ID of atoms for z-axis
 - `xz_plane_atoms_ids` (list): ID of atoms for xz-plane

The following parameters are optional and will be filled with default values if not specified:
 - `atoms_to_delete_ids` (list): ID of atoms to be deleted (default None)
 - `sphere_radius` (float): Sphere radius in Angstrom (default 3.5)
 - `displacement` (float): Displacement of oriented molecule from sphere center in Angstrom (default 0.0)
 - `mesh_size` (float): Mesh size for numerical integration (default 0.10)
 - `remove_H` (int): 0/1 Do not remove/remove H atoms from Vbur calculation (default 1)
 - `orient_z` (int): 0/1 Molecule oriented along negative/positive Z-axis (default 1)
 - `write_surf_files` (int): 0/1 Do not write/write files for top and bottom surfaces (default 1)
 - `path_to_sambvcax` (str): Path to the SambVca executable. Only needed to use py2sambvca.calc()(default "sambvca.exe")
 - `working_dir` (path): Path to the working directory where the output and input files are generated (default py2sambvca_temp_UUID).
 UUID is used to ensure that `py2sambvca` is threadsafe (i.e., can be run in parallel with multiprocessing or free threading).
 - `verbose` (int): 0 for no output, 1 for some output, 2 for the most output (default 1)
 - `radii_table` (dict or str): a dictionary of atomic symbols and their radii (angstroms), "vdw" for the Van der Waals radii, or "default" for the radii used in the original implementation


From here, running can be done stepwise or with a single function:
```python
meduphos_p2s.run()
# equivalent to
meduphos_p2s.write_input()
meduphos_p2s.calc()
meduphos_p2s.parse_output()
meduphos_p2s.clean_files()
```

All values for the total complex, quadrants, and octants are available through getters:

| Total Values | Quadrant Values | Octant Values |
| --- | --- | --- |
| `get_free_volume()` | `get_quadrant_free_volume()` | `get_octant_free_volume()` |
| `get_buried_volume()` | `get_quadrant_buried_volume()` | `get_octant_buried_volume()` |
| `get_exact_volume()` | _not available_ | _not available_ |
| `get_total_volume()` | `get_quadrant_total_volume()` | `get_octant_total_volume()` |
| `get_percent_buried_volume()` | `get_quadrant_percent_buried_volume()` | `get_octant_percent_buried_volume()` |
| `get_percent_free_volume()` | `get_quadrant_percent_free_volume()` | `get_octant_percent_free_volume()` |
| `get_percent_total_volume()` | _not available_ | _not available_ |

Results can also be accessed through a general getter method: `get()`, `get_quadrant_result()`, and `get_octant_result()`.

All results can also be directly accessed through dictionaries, returned from a call to `run()` or `parse_output()` and available through `p2s.total_results`, `p2s.quadrant_results`, and `p2s.octant_results`.

In case there is something else you are looking for, you can use a general purpose `get_regex()` function to return the line containing a pattern.

### Examples
Here are a couple repositories using `py2sambvca` as a Python package or extending its source code, check them out:
 - ~~[Metal-organic framework stability analysis by Hiu Ki](https://github.com/hiukiwong/mof-stability-ml)~~
 - [MOF Stability ML by Ruihan Wang](https://github.com/ruihwang/mof-stability-ml)

### See Also
 - Kjell Jorner's [morfeus](https://github.com/kjelljorner/morfeus) package re-implements the original buried volume algorithm directly in Python

## License

Everyone can use SambVca Desktop for non-commercial work, including research
and teaching. SambVca Desktop and the py2sambvca Python code are distributed
under the [GNU General Public License version 3](LICENSE).

The bundled SambVca 2.1 Fortran engine retains Luigi Cavallo's copyright and
GPL notice in [test/sambvca21.f](test/sambvca21.f). The upstream download page
states that results are for scientific purposes and directs industrial or
commercial users to Luigi Cavallo at lcavallo@unisa.it. Please cite SambVca
when publishing results. [Upstream terms of use](https://www.aocdweb.com/OMtools/sambvca2.1/download/download.html)

The MeDuPhos XYZ example is an extract of complex 4 from the supporting
coordinates by Falivene et al. It is distributed under
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
[Original coordinate dataset](https://doi.org/10.1021/acs.organomet.6b00371.s002)

## Citation
Please cite the `SambVca` underlying Fortran tool according to the guidelines on the buried volume webserver: [https://www.molnac.unisa.it/OMtools/sambvca2.1/help/help.html](https://www.molnac.unisa.it/OMtools/sambvca2.1/help/help.html)

`py2sambvca` has been uploaded to Figshare and may be cited as: Burns, J. figshare. 2020, DOI:[10.6084/m9.figshare.12846707](https://figshare.com/articles/software/py2sambvca/12846707)
