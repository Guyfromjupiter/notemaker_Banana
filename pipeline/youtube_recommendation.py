import json
import os
import re
from collections import Counter
from pathlib import Path
from urllib import parse, request

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "have", "has", "had", "will", "would", "could", "should", "into", "onto",
    "about", "over", "under", "between", "through", "after", "before", "then",
    "than", "when", "where", "what", "which", "who", "whom", "why", "how",
    "all", "any", "both", "each", "few", "more", "most", "other", "some",
    "such", "only", "own", "same", "too", "very", "can", "just", "now",
    "summary", "overview", "key", "concepts", "takeaways", "technical",
    "details", "numbers", "notes", "high", "value", "segments", "session",
}


class VideoRecommender:
    def __init__(self, api_key: str | None = None, max_results_per_query: int = 3):
        self.api_key = api_key or os.getenv("YOUTUBE_API_KEY", "")
        self.max_results_per_query = max_results_per_query

    def extract_queries(self, summary_text: str, max_queries: int = 3) -> list[str]:
        # Prefer section headings and bold phrases first
        headings = re.findall(r"^#+\s+(.+)$", summary_text, flags=re.MULTILINE)
        bold_terms = re.findall(r"\*\*([^*]{3,50})\*\*", summary_text)

        words = [
            w.lower()
            for w in re.findall(r"[A-Za-z][A-Za-z0-9_+#.-]{2,}", summary_text)
            if w.lower() not in STOPWORDS
        ]
        top_words = [word for word, _ in Counter(words).most_common(6)]

        queries: list[str] = []
        for candidate in headings + bold_terms:
            cleaned = re.sub(r"[^A-Za-z0-9\s+-]", " ", candidate).strip()
            cleaned = re.sub(r"\s+", " ", cleaned)
            low_tokens = [t for t in cleaned.lower().split() if t not in STOPWORDS]
            if 2 <= len(low_tokens) <= 6:
                q = " ".join(low_tokens[:4])
                if q not in queries:
                    queries.append(q)
            if len(queries) >= max_queries:
                break

        if not queries and top_words:
            queries.append(" ".join(top_words[:3]))
        if len(queries) < max_queries and len(top_words) >= 4:
            fallback = f"{top_words[0]} {top_words[1]} explained"
            if fallback not in queries:
                queries.append(fallback)

        return queries[:max_queries]

    def _search_youtube(self, query: str) -> list[dict]:
        if not self.api_key:
            return []

        params = parse.urlencode(
            {
                "part": "snippet",
                "q": query,
                "type": "video",
                "maxResults": self.max_results_per_query,
                "key": self.api_key,
            }
        )
        url = f"https://www.googleapis.com/youtube/v3/search?{params}"
        req = request.Request(url, method="GET")
        with request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        results: list[dict] = []
        for item in data.get("items", []):
            vid_id = item.get("id", {}).get("videoId")
            snippet = item.get("snippet", {})
            if not vid_id:
                continue
            results.append(
                {
                    "video_id": vid_id,
                    "title": snippet.get("title", "Untitled"),
                    "channel": snippet.get("channelTitle", "Unknown Channel"),
                    "url": f"https://www.youtube.com/watch?v={vid_id}",
                    "query": query,
                }
            )
        return results

    def recommend_from_summary(
        self,
        llm_md_path: str | Path,
        out_md_path: str | Path,
        max_queries: int = 3,
    ) -> Path:
        src = Path(llm_md_path)
        summary_text = src.read_text(encoding="utf-8") if src.exists() else ""
        queries = self.extract_queries(summary_text, max_queries=max_queries)

        seen_ids: set[str] = set()
        videos: list[dict] = []

        for q in queries:
            for vid in self._search_youtube(q):
                if vid["video_id"] not in seen_ids:
                    seen_ids.add(vid["video_id"])
                    videos.append(vid)

        lines = ["# Recommended External Videos", ""]
        if queries:
            lines.append(f"**Derived search queries:** {', '.join(f'`{q}`' for q in queries)}")
            lines.append("")

        if not self.api_key:
            lines.append("- Set `YOUTUBE_API_KEY` in your environment to fetch live YouTube recommendations.")
        elif not videos:
            lines.append("- No matching external videos found for the extracted summary topics.")
        else:
            for v in videos:
                lines.append(f"- [{v['title']}]({v['url']}) — *{v['channel']}* (query: `{v['query']}`)")

        out = Path(out_md_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return out
