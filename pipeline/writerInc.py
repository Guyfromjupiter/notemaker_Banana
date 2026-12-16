# =================================================================================================
# coder = Panda Supremacy
# date of creation = 07/12/2026
# date of modification = 07/12/2026
# =================================================================================================

import json
from pathlib import Path


class StreamWriter:
    def __init__(
        self,
        full_path: str | Path = "full_stream.jsonl",
        high_value_path: str | Path = "high_value.jsonl",
    ):
        self.full_path = Path(full_path)
        self.high_value_path = Path(high_value_path)

        self.full_path.parent.mkdir(parents=True, exist_ok=True)
        self.high_value_path.parent.mkdir(parents=True, exist_ok=True)

        self._full_file = self.full_path.open("a", encoding="utf-8")
        self._high_file = self.high_value_path.open("a", encoding="utf-8")

    def write_window(self, window: dict) -> None:
        line = json.dumps(window, ensure_ascii=False) + "\n"
        self._full_file.write(line)
        self._full_file.flush()

        if window.get("above_threshold"):
            self._high_file.write(line)
            self._high_file.flush()

    def close(self) -> None:
        if not self._full_file.closed:
            self._full_file.close()
        if not self._high_file.closed:
            self._high_file.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
