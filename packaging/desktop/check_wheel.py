"""Run the MeDuPhos calculation and export a map from an installed wheel."""

import os
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from desktop_calculation import ENGINE, EXAMPLE, WHEEL_DATA
from sambvca_desktop import Desktop


class InstalledDesktopTest(unittest.TestCase):
    def test_literature_example(self):
        self.assertEqual(ENGINE.parent, WHEEL_DATA)
        self.assertEqual(EXAMPLE.parent, WHEEL_DATA)
        self.assertTrue(os.access(ENGINE, os.X_OK))
        self.assertTrue((WHEEL_DATA / "steric-map-tutorial.txt").is_file())

        root = tk.Tk()
        root.withdraw()
        app = Desktop(root)
        self.addCleanup(app.close)
        with patch("tkinter.messagebox.showerror", side_effect=AssertionError):
            app.paper_btn.invoke()
            app.run_btn.invoke()
            deadline = time.monotonic() + 30
            while app.pending and time.monotonic() < deadline:
                root.update()
                time.sleep(.02)
            self.assertIsNone(app.pending)
            self.assertEqual(app.metric.get(), "47.0% buried volume")
            self.assertEqual(app.completed.wrapper.get_quadrant_percent_buried_volume(),
                             {"NE": 50.3, "SW": 50.3, "NW": 43.6, "SE": 43.6})
            with tempfile.TemporaryDirectory() as directory:
                image = Path(directory) / "MeDuPhos.png"
                with patch("tkinter.filedialog.asksaveasfilename", return_value=str(image)):
                    app.map_page.save()
                self.assertTrue(image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
