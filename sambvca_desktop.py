"""Windows desktop interface for SambVca 2.1."""

import argparse
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from desktop_calculation import Calculation, EXAMPLE, ROLES, centroid, grid_settings, group_ids, read_xyz, selections
from desktop_version import VERSION
from molecular_view import MolecularView, OVERLAY_COLORS
from steric_map import StericMap, VIEWER_PICKS, select_map_atoms


def table(parent, columns, widths, height):
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True)
    tree = ttk.Treeview(frame, columns=columns, show="headings", height=height)
    for column, width in zip(columns, widths):
        tree.heading(column, text=column)
        tree.column(column, width=width, minwidth=40, anchor="center")
    scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    tree.pack(side="left", fill="both", expand=True)
    return tree


class Desktop:
    def __init__(self, root):
        self.root = root
        root.title(f"SambVca Desktop {VERSION}")
        root.geometry("1000x685")
        root.minsize(780, 560)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.atoms = []
        self.dummy_sources = {}
        self.path = None
        self.pending = self.completed = None
        self.map_source = None
        self.overlay_picks = None
        self.pick_history = []
        self.after_id = None
        self.roles = [tk.StringVar() for _ in ROLES]
        self.active_role = tk.IntVar(value=0)
        self.filename = tk.StringVar(value="Open an XYZ structure or load the MeDuPhos literature example.")
        self.status = tk.StringVar(value="Ready")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10))
        style.configure("Treeview", rowheight=23, background="white", fieldbackground="white")
        style.configure("Treeview.Heading", font=("Segoe UI Semibold", 10))
        style.configure("TNotebook.Tab", padding=(14, 6))
        style.configure("Accent.TButton", background="#17685e", foreground="white", padding=(16, 7))
        style.map("Accent.TButton", background=[("disabled", "#627b76"), ("active", "#105348")])

        header = tk.Frame(root, bg="#173e39", padx=20, pady=12)
        header.pack(fill="x")
        tk.Label(header, text="Buried volume", fg="white", bg="#173e39",
                 font=("Segoe UI Semibold", 17)).pack(side="left")
        tk.Label(header, text="SambVca 2.1", fg="#b8dad4", bg="#173e39",
                 font=("Segoe UI", 11)).pack(side="right")
        bar = ttk.Frame(root, padding=(16, 10))
        bar.pack(fill="x")
        self.open_btn = ttk.Button(bar, text="Open XYZ…", command=self.open_file)
        self.open_btn.pack(side="left")
        self.paper_btn = ttk.Button(bar, text="Literature example", command=lambda: self.load(EXAMPLE, True))
        self.paper_btn.pack(side="left", padx=6)
        ttk.Label(bar, textvariable=self.filename).pack(side="left", padx=8)

        footer = ttk.Frame(root, padding=(16, 8))
        footer.pack(side="bottom", fill="x")
        ttk.Label(footer, textvariable=self.status).pack(side="left", fill="x", expand=True)
        self.cancel_btn = ttk.Button(footer, text="Cancel", command=self.cancel)
        self.run_btn = ttk.Button(footer, text="Calculate volume", style="Accent.TButton", command=self.run)
        self.run_btn.pack(side="right")
        self.run_btn.state(["disabled"])

        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill="both", expand=True, padx=16)
        structure = ttk.Frame(self.tabs, padding=12)
        settings = ttk.Frame(self.tabs, padding=16)
        self.result_page = ttk.Frame(self.tabs, padding=12)
        self.map_page = StericMap(self.tabs, self.edit_map_picks)
        for page, title in ((structure, "Structure"), (settings, "Settings"), (self.map_page, "Steric map"),
                            (self.result_page, "Volumes")):
            self.tabs.add(page, text=title)
        self.tabs.tab(self.result_page, state="disabled")
        self.tabs.tab(self.map_page, state="disabled")
        self.views = ttk.Notebook(structure)
        self.viewer = MolecularView(self.views, self.pick)
        coords = ttk.Frame(self.views)
        self.views.add(self.viewer, text="Molecule")
        self.views.add(coords, text="Atom coordinates (Å)")
        self.atom_table = table(coords, ("Atom", "Element", "X", "Y", "Z"), (48, 62, 78, 78, 78), 9)

        self.pick_modes = ttk.Notebook(structure)
        self.pick_modes.pack(side="right", fill="y", padx=(10, 0))
        right = ttk.Frame(self.pick_modes, padding=8)
        self.overlay_panel = ttk.Frame(self.pick_modes, padding=8)
        self.pick_modes.add(right, text="Orientation")
        self.pick_modes.add(self.overlay_panel, text="Map overlays")
        self.views.pack(side="left", fill="both", expand=True)
        ttk.Label(right, text="Orientation and exclusions", font=("Segoe UI Semibold", 11)).grid(
            row=0, columnspan=2, sticky="w")
        ttk.Label(right, text="Select a role, then click an atom. Ctrl-click adds or removes atoms in a group.",
                  wraplength=255).grid(row=1, columnspan=2, sticky="w", pady=5)
        for i, (role, var) in enumerate(zip(ROLES, self.roles)):
            row = 2 + i * 2
            ttk.Radiobutton(right, text=role + (" (optional)" if i == 3 else ""),
                            variable=self.active_role, value=i).grid(row=row, columnspan=2, sticky="w")
            entry = ttk.Entry(right, textvariable=var, width=19)
            entry.grid(row=row+1, column=0, sticky="ew", pady=(1, 5))
            entry.bind("<FocusIn>", lambda _, role=i: self.active_role.set(role))
        self.dummy_btn = ttk.Button(right, text="Place centroid dummy", command=self.place_dummy)
        self.dummy_btn.grid(row=10, columnspan=2, sticky="w", pady=(6, 2))
        self.manage_btn = ttk.Button(right, text="Edit / remove…", command=self.manage_dummy)
        self.manage_btn.grid(row=10, column=1, sticky="e", padx=(6, 0), pady=(6, 2))
        self.dummy_btn.grid_configure(columnspan=1)
        ttk.Label(right, text="Uses the mean position of 2 or more atoms in the selected orientation role.",
                  wraplength=250).grid(row=11, columnspan=2, sticky="w")
        self.active_role.trace_add("write", self.update_dummy_button)
        self.update_dummy_button()
        ttk.Button(coords, text="Assign selected rows",
                   command=self.assign_rows).pack(
                       before=coords.winfo_children()[0], anchor="w", pady=4)

        self.pick_target = tk.StringVar(value="Both")
        ttk.Label(self.overlay_panel, text="Click atoms to add or remove them.",
                  wraplength=220).pack(anchor="w", pady=(0, 6))
        for target in ("Symbols", "Atom spheres", "Both"):
            ttk.Radiobutton(self.overlay_panel, text=target, variable=self.pick_target,
                            value=target).pack(anchor="w")
        self.pick_labels = []
        for color in OVERLAY_COLORS:
            row = ttk.Frame(self.overlay_panel)
            row.pack(fill="x", pady=(8, 0))
            tk.Label(row, text="●", fg=color, bg="#192731", width=2).pack(side="left", anchor="n")
            var = tk.StringVar()
            self.pick_labels.append(var)
            ttk.Label(row, textvariable=var, wraplength=198).pack(side="left", padx=5)
        actions = ttk.Frame(self.overlay_panel)
        actions.pack(anchor="w", pady=10)
        self.undo_btn = ttk.Button(actions, text="Undo", width=8, command=self.undo_picks)
        self.undo_btn.pack(side="left")
        self.clear_btn = ttk.Button(actions, text="Clear picks", width=10,
                                    command=lambda: self.change_picks((frozenset(), frozenset())))
        self.clear_btn.pack(side="left", padx=3)
        self.view_map_btn = ttk.Button(self.overlay_panel, text="View steric map",
                                       command=lambda: self.tabs.select(self.map_page))
        self.view_map_btn.pack(anchor="w")
        self.pick_modes.bind("<<NotebookTabChanged>>", lambda _: self.refresh_picks())
        self.refresh_picks()

        self.numbers = []
        for i, (label, default) in enumerate((("Sphere radius (Å)", "3.5"), ("Mesh spacing (Å)", "0.10"),
                                              ("Displacement (Å)", "0.0"))):
            var = tk.StringVar(value=default)
            self.numbers.append(var)
            ttk.Label(settings, text=label).grid(row=i, column=0, sticky="w", pady=5)
            ttk.Entry(settings, textvariable=var, width=14).grid(row=i, column=1, sticky="w")
        self.radii = ttk.Combobox(settings, values=("Scaled radii (1.17×)", "Unscaled radii"),
                                  state="readonly", width=23)
        self.radii.current(0)
        ttk.Label(settings, text="Atomic radii").grid(row=3, column=0, sticky="w", padx=(0, 15), pady=5)
        self.radii.grid(row=3, column=1, sticky="w")
        self.flags = []
        for i, text in enumerate(("Exclude hydrogen atoms", "Orient along positive Z",
                                  "Calculate top and bottom steric maps")):
            var = tk.IntVar(value=1)
            self.flags.append(var)
            ttk.Checkbutton(settings, text=text, variable=var).grid(row=4+i, columnspan=2, sticky="w", pady=3)
        for var in [*self.roles, self.numbers[0], self.numbers[2], self.flags[1]]:
            var.trace_add("write", self.refresh_frame)

        result_bar = ttk.Frame(self.result_page)
        result_bar.pack(fill="x")
        self.metric = tk.StringVar()
        ttk.Label(result_bar, textvariable=self.metric, font=("Segoe UI Semibold", 16),
                  foreground="#17685e").pack(side="left")
        ttk.Button(result_bar, text="Save results ZIP…", command=self.save).pack(side="right")
        self.result_label = tk.StringVar()
        ttk.Label(self.result_page, textvariable=self.result_label, wraplength=680).pack(anchor="w", pady=(2, 8))
        self.results_table = table(self.result_page, ("Region", "Buried (%)", "Free (%)", "Buried (Å³)",
                                                      "Free (Å³)", "Total (Å³)"), (85, 90, 90, 105, 105, 105), 9)

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("XYZ structures", "*.xyz"), ("All files", "*.*")])
        if path:
            self.load(Path(path))

    def load(self, path, example=False):
        try:
            atoms = read_xyz(path)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Could not open structure", str(exc), parent=self.root)
            return
        self.path, self.atoms = path, atoms
        self.dummy_sources.clear()
        self.overlay_picks = None
        self.pick_history.clear()
        self.pick_modes.select(0)
        self.map_page.pick_button.state(["disabled"])
        self.refresh_picks()
        self.viewer.set_atoms(atoms)
        self.atom_table.delete(*self.atom_table.get_children())
        for i, (symbol, x, y, z) in enumerate(atoms, 1):
            self.atom_table.insert("", "end", iid=str(i), values=(i, symbol, f"{x:.4f}", f"{y:.4f}", f"{z:.4f}"))
        role_values = ("", "", "", "")
        if example:
            role_values = ("1", "2, 7", "2", "1, 22, 23")
        for var, value in zip(self.roles, role_values):
            var.set(value)
        if example:
            for var, value in zip(self.numbers, ("3.5", "0.10", "0.0")):
                var.set(value)
            for var in self.flags:
                var.set(1)
            self.flags[1].set(0)
            self.radii.current(0)
        self.filename.set(f"{path.name}  ·  {len(atoms)} atoms")
        self.active_role.set(0)
        self.views.select(self.viewer)
        self.tabs.select(0)
        self.run_btn.state(["!disabled"])
        self.status.set("Example ready to calculate." if example else "Choose the center, Z-axis and XZ-plane atoms.")

    def assign_rows(self):
        ids = self.atom_table.selection()
        if ids:
            if self.pick_modes.select() == str(self.overlay_panel):
                self.pick_overlays(set(map(int, ids)), replace=True)
            else:
                self.roles[self.active_role.get()].set(", ".join(ids))
        else:
            self.status.set("Select atom rows first. Hold Ctrl to select several.")

    def update_dummy_button(self, *_):
        enabled = bool(self.atoms) and self.pending is None and self.active_role.get() < 3
        self.dummy_btn.state(["!disabled" if enabled else "disabled"])
        self.manage_btn.state(["!disabled" if self.dummy_sources and self.pending is None else "disabled"])

    def place_dummy(self):
        role = self.active_role.get()
        if not self.atoms or self.pending is not None or role >= 3:
            return
        try:
            ids = group_ids(self.atoms, self.roles[role].get(), ROLES[role])
            if len(ids) < 2:
                raise ValueError("Select two or more atoms for the centroid. Ctrl-click to add atoms to the group.")
        except ValueError as exc:
            messagebox.showerror("Could not place dummy", str(exc), parent=self.root)
            return
        x, y, z = centroid(self.atoms, ids)
        # A previous result keeps its original atom numbering and pick snapshot.
        self.atoms = [*self.atoms, ("X", x, y, z)]
        index = len(self.atoms)
        self.dummy_sources[index] = ids
        self.update_dummy_button()
        self.viewer.append_dummy(self.atoms)
        self.atom_table.insert("", "end", iid=str(index), values=(index, "X", f"{x:.4f}", f"{y:.4f}", f"{z:.4f}"))
        self.roles[role].set(str(index))
        self.map_page.pick_button.state(["disabled"])
        self.refresh_picks()
        self.filename.set(f"{self.path.name}  ·  {index} sites including dummies")
        self.status.set(f"X{index} placed at the centroid of {', '.join(map(str, ids))} for {ROLES[role].lower()}.")

    def manage_dummy(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Centroid dummy atoms")
        dialog.transient(self.root)
        panel = ttk.Frame(dialog, padding=12)
        panel.pack()
        names = [f"X{i}" for i in self.dummy_sources]
        choice = ttk.Combobox(panel, values=names, state="readonly")
        current = self.roles[self.active_role.get()].get().strip()
        choice.set(f"X{current}" if f"X{current}" in names else names[-1])
        ttk.Label(panel, text="Dummy atom").pack(anchor="w")
        choice.pack(fill="x")
        sources = tk.StringVar()

        def show_sources(*_):
            sources.set(", ".join(map(str, self.dummy_sources[int(choice.get()[1:])])))
        choice.bind("<<ComboboxSelected>>", show_sources)
        show_sources()
        ttk.Label(panel, text="Defining atom numbers").pack(anchor="w", pady=(8, 0))
        ttk.Entry(panel, textvariable=sources).pack(fill="x")

        def apply(remove):
            try:
                self.revise_dummy(int(choice.get()[1:]), None if remove else sources.get())
            except ValueError as exc:
                messagebox.showerror("Could not change dummy", str(exc), parent=dialog)
                return
            dialog.destroy()
        actions = ttk.Frame(panel)
        actions.pack(pady=(10, 0))
        for text, command in (("Save changes", lambda: apply(False)), ("Remove", lambda: apply(True)),
                              ("Cancel", dialog.destroy)):
            ttk.Button(actions, text=text, command=command).pack(side="left")
        dialog.grab_set()

    def revise_dummy(self, index, source_text):
        atoms = self.atoms.copy()
        definitions = self.dummy_sources.copy()
        if source_text is None:
            dependents = [f"X{i}" for i, ids in definitions.items() if index in ids]
            if dependents:
                raise ValueError("First edit or remove the dummies that use this point: " + ", ".join(dependents))

            def remap(ids):
                return [i - (i > index) for i in ids if i != index]
            roles = []
            for name, var in zip(ROLES, self.roles):
                roles.append(remap(group_ids(atoms, var.get(), name)) if var.get().strip() else [])
            atoms.pop(index-1)
            del definitions[index]
            definitions = {i - (i > index): remap(ids) for i, ids in definitions.items()}
            if self.overlay_picks is not None:
                self.overlay_picks = tuple(frozenset(remap(ids)) for ids in self.overlay_picks)
            self.pick_history.clear()
        else:
            ids = group_ids(atoms, source_text, "centroid")
            if len(ids) < 2:
                raise ValueError("Choose at least two distinct defining atoms.")
            definitions[index] = ids
            pending = set(definitions)
            while pending:
                ready = [i for i in pending if pending.isdisjoint(definitions[i])]
                if not ready:
                    raise ValueError("A dummy cannot depend on itself, directly or through another dummy.")
                for i in ready:
                    atoms[i-1] = ("X", *centroid(atoms, definitions[i]))
                pending.difference_update(ready)
        self.atoms, self.dummy_sources = atoms, definitions
        self.viewer.set_atoms(atoms)
        self.atom_table.delete(*self.atom_table.get_children())
        for i, (symbol, x, y, z) in enumerate(atoms, 1):
            self.atom_table.insert("", "end", iid=str(i), values=(i, symbol, f"{x:.4f}", f"{y:.4f}", f"{z:.4f}"))
        if source_text is None:
            for var, ids in zip(self.roles, roles):
                var.set(", ".join(map(str, ids)))
        self.refresh_frame()
        self.refresh_picks()
        self.update_dummy_button()
        self.map_page.pick_button.state(["disabled"])
        self.filename.set(f"{self.path.name}  ·  {len(atoms)} sites")
        action = "removed" if source_text is None else "updated"
        self.status.set(f"X{index} {action}. Calculate volume to use the current structure.")

    def role_ids(self, variable):
        tokens = variable.get().replace(",", " ").split()
        if not all(token.isascii() and token.isdecimal() for token in tokens):
            return []
        ids = [int(token) for token in tokens]
        return ids if all(1 <= i <= len(self.atoms) for i in ids) else []

    def refresh_frame(self, *_):
        self.viewer.set_frame([self.role_ids(v) for v in self.roles], self.numbers[0].get(),
                              self.flags[1].get(), self.numbers[2].get())

    def pick(self, atom, extend):
        if self.pick_modes.select() == str(self.overlay_panel):
            self.pick_overlays({atom})
            return
        role = self.active_role.get()
        var = self.roles[role]
        ids = self.role_ids(var) if extend else []
        if atom in ids:
            ids.remove(atom)
        else:
            ids.append(atom)
        var.set(", ".join(map(str, ids)))
        self.status.set(f"{ROLES[role]} · {var.get() or 'No atoms selected'}")

    def edit_map_picks(self):
        if self.map_source is not self.atoms:
            return
        chart = self.map_page
        if chart.selection.get() != VIEWER_PICKS and (chart.symbols.get() or chart.atom_rings.get()):
            try:
                ids = frozenset(select_map_atoms(self.atoms, self.completed.wrapper, chart.selection.get()))
            except ValueError:
                ids = frozenset()
            self.overlay_picks = (ids if chart.symbols.get() else frozenset(),
                                  ids if chart.atom_rings.get() else frozenset())
            self.pick_history.clear()
        self.tabs.select(0)
        self.views.select(self.viewer)
        self.pick_modes.select(self.overlay_panel)
        self.refresh_picks()

    def pick_overlays(self, ids, replace=False):
        groups = list(self.overlay_picks or (frozenset(), frozenset()))
        target = self.pick_target.get()
        layers = {"Symbols": (0,), "Atom spheres": (1,), "Both": (0, 1)}[target]
        remove = all(ids <= groups[layer] for layer in layers)
        for layer in layers:
            if replace:
                groups[layer] = frozenset(ids)
            elif remove:
                groups[layer] = groups[layer] - ids
            else:
                groups[layer] = groups[layer] | ids
        self.change_picks(tuple(groups))

    def change_picks(self, groups, remember=True):
        previous = self.overlay_picks or (frozenset(), frozenset())
        if remember:
            if previous == groups:
                return
            self.pick_history.append(previous)
        self.overlay_picks = groups
        if self.map_source is self.atoms:
            chart = self.map_page
            chart.viewer_picks = groups
            chart.selection.set(VIEWER_PICKS)
            for ids, old_ids, visible in zip(groups, previous, (chart.symbols, chart.atom_rings)):
                if ids - old_ids:
                    visible.set(True)
            # Batch rapid picks while the user is in the molecule tab.
            chart.picks_changed = True
        self.refresh_picks()

    def undo_picks(self):
        if self.pick_history:
            self.change_picks(self.pick_history.pop(), remember=False)

    def refresh_picks(self):
        groups = self.overlay_picks or (frozenset(), frozenset())
        editing = self.pick_modes.select() == str(self.overlay_panel)
        self.viewer.overlay_groups = groups if editing else None
        self.viewer.draw()
        for var, name, ids in zip(self.pick_labels, ("Symbols", "Spheres"), groups):
            names = [f"{self.atoms[i-1][0]}{i}" for i in sorted(ids)[:6]]
            if len(ids) > 6:
                names.append("…")
            var.set(f"{name} ({len(ids)})  " + ", ".join(names))
        self.undo_btn.state(["!disabled" if self.pick_history else "disabled"])
        self.clear_btn.state(["!disabled" if any(groups) else "disabled"])
        self.view_map_btn.state(["!disabled" if self.map_source is self.atoms else "disabled"])

    def run(self):
        if self.pending is not None or not self.atoms:
            return
        try:
            groups = selections(self.atoms, [v.get() for v in self.roles])
            options = grid_settings(*(v.get() for v in self.numbers))
            options["radii_table"] = ("default", "vdw")[self.radii.current()]
            options.update(zip(("remove_H", "orient_z", "write_surf_files"), (v.get() for v in self.flags)))
            self.pending = Calculation(self.atoms, groups, options)
        except (OSError, ValueError, RuntimeError) as exc:
            messagebox.showerror("Could not start calculation", str(exc), parent=self.root)
            return
        self.job_name = self.path.stem
        self.job_label = (f"{self.path.name}  ·  Radius {options['sphere_radius']:g} Å  ·  "
                          f"Mesh {options['mesh_size']:g} Å  ·  Center {groups[0]}  ·  Z {groups[1]}  ·  XZ {groups[2]}")
        self.status.set(f"Calculating {self.path.name}…")
        self.update_dummy_button()
        for button in (self.run_btn, self.open_btn, self.paper_btn):
            button.state(["disabled"])
        self.cancel_btn.pack(side="right", padx=6)
        self.after_id = self.root.after(80, self.poll)

    def poll(self):
        if self.pending.process.poll() is None:
            self.after_id = self.root.after(100, self.poll)
            return
        self.after_id = None
        try:
            total, quads, octants = self.pending.results()
        except (OSError, ValueError, RuntimeError) as exc:
            self.cancel()
            self.status.set("Calculation failed.")
            messagebox.showerror("Calculation failed", str(exc), parent=self.root)
            return
        if self.completed:
            self.completed.close()
        self.completed, self.pending = self.pending, None
        self.export_name = self.job_name + "-sambvca.zip"
        self.metric.set(f"{total['percent_buried_volume']:.1f}% buried volume")
        self.result_label.set(self.job_label)
        self.results_table.delete(*self.results_table.get_children())
        keys = ("percent_buried_volume", "percent_free_volume", "buried_volume", "free_volume", "total_volume")
        self.results_table.insert("", "end", values=("Sphere", *(total[key] for key in keys)))
        for regions in (quads, octants):
            for region in regions[keys[0]]:
                self.results_table.insert("", "end", values=(region, *(regions[key][region] for key in keys)))
        self.tabs.tab(self.result_page, state="normal")
        maps = self.completed.wrapper.write_surf_files
        if self.overlay_picks is not None and self.map_source is not self.atoms:
            self.map_page.symbols.set(bool(self.overlay_picks[0]))
            self.map_page.atom_rings.set(bool(self.overlay_picks[1]))
        self.map_source = self.atoms if maps else None
        self.map_page.set_job(self.completed if maps else None, self.job_name, self.overlay_picks)
        self.map_page.pick_button.state(["!disabled" if maps else "disabled"])
        self.refresh_picks()
        self.tabs.tab(self.map_page, state="normal" if maps else "disabled")
        self.tabs.select(self.map_page if maps else self.result_page)
        self.ready("Calculation complete. Raw files are available under Volumes → Save results ZIP.")

    def ready(self, status):
        self.update_dummy_button()
        self.cancel_btn.pack_forget()
        for button in (self.run_btn, self.open_btn, self.paper_btn):
            button.state(["!disabled"])
        self.status.set(status)

    def cancel(self):
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        if self.pending:
            self.pending.close()
            self.pending = None
        self.ready("Calculation canceled.")

    def save(self):
        name = filedialog.asksaveasfilename(defaultextension=".zip", initialfile=self.export_name,
                                            filetypes=[("ZIP archive", "*.zip")])
        if name:
            try:
                self.completed.export(Path(name))
                self.status.set(f"Saved {Path(name).name}")
            except OSError as exc:
                messagebox.showerror("Could not save results", str(exc), parent=self.root)

    def close(self):
        self.cancel()
        if self.completed:
            self.completed.close()
        self.root.update_idletasks()
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description="Launch SambVca Desktop.")
    parser.add_argument("--version", action="version", version=f"SambVca Desktop {VERSION}")
    parser.parse_args()
    root = tk.Tk()
    Desktop(root)
    root.mainloop()


if __name__ == "__main__":
    main()
