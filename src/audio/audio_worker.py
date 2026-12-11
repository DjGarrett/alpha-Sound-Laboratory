import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal

from .audio_engine import AudioEngine


class AudioWorker(QThread):

    audio_data = pyqtSignal(object, object, object)
    band_energy = pyqtSignal(float, float, float)
    error = pyqtSignal(str)

    def __init__(self):
        super().__init__()

        self.engine = AudioEngine()
        self.running = False

    @staticmethod
    def _compute_band_energies(frequencies, magnitude):
        if frequencies is None or magnitude is None:
            return 0.0, 0.0, 0.0

        freqs = np.asarray(frequencies, dtype=np.float64)
        mags = np.asarray(magnitude, dtype=np.float64)

        if freqs.size == 0 or mags.size == 0:
            return 0.0, 0.0, 0.0

        size = min(freqs.size, mags.size)
        freqs = freqs[:size]
        mags = np.nan_to_num(mags[:size], nan=0.0, posinf=0.0, neginf=0.0)

        low_mask = (freqs >= 20.0) & (freqs < 250.0)
        mid_mask = (freqs >= 250.0) & (freqs < 4000.0)
        high_mask = (freqs >= 4000.0) & (freqs <= 20000.0)

        low = float(np.clip(np.mean(mags[low_mask]) * 12.0, 0.0, 1.0)) if np.any(low_mask) else 0.0
        mid = float(np.clip(np.mean(mags[mid_mask]) * 15.0, 0.0, 1.0)) if np.any(mid_mask) else 0.0
        high = float(np.clip(np.mean(mags[high_mask]) * 20.0, 0.0, 1.0)) if np.any(high_mask) else 0.0

        return low, mid, high

    def run(self):

        try:
            self.engine.start()
            self.running = True

            while self.running:

                frequencies, magnitude, audio = (
                    self.engine.process()
                )

                if frequencies is not None:
                    self.audio_data.emit(
                        frequencies,
                        magnitude,
                        audio
                    )

                    low, mid, high = self._compute_band_energies(
                        frequencies,
                        magnitude
                    )
                    self.band_energy.emit(low, mid, high)

        except Exception as e:
            self.error.emit(str(e))

        finally:
            self.running = False
            self.engine.stop()

    def stop(self):

        self.running = False
        self.wait()