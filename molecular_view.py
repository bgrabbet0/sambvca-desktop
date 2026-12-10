"""Orthographic XYZ viewer. Camera motion never changes the calculation frame."""

import itertools
import math
import tkinter as tk
from collections import defaultdict
from tkinter import ttk

import numpy as np

from desktop_calculation import orientation_frame


COLORS = {"H": "#e2e8ec", "C": "#58636d", "N": "#4278ce", "O": "#d85050", "F": "#81b675",
          "Cl": "#5da566", "Br": "#9f5e45", "I": "#986bb6", "P": "#de9647", "S": "#ddbf58",
          "Se": "#c78447", "Fe": "#bc7450", "Si": "#b29278"}
# Connectivity is a distance-based drawing aid. It is never passed to SambVca.
RADII = {"H": .31, "B": .85, "C": .76, "N": .71, "O": .66, "F": .57, "Si": 1.11,
         "P": 1.07, "S": 1.05, "Cl": 1.02, "Br": 1.2, "I": 1.39, "Se": 1.2}
ROLE_COLORS = ("#ffc96b", "#72c1ff", "#fd9de2", "#fc816e")
OVERLAY_COLORS = ("#62e3bd", "#ffae6e")


def infer_bonds(atoms):
    cells = defaultdict(list)
    bonds = []
    for i, (symbol, *point) in enumerate(atoms):
        if symbol == "X":
            continue
        cell = tuple(math.floor(v / 3.5) for v in point)
        for offset in itertools.product((-1, 0, 1), repeat=3):
            neighbor = tuple(a + b for a, b in zip(cell, offset))
            for other in cells.get(neighbor, ()):
                limit = 1.2 * (RADII.get(symbol, 1.45) + RADII.get(atoms[other][0], 1.45))
                if 0.1 < math.dist(point, atoms[other][1:]) <= limit:
                    bonds.append((other, i))
        cells[cell].append(i)
    return bonds


