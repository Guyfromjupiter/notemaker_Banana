# =================================================================================================
# coder = Panda supremacy
# date of creation =  06/12/2026
# date of modification = 06/12/2026
# =================================================================================================
# a little about re class, re stands for regular expression module lets someone seachh
# match and replace pattern in strings rahter than only exact literal word
import re


class FillerFilter:
    def __init__(self, extra_fillers: list[str] | None = None):
        base_fillers = [
            r"um+",
            r"uh+",
            r"er+",
            r"ah+",
            r"hmm+",
            r"you know",
            r"i mean",
            r"sort of",
            r"kind of",
        ]

        if extra_fillers:
            # this skips any whitespace, as well as whitespace in custom words that trails.
            # this also takes the literal meaning of symbo  instead of connecting it to regex reserve
            # symbol
            base_fillers.extend(
                re.escape(w.strip()) for w in extra_fillers if w.strip()
            )

        # Match whole filler tokens/phrases with optional trailing comma/spaces
        joined = "|".join(base_fillers)
        self._filler_re = re.compile(rf"\b(?:{joined})\b[,]?\s*", flags=re.IGNORECASE)
        # Collapse immediate repeated words like "the the" or "we we"
        self._repeat_re = re.compile(r"\b(\w+)(\s+\1\b)+", flags=re.IGNORECASE)

        # Clean stray punctuation and extra whitespace
        self._lead_punct_re = re.compile(r"^\s*[,;:]\s*")
        self._space_before_punct_re = re.compile(r"\s+([.,!?;:])")
        self._multi_space_re = re.compile(r"\s+")

    def clean_text(self, text: str) -> str:
        if not text:
            return ""

        out = self._filler_re.sub(" ", text)
        out = self._repeat_re.sub(r"\1", out)
        out = self._lead_punct_re.sub("", out)
        out = self._space_before_punct_re.sub(r"\1", out)
        out = self._multi_space_re.sub(" ", out).strip()
        return out

    def filter_segment(self, segment: dict) -> dict | None:
        if not segment or not isinstance(segment, dict):
            return None

        cleaned = self.clean_text(segment.get("text", ""))
        if not cleaned:
            return None

        return {
            **segment,
            "raw_text": segment.get("text", ""),
            "clean_text": cleaned,
        }
