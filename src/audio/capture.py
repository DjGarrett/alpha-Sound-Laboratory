
import soundcard as sc
import numpy as np

import time


SAMPLE_RATE = 48000
BLOCK_SIZE = 1024
DURATION = 10


def test_audio_capture():

    print("\n================================")
    print("       SPECTRUM ALPHA")
    print("       AUDIO CAPTURE TEST")
    print("================================\n")

    # Obtener dispositivo predeterminado
    speaker = sc.default_speaker()

    print("DEVICE:")
    print(speaker.name)

    # Obtener entrada Loopback
    microphone = sc.get_microphone(
        id=str(speaker.name),
        include_loopback=True
    )

    print("\nLOOPBACK:")
    print(microphone.name)

    print("\nStarting audio capture...")
    print("Play some music on your PC.\n")

    try:

        with microphone.recorder(
            samplerate=SAMPLE_RATE,
            channels=2
        ) as recorder:

            start_time = time.time()

            while time.time() - start_time < DURATION:

                audio = recorder.record(
                    numframes=BLOCK_SIZE
                )

                # Calcular volumen RMS
                rms = np.sqrt(np.mean(audio ** 2))

                # Calcular pico máximo
                peak = np.max(np.abs(audio))

                print(
                    f"RMS: {rms:.5f} | "
                    f"PEAK: {peak:.5f}"
                )

        print("\nCapture completed successfully!")

    except Exception as error:

        print("\nAUDIO CAPTURE ERROR:")
        print(error)


if __name__ == "__main__":
    test_audio_capture()
