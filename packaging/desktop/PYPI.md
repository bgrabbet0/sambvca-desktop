# SambVca Desktop

Open an XYZ structure, choose the orientation in the molecular viewer, and
calculate buried volumes and steric maps locally. The package includes the
Fortran engine and a MeDuPhos example.

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed,
run this command in a graphical desktop session.

```sh
uvx sambvca-desktop
```

Wheels are available for Windows x64, macOS 15+ (Apple silicon and Intel),
and Linux x86-64 with glibc. The GUI requires Python 3.13 or later with Tk.
If your Python lacks Tk, try `uvx --managed-python --python 3.13 sambvca-desktop`.

See the [project README](https://github.com/bgrabbet0/sambvca-desktop#readme)
for the tutorial, citations, software licence and terms for the bundled
[MeDuPhos coordinates](https://doi.org/10.1021/acs.organomet.6b00371.s002)
([CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)).
