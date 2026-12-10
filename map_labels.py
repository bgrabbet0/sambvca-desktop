"""Mouse interaction for atom annotations on a Matplotlib map."""

import numpy as np
from matplotlib.backend_bases import MouseButton
from matplotlib.text import Text


class MapLabels:
    def __init__(self, chart, highlight):
        self.chart = chart
        self.highlight = highlight
        self.artists = {}
        self.offsets = {}
        self.drag = None
        chart.mpl_connect("motion_notify_event", self.motion)
        chart.mpl_connect("button_press_event", self.press)
        chart.mpl_connect("button_release_event", self.release)
        chart.mpl_connect("figure_leave_event", self.leave)

    def clear_artists(self):
        self.artists.clear()
        self.leave()

    def leave(self, event=None):
        self.drag = None
        self.highlight(None)
        self.chart.get_tk_widget().configure(cursor="")

    def hit(self, event):
        renderer = self.chart.get_renderer()
        for key, label in reversed(self.artists.items()):
            # Test only the text box. A leader line can cross another label.
            if Text.get_window_extent(label, renderer).contains(event.x, event.y):
                return key
        return None

    def press(self, event):
        if event.button != MouseButton.LEFT:
            return
        key = self.hit(event)
        if key is not None:
            self.highlight(key[1])
            self.drag = key, np.array((event.x, event.y)), np.array(self.artists[key].get_position())

    def release(self, event):
        self.drag = None
        self.motion(event)

    def motion(self, event):
        if self.drag is None:
            key = self.hit(event)
            self.highlight(None if key is None else key[1])
            self.chart.get_tk_widget().configure(cursor="hand2" if key is not None else "")
            return
        key, start, initial = self.drag
        label = self.artists[key]
        # Text offsets use typographic points. Keep them stable on high-DPI PNG exports.
        delta = np.array((event.x, event.y)) - start
        if np.linalg.norm(delta) < 2 and key not in self.offsets:
            return
        position = initial + delta * (72 / label.figure.dpi)
        label.set_position(tuple(position))
        # Keep the whole label reachable even after a fast drag to the plot edge.
        box = Text.get_window_extent(label, self.chart.get_renderer())
        bounds = label.axes.bbox
        correction = (max(0, bounds.x0 - box.x0) + min(0, bounds.x1 - box.x1),
                      max(0, bounds.y0 - box.y0) + min(0, bounds.y1 - box.y1))
        position += np.array(correction) * (72 / label.figure.dpi)
        self.offsets[key] = tuple(position)
        label.set_position(self.offsets[key])
        label.arrow_patch.set_visible(True)
        self.chart.draw_idle()