class MolecularView(ttk.Frame):
    def __init__(self, parent, pick=None):
        super().__init__(parent)
        self.pick = pick
        self.atoms = []
        self.groups = [[], [], [], []]
        self.overlay_groups = None
        self.highlighted = None
        self.frame = None
        self.canvas = tk.Canvas(self, width=320, height=235, highlightthickness=0, bg="#192731")
        self.canvas.pack(fill="both", expand=True)
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", pady=(5, 0))
        self.map_button = ttk.Button(toolbar, text="Look down Z", command=self.align, state="disabled")
        self.map_button.pack(side="left")
        ttk.Button(toolbar, text="Fit", command=self.reset).pack(side="left", padx=4)
        self.show_h = tk.BooleanVar(value=True)
        ttk.Checkbutton(toolbar, text="Show H", variable=self.show_h, command=self.draw).pack(side="left")
        self.info = tk.StringVar(value="Drag to rotate · Scroll to zoom")
        ttk.Label(self, textvariable=self.info).pack(anchor="w")
        self.canvas.bind("<Configure>", lambda _: self.draw())
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.canvas.bind("<Motion>", self.hover)
        self.canvas.bind("<MouseWheel>", lambda e: self.zoom_by(1.15 if e.delta > 0 else 1/1.15))
        self.canvas.bind("<Button-4>", lambda _: self.zoom_by(1.15))
        self.canvas.bind("<Button-5>", lambda _: self.zoom_by(1/1.15))
        self.reset()

    def set_atoms(self, atoms):
        self.atoms = atoms
        self.highlighted = None
        self.coords = np.asarray([atom[1:] for atom in atoms])
        self.center = self.coords.mean(axis=0)
        self.extent = max(1.0, np.linalg.norm(self.coords - self.center, axis=1).max())
        self.bonds = infer_bonds(atoms)
        self.frame = None
        self.info.set("Drag to rotate · Scroll to zoom")
        self.reset()

    def set_frame(self, groups, radius, positive_z, displacement):
        self.groups = groups
        self.frame = None
        try:
            self.radius = float(radius)
            disp = float(displacement)
            if (self.atoms and all(groups[:3]) and math.isfinite(self.radius)
                    and self.radius > 0 and math.isfinite(disp)):
                origin, axes = orientation_frame(self.atoms, groups, positive_z, disp)
                self.frame = np.array(origin), np.array(axes)
        except ValueError:
            pass  # Partial edits and collinear picks have no orientation preview.
        self.map_button.state(["!disabled" if self.frame is not None else "disabled"])
        self.draw()

    def append_dummy(self, atoms):
        # A centroid is inside the existing structure and introduces no bonds.
        # Keep the camera position, zoom and center as the user placed them.
        self.atoms = atoms
        self.coords = np.vstack((self.coords, atoms[-1][1:]))
        self.draw()

    def reset(self):
        self.camera = np.eye(3)
        self.zoom = 1
        self.draw()

    def align(self):
        if self.frame is not None:
            self.camera = self.frame[1].copy()
            self.draw()

    def zoom_by(self, factor):
        self.zoom = min(7, max(.3, self.zoom * factor))
        self.draw()

    def press(self, event):
        self.start = self.last = (event.x, event.y)
        self.dragged = False

    def drag(self, event):
        if not self.dragged and math.dist(self.start, (event.x, event.y)) <= 4:
            return
        self.dragged = True
        yaw, pitch = (event.x - self.last[0]) * .012, (event.y - self.last[1]) * .012
        self.last = (event.x, event.y)
        cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
        rotation = np.array(((cy, 0, sy), (sp*sy, cp, -sp*cy), (-cp*sy, sp, cp*cy)))
        self.camera = rotation @ self.camera
        self.draw()

    def hit(self, x, y):
        for item in reversed(self.canvas.find_overlapping(x, y, x, y)):
            for tag in self.canvas.gettags(item):
                if tag.startswith("atom-"):
                    return int(tag[5:])
        return None

    def release(self, event):
        atom = self.hit(event.x, event.y)
        if self.pick is not None and atom and not self.dragged:
            self.pick(atom, bool(event.state & 4))

    def highlight(self, atom):
        if atom != self.highlighted:
            self.highlighted = atom
            self.draw()

    def hover(self, event):
        atom = self.hit(event.x, event.y)
        if atom:
            symbol, x, y, z = self.atoms[atom-1]
            self.info.set(f"{symbol} {atom}    ({x:.3f}, {y:.3f}, {z:.3f}) Å")
        else:
            self.info.set("Drag to rotate · Scroll to zoom")

    def project(self, points):
        projected = (points - self.center) @ self.camera.T
        projected[..., 0] = self.width/2 + self.scale * projected[..., 0]
        projected[..., 1] = self.height/2 - self.scale * projected[..., 1]
        return projected

    def draw(self):
        c = self.canvas
        c.delete("all")
        self.width, self.height = c.winfo_width(), c.winfo_height()
        if not self.atoms:
            c.create_text(self.width/2, self.height/2, text="Open an XYZ structure to pick atoms",
                          fill="#cfdae0", font=("Segoe UI", 12))
            return
        self.scale = .43 * min(self.width, self.height) * self.zoom / self.extent
        positions = self.project(self.coords)
        visible = [self.show_h.get() or a[0] != "H" for a in self.atoms]
        if self.frame is not None:
            origin, axes = self.frame
            for second, color in ((1, "#579496"), (2, "#987fa1")):
                angles = np.linspace(0, 2*np.pi, 81)[:, None]
                ring = origin + self.radius * (np.cos(angles)*axes[0] + np.sin(angles)*axes[second])
                c.create_line(*self.project(ring)[:, :2].ravel(), fill=color, dash=(3, 3))
        for i, j in self.bonds:
            if visible[i] and visible[j]:
                c.create_line(*positions[i, :2], *positions[j, :2], fill="#82929c",
                              width=max(1, min(5, self.scale*.09)))
        for i in np.argsort(positions[:, 2]):
            if not visible[i]:
                continue
            x, y, _ = positions[i]
            symbol = self.atoms[i][0]
            r = max(3, min(22, self.scale * (.21 if symbol == "H" else .34)))
            tag = f"atom-{i+1}"
            if symbol == "X":
                c.create_polygon(x, y-r, x+r, y, x, y+r, x-r, y, fill="#702b88",
                                 outline="#f6caff", width=2, tags=tag)
            else:
                c.create_oval(x-r, y-r, x+r, y+r, fill=COLORS.get(symbol, "#88b6ae"),
                              outline="#bac7cb", tags=tag)
            ring = r
            rings = (zip(self.groups, ROLE_COLORS) if self.overlay_groups is None
                     else zip(self.overlay_groups, OVERLAY_COLORS))
            for group, color in rings:
                if i+1 in group:
                    ring += 2
                    c.create_oval(x-ring, y-ring, x+ring, y+ring, outline=color, width=2, tags=tag)
            if ring > r or symbol == "X":
                c.create_text(x+ring+2, y-ring, text=f"{symbol}{i+1}", fill="white", anchor="w", tags=tag)
        if self.frame is not None:
            base = self.project(origin)[:2]
            for axis, name, color in zip(axes, "XYZ", ("#ffa697", "#97e2b1", "#85caff")):
                end = self.project(origin + self.radius * axis)[:2]
                c.create_line(*base, *end, fill=color, arrow="last", width=2)
                c.create_text(end[0]+7, end[1]-6, text=name, fill=color)
        if self.highlighted is not None:
            i = self.highlighted - 1
            x, y = positions[i, :2]
            r = max(6, min(25, self.scale * .34 + 4))
            c.create_oval(x-r, y-r, x+r, y+r, outline="#fff590", width=3)
            c.create_text(x, y-r-8, text=f"{self.atoms[i][0]}{i+1}", fill="#fff590",
                          font=("Segoe UI", 10, "bold"))
