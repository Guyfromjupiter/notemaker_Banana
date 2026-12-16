import json
import re
from pathlib import Path


def read_jsonl(path: str | Path) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    records: list[dict] = []
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


class RuleSummarizer:
    def __init__(self, max_bullets: int = 15):
        self.max_bullets = max_bullets
        self._sentence_split_re = re.compile(r"(?<=[.!?])\s+")
        self._number_re = re.compile(r"\b\d+(?:\.\d+)?%?\b")
        self._word_re = re.compile(r"\b\w+\b")
        self._cue_re = re.compile(
            r"\b(?:key point|main point|in summary|to summarize|important|remember|defined as|definition|because|therefore|step \w+)\b",
            flags=re.IGNORECASE,
        )

    def _sentence_score(self, sentence: str, window_score: int) -> int:
        score = 1 if window_score >= 4 else 0
        if self._cue_re.search(sentence):
            score += 3
        if self._number_re.search(sentence):
            score += 2
        if len(sentence.split()) >= 8:
            score += 1
        return score

    def summarize_windows(self, windows: list[dict], title: str = "Rule-Based Notes") -> str:
        candidates: list[tuple[int, float, float, str]] = []

        for w in windows:
            text = w.get("clean_text", "").strip()
            if not text:
                continue
            start = float(w.get("start", 0.0))
            end = float(w.get("end", start))
            w_score = int(w.get("score", 0))

            for sent in self._sentence_split_re.split(text):
                s = sent.strip()
                if len(s.split()) < 5:
                    continue
                s_score = self._sentence_score(s, w_score)
                if s_score >= 3:
                    candidates.append((s_score, start, end, s))

        # Sort by importance first, then chronological start time
        candidates.sort(key=lambda item: (-item[0], item[1]))

        selected: list[tuple[float, float, str]] = []
        seen_token_sets: list[set[str]] = []

        for _, start, end, sent in candidates:
            tokens = {t.lower() for t in self._word_re.findall(sent) if len(t) > 2}
            if not tokens:
                continue
            is_dup = any(
                len(tokens & prev) / max(len(tokens | prev), 1) >= 0.7
                for prev in seen_token_sets
            )
            if is_dup:
                continue

            selected.append((start, end, sent))
            seen_token_sets.append(tokens)
            if len(selected) >= self.max_bullets:
                break

        # Order final bullets chronologically
        selected.sort(key=lambda item: item[0])

        lines = [f"# {title}", "", "## Key Takeaways"]
        if not selected:
            lines.append("- No high-signal statements matched the rule thresholds.")
        else:
            for start, end, sent in selected:
                lines.append(f"- **[{start:.1f}s - {end:.1f}s]** {sent}")

        return "\n".join(lines) + "\n"

    def summarize_jsonl(self, jsonl_path: str | Path, md_out_path: str | Path, title: str = "Rule-Based Notes") -> Path:
        windows = read_jsonl(jsonl_path)
        md_text = self.summarize_windows(windows, title=title)
        out = Path(md_out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md_text, encoding="utf-8")
        return out
