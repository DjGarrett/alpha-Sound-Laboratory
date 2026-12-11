import sys

import numpy as np
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
import pyqtgraph as pg

from src.audio.audio_worker import AudioWorker
from src.visualizers.spectrum import SpectrumVisualizer
from src.visualizers.spectrogram import SpectrogramVisualizer
from src.visualizers.waveform import WaveformVisualizer


class SpectrumAlpha(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("αlpha | Sound Laboratory")
        self.resize(1440, 900)
        self.setMinimumSize(1050, 700)

        self.worker = None
        self.sensitivity = 1.0
        self._prev_palette_idx = -1
        self._prev_particle_idx = -1

        self.setStyleSheet("""
            QMainWindow {
                background-color: #0B0B0D;
            }

            QWidget {
                color: #EAEAEA;
                font-family: Segoe UI;
            }

            QLabel#brand {
                color: #FFFFFF;
                font-size: 32px;
                font-weight: bold;
            }

            QLabel#eyebrow {
                color: #85858D;
                font-size: 10px;
                letter-spacing: 3px;
            }

            QLabel#heroTitle {
                color: #FFFFFF;
                font-size: 27px;
                font-weight: bold;
            }

            QLabel#heroDescription {
                color: #92929B;
                font-size: 12px;
            }

            QLabel#sectionTitle {
                color: #FFFFFF;
                font-size: 13px;
                font-weight: bold;
                letter-spacing: 1px;
            }

            QLabel#sectionSubtitle {
                color: #777781;
                font-size: 10px;
            }

            QLabel#status {
                color: #00D9FF;
                font-size: 11px;
                font-weight: bold;
            }

            QLabel#metadata {
                color: #777781;
                font-size: 10px;
                letter-spacing: 1px;
            }

            QFrame#panel {
                background-color: #111115;
                border: 1px solid #25252C;
                border-radius: 9px;
            }

            QPushButton {
                background-color: #F0F0F0;
                color: #101014;
                border: none;
                border-radius: 5px;
                padding: 11px 25px;
                font-size: 10px;
                font-weight: bold;
                letter-spacing: 1px;
            }

            QPushButton:hover {
                background-color: #00D9FF;
                color: #080B14;
            }

            QPushButton:checked {
                background-color: #B47BFF;
                color: #0B0714;
            }

            QPushButton:disabled {
                background-color: #292930;
                color: #696973;
            }

            QPushButton#mostima {
                font-family: "Georgia", "Palatino Linotype", "Times New Roman", serif;
                font-style: italic;
                font-size: 13px;
                font-weight: bold;
                letter-spacing: 0.5px;
                padding: 9px 24px;
            }

            QPushButton#stop {
                background-color: #19191F;
                color: #FF668D;
                border: 1px solid #633044;
            }

            QPushButton#stop:hover {
                background-color: #633044;
                color: white;
            }

            QComboBox {
                background-color: #16161C;
                color: #EAEAEA;
                border: 1px solid #2A2A35;
                border-radius: 4px;
                padding: 3px 10px;
                font-size: 10px;
                font-weight: bold;
            }

            QComboBox:hover {
                border-color: #00D9FF;
            }

            QComboBox QAbstractItemView {
                background-color: #111115;
                color: #EAEAEA;
                selection-background-color: #00D9FF;
                selection-color: #080B14;
            }

            QFrame#separator {
                background-color: #292930;
                max-height: 1px;
                min-height: 1px;
                border: none;
            }
        """)

        self.create_interface()

        self._low_history = 0.0
        self._beat_pulse = 0.0
        self._beat_cooldown = 0

        self.animation_timer = QTimer(self)
        self.animation_timer.timeout.connect(self.animate_visualizers)
        self.animation_timer.start(25)

    def create_interface(self):

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(28, 22, 28, 20)
        main_layout.setSpacing(17)
        self.main_layout = main_layout

        # HEADER

        header = QHBoxLayout()

        brand_layout = QVBoxLayout()
        brand_layout.setSpacing(1)

        brand = QLabel("αlpha")
        brand.setObjectName("brand")

        brand_subtitle = QLabel("UNDERGROUND SOUND CULTURE")
        brand_subtitle.setObjectName("eyebrow")

        brand_layout.addWidget(brand)
        brand_layout.addWidget(brand_subtitle)

        header.addLayout(brand_layout)
        header.addStretch()

        header_info = QVBoxLayout()
        header_info.setSpacing(5)

        self.status_label = QLabel("● SYSTEM READY")
        self.status_label.setObjectName("status")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignRight)

        system_label = QLabel("SOUND LABORATORY / VERSION 01")
        system_label.setObjectName("metadata")
        system_label.setAlignment(Qt.AlignmentFlag.AlignRight)

        header_info.addWidget(self.status_label)
        header_info.addWidget(system_label)

        header.addLayout(header_info)
        main_layout.addLayout(header)

        # SEPARATOR

        separator = QFrame()
        separator.setObjectName("separator")
        main_layout.addWidget(separator)

        # HERO SECTION

        hero_layout = QHBoxLayout()
        hero_layout.setSpacing(20)

        hero_text = QVBoxLayout()
        hero_text.setSpacing(7)

        eyebrow = QLabel("REAL-TIME AUDIO ANALYSIS")
        eyebrow.setObjectName("eyebrow")

        hero_title = QLabel("Explore the sound.")
        hero_title.setObjectName("heroTitle")

        hero_description = QLabel(
            "An experimental space for sound visualization, "
            "frequency analysis and electronic music."
        )
        hero_description.setObjectName("heroDescription")
        hero_description.setWordWrap(True)

        hero_text.addWidget(eyebrow)
        hero_text.addWidget(hero_title)
        hero_text.addWidget(hero_description)

        self.energy_label = QLabel("LOW 00%   |   MID 00%   |   HIGH 00%")
        self.energy_label.setObjectName("metadata")

        hero_layout.addLayout(hero_text)
        hero_layout.addStretch()
        hero_layout.addWidget(self.energy_label, alignment=Qt.AlignmentFlag.AlignBottom)

        main_layout.addLayout(hero_layout)

        # MAIN SPECTRUM

        self.spectrum_mode_combo = QComboBox()
        self.spectrum_mode_combo.addItem("NEON BARS", "neon_bars")
        self.spectrum_mode_combo.addItem("MIRROR PULSE", "mirror_pulse")
        self.spectrum_mode_combo.addItem("STEPPED ANALYZER", "stepped")
        self.spectrum_mode_combo.currentIndexChanged.connect(self.on_spectrum_mode_changed)

        self.spectrum_palette_combo = QComboBox()
        self.spectrum_palette_combo.addItem("CYBER NEON", "cyber_neon")
        self.spectrum_palette_combo.addItem("SOLAR CRIMSON", "solar_crimson")
        self.spectrum_palette_combo.addItem("ACID EMERALD", "acid_emerald")
        self.spectrum_palette_combo.addItem("HYPER VIOLET", "hyper_violet")
        self.spectrum_palette_combo.addItem("ARCTIC MONO", "arctic_mono")
        self.spectrum_palette_combo.currentIndexChanged.connect(self.on_spectrum_palette_changed)

        self.spectrum_particle_combo = QComboBox()
        self.spectrum_particle_combo.addItem("PARTICLES: SPARKS", "sparks")
        self.spectrum_particle_combo.addItem("PARTICLES: ORBS", "orbs")
        self.spectrum_particle_combo.addItem("PARTICLES: SHOCKWAVE", "shockwave")
        self.spectrum_particle_combo.addItem("PARTICLES: OFF", "off")
        self.spectrum_particle_combo.currentIndexChanged.connect(self.on_spectrum_particle_changed)

        spectrum_controls = QHBoxLayout()
        spectrum_controls.setSpacing(8)
        spectrum_controls.addWidget(self.spectrum_mode_combo)
        spectrum_controls.addWidget(self.spectrum_palette_combo)
        spectrum_controls.addWidget(self.spectrum_particle_combo)

        spectrum_container = QWidget()
        spectrum_container.setLayout(spectrum_controls)

        self.spectrum_plot = pg.PlotWidget()
        self.spectrum_panel = self.create_panel(
            "01 / FREQUENCY SPECTRUM",
            "LIVE FREQUENCY RESPONSE",
            self.spectrum_plot,
            header_extra=spectrum_container,
        )
        main_layout.addWidget(self.spectrum_panel, 5)
        self._spectrum_layout_idx = main_layout.count() - 1

        # SECONDARY VISUALIZATIONS

        bottom_layout = QGridLayout()
        bottom_layout.setSpacing(15)
        self.bottom_layout = bottom_layout

        self.waveform_plot = pg.PlotWidget()
        self.spectrogram_plot = pg.PlotWidget()

        self.waveform_panel = self.create_panel(
            "02 / WAVEFORM",
            "TIME DOMAIN",
            self.waveform_plot
        )

        self.spectrogram_panel = self.create_panel(
            "03 / SPECTROGRAM",
            "FREQUENCY OVER TIME",
            self.spectrogram_plot
        )

        bottom_layout.addWidget(self.waveform_panel, 0, 0)
        bottom_layout.addWidget(self.spectrogram_panel, 0, 1)

        main_layout.addLayout(bottom_layout, 3)
        self._bottom_layout_idx = main_layout.count() - 1

        # VISUALIZERS

        self.spectrum = SpectrumVisualizer(self.spectrum_plot)
        self.waveform = WaveformVisualizer(self.waveform_plot)
        self.spectrogram = SpectrogramVisualizer(self.spectrogram_plot)

        # CONTROLS

        controls = QHBoxLayout()
        controls.setSpacing(10)

        self.start_button = QPushButton("▶   START ENGINE")
        self.stop_button = QPushButton("■   STOP ENGINE")
        self.stop_button.setObjectName("stop")
        self.stop_button.setEnabled(False)

        self.sensitivity_combo = QComboBox()
        self.sensitivity_combo.addItem("GAIN: 1.0X", 1.0)
        self.sensitivity_combo.addItem("GAIN: 0.75X", 0.75)
        self.sensitivity_combo.addItem("GAIN: 1.5X", 1.5)
        self.sensitivity_combo.addItem("GAIN: 2.0X", 2.0)
        self.sensitivity_combo.currentIndexChanged.connect(self.on_sensitivity_changed)

        self.focus_button = QPushButton("⛶   FOCUS SPECTRUM [F]")
        self.focus_button.clicked.connect(self.toggle_focus_mode)

        self.mostima_button = QPushButton("◈   Mostima")
        self.mostima_button.setObjectName("mostima")
        self.mostima_button.setCheckable(True)
        self.mostima_button.clicked.connect(self.toggle_mostima_archive)

        self.start_button.clicked.connect(self.start_audio)
        self.stop_button.clicked.connect(self.stop_audio)

        controls.addWidget(self.start_button)
        controls.addWidget(self.stop_button)
        controls.addWidget(self.sensitivity_combo)
        controls.addWidget(self.focus_button)
        controls.addWidget(self.mostima_button)
        controls.addStretch()

        audio_info = QLabel(
            "INPUT: SYSTEM LOOPBACK     "
            "SAMPLE RATE: 48,000 HZ"
        )
        audio_info.setObjectName("metadata")
        controls.addWidget(audio_info)

        main_layout.addLayout(controls)

        # FOOTER

        footer_separator = QFrame()
        footer_separator.setObjectName("separator")
        main_layout.addWidget(footer_separator)

        footer = QHBoxLayout()

        footer_left = QLabel("αlpha / SOUND LABORATORY")
        footer_left.setObjectName("metadata")

        footer_right = QLabel("EXPERIMENTAL AUDIO VISUALIZATION")
        footer_right.setObjectName("metadata")

        footer.addWidget(footer_left)
        footer.addStretch()
        footer.addWidget(footer_right)

        main_layout.addLayout(footer)

    def create_panel(self, title, subtitle, plot, header_extra=None):

        panel = QFrame()
        panel.setObjectName("panel")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(15, 13, 15, 13)
        layout.setSpacing(9)

        heading = QHBoxLayout()

        title_label = QLabel(title)
        title_label.setObjectName("sectionTitle")

        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("sectionSubtitle")

        heading.addWidget(title_label)
        heading.addStretch()
        if header_extra is not None:
            heading.addWidget(header_extra)
            heading.addSpacing(10)
        heading.addWidget(subtitle_label)

        layout.addLayout(heading)
        layout.addWidget(plot)

        return panel

    def on_spectrum_mode_changed(self, index: int):
        mode = self.spectrum_mode_combo.itemData(index)
        if mode:
            self.spectrum.set_mode(mode)

    def on_spectrum_palette_changed(self, index: int):
        palette = self.spectrum_palette_combo.itemData(index)
        if palette:
            self.spectrum.set_palette(palette)

    def on_spectrum_particle_changed(self, index: int):
        particle_type = self.spectrum_particle_combo.itemData(index)
        if particle_type:
            self.spectrum.set_particle_type(particle_type)

    def on_sensitivity_changed(self, index: int):
        gain = self.sensitivity_combo.itemData(index)
        if gain is not None:
            self.sensitivity = float(gain)

    def toggle_focus_mode(self):
        focus_active = self.waveform_panel.isVisible()

        if focus_active:
            self.waveform_panel.setVisible(False)
            self.spectrogram_panel.setVisible(False)
            self.main_layout.setStretch(self._spectrum_layout_idx, 8)
            self.main_layout.setStretch(self._bottom_layout_idx, 0)
            self.focus_button.setText("◱   FULL LAB [F]")
        else:
            self.waveform_panel.setVisible(True)
            self.spectrogram_panel.setVisible(True)
            self.main_layout.setStretch(self._spectrum_layout_idx, 5)
            self.main_layout.setStretch(self._bottom_layout_idx, 3)

            self.spectrum_panel.setMinimumHeight(0)
            self.spectrum_plot.setMinimumHeight(0)
            self.waveform_panel.setMinimumHeight(0)
            self.spectrogram_panel.setMinimumHeight(0)

            self.spectrum_panel.updateGeometry()
            self.spectrum_plot.updateGeometry()
            self.waveform_panel.updateGeometry()
            self.spectrogram_panel.updateGeometry()
            self.focus_button.setText("⛶   FOCUS SPECTRUM [F]")

        self.main_layout.invalidate()
        self.main_layout.activate()
        QApplication.processEvents()

    def toggle_mostima_archive(self, checked: bool):
        self.spectrum.set_mostima_mode(checked)

        if checked:
            self._prev_palette_idx = self.spectrum_palette_combo.currentIndex()
            self._prev_particle_idx = self.spectrum_particle_combo.currentIndex()

            palette_idx = self.spectrum_palette_combo.findData("hyper_violet")
            particle_idx = self.spectrum_particle_combo.findData("orbs")

            if palette_idx != -1:
                self.spectrum_palette_combo.setCurrentIndex(palette_idx)
            if particle_idx != -1:
                self.spectrum_particle_combo.setCurrentIndex(particle_idx)

            self.mostima_button.setText("◈   Mostima: Active")
            self.status_label.setText("● ARCHIVE: MOSTIMA [SUSPENDED FREQ]")
        else:
            if self._prev_palette_idx != -1:
                self.spectrum_palette_combo.setCurrentIndex(self._prev_palette_idx)
            if self._prev_particle_idx != -1:
                self.spectrum_particle_combo.setCurrentIndex(self._prev_particle_idx)

            self.mostima_button.setText("◈   Mostima")
            if self.worker is not None and self.worker.isRunning():
                self.status_label.setText("● AUDIO ENGINE ACTIVE")
            else:
                self.status_label.setText("● SYSTEM READY")

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_F and not event.isAutoRepeat():
            self.toggle_focus_mode()
            event.accept()
            return
        super().keyPressEvent(event)

    def _reset_beat_state(self):
        self._low_history = 0.0
        self._beat_pulse = 0.0
        self._beat_cooldown = 0
        self.energy_label.setText("LOW 00%   |   MID 00%   |   HIGH 00%")

    def update_band_energy(self, low: float, mid: float, high: float):
        low_clamped = max(0.0, min(1.0, float(low) * self.sensitivity))
        mid_clamped = max(0.0, min(1.0, float(mid) * self.sensitivity))
        high_clamped = max(0.0, min(1.0, float(high) * self.sensitivity))

        delta_low = low_clamped - self._low_history
        self._low_history = self._low_history * 0.78 + low_clamped * 0.22

        if (
            low_clamped > 0.24
            and delta_low > 0.08
            and self._beat_cooldown == 0
        ):
            self._beat_pulse = 1.0
            self._beat_cooldown = 8

            if self.spectrum.particle_type != "off":
                low_indices = np.arange(0, 18)
                chosen = self.spectrum._rng.choice(low_indices, size=5, replace=False)
                ox = self.spectrum.x_positions[chosen] + self.spectrum._rng.uniform(-0.2, 0.2, size=5)
                oy = np.minimum(self.spectrum.levels[chosen], 0.9)
                self.spectrum._spawn_particles(
                    5,
                    chosen,
                    ox,
                    oy,
                    min(1.0, low_clamped + 0.25),
                )

        pulse_marker = " *" if self._beat_pulse > 0.35 else ""
        self.energy_label.setText(
            f"LOW {int(low_clamped * 100):02d}%{pulse_marker}   |   "
            f"MID {int(mid_clamped * 100):02d}%   |   "
            f"HIGH {int(high_clamped * 100):02d}%"
        )

    def animate_visualizers(self):

        if self._beat_cooldown > 0:
            self._beat_cooldown -= 1

        if self._beat_pulse > 0.0:
            self._beat_pulse = max(0.0, self._beat_pulse - 0.08)

        self.spectrum.animate()
        self.waveform.animate()
        self.spectrogram.animate()

    def start_audio(self):

        if self.worker is not None and self.worker.isRunning():
            return

        self.worker = AudioWorker()

        self.worker.audio_data.connect(self.update_visualizers)
        self.worker.band_energy.connect(self.update_band_energy)
        self.worker.error.connect(self.show_error)
        self.worker.finished.connect(self.audio_finished)

        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)

        self.status_label.setText("● CONNECTING ENGINE...")
        self.worker.start()

    def update_visualizers(self, frequencies, magnitude, audio):

        if magnitude is not None:
            mags = np.asarray(magnitude, dtype=np.float64)
            mags = np.nan_to_num(mags, nan=0.0, posinf=0.0, neginf=0.0)
            scaled_magnitude = np.clip(mags * self.sensitivity, 0.0, 1.0)
        else:
            scaled_magnitude = magnitude

        self.spectrum.update(frequencies, scaled_magnitude)
        self.waveform.update(audio)
        self.spectrogram.update(scaled_magnitude, frequencies)

        if not self.mostima_button.isChecked():
            self.status_label.setText("● AUDIO ENGINE ACTIVE")

    def stop_audio(self):

        if self.worker is not None and self.worker.isRunning():
            self.status_label.setText("● STOPPING ENGINE...")
            self.spectrum.stop_decay()
            self.spectrogram.set_active(False)
            self._reset_beat_state()
            self.worker.stop()

    def show_error(self, message):

        self.status_label.setText("● ENGINE ERROR")
        print("Audio error:", message)

    def audio_finished(self):

        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.spectrum.stop_decay()
        self.spectrogram.set_active(False)
        self._reset_beat_state()

        if "ERROR" not in self.status_label.text():
            if self.mostima_button.isChecked():
                self.status_label.setText("● ARCHIVE: MOSTIMA [SUSPENDED FREQ]")
            else:
                self.status_label.setText("● SYSTEM READY")

    def closeEvent(self, event):

        self.animation_timer.stop()

        if self.worker is not None and self.worker.isRunning():
            self.worker.stop()

        event.accept()


if __name__ == "__main__":

    app = QApplication(sys.argv)

    pg.setConfigOptions(antialias=True)

    window = SpectrumAlpha()
    window.show()

    sys.exit(app.exec())