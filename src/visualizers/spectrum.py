import numpy as np
import pyqtgraph as pg
from PyQt6.QtGui import QPen


class SpectrumVisualizer:

    MODES = ("neon_bars", "mirror_pulse", "stepped")

    PARTICLE_TYPES = ("off", "sparks", "orbs", "shockwave")

    PALETTES = {
        "cyber_neon": [
            (0, 217, 255),
            (0, 120, 255),
            (100, 60, 255),
            (190, 40, 255),
            (255, 40, 180),
        ],
        "solar_crimson": [
            (255, 200, 50),
            (255, 120, 30),
            (255, 50, 75),
            (220, 25, 130),
            (140, 20, 210),
        ],
        "acid_emerald": [
            (0, 255, 156),
            (0, 229, 255),
            (0, 165, 225),
            (20, 110, 190),
            (90, 70, 210),
        ],
        "hyper_violet": [
            (225, 190, 255),
            (175, 100, 255),
            (123, 44, 191),
            (215, 55, 165),
            (255, 77, 141),
        ],
        "arctic_mono": [
            (242, 246, 255),
            (175, 220, 255),
            (110, 175, 235),
            (65, 120, 185),
            (45, 80, 130),
        ],
    }

    def __init__(
        self,
        plot,
        mode: str = "neon_bars",
        palette: str = "cyber_neon",
        particle_type: str = "sparks",
    ):

        self.plot = plot
        self.mode = mode if mode in self.MODES else "neon_bars"
        self.palette = palette if palette in self.PALETTES else "cyber_neon"
        self.particle_type = (
            particle_type if particle_type in self.PARTICLE_TYPES else "sparks"
        )
        self.mostima_mode = False

        # =====================================
        # PANEL CONFIGURATION
        # =====================================

        self.plot.setBackground("#080B14")
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.disableAutoRange()

        self.plot.hideAxis("left")
        self.plot.hideAxis("bottom")

        self.plot.setXRange(-40, 40, padding=0)
        self.plot.setYRange(-0.85, 1.20, padding=0)

        self.idle_floor = 0.022
        self.steps_count = 18
        self._ambient_phase = 0.0

        # =====================================
        # FREQUENCY BANDS
        # =====================================

        self.band_count = 80

        self.frequencies = np.geomspace(
            20,
            20000,
            self.band_count + 1
        )

        self.levels = np.full(self.band_count, self.idle_floor, dtype=np.float64)
        self.target_levels = np.full(self.band_count, self.idle_floor, dtype=np.float64)

        self.peaks = np.full(self.band_count, self.idle_floor, dtype=np.float64)
        self.peak_decay = 0.012

        self.bar_width = 0.72

        self.x_positions = (
            np.arange(self.band_count)
            - self.band_count / 2
        )

        # =====================================
        # COLOR GRADIENT
        # =====================================

        self.colors = self._build_gradient_colors(self.palette)

        # =====================================
        # GLOW LAYERS
        # =====================================

        self.glow_layers = []

        glow_settings = [
            (3.5, 12),
            (2.8, 20),
            (2.0, 35),
            (1.4, 55)
        ]

        for width_factor, alpha in glow_settings:

            layer = []

            for i in range(self.band_count):

                color = self.colors[i]
                glow_color = (
                    color[0],
                    color[1],
                    color[2],
                    alpha
                )

                bar = pg.BarGraphItem(
                    x=[self.x_positions[i]],
                    y0=0,
                    height=[self.idle_floor],
                    width=self.bar_width * width_factor,
                    brush=pg.mkBrush(*glow_color),
                    pen=None
                )

                self.plot.addItem(bar)
                layer.append(bar)

            self.glow_layers.append(layer)

        # =====================================
        # MAIN BARS & MIRROR BARS
        # =====================================

        self.bars = []
        self.mirror_bars = []

        for i in range(self.band_count):

            color = self.colors[i]

            bar = pg.BarGraphItem(
                x=[self.x_positions[i]],
                y0=0,
                height=[self.idle_floor],
                width=self.bar_width,
                brush=pg.mkBrush(*color),
                pen=None
            )

            mirror = pg.BarGraphItem(
                x=[self.x_positions[i]],
                y0=0,
                height=[0],
                width=self.bar_width,
                brush=pg.mkBrush(color[0], color[1], color[2], 145),
                pen=None
            )

            self.plot.addItem(bar)
            self.plot.addItem(mirror)
            self.bars.append(bar)
            self.mirror_bars.append(mirror)

        # =====================================
        # REFLECTION (NEON BARS MODE)
        # =====================================

        self.reflection = []

        for i in range(self.band_count):

            color = self.colors[i]
            reflection_color = (
                color[0],
                color[1],
                color[2],
                55
            )

            bar = pg.BarGraphItem(
                x=[self.x_positions[i]],
                y0=0,
                height=[0],
                width=self.bar_width,
                brush=pg.mkBrush(*reflection_color),
                pen=None
            )

            self.plot.addItem(bar)
            self.reflection.append(bar)

        # =====================================
        # PEAK INDICATORS
        # =====================================

        self.peak_bars = []

        for i in range(self.band_count):

            color = self.colors[i]
            peak_color = (
                min(color[0] + 35, 255),
                min(color[1] + 35, 255),
                min(color[2] + 35, 255)
            )

            bar = pg.BarGraphItem(
                x=[self.x_positions[i]],
                y0=0,
                height=[0],
                width=self.bar_width,
                brush=pg.mkBrush(*peak_color),
                pen=None
            )

            self.plot.addItem(bar)
            self.peak_bars.append(bar)

        # =====================================
        # SUBTLE FREQUENCY MARKERS
        # =====================================

        marker_freqs = [
            (60.0, "60 Hz"),
            (1000.0, "1 kHz"),
            (10000.0, "10 kHz"),
        ]

        for target_hz, label_text in marker_freqs:
            idx = int(np.argmin(np.abs(self.frequencies[:-1] - target_hz)))
            x_pos = float(self.x_positions[idx])

            tick = pg.PlotCurveItem(
                [x_pos, x_pos],
                [-0.12, -0.06],
                pen=pg.mkPen(color=(120, 130, 160, 55), width=1),
            )
            tick.setZValue(1)
            self.plot.addItem(tick)

            text = pg.TextItem(
                text=label_text,
                color=(130, 140, 170, 95),
                anchor=(0.5, 0.0),
            )
            text.setPos(x_pos, -0.24)
            text.setZValue(1)
            self.plot.addItem(text)

        # =====================================
        # PARTICLE SYSTEM (MAGICAL & DELICATE)
        # =====================================

        self._rng = np.random.default_rng()
        self.max_particles = 130
        self._p_cursor = 0
        self._phase = 0.0

        self._px = np.zeros(self.max_particles, dtype=np.float64)
        self._py = np.zeros(self.max_particles, dtype=np.float64)
        self._pvx = np.zeros(self.max_particles, dtype=np.float64)
        self._pvy = np.zeros(self.max_particles, dtype=np.float64)
        self._plife = np.zeros(self.max_particles, dtype=np.float64)
        self._pband = np.zeros(self.max_particles, dtype=np.int32)
        self._pseed = self._rng.uniform(0.0, np.pi * 2.0, size=self.max_particles)

        self.particle_scatter = pg.ScatterPlotItem(
            pxMode=True,
        )
        self.particle_scatter.setZValue(25)
        self.plot.addItem(self.particle_scatter)

        self.spark_lines = []
        for _ in range(self.max_particles):
            line = pg.PlotCurveItem([0.0, 0.0], [0.0, 0.0])
            line.setZValue(25)
            line.setVisible(False)
            self.plot.addItem(line)
            self.spark_lines.append(line)

    def _build_gradient_colors(self, palette_name: str):
        gradient = self.PALETTES.get(palette_name, self.PALETTES["cyber_neon"])
        colors = []

        for i in range(self.band_count):
            position = i / (self.band_count - 1)
            segment = position * (len(gradient) - 1)

            index = int(segment)
            fraction = segment - index

            if index >= len(gradient) - 1:
                color = gradient[-1]
            else:
                c1 = gradient[index]
                c2 = gradient[index + 1]
                color = tuple(
                    int(
                        c1[j] * (1 - fraction)
                        + c2[j] * fraction
                    )
                    for j in range(3)
                )

            colors.append(color)

        return colors

    def set_palette(self, palette_name: str):
        if palette_name not in self.PALETTES:
            return

        self.palette = palette_name
        self.colors = self._build_gradient_colors(palette_name)

        glow_alphas = [12, 20, 35, 55]

        for i in range(self.band_count):
            r, g, b = self.colors[i]

            for layer_idx, layer in enumerate(self.glow_layers):
                alpha = glow_alphas[layer_idx]
                layer[i].setOpts(brush=pg.mkBrush(r, g, b, alpha))

            self.bars[i].setOpts(brush=pg.mkBrush(r, g, b))
            self.mirror_bars[i].setOpts(brush=pg.mkBrush(r, g, b, 145))
            self.reflection[i].setOpts(brush=pg.mkBrush(r, g, b, 55))
            self.peak_bars[i].setOpts(
                brush=pg.mkBrush(min(r + 35, 255), min(g + 35, 255), min(b + 35, 255))
            )

        self._render_frame()
        self._render_particles()

    def set_mode(self, mode: str):
        if mode in self.MODES:
            self.mode = mode
            self._render_frame()

    def set_particle_type(self, particle_type: str):
        if particle_type in self.PARTICLE_TYPES:
            self.particle_type = particle_type
            if particle_type == "off":
                self._plife.fill(0.0)
                self.particle_scatter.clear()
                for line in self.spark_lines:
                    line.setVisible(False)
            else:
                self._render_particles()

    def set_mostima_mode(self, enabled: bool):
        self.mostima_mode = bool(enabled)

    def _spawn_particles(
        self,
        count: int,
        band_indices: np.ndarray,
        origin_x: np.ndarray,
        origin_y: np.ndarray,
        intensity: float,
    ):
        if self.particle_type == "off" or count <= 0:
            return

        count = min(count, self.max_particles)
        idx = (np.arange(count) + self._p_cursor) % self.max_particles
        self._p_cursor = (self._p_cursor + count) % self.max_particles

        self._px[idx] = origin_x[:count]
        self._py[idx] = origin_y[:count]
        self._pband[idx] = band_indices[:count]
        self._plife[idx] = 1.0
        self._pseed[idx] = self._rng.uniform(0.0, np.pi * 2.0, size=count)

        if self.particle_type == "sparks":
            self._pvx[idx] = self._rng.normal(0.0, 0.035, size=count)
            self._pvy[idx] = self._rng.uniform(0.008, 0.020, size=count) * (0.65 + intensity * 0.45)
        elif self.particle_type == "orbs":
            self._pvx[idx] = self._rng.normal(0.0, 0.045, size=count)
            self._pvy[idx] = self._rng.uniform(0.005, 0.016, size=count)
        elif self.particle_type == "shockwave":
            directions = np.where(self._px[idx] >= 0.0, 1.0, -1.0)
            self._pvx[idx] = directions * self._rng.uniform(0.18, 0.52, size=count) * (0.65 + intensity * 0.5)
            self._pvy[idx] = self._rng.normal(0.014, 0.025, size=count)

    def _update_particles(self):
        if self.particle_type == "off":
            return

        self._phase += 0.09
        alive = self._plife > 0.0

        if not np.any(alive):
            self.particle_scatter.clear()
            for line in self.spark_lines:
                line.setVisible(False)
            return

        if self.particle_type == "sparks":
            swirl = np.sin(self._phase * 1.4 + self._pseed[alive]) * 0.012
            self._px[alive] += self._pvx[alive] + swirl
            self._py[alive] += self._pvy[alive]
            self._pvy[alive] *= 0.96
            self._plife[alive] -= 0.045

        elif self.particle_type == "orbs":
            drift_x = np.cos(self._phase * 0.8 + self._pseed[alive]) * 0.035
            drift_y = np.sin(self._phase * 0.6 + self._pseed[alive]) * 0.006
            self._px[alive] += self._pvx[alive] + drift_x
            self._py[alive] += self._pvy[alive] + drift_y
            self._plife[alive] -= 0.014

        elif self.particle_type == "shockwave":
            self._px[alive] += self._pvx[alive]
            self._py[alive] += self._pvy[alive]
            self._pvx[alive] *= 0.95
            self._pvy[alive] = self._pvy[alive] * 0.95 - 0.0008
            self._plife[alive] -= 0.032

        out_of_bounds = (
            (self._px < -41.5)
            | (self._px > 41.5)
            | (self._py > 1.25)
            | (self._py < -0.90)
        )
        self._plife[out_of_bounds] = 0.0
        self._plife = np.maximum(self._plife, 0.0)

        self._render_particles()

    def _render_particles(self):
        if self.particle_type == "off":
            self.particle_scatter.clear()
            for line in self.spark_lines:
                line.setVisible(False)
            return

        if self.particle_type == "sparks":
            for line in self.spark_lines:
                line.setVisible(False)

            alive_idx = np.flatnonzero(self._plife > 0.0)
            if alive_idx.size == 0:
                self.particle_scatter.clear()
                return

            spots = []
            for idx in alive_idx:
                life = float(self._plife[idx])
                band = int(self._pband[idx]) % self.band_count
                r, g, b = self.colors[band]
                twinkle = 0.75 + 0.25 * float(np.sin(self._phase * 3.0 + self._pseed[idx]))
                alpha = int(min(255, max(0, life * twinkle * 220)))

                spots.append({
                    "pos": (float(self._px[idx]), float(self._py[idx])),
                    "size": 1.8 + life * 1.4,
                    "symbol": "o",
                    "brush": pg.mkBrush(
                        min(r + 60, 255),
                        min(g + 60, 255),
                        min(b + 60, 255),
                        alpha,
                    ),
                    "pen": None,
                })

            self.particle_scatter.setData(spots=spots)
            return

        for line in self.spark_lines:
            line.setVisible(False)

        alive_idx = np.flatnonzero(self._plife > 0.0)
        if alive_idx.size == 0:
            self.particle_scatter.clear()
            return

        spots = []
        for idx in alive_idx:
            life = float(self._plife[idx])
            band = int(self._pband[idx]) % self.band_count
            r, g, b = self.colors[band]
            twinkle = 0.7 + 0.3 * float(np.sin(self._phase * 2.6 + self._pseed[idx]))
            pos = (float(self._px[idx]), float(self._py[idx]))

            if self.particle_type == "orbs":
                halo_alpha = int(min(255, max(0, life * twinkle * 32)))
                core_alpha = int(min(255, max(0, life * twinkle * 210)))

                spots.append({
                    "pos": pos,
                    "size": 8.0 + (1.0 - life) * 8.0,
                    "symbol": "o",
                    "brush": pg.mkBrush(r, g, b, halo_alpha),
                    "pen": None,
                })
                spots.append({
                    "pos": pos,
                    "size": 2.4 + life * 1.6,
                    "symbol": "o",
                    "brush": pg.mkBrush(
                        min(r + 65, 255),
                        min(g + 65, 255),
                        min(b + 65, 255),
                        core_alpha,
                    ),
                    "pen": None,
                })
            else:  # "shockwave"
                alpha_star = int(min(255, max(0, life * twinkle * 225)))
                size = 3.0 + life * 2.5
                pen = QPen(pg.mkColor(250, 252, 255, int(alpha_star * 0.7)))
                pen.setWidthF(0.8)
                brush = pg.mkBrush(min(r + 40, 255), min(g + 40, 255), min(b + 40, 255), alpha_star)
                spots.append({
                    "pos": pos,
                    "size": size,
                    "symbol": "o",
                    "brush": brush,
                    "pen": pen,
                })

        self.particle_scatter.setData(spots=spots)

    # =====================================
    # AUDIO UPDATE
    # =====================================

    def update(self, frequencies, magnitude):

        if frequencies is None or magnitude is None:
            self.target_levels.fill(self.idle_floor)
            return

        freqs = np.asarray(frequencies, dtype=np.float64)
        mags = np.asarray(magnitude, dtype=np.float64)

        if freqs.size == 0 or mags.size == 0:
            self.target_levels.fill(self.idle_floor)
            return

        mags = np.nan_to_num(mags, nan=0.0, posinf=0.0, neginf=0.0)
        bands = np.full(self.band_count, self.idle_floor, dtype=np.float64)

        for i in range(self.band_count):

            mask = (
                (freqs >= self.frequencies[i])
                & (freqs < self.frequencies[i + 1])
            )

            if np.any(mask):
                val = float(np.max(mags[mask])) * 12.0
                bands[i] = max(self.idle_floor, min(1.0, val))

        prev_targets = self.target_levels
        self.target_levels = bands

        if self.particle_type != "off":
            deltas = np.maximum(0.0, bands - prev_targets)
            active_bands = np.flatnonzero((bands > 0.28) & (deltas > 0.04))
            if active_bands.size > 0:
                spawn_count = int(min(8, 1 + np.sum(deltas[active_bands]) * 10))
                chosen = self._rng.choice(active_bands, size=spawn_count, replace=True)
                ox = self.x_positions[chosen] + self._rng.uniform(-0.25, 0.25, size=spawn_count)
                if self.particle_type == "shockwave":
                    oy = np.zeros(spawn_count, dtype=np.float64)
                else:
                    oy = np.minimum(self.levels[chosen], 0.95)
                intensity = float(np.clip(np.max(bands[chosen]), 0.0, 1.0))
                self._spawn_particles(spawn_count, chosen, ox, oy, intensity)

    def stop_decay(self):
        self.target_levels.fill(self.idle_floor)

    def reset(self):

        self.target_levels.fill(self.idle_floor)
        self.levels.fill(self.idle_floor)
        self.peaks.fill(self.idle_floor)
        self._ambient_phase = 0.0
        self._plife.fill(0.0)
        self.particle_scatter.clear()
        for line in self.spark_lines:
            line.setVisible(False)
        self._render_frame()

    # =====================================
    # ANIMATION & RENDERING
    # =====================================

    def animate(self):

        self._ambient_phase += 0.035

        effective_targets = self.target_levels.copy()
        is_idle = np.all(effective_targets <= self.idle_floor + 1e-6)

        if is_idle:
            wave = 0.5 + 0.5 * np.sin(
                self._ambient_phase + self.x_positions * 0.14
            )
            envelope = 0.65 + 0.35 * np.sin(self._ambient_phase * 0.45)
            ambient_height = self.idle_floor + wave * envelope * 0.042
            effective_targets = np.maximum(effective_targets, ambient_height)

        attack = 0.42 if self.mostima_mode else 0.48
        release = 0.065 if self.mostima_mode else 0.14

        rising = effective_targets > self.levels

        self.levels[rising] += (
            effective_targets[rising] - self.levels[rising]
        ) * attack

        self.levels[~rising] += (
            effective_targets[~rising] - self.levels[~rising]
        ) * release

        self.levels = np.clip(self.levels, self.idle_floor, 1.0)

        self.peaks = np.maximum(
            self.peaks - self.peak_decay,
            self.levels
        )
        self.peaks = np.clip(self.peaks, self.idle_floor, 1.0)

        self._render_frame()
        self._update_particles()

    def _quantize_level(self, value: float) -> float:
        step_size = 1.0 / self.steps_count
        quantized = np.floor(value / step_size) * step_size
        return max(self.idle_floor, float(quantized))

    def _render_frame(self):

        for i in range(self.band_count):

            x = self.x_positions[i]
            raw_h = float(self.levels[i])
            peak = float(self.peaks[i])

            if self.mode == "mirror_pulse":
                half_h = raw_h * 0.72
                for layer in self.glow_layers:
                    layer[i].setOpts(x=[x], y0=-half_h * 0.85, height=[half_h * 1.7])

                self.bars[i].setOpts(x=[x], y0=0.0, height=[half_h])
                self.mirror_bars[i].setOpts(x=[x], y0=-half_h, height=[half_h])
                self.reflection[i].setOpts(x=[x], y0=0.0, height=[0.0])

                peak_half = peak * 0.72
                if peak > self.idle_floor + 0.008:
                    self.peak_bars[i].setOpts(x=[x], y0=peak_half, height=[0.016])
                else:
                    self.peak_bars[i].setOpts(x=[x], y0=0.0, height=[0.0])

            elif self.mode == "stepped":
                height = self._quantize_level(raw_h)
                for layer in self.glow_layers:
                    layer[i].setOpts(x=[x], y0=0.0, height=[height * 0.92])

                self.bars[i].setOpts(x=[x], y0=0.0, height=[height])
                self.mirror_bars[i].setOpts(x=[x], y0=0.0, height=[0.0])
                self.reflection[i].setOpts(x=[x], y0=0.0, height=[0.0])

                if peak > self.idle_floor + 0.008:
                    peak_y0 = max(self.idle_floor, peak - 0.018)
                    self.peak_bars[i].setOpts(x=[x], y0=peak_y0, height=[0.018])
                else:
                    self.peak_bars[i].setOpts(x=[x], y0=0.0, height=[0.0])

            else:  # "neon_bars"
                for layer in self.glow_layers:
                    layer[i].setOpts(x=[x], y0=0.0, height=[raw_h])

                self.bars[i].setOpts(x=[x], y0=0.0, height=[raw_h])
                self.mirror_bars[i].setOpts(x=[x], y0=0.0, height=[0.0])

                active_height = max(0.0, raw_h - self.idle_floor)
                reflection_height = active_height * 0.65
                self.reflection[i].setOpts(
                    x=[x],
                    y0=-reflection_height,
                    height=[reflection_height]
                )

                peak_height = 0.018
                if peak > self.idle_floor + 0.008:
                    peak_y0 = max(self.idle_floor, peak - peak_height)
                    peak_h = peak_height
                else:
                    peak_y0 = 0.0
                    peak_h = 0.0

                self.peak_bars[i].setOpts(
                    x=[x],
                    y0=peak_y0,
                    height=[peak_h]
                )