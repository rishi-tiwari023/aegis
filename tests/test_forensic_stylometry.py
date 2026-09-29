import math

import pytest

from ml.forensics.stylometry import extract_stylometric_features


@pytest.fixture(scope="module")
def sample():
    return extract_stylometric_features(
        "The careful researcher checks the evidence. " "Results vary considerably!"
    )


def test_vocabulary_metrics(sample):
    assert sample["word_count"] == 9
    assert sample["ttr"] == pytest.approx(8 / 9)
    assert sample["hapax_legomena_ratio"] == pytest.approx(7 / 9)
    assert sample["yules_k"] == pytest.approx(10000 * 2 / 81)


def test_sentence_statistics(sample):
    assert sample["sentence_count"] == 2
    assert sample["sentence_length_mean"] == 4.5
    assert sample["sentence_length_variance"] == 2.25
    assert sample["sentence_length_min"] == 3
    assert sample["sentence_length_max"] == 6


def test_function_words_and_punctuation(sample):
    assert sample["function_the_ratio"] == pytest.approx(2 / 9)
    assert sample["exclamation_per_100_words"] == pytest.approx(100 / 9)
    assert sample["comma_per_100_words"] == 0


def test_pos_ratios(sample):
    assert sample["pos_noun_ratio"] == pytest.approx(3 / 9)
    assert sample["pos_verb_ratio"] == pytest.approx(2 / 9)
    assert sample["pos_adjective_ratio"] == pytest.approx(1 / 9)
    assert sample["pos_adverb_ratio"] == pytest.approx(1 / 9)


def test_schema_and_finite_values(sample):
    other = extract_stylometric_features("Birds sing.")
    assert sample.keys() == other.keys()
    assert all(math.isfinite(value) for value in sample.values())
    assert all(math.isfinite(value) for value in other.values())
    assert other["sentence_length_variance"] == 0


def test_punctuation_rates():
    result = extract_stylometric_features("Birds sing, fly; rest! Why?")
    assert result["word_count"] == 5
    for name in ("comma", "semicolon", "exclamation", "question"):
        assert result[f"{name}_per_100_words"] == pytest.approx(20)


@pytest.mark.parametrize("text", ["", "   ", "123 !!!"])
def test_unusable_text_rejected(text):
    with pytest.raises(ValueError):
        extract_stylometric_features(text)


@pytest.mark.parametrize("text", [None, 42])
def test_non_string_rejected(text):
    with pytest.raises(TypeError):
        extract_stylometric_features(text)
