# αlpha | Sound Laboratory

Laboratorio experimental de análisis y visualización de audio en tiempo real construido con **Python**, **PyQt6** y **pyqtgraph**.

## Características

- **Espectro de frecuencia (`01 / FREQUENCY SPECTRUM`)**: 80 bandas distribuidas de forma logarítmica entre `20 Hz` y `20 kHz`, con indicadores de pico, reflejo y marcas en `60 Hz`, `1 kHz` y `10 kHz`.
- **Modos de visualización**: `NEON BARS`, `MIRROR PULSE` y `STEPPED ANALYZER`.
- **Paletas de color**: `CYBER NEON`, `SOLAR CRIMSON`, `ACID EMERALD`, `HYPER VIOLET` y `ARCTIC MONO`.
- **Sistemas de partículas**: `SPARKS`, `ORBS`, `SHOCKWAVE` o desactivadas (`OFF`).
- **Paneles secundarios**: forma de onda (`02 / WAVEFORM`) y espectrograma (`03 / SPECTROGRAM`).
- **Controles en vivo**: ganancia (`0.75X` a `2.0X`), medidor de energía en `LOW / MID / HIGH`, modo enfoque (`F`) y perfil **Mostima**.

## Estructura del proyecto

```text
├── main.py
└── src/
    ├── audio/
    │   └── audio_worker.py
    └── visualizers/
        ├── spectrum.py
        ├── waveform.py
        └── spectrogram.py
