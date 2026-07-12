"""Bounded, in-memory explanation cache for one model instance."""

from __future__ import annotations

from collections import OrderedDict
from copy import deepcopy
from hashlib import sha256
from threading import RLock
from typing import Any

from ml.explainability.xai import generate_explanation


class CachedExplainer:
    """Reuse this object across requests. Clear after changing model weights."""

    def __init__(self, model: Any, max_entries: int = 128):
        if max_entries < 1:
            raise ValueError("max_entries must be positive")

        self._model = model
        self._max_entries = max_entries
        self._cache: OrderedDict[tuple[str, str], dict[str, Any]] = OrderedDict()
        self._lock = RLock()

    def explain(self, text: str, method: str = "lime") -> dict[str, Any]:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string")
        if method not in {"shap", "lime"}:
            raise ValueError("method must be 'shap' or 'lime'")
        if getattr(self._model, "_is_ready", True) is False:
            raise RuntimeError("The classifier is in heuristic fallback mode.")

        key = (method, sha256(text.encode("utf-8")).hexdigest())

        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                return deepcopy(self._cache[key])

            result = generate_explanation(text, self._model, method=method)
            self._cache[key] = deepcopy(result)

            if len(self._cache) > self._max_entries:
                self._cache.popitem(last=False)

            return result

    def clear(self) -> None:
        """Discard stored explanations after a model or configuration change."""
        with self._lock:
            self._cache.clear()
