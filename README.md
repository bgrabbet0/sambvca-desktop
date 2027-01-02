# SambVca Desktop

[![Latest release](https://img.shields.io/github/v/release/bgrabbet0/sambvca-desktop?label=release&color=17685e)](https://github.com/bgrabbet0/sambvca-desktop/releases/latest)
[![PyPI version](https://img.shields.io/pypi/v/sambvca-desktop?label=PyPI&color=306998)](https://pypi.org/project/sambvca-desktop/)
[![Windows, macOS and Linux](https://img.shields.io/badge/platforms-Windows%20%7C%20macOS%20%7C%20Linux-45566b)](#quick-start)
[![Tests on main](https://github.com/bgrabbet0/sambvca-desktop/actions/workflows/run_tests.yml/badge.svg?branch=main)](https://github.com/bgrabbet0/sambvca-desktop/actions/workflows/run_tests.yml?query=branch%3Amain)

Open an XYZ structure, choose the orientation in the molecular viewer, and
calculate buried volumes and steric maps locally. The app includes the
SambVca Fortran engine and a MeDuPhos example.

<p align="center">
  <a href="docs/screenshots/meduphos-viewer.png"><img src="docs/screenshots/meduphos-viewer.png" width="52%" alt="MeDuPhos in the molecular viewer with Pd1 at the sphere center and P2 and P7 defining the Z-axis"></a>
  <a href="docs/screenshots/meduphos-top.png"><img src="docs/screenshots/meduphos-top.png" width="45%" alt="MeDuPhos top surface with 50.3% buried volume in the northeast and southwest quadrants and 43.6% in the other two"></a>
</p>

**MeDuPhos** · [Molecular viewer](docs/screenshots/meduphos-viewer.png) ·
[Full-resolution steric map](docs/screenshots/meduphos-top.png)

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

Select **Literature example** and click **Calculate volume**. The MeDuPhos
example should give **47.0% buried volume**. Open **Steric map** to see how
the ligand fills the four quadrants.

To reproduce the fine contours shown here, load **Literature example**,
change **Settings → Mesh spacing (Å)** from `0.10` to `0.01`, then click
**Calculate volume**. The finer mesh takes longer to calculate.

![MeDuPhos topographic map with Pd1, P2 and P7 labels and the linked molecular viewer](docs/screenshots/meduphos-linked.png)

To match the labels, enable **Element symbols** and **Linked molecule**,
enter `Pd, P` in **Atoms (IDs or elements)** and press Enter. Hover over a
label to highlight the corresponding atom in the molecule.

### Make a map from your own structure

1. **Open the molecule.** Select **Open XYZ** and choose a single-frame XYZ
   file with coordinates in ångströms. Drag to rotate and scroll to zoom.
   Hover over an atom to see its element, number and coordinates.
2. **Set the orientation.** Choose **Sphere center** and click the metal or
   other reference point. For **Z-axis**, select the atom or group that
   defines the axis from the center. For **XZ-plane**, choose an off-axis
   atom to fix the rotation. Use **Look down Z** to check that positive X
   points right and positive Y points up. Rotating the camera only changes
   the view.
3. **Choose exclusions and settings.** Exclude the atoms you want to leave
   out of the volume, such as the metal and any spectator ligands. In
   **Settings**, check the sphere radius, mesh spacing, displacement, radii
   table, hydrogen exclusion, axis direction and surface output.
4. **Calculate and inspect.** Click **Calculate volume**. Open **Volumes**
   for the total, quadrants and octants. In **Steric map**, choose the top
   or bottom surface. Colours show signed Z heights in ångströms. Each
   corner percentage is the buried fraction of that quadrant.
5. **Save your work.** Use **Save map PNG** for the figure and **Save results
   ZIP** for the input, report, oriented coordinates and data files. Save
   before running another calculation or closing the app.

See the [step-by-step steric map tutorial](steric-map-tutorial.txt) for
guidance on choosing the center, axes, plane and exclusions.

<details>
<summary>Choose groups and place or edit dummy atoms</summary>

Click an atom in the molecule, then Ctrl-click to add or remove other
atoms in the same group. You can also type atom numbers or assign selected
rows from **Atom coordinates**. The viewer uses
[Jmol element colours](https://jmol.sourceforge.net/jscolors/). Atom numbers
distinguish sites of the same element. Bonds are inferred from distances
for display only.

Each orientation group uses the mean coordinates of its atoms. To reuse a
point, select an orientation role, choose the defining atoms and click
**Place centroid dummy**. Two ethylene carbons give the bond midpoint.
Selecting all atoms in a ring gives its geometric center.

The purple diamond marked `X` and a number becomes the selected reference.
Dummy atoms appear in the exported XYZ and calculator exclusions and
contribute no steric volume. Use **Edit / remove…** to change the defining
atoms or delete a dummy. Editing updates dependent centroids. Removing a
dummy updates later numbers and selections. Recalculate to update the map.

</details>

<details>
<summary>Customise colours, atom labels and sphere outlines</summary>

**Palette** changes the surface colours and height scale. **Show raw grid**
shows individual voxel columns. For the standard 3.5 Å sphere, contours are
spaced 0.5 Å apart. The viewer shows the oriented axes and the XY and XZ
circles through the sphere.

- **Calculation sphere** outlines the integration disk. **Atom spheres**
  shows projected atomic radii clipped to that disk. Dashed rings identify
  excluded atoms.
- **Element symbols** shows elements and original XYZ numbers, including
  excluded metals. Choose **Frame atoms**, **Heavy atoms** (all except H)
  or **All atoms**, or enter atom IDs or elements such as `Pd, P` and press Enter.
- To select individual atoms, open **Structure → Map overlays** or click
  **Pick in molecule**. Choose **Symbols**, **Atom spheres** or **Both**.
  Click atoms to toggle them. Mint marks symbol picks and orange marks
  sphere picks. Use **Undo** to reverse the last change and **View steric map**
  to return. You can also select atoms before calculating. **Viewer picks**
  restores the selections after using another filter.
- With **Element symbols** and **Linked molecule** enabled, hover over a
  label to highlight its atom in the molecule. Drag overlapping labels
  apart. The PNG includes the selected overlays and leader lines.
  **Reset label positions** restores the current surface's layout.
- Use **Save preset** and **Load preset** to reuse the palette, surface,
  grid mode, sphere and symbol visibility, and linked view. Selections and
  label positions stay with each complex. Use the same sphere radius to
  compare absolute heights by colour.

</details>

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

## Credits and citation

SambVca Desktop uses Luigi Cavallo's SambVca engine and Jackson Burns's
[py2sambvca](https://github.com/JacksonBurns/py2sambvca) Python interface.
Please follow the [SambVca citation guidelines](https://www.molnac.unisa.it/OMtools/sambvca2.1/help/help.html)
when publishing results. The Python interface can be cited as Burns, J.
*py2sambvca*. Figshare, 2020. [DOI 10.6084/m9.figshare.12846707](https://figshare.com/articles/software/py2sambvca/12846707).

## Further documentation

[Desktop development](DEVELOPMENT.md) · [Using py2sambvca in Python](PY2SAMBVCA.md)
