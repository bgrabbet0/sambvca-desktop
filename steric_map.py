"""Plot SambVca's signed top and bottom surface heights in its XY frame."""

import json
import math
import os
import tkinter as tk
from pathlib import Path
from tempfile import NamedTemporaryFile
from tkinter import filedialog, messagebox, ttk

import numpy as np
from matplotlib import patheffects
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.figure import Figure
from matplotlib.patches import Circle
from desktop_calculation import read_xyz
from molecular_view import MolecularView
from map_labels import MapLabels


# Samples from the 28 swatches in the shared height legend of Falivene et al.,
# Organometallics 2016, 35, 2286-2293, Figure 6 (10.1021/acs.organomet.6b00371).
HEIGHT_COLORS = ListedColormap([
    "#2c2c72", "#283a8f", "#354a9c", "#3a54a2", "#3b54a3", "#3e5ca8", "#416cb2",
    "#4687c8", "#42b4e7", "#58c8e3", "#70c9bd", "#79c6a3", "#82c787", "#92cb6b",
    "#a7ce4b", "#bcd42f", "#d5dd26", "#f3ea20", "#fcce0c", "#f8a71a", "#f48420",
    "#f06224", "#ed4425", "#ec2c26", "#d82128", "#aa1f25", "#7f1519", "#610c0f",
], name="steric_height")
PALETTES = {"Topographic": HEIGHT_COLORS, "Viridis": "viridis", "Cividis": "cividis",
            "Cool to warm": "coolwarm", "Grayscale": "Greys"}
ATOM_GROUPS = ("Frame atoms", "Heavy atoms", "All atoms")
VIEWER_PICKS = "Viewer picks"


def select_map_atoms(atoms, model, selection):
    """Return original one-based XYZ IDs, including excluded reference atoms."""
    selection = selection.strip()
    if selection == "Frame atoms":
        return sorted(set(model.sphere_center_atom_ids + model.z_ax_atom_ids + model.xz_plane_atoms_ids))
    if selection == "Heavy atoms":
        return [i for i, atom in enumerate(atoms, 1) if atom[0] not in ("H", "X")]
    if selection == "All atoms":
        return list(range(1, len(atoms) + 1))
    ids = set()
    for token in selection.replace(",", " ").split():
        if token.isascii() and token.isdecimal() and 1 <= int(token) <= len(atoms):
            ids.add(int(token))
        else:
            matches = [i for i, atom in enumerate(atoms, 1) if atom[0] == token.capitalize()]
            if not matches:
                raise ValueError(f"No atom matches “{token}”. Use an element or an XYZ atom number.")
            ids.update(matches)
    return sorted(ids)


def surface_grid(path, radius):
    # The Fortran writer loops over X first and Y second, with no row separators.
    # It writes fixed-width fields, which can touch for large negative values.
    heights = np.fromiter((float(line[16:24]) for line in path.read_text().splitlines()), dtype=float)
    size = math.isqrt(heights.size)
    if not size or size * size != heights.size:
        raise ValueError("The surface file has an incomplete XY grid.")
    grid = heights.reshape(size, size).T
    # Unoccupied columns contain +/-2R rounded to two decimal places.
    return np.ma.masked_where(abs(grid) > radius + .005, grid)


