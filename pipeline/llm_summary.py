import json
import re
from pathlib import Path
from urllib import request
from urllib.error import URLError


class LocalLlmSummarizer:
    def __init__(
        self,
        endpoint: str = "http://localhost:11434/api/generate",
        model: str = "qwen3:4b",
        timeout: int = 600,
        max_windows: int = 8,
        max_chars_per_window: int = 150,
    ):
        self.endpoint = endpoint
        self.model = model
        self.timeout = timeout
        self.max_windows = max_windows
        self.max_chars_per_window = max_chars_per_window

    def _select_windows(self, windows: list[dict]) -> list[str]:
        if not windows:
            return []

        has_score = any(
            isinstance(w, dict) and ("score" in w or "mk_score" in w)
            for w in windows
        )
        ordered = (
            sorted(
                windows,
                key=lambda w: w.get("score", w.get("mk_score", 0)),
                reverse=True,
            )
            if has_score
            else windows
        )

        passages: list[str] = []
        for w in ordered[: self.max_windows]:
            text = w.get("clean_text", "").strip()
            if not text:
                continue
            if len(text) > self.max_chars_per_window:
                text = text[: self.max_chars_per_window].rstrip() + "..."
            passages.append(f"- {text}")
        return passages

    def _build_prompt(self, windows: list[dict]) -> str:
        clean_passages = "\n".join(self._select_windows(windows))

        return (
            "Write structured study notes from the excerpts below.\n"
            "Start immediately with '## Overview'. No preamble, no meta-commentary, "
            "and no timestamps.\n\n"
            "## Overview\n"
            "Concise summary of the session.\n\n"
            "## Key Concepts & Takeaways\n"
            "- Key concepts, functions, and design trade-offs.\n\n"
            "## Technical Details & Numbers\n"
            "- Specific sizes, counts, pointer behavior, and checks.\n\n"
            "Excerpts:\n"
            f"{clean_passages}\n\n"
            "/no_think"
        )

    def _call_ollama(self, prompt: str) -> str:
        system_prompt = (
            "You are a concise technical note formatter. "
            "Output ONLY Markdown starting directly with '## Overview'. "
            "Never address a user, never repeat instructions, and never include timestamps."
        )
        payload = json.dumps(
            {
                "model": self.model,
                "system": system_prompt,
                "prompt": prompt,
                "stream": False,
                "think": False,
                "keep_alive": "15m",
                "options": {
                    "temperature": 0.1,
                    "num_predict": 800,
                },
            }
        ).encode("utf-8")

        req = request.Request(
            self.endpoint,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        raw = data.get("response", "").strip()
        cleaned = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()

        heading_idx = cleaned.find("## Overview")
        if heading_idx != -1:
            cleaned = cleaned[heading_idx:].strip()

        lines = cleaned.splitlines()
        if lines:
            last = lines[-1].strip()
            if last and not last.startswith("#") and last[-1] not in ".!?`\"')":
                cleaned = "\n".join(lines[:-1]).strip()

        return cleaned

    def write_from_jsonl(
        self, high_value_jsonl: str | Path, out_md: str | Path
    ) -> Path:
        hv_path = Path(high_value_jsonl)
        windows: list[dict] = []
        if hv_path.exists():
            for line in hv_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    windows.append(json.loads(line))

        if not windows:
            body = "No high-value windows were available to summarize."
        else:
            prompt = self._build_prompt(windows)
            try:
                body = self._call_ollama(prompt)
                if not body:
                    body = "LLM returned an empty summary."
            except (TimeoutError, URLError, OSError) as exc:
                body = f"LLM summary timed out or failed ({exc}); using rule-based highlights."

        out = Path(out_md)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(f"# LLM Summary\n\n{body}\n", encoding="utf-8")
        return out
