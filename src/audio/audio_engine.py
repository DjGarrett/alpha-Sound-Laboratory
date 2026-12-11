
import soundcard as sc
import numpy as np

try:
    from .analysis import calculate_fft
except ImportError:
    from analysis import calculate_fft


SAMPLE_RATE = 48000
BLOCK_SIZE = 2048


class AudioEngine:

    def __init__(self):
        self.speaker = sc.default_speaker()

        self.loopback = sc.get_microphone(
            id=str(self.speaker.name),
            include_loopback=True
        )

        self.recorder = None

    def start(self):
        self.recorder = self.loopback.recorder(
            samplerate=SAMPLE_RATE,
            channels=2
        )

        self.recorder.__enter__()

        print("Spectrum Alpha Audio Engine: STARTED")

    def process(self):

        if self.recorder is None:
            return None, None, None

        audio = self.recorder.record(
            numframes=BLOCK_SIZE
        )

        frequencies, magnitude = calculate_fft(
            audio,
            SAMPLE_RATE
        )

        return frequencies, magnitude, audio

    def stop(self):

        if self.recorder is not None:
            self.recorder.__exit__(None, None, None)
            self.recorder = None

            print("Audio Engine: STOPPED")


if __name__ == "__main__":

    engine = AudioEngine()

    try:
        engine.start()

        print("Reproduce música en tu PC...\n")

        for i in range(100):

            frequencies, magnitude, audio = engine.process()

            if frequencies is not None:

                valid = (frequencies >= 20) & (frequencies <= 20000)

                if np.any(valid):
                    valid_indices = np.where(valid)[0]
                    dominant_index = valid_indices[
                        np.argmax(magnitude[valid])
                    ]

                    dominant_frequency = frequencies[dominant_index]

                    print(
                        f"Dominant Frequency: "
                        f"{dominant_frequency:.2f} Hz"
                    )

    except KeyboardInterrupt:
        print("\nCapture interrupted.")

    finally:
        engine.stop()
