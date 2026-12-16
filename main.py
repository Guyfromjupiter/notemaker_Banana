from pathlib import Path
from urllib.error import URLError

from pipeline.cv_slide_detector import SlideDetector
from pipeline.file_combiner import build_final_summary
from pipeline.filter import FillerFilter
from pipeline.infoMkScorer import InfoMKScore
from pipeline.llm_summary import LocalLlmSummarizer
from pipeline.rec_based_summary import RuleSummarizer
from pipeline.speechToText import Stt
from pipeline.writerInc import StreamWriter
from pipeline.youtube_recommendation import VideoRecommender

BASE_DIR = Path(__file__).resolve().parent
AUDIO_DIR = BASE_DIR / "output_audio"
VIDEO_PATH = BASE_DIR / "output_video" / "lecture.mp4"  # Update filename if using video
OUT_DIR = BASE_DIR / "outputs"
SLIDES_DIR = OUT_DIR / "slides"

FULL_LOG = OUT_DIR / "full_stream.jsonl"
HIGH_LOG = OUT_DIR / "high_value.jsonl"

RULE_MD = OUT_DIR / "rule_transcript.md"
LLM_MD = OUT_DIR / "llm_summary.md"
VIDEOS_MD = OUT_DIR / "recommended_videos.md"
FINAL_MD = OUT_DIR / "final_summary.md"


def main() -> None:
    stt = Stt(
        audio_dir=str(AUDIO_DIR),
        model_size="base.en",
    )
    filler = FillerFilter()
    scorer = InfoMKScore(threshold=4)

    raw_count = 0
    clean_count = 0
    window_count = 0
    high_count = 0

    # 1. Stream STT -> Filler Filter -> Score -> JSONL Logs
    with StreamWriter(FULL_LOG, HIGH_LOG) as writer:
        for raw_seg in stt.farttoshit():
            raw_count += 1
            if raw_seg is None:
                continue

            clean_seg = filler.filter_segment(raw_seg)
            if clean_seg is None:
                continue
            clean_count += 1

            for window in scorer.push(clean_seg):
                window_count += 1
                if window["above_threshold"]:
                    high_count += 1
                writer.write_window(window)

        for window in scorer.flush():
            window_count += 1
            if window["above_threshold"]:
                high_count += 1
            writer.write_window(window)

    print(
        f"raw={raw_count}, clean={clean_count}, windows={window_count}, high_value={high_count}"
    )

    # 2. Rule-Based Timestamped Highlights & Transcript
    RuleSummarizer(max_bullets=12).summarize_jsonl(
        FULL_LOG,
        RULE_MD,
        title="Rule-Based Transcript & Highlights",
    )

    # 3. Clean LLM Summary (No Timestamps)
    try:
        LocalLlmSummarizer(model="qwen3:4b").write_from_jsonl(HIGH_LOG, LLM_MD)
    except (URLError, TimeoutError, OSError) as exc:
        LLM_MD.parent.mkdir(parents=True, exist_ok=True)
        LLM_MD.write_text(
            f"# LLM Summary\n\nSkipped LLM summary ({exc}).\n",
            encoding="utf-8",
        )

    # 4. External Video Recommendations from LLM Summary
    VideoRecommender(max_results_per_query=3).recommend_from_summary(
        LLM_MD,
        VIDEOS_MD,
        max_queries=3,
    )

    # 5. OpenCV Slide Change Detection (skips gracefully if VIDEO_PATH doesn't exist)
    detector = SlideDetector(
        sample_interval_sec=1.0,
        pixel_delta=25,
        change_threshold=0.10,
        cooldown_sec=3.0,
    )
    slide_events = detector.detect_slides(VIDEO_PATH, SLIDES_DIR)
    slides_md = detector.build_slides_markdown(slide_events)

    # 6. Merge Everything into Final Polished Markdown
    build_final_summary(
        llm_md_path=LLM_MD,
        rule_md_path=RULE_MD,
        final_md_path=FINAL_MD,
        slides_md=slides_md,
        videos_md_path=VIDEOS_MD,
    )
    print(f"Done! Final notes saved to: {FINAL_MD}")


if __name__ == "__main__":
    main()
