from pathlib import Path
from urllib.error import URLError

from pipeline.llm_summary import LocalLlmSummarizer

BASE_DIR = Path(__file__).resolve().parent
HIGH_LOG = BASE_DIR / "outputs" / "high_value.jsonl"
LLM_MD = BASE_DIR / "outputs" / "llm_summary.md"

summarizer = LocalLlmSummarizer(
    model="qwen3:4b",
    timeout=600,
)

try:
    summarizer.write_from_jsonl(HIGH_LOG, LLM_MD)
    print(f"Wrote summary to {LLM_MD}")
    print("-" * 40)
    print(LLM_MD.read_text(encoding="utf-8")[:1500])
except (URLError, TimeoutError, OSError) as exc:
    print(f"LLM failed: {exc}")
