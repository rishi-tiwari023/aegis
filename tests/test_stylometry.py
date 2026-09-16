"""
Unit tests for Stylometric Feature Extraction Module
Phase 5 Task 1 deliverable by Member 4 (Akhil Pandey)
"""

from ml.features.stylometry import (
    extract_stylometric_features,
    compute_shannon_entropy,
    compute_vocabulary_richness,
    compute_burstiness
)


def test_extract_stylometric_features_valid_text():
    text = "The quick brown fox jumps over the lazy dog. The fox was extremely fast and sneaky!"
    features = extract_stylometric_features(text)

    assert isinstance(features, dict)
    assert "char_entropy" in features
    assert "word_entropy" in features
    assert "burstiness" in features
    assert "ttr" in features
    assert "perplexity" in features

    assert features["char_entropy"] > 0.0
    assert features["word_entropy"] > 0.0
    assert 0.0 <= features["ttr"] <= 1.0


def test_extract_stylometric_features_empty_text():
    features = extract_stylometric_features("")
    assert features["char_entropy"] == 0.0
    assert features["word_entropy"] == 0.0
    assert features["ttr"] == 0.0


def test_compute_shannon_entropy():
    # Constant sequence has zero entropy
    items = ["a", "a", "a", "a"]
    assert compute_shannon_entropy(items) == 0.0

    # Uniform binary sequence has 1 bit entropy
    items = ["a", "b"]
    assert compute_shannon_entropy(items) == 1.0


def test_compute_vocabulary_richness():
    words = ["apple", "banana", "apple", "cherry"]
    res = compute_vocabulary_richness(words)
    assert res["ttr"] == 0.75
    assert res["hapax_legomena_ratio"] == 0.5
