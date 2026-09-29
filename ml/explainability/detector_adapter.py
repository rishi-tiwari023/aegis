"""Load the trained AI-text detector for XAI predictions."""

from __future__ import annotations

from pathlib import Path

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

DEFAULT_MODEL_DIR = Path(__file__).resolve().parents[1] / "models" / "detector" / "v1"


class TrainedDetector:
    """Expose the trained detector through the XAI predict_batch interface."""

    def __init__(self, model_dir: str | Path = DEFAULT_MODEL_DIR):
        path = Path(model_dir)
        weights = path / "model.safetensors"

        if not weights.is_file() or weights.stat().st_size < 1_000_000:
            raise RuntimeError(
                f"Trained weights are unavailable at {weights}. "
                "Download this Git LFS file before running real-model explanations."
            )

        self.tokenizer = AutoTokenizer.from_pretrained(str(path), local_files_only=True)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            str(path), local_files_only=True
        )
        self.model.eval()

        labels = {
            int(index): name.lower()
            for index, name in self.model.config.id2label.items()
        }
        if labels.get(0) != "human" or labels.get(1) != "ai":
            raise ValueError(f"Unexpected detector labels: {labels}")

        self._is_ready = True

    def predict_batch(self, texts: list[str]) -> list[dict[str, float | str]]:
        predictions: list[dict[str, float | str]] = []

        for start in range(0, len(texts), 16):
            batch = texts[start : start + 16]
            inputs = self.tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt",
            )

            with torch.inference_mode():
                logits = self.model(**inputs).logits
                ai_probabilities = torch.softmax(logits, dim=-1)[:, 1]

            for probability in ai_probabilities.tolist():
                predictions.append(
                    {
                        "label": ("AI_GENERATED" if probability >= 0.5 else "HUMAN"),
                        "probability": probability,
                    }
                )

        return predictions
