"""Offline engineering tests; fixtures are not real model-family samples."""

import copy
import json

import numpy as np
import pytest

from ml.forensics.fingerprinting import (
    FAMILIES,
    Fingerprinter,
    build_profiles,
    evaluate,
    forensic_update,
    metric_table,
    read_records,
    unit,
)


class FakeEncoder:
    signature = {"model": "offline-test-fixture"}

    def __call__(self, text):
        index = int(text.split()[0])
        return {"style": float(index), "word_count": 60.0}, np.eye(4)[index]


def samples():
    return [
        {
            "id": f"ref-{i}-{j}",
            "text": f"{i} {j} " + "word " * 45,
            "family": family,
            "group_id": f"reference-{j}",
            "provenance_ref": "unit-test-only",
            "provenance_verified": True,
            "variant": "original",
        }
        for i, family in enumerate(FAMILIES)
        for j in range(2)
    ]


@pytest.fixture
def profiles():
    return build_profiles(samples(), FakeEncoder(), min_per_family=2)


def test_mean_std_centroid_and_length_exclusion(profiles):
    idx = profiles["feature_names"].index("style")
    family = profiles["families"]["llama3"]
    assert family["mean"][idx] == 2.0
    assert family["std"][idx] == 0.0
    assert np.linalg.norm(family["embedding"]) == pytest.approx(1)
    length_idx = profiles["feature_names"].index("word_count")
    assert profiles["active_features"][length_idx] is False


def test_nonzero_std():
    class Varying(FakeEncoder):
        def __call__(self, text):
            features, vector = super().__call__(text)
            features["style"] += float(text.split()[1])
            return features, vector

    p = build_profiles(samples(), Varying(), min_per_family=2)
    idx = p["feature_names"].index("style")
    assert p["families"]["gpt4"]["std"][idx] == pytest.approx(0.5)


def test_ranking_and_uncalibrated_confidence(profiles):
    result = Fingerprinter(profiles, FakeEncoder()).predict("2 " + "word " * 45)
    assert result["predicted_family"] == "llama3"
    assert result["ranking"][0]["score"] == pytest.approx(1)
    assert result["confidence"] is None


def test_pilot_cannot_claim_attribution(profiles):
    profiles["pilot"] = True
    result = Fingerprinter(profiles, FakeEncoder()).predict("2 " + "word " * 45)
    assert result["status"] == "pilot_only"
    assert result["predicted_family"] == "unknown"


def test_short_text_and_unavailable_profiles(profiles):
    assert (
        Fingerprinter(profiles, FakeEncoder()).predict("short")["status"]
        == "insufficient_text"
    )
    assert forensic_update("text")["attribution"]["status"] == "profiles_unavailable"
    assert "decision" not in forensic_update("text")


def test_ambiguous_and_low_score(profiles):
    profiles["families"]["claude"] = copy.deepcopy(profiles["families"]["gpt4"])
    text = "0 " + "word " * 45
    assert Fingerprinter(profiles, FakeEncoder()).predict(text)["status"] == "ambiguous"

    class Distant(FakeEncoder):
        def __call__(self, text):
            return {"style": 1000.0, "word_count": 60.0}, -np.ones(4)

    assert (
        Fingerprinter(profiles, Distant()).predict(text)["status"] == "low_similarity"
    )


def test_signature_mismatch(profiles):
    profiles["encoder_signature"] = {"model": "different"}
    with pytest.raises(ValueError, match="mismatch"):
        Fingerprinter(profiles, FakeEncoder())


@pytest.mark.parametrize("vector", [[0, 0], [float("nan"), 1], [float("inf"), 1]])
def test_invalid_vectors(vector):
    with pytest.raises(ValueError):
        unit(vector)


def test_provenance_required():
    rows = samples()
    rows[0]["provenance_verified"] = False
    with pytest.raises(ValueError, match="provenance"):
        build_profiles(rows, FakeEncoder(), min_per_family=2)


def test_duplicate_normalized_text(tmp_path):
    rows = samples()[:2]
    rows[1]["text"] = rows[0]["text"].upper() + "  "
    path = tmp_path / "data.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        read_records(path)


@pytest.mark.parametrize("overlap", ["text", "group_id", "id"])
def test_evaluation_leakage_rejected(profiles, overlap):
    rows = samples()[::2]
    for row in rows:
        row["id"] += "-heldout"
        row["group_id"] = "heldout-group"
        row["text"] += " novel ending"
    original = samples()[0]
    rows[0][overlap] = original[overlap]
    with pytest.raises(ValueError, match="leakage"):
        evaluate(rows, Fingerprinter(profiles, FakeEncoder()))


def test_heldout_evaluation(profiles):
    rows = samples()[::2]
    for row in rows:
        row["id"] += "-heldout"
        row["group_id"] = "heldout-group"
        row["text"] += " novel ending"
    result = evaluate(rows, Fingerprinter(profiles, FakeEncoder()))
    assert result["metrics"]["accuracy"] == 1.0
    assert result["missing_adversarial_variants"] == [
        "human_polished_ai",
        "paraphrased_ai",
    ]


def test_unknown_counts_as_false_negative():
    metrics = metric_table(
        [
            {"expected": "claude", "predicted": "unknown"},
            {"expected": "claude", "predicted": "claude"},
        ]
    )
    assert metrics["per_family"]["claude"]["recall"] == 0.5
    assert metrics["coverage"] == 0.5
