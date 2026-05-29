import asyncio
import os
import time
from typing import Any, Dict

import onnxruntime as ort
from loguru import logger
from transformers import AutoTokenizer


class ModelService:
    def __init__(self, model_dir: str = "models", default_version: str = "v1"):
        self.model_dir = model_dir
        self.default_version = default_version
        self.session = None
        self.tokenizer = None
        self.current_version = None
        self.is_loaded = False

    def get_model_path(self, version: str) -> str:
        return os.path.join(self.model_dir, version, "model.onnx")

    def get_tokenizer_path(self, version: str) -> str:
        return os.path.join(self.model_dir, version)

    def load_model(self, version: str = None) -> bool:
        """Loads the ONNX model and tokenizer for a specific version."""
        version = version or self.default_version
        model_path = self.get_model_path(version)
        tokenizer_path = self.get_tokenizer_path(version)

        try:
            logger.info(f"Loading tokenizer from {tokenizer_path}...")
            self.tokenizer = AutoTokenizer.from_pretrained(tokenizer_path)

            logger.info(f"Loading ONNX model from {model_path}...")
            self.session = ort.InferenceSession(
                model_path, providers=["CPUExecutionProvider"]
            )

            self.current_version = version
            self.is_loaded = True
            logger.info(f"Successfully loaded model version {version}")

            self._warmup()
            return True
        except Exception as e:
            logger.error(f"Failed to load model {version}: {str(e)}")
            self.is_loaded = False
            return False

    def _warmup(self):
        """Run a dummy inference to warm up the model."""
        logger.info("Warming up the model...")
        try:
            self.predict("This is a warmup test.")
            logger.info("Model warmup complete.")
        except Exception as e:
            logger.warning(
                "Model warmup failed (this might be expected "
                f"if model signature differs): {str(e)}"
            )

    def predict(self, text: str, timeout: float = 30.0) -> Dict[str, Any]:
        """Run synchronous prediction (internal method)."""
        if not self.is_loaded:
            raise RuntimeError("Model is not loaded.")

        start_time = time.time()

        inputs = self.tokenizer(
            text,
            return_tensors="np",
            padding=True,
            truncation=True,
            max_length=512,
        )

        ort_inputs = {
            self.session.get_inputs()[0].name: inputs["input_ids"],
            self.session.get_inputs()[1].name: inputs["attention_mask"],
        }

        ort_outs = self.session.run(None, ort_inputs)

        logits = ort_outs[0][0]

        import numpy as np

        exp_logits = np.exp(logits - np.max(logits))
        probs = exp_logits / exp_logits.sum()

        risk_score = float(probs[1]) if len(probs) > 1 else float(probs[0])

        end_time = time.time()
        latency = (end_time - start_time) * 1000

        return {
            "risk_score": risk_score,
            "label": "malicious" if risk_score > 0.5 else "benign",
            "confidence": max(float(probs[0]), risk_score),
            "intent": "unknown",
            "explanation": {"feature_importance": []},
            "latency_ms": latency,
        }

    async def predict_async(
        self, text: str, timeout: float = 30.0
    ) -> Dict[str, Any]:
        """Run prediction asynchronously to avoid blocking the event loop."""
        try:
            result = await asyncio.wait_for(
                asyncio.to_thread(self.predict, text), timeout=timeout
            )
            return result
        except asyncio.TimeoutError:
            logger.error(f"Inference timeout after {timeout} seconds")
            raise TimeoutError(
                f"Model inference timed out after {timeout} seconds"
            )


model_service = ModelService()
