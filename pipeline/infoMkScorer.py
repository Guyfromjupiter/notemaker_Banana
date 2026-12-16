# =================================================================================================
# coder = Panda Supremacy
# date of creation = 06/12/2026
# date of modification = 06/12/2026
# =================================================================================================

import re


class InfoMKScore:
    def __init__(
        self,
        threshold: int = 4,
        pause_t: float = 1.5,
        min_sen_wrds: int = 25,
        max_wrds: int = 90,
    ):
        self.threshold = threshold
        self.pause_t = pause_t
        self.min_sen_wrds = min_sen_wrds
        self.max_wrds = max_wrds

        self._buffer: list[dict] = []
        self._prev_tokens: set[str] = set()

        self._cue_phrases = (
            "the key point",
            "main point",
            "in summary",
            "to summarize",
            "important",
            "remember",
            "defined as",
            "definition",
            "step one",
            "first step",
            "the reason",
            "because",
            "therefore",
            "however",
            "for example",
        )

        # it just seperates the word in pattern in which we want like, number re will give
        # numbers, cap word will give all capital words in sentence
        # last one will give all the words

        self._number_re = re.compile(r"\b\d+(?:\.\d+)?%?\b")
        self._cap_word_re = re.compile(r"\b[A-Z][a-zA-Z0-9_+-]{1,}\b")
        self._word_re = re.compile(r"\b\w+\b")

    def _window_word_count(self) -> int:
        return sum(len(seg["clean_text"].split()) for seg in self._buffer)

    def flush_bef(self, seg: dict) -> bool:
        if not self._buffer:
            return False
        gap = seg["start"] - self._buffer[-1]["end"]
        return gap > self.pause_t

    def flush_aft(self, seg: dict) -> bool:
        if not self._buffer:
            return False
        words = self._window_word_count()
        ends_sen = seg["clean_text"].endswith((",", "!", "?"))
        return (ends_sen and words >= self.min_sen_wrds) or (words >= self.max_wrds)

    def score_txt(self, text: str) -> tuple[int, list[str]]:

        score = 0
        reasons: list[str] = []
        lower = text.lower()
        words = text.split()
        word_count = len(words)

        # positive signal
        if any(phrase in lower for phrase in self._cue_phrases):
            score += 3
            reasons.append("cue:+3")

        if "?" in text:
            score += 2
            reasons.append("question:+2")

        # skip the first letter which areusually capitalized
        mid_sen_caps = len(self._cap_word_re.findall(" ".join(words[1:])))
        if mid_sen_caps >= 2:
            score += 2
            reasons.append("terms:+2")

        if word_count >= 25:
            score += 1
            reasons.append("substantive:+1")

        # Negative / redundancy signals
        if word_count < 8:
            score -= 2
            reasons.append("short:-2")

        tokens = {t.lower() for t in self._word_re.findall(text) if len(t) > 2}
        if tokens and self._prev_tokens:
            overlap = len(tokens & self._prev_tokens) / len(tokens)
            if overlap >= 0.65:
                score -= 2
                reasons.append("repetition:-2")

        if tokens:
            self._prev_tokens = tokens

        return score, reasons

    def _the_window_who_survived(self) -> dict:
        start = self._buffer[0]["start"]
        end = self._buffer[-1]["end"]
        clean_txt = " ".join(seg["clean_text"] for seg in self._buffer).strip()
        raw_txt = " ".join(
            seg.get("raw_text", seg["clean_text"]) for seg in self._buffer
        ).strip()

        score, reasons = self.score_txt(clean_txt)
        windows = {
            "start": round(start, 2),
            "end": round(end, 2),
            "raw_text": raw_txt,
            "clean_text": clean_txt,
            "score": score,
            "reasons": reasons,
            "above_threshold": score >= self.threshold,
        }
        self._buffer = []
        return windows

    def push(self, seg: dict):
        if self.flush_bef(seg):
            yield self._the_window_who_survived()

        self._buffer.append(seg)

        if self.flush_aft(seg):
            yield self._the_window_who_survived()

    def flush(self):
        if self._buffer:
            yield self._the_window_who_survived()
