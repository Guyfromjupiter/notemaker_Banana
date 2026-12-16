# ================================================================================================
# coded by = Sukumar Neelam (Panda supremacy)
# date of change = 5/12/2026 (dd/mm/yyyy)
# ================================================================================================
import os
import subprocess

video_path = "/home/guyfromjupiter/Projects/Notes_Maker/tut_mem_c.mp4"

def_out_dir = "/home/guyfromjupiter/Projects/Notes_Maker/output_audio/"


class Audio_ex:
    def __init__(self, video_path: str, out_dir: str = def_out_dir):
        self.video_path = video_path
        self.out_dir = out_dir

    def subprocess(self):
        if not os.path.isfile(self.video_path):
            print("game over, bonkers, there is no file you goose")
            raise SystemExit(1)

        os.makedirs(self.out_dir, exist_ok=True)
        try:
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    self.video_path,
                    "-vn",  # drop video track
                    "-ac",
                    "1",  # mono (best for speech models)
                    "-ar",
                    "16000",  # 16 kHz sample rate
                    "-f",
                    "segment",
                    "-segment_time",
                    "300",  # 5-minute chunks (300 seconds)
                    "-c:a",
                    "pcm_s16le",  # standard uncompressed 16-bit WAV
                    os.path.join(self.out_dir, "chunk_%03d.wav"),
                ],
                check=True,
            )

        except FileNotFoundError:
            print("BAKA BAKA BAKA, NO FFMPEG!!!!")
            raise SystemExit(1)

        except:
            print("I don't know man. FFMPEG is going nuts or something")
            raise SystemExit(exc.returncode)
        print("Audio segment ready in", self.out_dir)


if __name__ == "__main__":
    extractor = Audio_ex(video_path)
    extractor.extract_audio()