class StericMap(ttk.Frame):
    def __init__(self, parent, pick_in_viewer):
        super().__init__(parent, padding=8)
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x")
        self.side = tk.StringVar(value="Top")
        for side in ("Top", "Bottom"):
            ttk.Radiobutton(toolbar, text=f"{side} surface", variable=self.side, value=side,
                            command=self.draw).pack(side="left", padx=4)
        self.raw = tk.BooleanVar(value=False)
        ttk.Checkbutton(toolbar, text="Show raw grid", variable=self.raw, command=self.draw).pack(side="left", padx=12)
        ttk.Label(toolbar, text="Palette").pack(side="left")
        self.palette = tk.StringVar(value="Topographic")
        palette_menu = ttk.Combobox(toolbar, state="readonly", values=tuple(PALETTES), width=12,
                                    textvariable=self.palette)
        palette_menu.pack(side="left", padx=4)
        palette_menu.bind("<<ComboboxSelected>>", lambda _: self.draw())
        ttk.Button(toolbar, text="Save map PNG…", command=self.save).pack(side="right")
        self.pick_button = ttk.Button(toolbar, text="Pick in molecule…", command=pick_in_viewer)
        self.pick_button.pack(side="right", padx=4)
        overlays = ttk.Frame(self)
        overlays.pack(fill="x", pady=(5, 0))
        self.sphere = tk.BooleanVar(value=True)
        self.atom_rings = tk.BooleanVar(value=False)
        self.symbols = tk.BooleanVar(value=False)
        for label, var in (("Calculation sphere", self.sphere), ("Atom spheres", self.atom_rings),
                           ("Element symbols", self.symbols)):
            ttk.Checkbutton(overlays, text=label, variable=var, command=self.draw).pack(side="left", padx=3)
        ttk.Label(overlays, text="Atoms (IDs or elements)").pack(side="left", padx=(12, 3))
        self.selection = tk.StringVar(value=ATOM_GROUPS[0])
        atom_menu = ttk.Combobox(overlays, values=(*ATOM_GROUPS, VIEWER_PICKS), width=15, textvariable=self.selection)
        atom_menu.pack(side="left")
        for event in ("<<ComboboxSelected>>", "<Return>", "<FocusOut>"):
            atom_menu.bind(event, lambda _: self.draw())
        display = ttk.Frame(self)
        display.pack(fill="x", pady=(4, 0))
        self.linked = tk.BooleanVar(value=True)
        ttk.Checkbutton(display, text="Linked molecule", variable=self.linked, command=self.draw).pack(side="left")
        ttk.Button(display, text="Reset label positions", command=self.reset_labels).pack(side="left", padx=4)
        ttk.Button(display, text="Save preset…", command=self.save_preset).pack(side="right")
        ttk.Button(display, text="Load preset…", command=self.load_preset).pack(side="right", padx=4)
        self.overlay_message = tk.StringVar()
        ttk.Label(self, textvariable=self.overlay_message).pack(anchor="w")
        plot_area = ttk.Frame(self)
        plot_area.pack(fill="both", expand=True)
        self.preview = MolecularView(plot_area)
        self.preview.canvas.configure(width=250, height=150)
        self.preview_source = None
        self.figure = Figure(figsize=(5, 3.5), dpi=90, layout="constrained")
        self.chart = FigureCanvasTkAgg(self.figure, master=plot_area)
        self.chart.get_tk_widget().pack(fill="both", expand=True)
        self.labels = MapLabels(self.chart, self.highlight_atom)
        self.job = None
        self.picks_changed = False
        self.bind("<Map>", lambda _: self.draw() if self.picks_changed else None)

    def set_job(self, job, name, viewer_picks=None):
        self.job = job
        self.name = name
        self.grids = {}
        self.atoms = None
        self.viewer_picks = viewer_picks or (frozenset(), frozenset())
        self.selection.set(VIEWER_PICKS if viewer_picks is not None else ATOM_GROUPS[0])
        self.labels.clear_artists()
        self.labels.offsets.clear()
        self.preview_source = None
        self.preview.pack_forget()
        self.figure.clear()
        if job is not None:
            self.draw()

    def draw(self):
        self.picks_changed = False
        if self.job is None:
            return
        self.labels.clear_artists()
        radius = self.job.wrapper.sphere_radius
        mesh = self.job.wrapper.mesh_size
        side = self.side.get()
        suffix = "TopSurface" if side == "Top" else "BotSurface"
        path = self.job.folder / f"py2sambvca_input-{suffix}.dat"
        self.figure.clear()
        ax = self.figure.subplots()
        try:
            if side not in self.grids:
                self.grids[side] = surface_grid(path, radius)
            grid = self.grids[side]
        except (ValueError, OSError) as exc:
            ax.text(.5, .5, f"Could not read the surface grid.\n{exc}", ha="center",
                    va="center", transform=ax.transAxes, wrap=True)
            self.chart.draw_idle()
            return
        coords = np.arange(grid.shape[0]) * mesh - radius
        levels = np.linspace(-radius, radius, 15)
        palette = self.palette.get()
        cmap = PALETTES[palette]
        scale = {"vmin": -radius, "vmax": radius}
        ticks = levels[1:-1:2]
        if palette == "Topographic":
            # Keep full quarter-angstrom bands around zero, with partial bands
            # at the ends for radii that are not multiples of 0.25 Å.
            quarter = np.arange(-math.ceil(4 * radius), math.ceil(4 * radius) + 1) / 4
            levels = np.r_[-radius, quarter[abs(quarter) < radius], radius]
            midpoints = (levels[:-1] + levels[1:]) / 2
            cmap = ListedColormap(HEIGHT_COLORS((midpoints + radius) / (2 * radius)),
                                  name=HEIGHT_COLORS.name)
            scale = {"norm": BoundaryNorm(levels, cmap.N, clip=True)}
            tick_step = max(1, math.ceil(radius / 4))
            ticks = np.arange(-math.floor(radius / tick_step), math.floor(radius / tick_step) + 1) * tick_step
        if self.raw.get():
            lo, hi = coords[0] - mesh/2, coords[-1] + mesh/2
            img = ax.imshow(grid, extent=(lo, hi, lo, hi), origin="lower", interpolation="nearest",
                            cmap=cmap, **scale)
        else:
            # Only interpolate adjacent valid samples. Leave gaps in the surface open.
            img = ax.contourf(coords, coords, grid.clip(-radius, radius), levels=levels,
                              cmap=cmap, corner_mask=False, **scale)
            if grid.count():
                lines = levels[(levels > grid.min()) & (levels < grid.max())]
                if lines.size:
                    ax.contour(coords, coords, grid, levels=lines, colors="#243f42", linewidths=.5,
                               linestyles="solid", corner_mask=False)
        ax.set_aspect("equal")
        if self.sphere.get():
            ax.add_patch(Circle((0, 0), radius, fill=False, lw=1.1, edgecolor="#38494c", zorder=5))
        ax.axhline(0, color="#687e81", lw=.65, ls="--")
        ax.axvline(0, color="#687e81", lw=.65, ls="--")
        ax.set(xlim=(-radius, radius), ylim=(-radius, radius), xlabel="X (Å)", ylabel="Y (Å)",
               title=f"{self.name}  ·  {side.lower()} surface  ·  {self.job.wrapper.get_percent_buried_volume():.1f}% buried")
        model = self.job.wrapper
        self.overlay_message.set("")
        if self.atom_rings.get() or self.symbols.get():
            try:
                self.draw_atoms(ax, model)
            except (ValueError, OSError) as exc:
                self.overlay_message.set(str(exc))
        if self.linked.get() and self.symbols.get() and self.atoms is not None:
            if self.preview_source is not self.job:
                # This snapshot belongs to the plotted result, even if a different
                # XYZ has since been opened in the Structure tab.
                self.preview.set_atoms(self.atoms)
                self.preview.set_frame([model.sphere_center_atom_ids, model.z_ax_atom_ids,
                                        model.xz_plane_atoms_ids, []], radius, model.orient_z, model.displacement)
                self.preview.align()
                self.preview_source = self.job
            self.preview.pack(side="right", fill="y", before=self.chart.get_tk_widget())
        else:
            self.preview.pack_forget()
        percentages = model.get_quadrant_percent_buried_volume()
        for region, x, y in (("NW", .02, .98), ("NE", .98, .98), ("SW", .02, .02), ("SE", .98, .02)):
            ax.text(x, y, f"{region}\n{percentages[region]:.1f}%", transform=ax.transAxes,
                    ha="left" if x < .5 else "right", va="top" if y > .5 else "bottom",
                    fontsize=8, linespacing=1, bbox=dict(facecolor="white", edgecolor="none", pad=1, alpha=.9))
        self.figure.suptitle(
            f"Center {model.sphere_center_atom_ids}    "
            f"{'+' if model.orient_z else '−'}Z {model.z_ax_atom_ids}    XZ {model.xz_plane_atoms_ids}",
            fontsize=9, color="#42585a", wrap=True,
        )
        self.figure.colorbar(img, ax=ax, label="Surface Z (Å)", shrink=.88, ticks=ticks)
        self.chart.draw_idle()

    def draw_atoms(self, ax, model):
        if self.atoms is None:
            self.atoms = read_xyz(self.job.folder / "py2sambvca_input-rotated.xyz")
        if self.selection.get() == VIEWER_PICKS:
            symbol_ids, ring_ids = self.viewer_picks
        else:
            symbol_ids = ring_ids = set(select_map_atoms(self.atoms, model, self.selection.get()))
        ids = sorted(symbol_ids | ring_ids)
        radius = model.sphere_radius
        disk = Circle((0, 0), radius, transform=ax.transData)
        excluded = set(model.atoms_to_delete_ids or [])
        groups = {}
        halo = [patheffects.withStroke(linewidth=2.3, foreground="white")]
        for i in ids:
            symbol, x, y, _ = self.atoms[i-1]
            distance = math.hypot(x, y)
            omitted = i in excluded or (symbol == "H" and model.remove_H)
            if self.atom_rings.get() and i in ring_ids and symbol != "X":
                atom_radius = round(self.job.atom_radii[symbol.upper()], 2)
                if distance <= radius + atom_radius:
                    ring = Circle((x, y), atom_radius, fill=False, edgecolor="#25282b", lw=.9,
                                  ls="--" if omitted else "-", zorder=4, path_effects=halo)
                    ax.add_patch(ring)
                    ring.set_clip_path(disk)
            if self.symbols.get() and i in symbol_ids and distance <= radius + 1e-5:
                groups.setdefault((x, y), []).append(i)
        for (x, y), atom_ids in groups.items():
            ax.plot(x, y, marker="o", ms=3, color="#242627", markeredgecolor="white", mew=.6, zorder=6)
            right = x <= .75 * radius
            for row, i in enumerate(atom_ids):
                key = (self.side.get(), i)
                dy = 3 + 11*row if y < .75*radius else -9 - 11*row
                offset = self.labels.offsets.get(key, (3 if right else -3, dy))
                label = ax.annotate(f"{self.atoms[i-1][0]}{i}", (x, y), xytext=offset,
                                    textcoords="offset points", ha="left" if right else "right", fontsize=8,
                                    color="#16191a", path_effects=halo, zorder=7,
                                    arrowprops=dict(arrowstyle="-", color="#3a464a", lw=.85, shrinkB=1))
                label.arrow_patch.set_visible(key in self.labels.offsets or row > 0)
                label.set_in_layout(False)
                self.labels.artists[key] = label
        if ids:
            if self.labels.artists:
                self.overlay_message.set("Drag a label to move it." + (" Hover to locate its atom in the molecule."
                                         if self.linked.get() else ""))
            else:
                self.overlay_message.set("Atom spheres project onto XY. Dashed rings indicate excluded atoms."
                                         if self.atom_rings.get() else "No selected centers project inside the XY disk.")
        elif self.selection.get() == VIEWER_PICKS:
            self.overlay_message.set("No viewer picks. Choose Pick in molecule to select atoms.")
        else:
            self.overlay_message.set("Choose a group or enter atom IDs or elements, e.g. Pd, P or 1, 2, 7.")

    def highlight_atom(self, atom):
        if self.preview.winfo_manager():
            self.preview.highlight(atom)

    def reset_labels(self):
        side = self.side.get()
        self.labels.offsets = {k: v for k, v in self.labels.offsets.items() if k[0] != side}
        self.draw()

    def preset_controls(self):
        return {"surface": self.side, "palette": self.palette, "raw_grid": self.raw, "sphere": self.sphere,
                "atom_spheres": self.atom_rings, "element_symbols": self.symbols, "linked_molecule": self.linked}

    def save_preset(self):
        filename = filedialog.asksaveasfilename(parent=self, title="Save display preset", defaultextension=".json",
                                                filetypes=[("Display presets", "*.json")])
        if not filename:
            return
        data = {"format": "sambvca-display-v1", "display": {k: v.get() for k, v in self.preset_controls().items()}}
        staging = None
        try:
            with NamedTemporaryFile(mode="w", dir=Path(filename).parent, delete=False, encoding="utf-8") as f:
                staging = Path(f.name)
                json.dump(data, f, indent=2)
            os.replace(staging, filename)
        except OSError as exc:
            messagebox.showerror("Could not save preset", str(exc), parent=self)
        finally:
            if staging is not None:
                staging.unlink(missing_ok=True)

    def load_preset(self):
        filename = filedialog.askopenfilename(parent=self, title="Load display preset",
                                              filetypes=[("Display presets", "*.json")])
        if not filename:
            return
        controls = self.preset_controls()
        try:
            data = json.loads(Path(filename).read_text(encoding="utf-8-sig"))
            if not isinstance(data, dict) or data.get("format") != "sambvca-display-v1":
                raise ValueError("Choose a SambVca Desktop display preset.")
            style = data.get("display")
            if (not isinstance(style, dict) or style.keys() != controls.keys()
                    or style["surface"] not in ("Top", "Bottom") or style["palette"] not in tuple(PALETTES)
                    or any(type(style[k]) is not bool for k in controls if k not in ("surface", "palette"))):
                raise ValueError("The preset has missing or invalid display settings.")
        except (OSError, ValueError) as exc:
            messagebox.showerror("Could not load preset", str(exc), parent=self)
            return
        for key, var in controls.items():
            var.set(style[key])
        self.draw()

    def save(self):
        name = filedialog.asksaveasfilename(defaultextension=".png",
                                            initialfile=f"{self.name}-{self.side.get().lower()}.png",
                                            filetypes=[("PNG image", "*.png")])
        if name:
            try:
                self.figure.savefig(name, dpi=220, bbox_inches="tight")
            except (OSError, ValueError) as exc:
                messagebox.showerror("Could not save map", str(exc), parent=self)
