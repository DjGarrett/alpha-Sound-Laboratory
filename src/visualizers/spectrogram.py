import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import QRectF


class SpectrogramVisualizer:

    def __init__(self, plot, history_size: int = 140, freq_bins: int = 128):

        self.plot = plot
        self.history_size = history_size
        self.freq_bins = freq_bins
        self.active = False

        # =====================================
        # PANEL CONFIGURATION (FULL BLEED)
        # =====================================

        self.plot.setBackground("#080B14")
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.disableAutoRange()

        view_box = self.plot.getViewBox()
        if view_box is not None:
            view_box.setDefaultPadding(0.0)
            view_box.setLimits(
                xMin=0.0,
                xMax=float(self.history_size),
                yMin=0.0,
                yMax=float(self.freq_bins),
            )

        self.plot.hideAxis("left")
        self.plot.hideAxis("bottom")

        self.x_min = 0.0
        self.x_max = float(self.history_size)
        self.y_min = 0.0
        self.y_max = float(self.freq_bins)

        self.plot.setXRange(self.x_min, self.x_max, padding=0.0)
        self.plot.setYRange(self.y_min, self.y_max, padding=0.0)

        # =====================================
        # LOGARITHMIC FREQUENCY MAPPING
        # =====================================

        self.log_freqs = np.geomspace(20.0, 20000.0, self.freq_bins)
        self.buffer = np.zeros((self.history_size, self.freq_bins), dtype=np.float32)
        self._pending_row = None

        # =====================================
        # COLORMAP & IMAGE ITEM
        # =====================================

        colormap = pg.ColorMap(
            pos=np.linspace(0.0, 1.0, 5),
            color=[
                (8, 11, 20, 255),
                (0, 80, 200, 255),
                (0, 217, 255, 255),
                (155, 60, 255, 255),
                (255, 60, 180, 255),
            ],
        )

        self.image = pg.ImageItem(
            self.buffer,
            levels=(0.0, 1.0),
            axisOrder="row-major",
        )
        self.image.setLookupTable(colormap.getLookupTable(nPts=256))
        self.image.setRect(
            QRectF(
                self.x_min,
                self.y_min,
                self.x_max - self.x_min,
                self.y_max - self.y_min,
            )
        )
        self.plot.addItem(self.image)

    def set_active(self, active: bool):
        self.active = bool(active)
        if not self.active:
            self._pending_row = None

    def update(self, magnitude, frequencies):
        if magnitude is None or frequencies is None:
            return

        freqs = np.asarray(frequencies, dtype=np.float64)
        mags = np.asarray(magnitude, dtype=np.float64)

        if freqs.size == 0 or mags.size == 0:
            return

        mags = np.nan_to_num(mags, nan=0.0, posinf=0.0, neginf=0.0)
        order = np.argsort(freqs)
        freqs_sorted = freqs[order]
        mags_sorted = mags[order]

        interp_mags = np.interp(self.log_freqs, freqs_sorted, mags_sorted)
        row = np.clip(interp_mags * 12.0, 0.0, 1.0).astype(np.float32)

        self._pending_row = row
        self.active = True

    def animate(self):
        if self._pending_row is not None:
            self.buffer[:-1] = self.buffer[1:]
            self.buffer[-1] = self._pending_row
            self._pending_row = None
        elif self.active:
            self.buffer[:-1] = self.buffer[1:]
            self.buffer[-1] *= 0.92

        self.image.setImage(
            self.buffer,
            autoLevels=False,
            levels=(0.0, 1.0),
        )
        self.image.setRect(
            QRectF(
                self.x_min,
                self.y_min,
                self.x_max - self.x_min,
                self.y_max - self.y_min,
            )
        )

    def reset(self):
        self.active = False
        self._pending_row = None
        self.buffer.fill(0.0)
        self.image.setImage(
            self.buffer,
            autoLevels=False,
            levels=(0.0, 1.0),
        )
        self.image.setRect(
            QRectF(
                self.x_min,
                self.y_min,
                self.x_max - self.x_min,
                self.y_max - self.y_min,
            )
        )