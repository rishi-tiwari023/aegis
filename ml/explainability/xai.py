"""Local explanations for the AI-versus-human text classifier."""

from __future__ import annotations

from typing import Any

import numpy as np

MAX_WORDS = 80


def _prepare_text(text: str) -> tuple[str, bool]:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be a non-empty string")

    words = text.split()
    return " ".join(words[:MAX_WORDS]), len(words) > MAX_WORDS


def _predict_probabilities(texts: Any, model: Any) -> np.ndarray:
    """Return [human_probability, ai_probability] for each text."""
    if getattr(model, "_is_ready", True) is False:
        raise RuntimeError("The classifier is in heuristic fallback mode.")

    samples = [str(text) for text in texts]

    if hasattr(model, "predict_batch"):
        predictions = model.predict_batch(samples)
    elif hasattr(model, "predict"):
        predictions = [model.predict(text) for text in samples]
    else:
        raise TypeError("model needs predict_batch(texts) or predict(text)")

    if len(predictions) != len(samples):
        raise ValueError("The classifier returned the wrong number of predictions")

    probabilities = []
    for prediction in predictions:
        if not isinstance(prediction, dict) or "probability" not in prediction:
            raise ValueError("Each prediction must contain an AI 'probability'")

        probability = float(prediction["probability"])
        if not np.isfinite(probability) or not 0 <= probability <= 1:
            raise ValueError("AI probability must be a finite value from 0 to 1")

        probabilities.append([1 - probability, probability])

    return np.asarray(probabilities, dtype=float)


def _make_result(
    text: str,
    model: Any,
    method: str,
    token_values: list[tuple[str, float]],
    truncated: bool,
) -> dict[str, Any]:
    meaningful = [
        (token.strip(), float(value))
        for token, value in token_values
        if token.strip() and np.isfinite(value) and abs(value) > 1e-8
    ]
    ranked = sorted(meaningful, key=lambda item: abs(item[1]), reverse=True)
    top = ranked[:3]

    highlighted_tokens = [
        {
            "token": token,
            "importance": value,
            "direction": "ai" if value > 0 else "human",
        }
        for token, value in meaningful
    ]

    feature_importances = [
        {"feature": token, "value": value} for token, value in ranked[:10]
    ]

    ai_probability = float(_predict_probabilities([text], model)[0, 1])

    if top:
        terms = ", ".join(f'"{token}"' for token, _ in top)
        summary = f"The strongest local influences on the AI score were {terms}."
    else:
        summary = "No reliable token influences were returned."

    summary += (
        " Positive values raise the model's AI score; negative values lower it."
        " These influences do not establish who wrote the text."
    )

    return {
        "method": method,
        "predicted_ai_probability": ai_probability,
        "truncated": truncated,
        "highlighted_tokens": highlighted_tokens,
        "feature_importances": feature_importances,
        "explanation_text": summary,
    }


def explain_with_shap(text: str, model: Any) -> dict[str, Any]:
    """Explain the model's AI probability with SHAP text masking."""
    import shap

    prepared, truncated = _prepare_text(text)
    tokenizer = getattr(model, "tokenizer", None)
    masker = shap.maskers.Text(tokenizer)

    explainer = shap.Explainer(
        lambda samples: _predict_probabilities(samples, model),
        masker,
        output_names=["human", "ai"],
    )
    explanation = explainer(
        [prepared],
        max_evals=64,
        batch_size=16,
    )

    tokens = explanation.data[0]
    ai_values = np.asarray(explanation.values)[0, :, 1]
    token_values = list(zip(tokens, ai_values))

    return _make_result(prepared, model, "shap", token_values, truncated)


def explain_with_lime(text: str, model: Any) -> dict[str, Any]:
    """Explain the model's AI probability with LIME text perturbations."""
    from lime.lime_text import LimeTextExplainer

    prepared, truncated = _prepare_text(text)
    explainer = LimeTextExplainer(
        class_names=["human", "ai"],
        random_state=42,
        split_expression=r"\W+",
    )
    explanation = explainer.explain_instance(
        prepared,
        lambda samples: _predict_probabilities(samples, model),
        labels=(1,),
        num_features=10,
        num_samples=64,
    )

    return _make_result(
        prepared,
        model,
        "lime",
        explanation.as_list(label=1),
        truncated,
    )


def generate_explanation(
    text: str,
    model: Any,
    method: str = "lime",
) -> dict[str, Any]:
    """Generate an explanation with the selected method."""
    if method == "shap":
        return explain_with_shap(text, model)
    if method == "lime":
        return explain_with_lime(text, model)
    raise ValueError("method must be 'shap' or 'lime'")
