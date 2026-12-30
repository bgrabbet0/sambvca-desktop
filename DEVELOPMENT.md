# SambVca Desktop development

[Desktop installation and user guide](README.md) · [Python library reference](PY2SAMBVCA.md)

Run these commands from the repository root. For local desktop development,
use Python 3.13 with Tk and a graphical session. The desktop builds bundle
the engine compiled from [test/sambvca21.f](test/sambvca21.f).

## Run the GUI from source

Install the dependencies in a Python environment for this checkout.

```sh
python -m pip install numpy matplotlib==3.10.9
```

The app looks for the engine beside `sambvca_desktop.py`. On Windows you
can copy `sambvca21.exe` from an existing installation. To compile locally,
put GNU Fortran on PATH and use the command for your platform.

**Windows x64 (PowerShell)**

```powershell
gfortran -O2 -static -o sambvca21.exe test/sambvca21.f
```

**macOS or Linux**

```sh
gfortran -O2 -o sambvca21.x test/sambvca21.f
```

Launch the GUI or run the desktop regression suite.

```sh
python sambvca_desktop.py
python -m unittest -v desktop_tests
```

The [installed wheel test](packaging/desktop/check_wheel.py) checks the
bundled engine, example and tutorial. It runs MeDuPhos, verifies 47.0%
buried volume and the quadrant values, and exports a PNG.

## Build a wheel from source

The build targets are Windows x64, macOS 15 or later on Apple silicon and
Intel, and Linux x86-64. Install [uv](https://docs.astral.sh/uv/getting-started/installation/)
and GNU Fortran, then build a wheel for the current host.

```sh
uv run --python 3.13 python packaging/desktop/build_wheel.py
```

The `Verify Desktop Release` workflow builds the Linux wheel with manylinux
and auditwheel. On each platform it checks the package metadata, tests
`uvx sambvca-desktop` against local packages, and verifies Jmol colours,
the MeDuPhos calculation and PNG export in a fresh installation.

## Rebuild the desktop installer

On 64-bit Windows, use 64-bit Python 3.13 with Tk, cx-Freeze 8.7.4 and a
MinGW-w64 `gfortran` toolchain on PATH. From this directory in a build environment, run

```powershell
python -m pip install cx-Freeze==8.7.4 matplotlib==3.10.9 numpy
python build_desktop.py bdist_msi
```

The build compiles the bundled Fortran source and creates the MSI in `dist`.
The desktop edition handles parallel and antiparallel axes in the rotation routine
and keeps quadrant and octant results in independent dictionaries.

## Preparing a desktop release

1. Update `VERSION` in [`desktop_version.py`](desktop_version.py). Optionally
   add release notes in `packaging/desktop/notes/vX.Y.Z.md`.
2. Commit the changes and push a matching `vX.Y.Z` tag. The tag is public immediately.
3. After all four platforms pass, the [release workflow](.github/workflows/desktop_release.yml)
   creates a GitHub draft with the Windows installer and four wheels. Review
   the draft and publish it manually.
4. Update the [README download links](README.md#manual-downloads) to match
   the published filenames.

Pull requests and manual workflow runs only build and test the packages.

## Publishing the desktop wheels to PyPI

Publishing a stable GitHub release starts [Publish SambVca Desktop to PyPI](.github/workflows/publish-pypi.yml).
It checks the four attached wheels against the tagged version and records
their SHA-256 hashes. Compare them with the tag build's summary, then use
**Review deployments** in GitHub Actions to approve the `pypi` job when ready.
Only that job can request a PyPI publishing token. The MSI stays on GitHub.
Drafts and prereleases do not upload packages.

After publication, check the [PyPI files](https://pypi.org/project/sambvca-desktop/#files)
against the GitHub release. From outside the checkout, run
`uvx sambvca-desktop --version` and follow the [first-run check](README.md#first-run).
