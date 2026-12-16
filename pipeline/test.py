import re

number_re = re.compile(r"\b\d+(?:\.\d+)?%?\b")
cap_word_re = re.compile(r"\b[A-Z][a-zA-Z0-9_+-]{1,}\b")
word_re = re.compile(r"\b\w+\b")

samples = [
    "We split audio into 300s chunks using WhisperModel on CPU.",
    "Accuracy improved by 12.5% and latency dropped by 40% in int8.",
    "I used PyAV and C++ with 2-pass filtering for notes.",
    "Okay so um yeah I like that.",
]

for text in samples:
    words = text.split()
    mid_caps = cap_word_re.findall(" ".join(words[1:]))
    print("TEXT:      ", text)
    print("  numbers: ", number_re.findall(text))
    print("  all_caps:", cap_word_re.findall(text))
    print("  mid_caps:", mid_caps)
    print("  tokens:  ", word_re.findall(text))
    print("-" * 55)
