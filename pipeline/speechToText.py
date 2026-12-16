# =================================================================================================
# coder = sukumar neelam (pana supremacy)
# date of modification = 06/12/2026 (dd/mm/yyyy)
# =================================================================================================


import glob
import os
from faster_whisper import WhisperModel

audio_dir = "/home/guyfromjupiter/Projects/Notes_Maker/output_audio"


class Stt:
    def __init__(self, audio_dir, model_size):
        self.audio_dir = audio_dir
        self.model_size = model_size
        self.model = WhisperModel(model_size, device="cpu", compute_type="int8")

    def farttoshit(self):
        audio_file = sorted(glob.glob(os.path.join(self.audio_dir, "chunk_*.wav")))

        if not audio_file:
            raise FileNotFoundError(f"game over, no file found in {self.audio_dir}")

        for idx, audio_path in enumerate(audio_file):
            offset = idx * 300
            segments, info = self.model.transcribe(audio_path, beam_size=5)
            print(
                "Detected language '%s' with probability %f"
                % (info.language, info.language_probability)
            )
            for segment in segments:
                yield {
                    "chunk_idx": idx,
                    "start": segment.start + offset,
                    "end": segment.end + offset,
                    "text": segment.text.strip(),
                }


# Using yield turns transcribe_chunks into a generator—
# it produces one segment dictionary at a time on demand
# instead of building and holding the entire list of segments from every 5-minute
# chunk in memory first.
