import numpy as np
import pyqtgraph as pg


class WaveformVisualizer:

    def __init__(self, plot):

        self.plot = plot

        # CONFIGURACION DEL PANEL
        self.plot.setBackground("#080B14")
        self.plot.showGrid(x=False, y=False)
        self.plot.setMouseEnabled(x=False, y=False)

        self.plot.setYRange(-1.15, 1.15)
        self.sample_count = 1024
        self.plot.setXRange(0, self.sample_count, padding=0)

        self.plot.hideAxis("left")
        self.plot.hideAxis("bottom")

        # LINEA CENTRAL
        self.center_line = pg.InfiniteLine(
            pos=0,
            angle=0,
            pen=pg.mkPen("#263449", width=1)
        )
        self.plot.addItem(self.center_line)

        # ESTADO DEL AUDIO
        self.audio = np.zeros(self.sample_count, dtype=np.float32)
        self._dirty = True

        # CAPA DE BRILLO LIGERA
        self.glow_curve = self.plot.plot(
            pen=pg.mkPen(color=(0, 220, 255, 24), width=7)
        )

        # ONDA PRINCIPAL
        self.curve = self.plot.plot(
            pen=pg.mkPen("#42E8FF", width=2.0)
        )

        # DETALLE SECUNDARIO
        self.detail_curve = self.plot.plot(
            pen=pg.mkPen("#A855F7", width=1)
        )

        self.x = np.arange(self.sample_count, dtype=np.float32)

        # PRIMER DIBUJO
        self._draw()

    def update(self, audio):

        if audio is None or len(audio) == 0:
            return

        audio = np.asarray(audio, dtype=np.float32)

        # CONVERTIR ESTEREO A MONO
        if audio.ndim == 2:
            audio = np.mean(audio, axis=1)

        # ELIMINAR COMPONENTE DC
        audio = audio - np.mean(audio)

        # AJUSTAR AL TAMAÑO DEL VISUALIZADOR
        if len(audio) != self.sample_count:
            old_x = np.linspace(0, 1, len(audio))
            new_x = np.linspace(0, 1, self.sample_count)
            audio = np.interp(new_x, old_x, audio).astype(np.float32)

        self.audio = audio
        self._dirty = True

    def animate(self):

        if not self._dirty:
            return

        self._draw()
        self._dirty = False

    def _draw(self):

        audio = self.audio
        self.glow_curve.setData(self.x, audio)
        self.curve.setData(self.x, audio)
        self.detail_curve.setData(self.x, audio * 0.985)