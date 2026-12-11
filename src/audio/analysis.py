
import numpy as np


def calculate_fft(audio, sample_rate=48000):

    # Convertir audio estéreo a mono
    if audio.ndim == 2:
        audio = np.mean(audio, axis=1)

    # Eliminar componente continua
    audio = audio - np.mean(audio)

    # Aplicar ventana Hann
    window = np.hanning(len(audio))
    audio_windowed = audio * window

    # Transformada rápida de Fourier
    fft_result = np.fft.rfft(audio_windowed)

    # Calcular magnitudes
    magnitude = np.abs(fft_result)

    # Normalizar amplitudes
    magnitude = magnitude / (np.sum(window) / 2)

    # Obtener frecuencias
    frequencies = np.fft.rfftfreq(
        len(audio),
        d=1 / sample_rate
    )

    return frequencies, magnitude


if __name__ == "__main__":

    print("Spectrum Alpha - FFT Engine")
    print("FFT module loaded successfully!")
