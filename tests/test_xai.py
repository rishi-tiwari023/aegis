import pytest

from ml.explainability.xai import generate_explanation


class DemoClassifier:
    def predict_batch(self, texts):
        return [
            {"probability": 0.8 if "synthetic" in text.lower() else 0.2}
            for text in texts
        ]


@pytest.mark.parametrize("method", ["shap", "lime"])
def test_explanation_highlights_influential_word(method):
    result = generate_explanation(
        "This synthetic paragraph is a test.",
        DemoClassifier(),
        method=method,
    )

    assert result["method"] == method
    assert result["predicted_ai_probability"] == pytest.approx(0.8)
    assert result["truncated"] is False
    assert result["explanation_text"]
    assert any(
        item["token"].strip().lower() == "synthetic" and item["direction"] == "ai"
        for item in result["highlighted_tokens"]
    )
    assert all(abs(item["importance"]) > 1e-8 for item in result["highlighted_tokens"])


def test_empty_text_is_rejected():
    with pytest.raises(ValueError, match="non-empty"):
        generate_explanation("   ", DemoClassifier())


def test_unknown_method_is_rejected():
    with pytest.raises(ValueError, match="method"):
        generate_explanation("Some text", DemoClassifier(), method="unknown")


def test_heuristic_fallback_is_rejected():
    classifier = DemoClassifier()
    classifier._is_ready = False

    with pytest.raises(RuntimeError, match="heuristic fallback"):
        generate_explanation("Some text", classifier, method="lime")


def test_long_text_is_truncated():
    text = "synthetic " * 81

    result = generate_explanation(text, DemoClassifier(), method="lime")

    assert result["truncated"] is True
    assert result["predicted_ai_probability"] == pytest.approx(0.8)


def test_lime_is_consistent_for_same_input():
    text = "This synthetic paragraph is a test."
    classifier = DemoClassifier()

    first = generate_explanation(text, classifier, method="lime")
    second = generate_explanation(text, classifier, method="lime")

    assert first["highlighted_tokens"] == second["highlighted_tokens"]
    assert first["predicted_ai_probability"] == second["predicted_ai_probability"]


def test_non_english_text_produces_explanation():
    result = generate_explanation(
        "यह एक परीक्षण वाक्य है।",
        DemoClassifier(),
        method="lime",
    )

    assert result["method"] == "lime"
    assert result["predicted_ai_probability"] == pytest.approx(0.2)
    assert isinstance(result["highlighted_tokens"], list)


def test_cache_reuses_result_and_protects_stored_data(monkeypatch):
    from ml.explainability import cache

    calls = []

    def fake_explanation(text, model, method="lime"):
        calls.append((text, method))
        return {"highlighted_tokens": [{"token": "example", "importance": 0.5}]}

    monkeypatch.setattr(cache, "generate_explanation", fake_explanation)
    explainer = cache.CachedExplainer(DemoClassifier())

    first = explainer.explain("example text")
    first["highlighted_tokens"][0]["importance"] = 999

    second = explainer.explain("example text")

    assert len(calls) == 1
    assert second["highlighted_tokens"][0]["importance"] == 0.5

    second["highlighted_tokens"].clear()
    assert explainer.explain("example text")["highlighted_tokens"]
    assert len(calls) == 1
