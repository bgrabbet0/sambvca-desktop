"""Desktop regression checks. Run with the desktop dependencies and compiled engine."""

import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
from matplotlib.backend_bases import MouseEvent
from matplotlib.text import Text

from desktop_calculation import Calculation, EXAMPLE, centroid, orientation_frame, read_xyz, selections
from molecular_view import MolecularView, infer_bonds
from sambvca_desktop import Desktop
from steric_map import HEIGHT_COLORS, PALETTES, surface_grid


NHC_FIXTURE = Path(__file__).parent / "test/data/nhc.xyz"


def load_nhc_fixture(app):
    app.load(NHC_FIXTURE)
    for var, value in zip(app.roles, ("22", "5", "1", "")):
        var.set(value)
    app.flags[1].set(1)


class FrameTests(unittest.TestCase):
    def test_dummy_alignment_and_exclusion(self):
        atoms = read_xyz(EXAMPLE)
        for source in ([2, 7], [3, 11, 12, 13, 14, 8]):
            expected = np.mean([atoms[i-1][1:] for i in source], axis=0)
            point = centroid(atoms, source)
            np.testing.assert_allclose(point, expected)
            sites = atoms + [("X", *point)]
            self.assertEqual(infer_bonds(atoms), infer_bonds(sites))
            for role in range(3):
                with self.subTest(source=source, role=role):
                    base = [[1], [3], [2], [1, 22, 23]]
                    base[role] = source
                    virtual = base.copy()
                    virtual[role] = [len(sites)]
                    options = dict(orient_z=0, displacement=.25)
                    original = Calculation(atoms, base, options)
                    self.addCleanup(original.close)
                    dummy = Calculation(sites, virtual, options)
                    self.addCleanup(dummy.close)
                    for job in (original, dummy):
                        job.process.wait(timeout=10)
                    self.assertEqual(original.results(), dummy.results())
                    self.assertIn(len(sites), dummy.wrapper.atoms_to_delete_ids)
                    for side in ("Top", "Bot"):
                        path = f"py2sambvca_input-{side}Surface.dat"
                        self.assertEqual((original.folder/path).read_bytes(), (dummy.folder/path).read_bytes())

    def test_preview_matches_engine(self):
        atoms = read_xyz(NHC_FIXTURE)
        groups = selections(atoms, ["21,22", "5", "1 3", "22"])
        for positive in (0, 1):
            job = Calculation(atoms, groups, dict(orient_z=positive, displacement=.45))
            try:
                job.process.wait(timeout=10)
                job.results()
                origin, axes = orientation_frame(atoms, groups, positive, .45)
                coords = np.array([a[1:] for a in atoms])
                expected = (coords - origin) @ np.asarray(axes).T
                rotated = np.loadtxt(job.folder / "py2sambvca_input-rotated.xyz",
                                     skiprows=2, usecols=(1, 2, 3))
                np.testing.assert_allclose(rotated, expected, atol=.0001)
            finally:
                job.close()

    def test_antiparallel_axes(self):
        for z, x in ((1, 1), (-1, 1), (1, -1)):
            atoms = [("Pd", 0, 0, 0), ("C", 0, 0, z), ("N", x, 0, 0)]
            job = Calculation(atoms, [[1], [2], [3], [1]], {})
            try:
                job.process.wait(timeout=10)
                self.assertEqual(job.results()[0]["percent_buried_volume"], 24.8)
            finally:
                job.close()

    def test_incomplete_and_collinear_selections(self):
        atoms = [("C", i, 0, 0) for i in range(3)]
        for roles in (["1", "2", "3", ""], ["1", "1", "3", ""], ["", "2", "3", ""],
                      ["1", "2", "4", ""], ["1,1", "2", "3", ""]):
            with self.assertRaises(ValueError):
                selections(atoms, roles)

    def test_map_axis_order_and_empty_cells(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "grid.dat"
            rows = [(0, 0, -4), (0, 1, .9), (1, 0, -.5), (1, 1, 1.5)]
            path.write_text("".join(f"{x:8.2f}{y:8.2f}{z:8.2f}\n" for x, y, z in rows))
            grid = surface_grid(path, 2)
            self.assertTrue(grid.mask[0, 0])
            self.assertEqual(grid[1, 0], .9)
            self.assertEqual(grid[0, 1], -.5)


class DesktopTests(unittest.TestCase):
    def test_jmol_element_colors_in_viewer(self):
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        viewer = MolecularView(root)
        viewer.set_atoms([
            ("Fe", 0.0, 0.0, 0.0),
            ("Pd", 2.0, 0.0, 0.0),
            ("Au", 4.0, 0.0, 0.0),
            ("Pd", 6.0, 0.0, 0.0),
            ("X", 3.0, 0.0, 0.0),
        ])
        for atom_id, expected in enumerate(("#e06633", "#006985", "#ffd123", "#006985", "#702b88"), 1):
            with self.subTest(atom=atom_id):
                atom = viewer.canvas.find_withtag(f"atom-{atom_id}")[0]
                self.assertEqual(viewer.canvas.itemcget(atom, "fill"), expected)

    def test_edit_and_remove_centroids(self):
        root = tk.Tk()
        app = Desktop(root)
        root.geometry("+10000+10000")
        self.addCleanup(app.close)
        app.paper_btn.invoke()
        app.active_role.set(1)
        app.place_dummy()  # X52 from P2 and P7
        app.roles[2].set("52, 3")
        app.active_role.set(2)
        app.place_dummy()  # X53 depends on X52
        app.revise_dummy(52, "4, 5")
        np.testing.assert_allclose(app.atoms[51][1:], centroid(app.atoms, [4, 5]))
        np.testing.assert_allclose(app.atoms[52][1:], centroid(app.atoms, [52, 3]))
        with self.assertRaises(ValueError):
            app.revise_dummy(52, "53, 2")
        with self.assertRaises(ValueError):
            app.revise_dummy(52, None)
        self.assertEqual(app.dummy_sources[52], [4, 5])
        app.revise_dummy(53, "2, 3, 4")
        app.overlay_picks = (frozenset({52, 53}), frozenset({2, 53}))
        app.revise_dummy(52, None)
        self.assertEqual(app.roles[1].get(), "")
        self.assertEqual(app.roles[2].get(), "52")
        self.assertEqual(app.overlay_picks, ({52}, {2, 52}))
        self.assertEqual(app.dummy_sources, {52: [2, 3, 4]})
        app.manage_btn.invoke()
        dialog = root.grab_current()
        self.assertEqual(dialog.title(), "Centroid dummy atoms")
        dialog.destroy()
        app.revise_dummy(52, None)
        self.assertEqual(len(app.atoms), 51)
        self.assertTrue(app.manage_btn.instate(["disabled"]))

    def test_place_centroid_from_orientation(self):
        root = tk.Tk()
        app = Desktop(root)
        root.geometry("+10000+10000")
        self.addCleanup(app.close)
        app.paper_btn.invoke()
        app.active_role.set(1)
        original = app.atoms
        app.roles[1].set("2")
        with patch("tkinter.messagebox.showerror") as warning:
            app.dummy_btn.invoke()
            warning.assert_called_once()
            self.assertIs(app.atoms, original)
        app.pick(7, True)
        app.dummy_btn.invoke()
        self.assertEqual(app.roles[1].get(), "52")
        np.testing.assert_allclose(app.atoms[-1][1:], np.mean([original[i-1][1:] for i in (2, 7)], axis=0))
        self.assertEqual(app.atom_table.item("52", "values")[1], "X")
        app.active_role.set(3)
        self.assertTrue(app.dummy_btn.instate(["disabled"]))
        app.run_btn.invoke()
        deadline = time.monotonic() + 15
        while app.pending and time.monotonic() < deadline:
            root.update()
            time.sleep(.02)
        self.assertEqual(app.metric.get(), "47.0% buried volume")
        chart = app.map_page
        chart.selection.set("X")
        chart.symbols.set(True)
        chart.atom_rings.set(True)
        chart.draw()
        self.assertEqual(set(chart.labels.artists), {("Top", 52)})
        self.assertEqual(len(chart.figure.axes[0].patches), 1)
        self.assertEqual(chart.preview.atoms[-1][0], "X")
        self.assertEqual(read_xyz(app.completed.folder / "structure.xyz"), app.atoms)
        app.paper_btn.invoke()
        self.assertEqual(len(app.atoms), 51)

    def test_hover_drag_and_preset(self):
        root = tk.Tk()
        app = Desktop(root)
        root.geometry("+10000+10000")
        self.addCleanup(app.close)

        def calculate():
            app.run_btn.invoke()
            deadline = time.monotonic() + 15
            while app.pending and time.monotonic() < deadline:
                root.update()
                time.sleep(.02)
            root.update()
        app.paper_btn.invoke()
        calculate()
        chart = app.map_page
        chart.palette.set("Cividis")
        chart.side.set("Bottom")
        chart.symbols.set(True)
        chart.selection.set("Pd, P")
        chart.draw()
        root.update()
        chart.chart.draw()
        key = ("Bottom", 1)
        label = chart.labels.artists[key]
        anchor = label.xy
        box = Text.get_window_extent(label, chart.chart.get_renderer())
        x, y = box.x0 + box.width/2, box.y0 + box.height/2

        def mouse(name, px, py, button=None):
            event = MouseEvent(name, chart.chart, px, py, button=button)
            chart.chart.callbacks.process(name, event)
        mouse("motion_notify_event", x, y)
        self.assertEqual(chart.preview.highlighted, 1)
        self.assertTrue(chart.preview.winfo_ismapped())
        mouse("button_press_event", x, y, 1)
        mouse("motion_notify_event", x+25, y+18, 1)
        mouse("button_release_event", x+25, y+18, 1)
        self.assertNotEqual(chart.labels.offsets[key], (3, 3))
        mouse("motion_notify_event", 0, 0)
        self.assertIsNone(chart.preview.highlighted)
        chart.draw()
        self.assertEqual(chart.labels.artists[key].xy, anchor)
        self.assertEqual(chart.labels.artists[key].get_position(), chart.labels.offsets[key])
        self.assertTrue(chart.labels.artists[key].arrow_patch.get_visible())
        with tempfile.TemporaryDirectory() as folder:
            preset = str(Path(folder) / "comparison.json")
            with patch("tkinter.filedialog.asksaveasfilename", return_value=preset):
                chart.save_preset()
            chart.reset_labels()
            self.assertFalse(chart.labels.artists[key].arrow_patch.get_visible())
            load_nhc_fixture(app)
            calculate()
            self.assertFalse(chart.labels.offsets)
            chart.palette.set("Viridis")
            chart.side.set("Top")
            chart.symbols.set(False)
            with patch("tkinter.filedialog.askopenfilename", return_value=preset):
                chart.load_preset()
                self.assertEqual(chart.palette.get(), "Cividis")
                self.assertEqual(chart.side.get(), "Bottom")
                self.assertTrue(chart.symbols.get())
                self.assertEqual(chart.selection.get(), "Frame atoms")
                # The NHC center and its Z reference project onto the same XY point.
                chart.chart.draw()
                center = chart.labels.artists["Bottom", 22]
                donor = chart.labels.artists["Bottom", 5]
                self.assertEqual(center.xy, donor.xy)
                self.assertNotEqual(center.get_position(), donor.get_position())
                for atom, artist in ((22, center), (5, donor)):
                    box = Text.get_window_extent(artist, chart.chart.get_renderer())
                    mouse("motion_notify_event", box.x0 + box.width/2, box.y0 + box.height/2)
                    self.assertEqual(chart.preview.highlighted, atom)
                Path(preset).write_text('{"format":"sambvca-display-v1","display":{}}')
                with patch("tkinter.messagebox.showerror") as error:
                    chart.load_preset()
                    error.assert_called_once()
                self.assertEqual(chart.palette.get(), "Cividis")

    def test_viewer_overlay_picks(self):
        root = tk.Tk()
        app = Desktop(root)
        root.geometry("+10000+10000")
        self.addCleanup(app.close)
        app.paper_btn.invoke()
        app.pick_modes.select(app.overlay_panel)
        root.update()
        viewer = app.viewer
        # Look down map Z to pick the separated Pd and P centers.
        viewer.align()
        viewer.show_h.set(False)
        viewer.draw()

        def click_atom(atom):
            x, y = np.round(viewer.project(viewer.coords)[atom-1, :2]).astype(int)
            self.assertEqual(viewer.hit(x, y), atom)
            for event in ("<ButtonPress-1>", "<ButtonRelease-1>"):
                viewer.canvas.event_generate(event, x=x, y=y)
        roles = [var.get() for var in app.roles]
        app.pick_target.set("Symbols")
        click_atom(1)
        app.pick_target.set("Atom spheres")
        # Use the coordinate table to select a phosphorus obscured by other atoms.
        app.atom_table.selection_set("2")
        app.assign_rows()
        self.assertEqual(app.overlay_picks, ({1}, {2}))
        app.run_btn.invoke()
        deadline = time.monotonic() + 15
        while app.pending and time.monotonic() < deadline:
            root.update()
            time.sleep(.02)
        chart = app.map_page

        def labels():
            return {t.get_text() for t in chart.figure.axes[0].texts if hasattr(t, "xy")}
        self.assertEqual(labels(), {"Pd1"})
        self.assertEqual(len(chart.figure.axes[0].patches), 2)
        result = app.completed
        chart.pick_button.invoke()
        root.update()
        app.pick_target.set("Both")
        click_atom(1)
        self.assertEqual(app.overlay_picks, ({1}, {1, 2}))
        click_atom(1)
        self.assertEqual(app.overlay_picks, (set(), {2}))
        app.clear_btn.invoke()
        self.assertFalse(any(app.overlay_picks))
        app.undo_btn.invoke()
        app.undo_btn.invoke()
        app.view_map_btn.invoke()
        root.update()
        self.assertEqual(app.tabs.select(), str(chart))
        self.assertEqual(labels(), {"Pd1"})
        self.assertEqual(len(chart.figure.axes[0].patches), 3)
        self.assertIs(app.completed, result)
        self.assertEqual([var.get() for var in app.roles], roles)
        load_nhc_fixture(app)
        self.assertIsNone(app.overlay_picks)
        self.assertTrue(chart.pick_button.instate(["disabled"]))
        app.pick_modes.select(app.overlay_panel)
        app.pick_overlays({5})
        self.assertEqual(chart.viewer_picks, ({1}, {1, 2}))

    def test_picking_running_and_exporting(self):
        root = tk.Tk()
        root.geometry("+10000+10000")
        app = Desktop(root)
        root.geometry("+10000+10000")
        self.addCleanup(app.close)
        with patch("tkinter.messagebox.showerror", side_effect=AssertionError):
            load_nhc_fixture(app)
            root.update()
            viewer = app.viewer
            atom = next(i for i, pos in enumerate(viewer.project(viewer.coords), 1)
                        if viewer.hit(*pos[:2]) == i and i not in (1, 5, 22))
            x, y, _ = viewer.project(viewer.coords)[atom-1]
            canvas = viewer.canvas

            def click(state=0):
                for event in ("<ButtonPress-1>", "<ButtonRelease-1>"):
                    canvas.event_generate(event, x=round(x), y=round(y), state=state)
            app.active_role.set(3)
            click()
            self.assertEqual(app.roles[3].get(), str(atom))
            click(4)
            self.assertEqual(app.roles[3].get(), "")
            before = viewer.camera.copy()
            canvas.event_generate("<ButtonPress-1>", x=40, y=40)
            canvas.event_generate("<B1-Motion>", x=70, y=80)
            canvas.event_generate("<ButtonRelease-1>", x=70, y=80)
            self.assertFalse(np.allclose(before, viewer.camera))
            self.assertEqual(app.roles[3].get(), "")
            viewer.align()
            np.testing.assert_allclose(viewer.camera, viewer.frame[1])
            app.run_btn.invoke()
            deadline = time.monotonic() + 15
            while app.pending and time.monotonic() < deadline:
                root.update()
                time.sleep(.02)
            self.assertEqual(app.metric.get(), "55.7% buried volume")
            self.assertEqual(len(app.results_table.get_children()), 13)
            self.assertEqual(app.tabs.select(), str(app.map_page))
            chart = app.map_page
            self.assertGreater(len(chart.figure.axes[0].collections), 0)
            chart.raw.set(True)
            chart.draw()
            top = chart.figure.axes[0].images[0].get_array().copy()
            chart.side.set("Bottom")
            chart.draw()
            bottom = chart.figure.axes[0].images[0].get_array()
            self.assertTrue(np.all(top.compressed() >= bottom.compressed()))
            self.assertTrue(np.any(top.compressed() > bottom.compressed()))
            with tempfile.TemporaryDirectory() as folder:
                archive = Path(folder) / "result.zip"
                with patch("tkinter.filedialog.asksaveasfilename", return_value=str(archive)):
                    app.save()
                with ZipFile(archive) as saved:
                    self.assertIn("py2sambvca_input-TopSurface.dat", saved.namelist())
                image = Path(folder) / "bottom.png"
                with patch("tkinter.filedialog.asksaveasfilename", return_value=str(image)):
                    chart.save()
                self.assertTrue(image.read_bytes().startswith(b"\x89PNG"))
            app.paper_btn.invoke()
            app.run_btn.invoke()
            deadline = time.monotonic() + 15
            while app.pending and time.monotonic() < deadline:
                root.update()
                time.sleep(.02)
            self.assertEqual(app.metric.get(), "47.0% buried volume")
            chart.raw.set(False)
            chart.draw()
            ax = chart.figure.axes[0]
            self.assertGreaterEqual(len(ax.collections), 2)
            self.assertEqual({label.get_text() for label in ax.texts},
                             {"NE\n50.3%", "SW\n50.3%", "SE\n43.6%", "NW\n43.6%"})
            self.assertEqual(tuple(PALETTES), ("Topographic", "Viridis", "Cividis", "Cool to warm", "Grayscale"))
            edges = np.arange(-3.5, 3.75, .25)
            np.testing.assert_array_equal(ax.collections[0].levels, edges)
            self.assertEqual(ax.collections[0].cmap.colors.tolist(), HEIGHT_COLORS(np.arange(28) / 28).tolist())
            chart.raw.set(True)
            chart.draw()
            np.testing.assert_array_equal(chart.figure.axes[0].images[0].norm.boundaries, edges)
            chart.raw.set(False)
            chart.sphere.set(False)
            chart.atom_rings.set(True)
            chart.symbols.set(True)
            chart.selection.set("Pd, P")
            chart.palette.set("Cividis")
            chart.draw()
            ax = chart.figure.axes[0]
            self.assertEqual(ax.collections[0].cmap.name, "cividis")
            labels = {a.get_text(): a.xy for a in ax.texts if hasattr(a, "xy")}
            self.assertEqual(set(labels), {"Pd1", "P2", "P7"})
            np.testing.assert_allclose(labels["Pd1"], (0, 0), atol=1e-5)
            self.assertEqual(len(ax.patches), 3)
            self.assertEqual(ax.patches[0].get_linestyle(), "--")
            self.assertAlmostEqual(ax.patches[0].radius, 1.91)
            chart.side.set("Bottom")
            chart.raw.set(True)
            chart.selection.set("1")
            chart.sphere.set(True)
            chart.draw()
            ax = chart.figure.axes[0]
            self.assertEqual(len(ax.patches), 2)
            self.assertEqual(ax.patches[0].radius, 3.5)
            self.assertEqual(ax.images[0].cmap.name, "cividis")
            self.assertEqual(ax.images[0].get_clim(), (-3.5, 3.5))


if __name__ == "__main__":
    unittest.main()
