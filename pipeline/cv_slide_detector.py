from pathlib import Path
import cv2


class SlideDetector:
    def __init__(
        self,
        sample_interval_sec: float = 1.0,
        pixel_delta: int = 25,
        change_threshold: float = 0.10,
        cooldown_sec: float = 3.0,
        target_width: int = 640,
    ):
        self.sample_interval_sec = sample_interval_sec
        self.pixel_delta = pixel_delta
        self.change_threshold = change_threshold
        self.cooldown_sec = cooldown_sec
        self.target_width = target_width

    def _preprocess(self, bgr_frame):
        h, w = bgr_frame.shape[:2]
        if w > self.target_width:
            scale = self.target_width / float(w)
            resized = cv2.resize(
                bgr_frame,
                (int(w * scale), int(h * scale)),
                interpolation=cv2.INTER_AREA,
            )
        else:
            resized = bgr_frame

        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
        return cv2.GaussianBlur(gray, (5, 5), 0)

    def _change_ratio(self, prev_gray, curr_gray) -> float:
        diff = cv2.absdiff(prev_gray, curr_gray)
        _, mask = cv2.threshold(diff, self.pixel_delta, 255, cv2.THRESH_BINARY)
        total = mask.shape[0] * mask.shape[1]
        if total == 0:
            return 0.0
        return float(cv2.countNonZero(mask)) / float(total)

    def detect_slides(self, video_path: str | Path, slides_dir: str | Path) -> list[dict]:
        src = Path(video_path)
        if not src.exists():
            return []

        out_dir = Path(slides_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        cap = cv2.VideoCapture(str(src))
        if not cap.isOpened():
            return []

        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps is None or fps <= 0.0:
            fps = 30.0

        step_frames = max(1, int(round(fps * self.sample_interval_sec)))
        prev_processed = None
        last_saved_ts = -1e9
        slide_index = 0
        frame_idx = 0
        events: list[dict] = []

        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                break

            if frame_idx % step_frames == 0:
                ts = frame_idx / fps
                curr_processed = self._preprocess(frame)

                if prev_processed is None:
                    slide_index += 1
                    img_name = f"slide_{slide_index:02d}_{ts:.1f}s.png"
                    img_path = out_dir / img_name
                    cv2.imwrite(str(img_path), frame)
                    events.append(
                        {
                            "slide_num": slide_index,
                            "timestamp": round(ts, 2),
                            "frame_idx": frame_idx,
                            "change_ratio": 1.0,
                            "image_path": str(img_path),
                        }
                    )
                    prev_processed = curr_processed
                    last_saved_ts = ts
                else:
                    ratio = self._change_ratio(prev_processed, curr_processed)
                    if ratio >= self.change_threshold and (ts - last_saved_ts) >= self.cooldown_sec:
                        slide_index += 1
                        img_name = f"slide_{slide_index:02d}_{ts:.1f}s.png"
                        img_path = out_dir / img_name
                        cv2.imwrite(str(img_path), frame)
                        events.append(
                            {
                                "slide_num": slide_index,
                                "timestamp": round(ts, 2),
                                "frame_idx": frame_idx,
                                "change_ratio": round(ratio, 4),
                                "image_path": str(img_path),
                            }
                        )
                        prev_processed = curr_processed
                        last_saved_ts = ts

            frame_idx += 1

        cap.release()
        return events

    def build_slides_markdown(self, events: list[dict]) -> str:
        if not events:
            return "## Visual Slide Snapshots\n\n> *No video input provided or no major visual slide transitions detected.*\n"

        lines = [
            "## Visual Slide Snapshots",
            "",
            "| Slide | Timestamp | Change | Snapshot |",
            "| :---: | :---: | :---: | :--- |",
        ]
        for ev in events:
            rel_img = Path(ev["image_path"]).name
            lines.append(
                f"| **#{ev['slide_num']:02d}** | `{ev['timestamp']:.1f}s` | `{ev['change_ratio']*100:.1f}%` | `slides/{rel_img}` |"
            )

        lines.append("")
        for ev in events:
            rel_img = Path(ev["image_path"]).name
            lines.extend(
                [
                    f"### Slide #{ev['slide_num']:02d} — `{ev['timestamp']:.1f}s`",
                    f"![Slide {ev['slide_num']:02d} at {ev['timestamp']:.1f}s](slides/{rel_img})",
                    "",
                ]
            )

        return "\n".join(lines).strip() + "\n"
