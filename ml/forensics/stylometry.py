"""English stylometric features for model-family attribution research.

These features describe writing style; they do not establish authorship.
Use the same extractor and NLP model versions for references and queries.
"""

from __future__ import annotations

import math
from collections import Counter
from functools import lru_cache
from statistics import mean, pvariance

import spacy
import textstat

SCHEMA_VERSION = "1.0"

FUNCTION_WORDS = (
    "a",
    "an",
    "the",
    "and",
    "or",
    "but",
    "if",
    "because",
    "as",
    "of",
    "to",
    "in",
    "on",
    "at",
    "for",
    "from",
    "with",
    "by",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "it",
    "this",
    "that",
    "these",
    "those",
    "I",
    "we",
    "you",
    "he",
    "she",
    "they",
    "not",
    "can",
    "will",
    "would",
    "should",
)

POS_GROUPS = {
    "noun": {"NOUN", "PROPN"},
    "verb": {"VERB", "AUX"},
    "adjective": {"ADJ"},
    "adverb": {"ADV"},
}

PUNCTUATION = {
    "comma": ",",
    "semicolon": ";",
    "exclamation": "!",
    "question": "?",
}


@lru_cache(maxsize=1)
def _get_nlp():
    # Keep tagging and sentence parsing; entity recognition is unnecessary.
    return spacy.load("en_core_web_sm", disable=["ner"])


def extract_stylometric_features(text: str) -> dict[str, float]:
    """Extract a fixed set of finite numerical features.

    Word tokens are spaCy tokens containing only alphabetic characters.
    Vocabulary and function-word comparisons are case-insensitive.
    POS ratios use word-token count as their denominator.
    Punctuation rates are occurrences per 100 word tokens.
    Sentence-length variance is population variance.

    English input is required. Language is not detected automatically.
    Empty text and text without alphabetic tokens are rejected.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if not text.strip():
        raise ValueError("text must be non-empty")

    nlp = _get_nlp()
    if len(text) > nlp.max_length:
        raise ValueError(f"text exceeds the NLP limit of {nlp.max_length} characters")

    doc = nlp(text)
    words = [token for token in doc if token.is_alpha]
    if not words:
        raise ValueError("text must contain alphabetic word tokens")

    counts = Counter(token.text.casefold() for token in words)
    word_count = len(words)

    sentence_lengths = [
        sum(token.is_alpha for token in sentence) for sentence in doc.sents
    ]
    # Ignore punctuation-only sentence fragments.
    sentence_lengths = [length for length in sentence_lengths if length]

    if not sentence_lengths:
        raise ValueError("No usable sentences were detected")

    features = {
        "word_count": float(word_count),
        "sentence_count": float(len(sentence_lengths)),
        "ttr": len(counts) / word_count,
        "hapax_legomena_ratio": (
            sum(count == 1 for count in counts.values()) / word_count
        ),
        "yules_k": (
            10000.0
            * (sum(count * count for count in counts.values()) - word_count)
            / (word_count * word_count)
        ),
        "sentence_length_mean": mean(sentence_lengths),
        "sentence_length_variance": pvariance(sentence_lengths),
        "sentence_length_min": float(min(sentence_lengths)),
        "sentence_length_max": float(max(sentence_lengths)),
        "mean_word_length": mean(len(token.text) for token in words),
    }

    for name, tags in POS_GROUPS.items():
        features[f"pos_{name}_ratio"] = (
            sum(token.pos_ in tags for token in words) / word_count
        )

    for name, symbol in PUNCTUATION.items():
        features[f"{name}_per_100_words"] = text.count(symbol) * 100.0 / word_count

    for word in FUNCTION_WORDS:
        normalized = word.casefold()
        features[f"function_{normalized}_ratio"] = counts[normalized] / word_count

    # Readability uses textstat's own word/sentence counting conventions.
    # Short texts can produce unstable grades; negative grades are valid.
    features.update(
        {
            "flesch_kincaid_grade": textstat.flesch_kincaid_grade(text),
            "coleman_liau_index": textstat.coleman_liau_index(text),
            "automated_readability_index": (textstat.automated_readability_index(text)),
        }
    )

    result = {name: float(value) for name, value in features.items()}
    if not all(math.isfinite(value) for value in result.values()):
        raise ValueError("Feature extraction produced a non-finite value")

    return result
