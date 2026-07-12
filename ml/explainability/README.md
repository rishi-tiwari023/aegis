# Text classifier explainability

Member 3's Phase 1 XAI module provides SHAP and LIME explanations
for the trained AI-versus-human text classifier.

## Setup

From the repository root, install the backend and XAI dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt -r ml/requirements-xai.txt
```

Download the trained weights if the local file is a Git LFS pointer:

```powershell
git lfs pull --include="ml/models/detector/v1/model.safetensors" --exclude=""
```

The detector adapter loads the model and tokenizer locally from
`ml/models/detector/v1`. Expected labels are `0: human` and `1: ai`.

## Usage

```python
from ml.explainability.detector_adapter import TrainedDetector
from ml.explainability.xai import generate_explanation

model = TrainedDetector()

result = generate_explanation(
    "Text to explain.",
    model,
    method="lime",
)
print(result["explanation_text"])
print(result["highlighted_tokens"])
```

LIME is the default. Pass `method="shap"` to use SHAP.

## Repeated queries

```python
from ml.explainability.cache import CachedExplainer

explainer = CachedExplainer(model, max_entries=128)
first = explainer.explain("Text to explain.", method="lime")
second = explainer.explain("Text to explain.", method="lime")
```

Reuse the same CachedExplainer instance across requests.
The cache is held in memory and disappears when the process exits.

Entries are specific to the exact input text and explanation method.
Each cache instance belongs to one model instance. Returned results
are copied to protect stored data from caller modifications.

Call `explainer.clear()` after changing model weights or explanation
settings. Calling `generate_explanation()` directly does not use this cache.

## Output

- `method`: explanation method.
- `predicted_ai_probability`: model score for the explained text.
- `truncated`: whether input exceeded the 80-word limit.
- `highlighted_tokens`: features with signed importance and direction.
- `feature_importances`: up to ten features ranked by absolute importance.
- `explanation_text`: summary of the three strongest influences.

Positive importance raises the AI score; negative importance lowers it.
LIME features represent word types rather than individual word positions.
SHAP uses the detector tokenizer and may include subwords or punctuation.

## Performance settings

- Input limited to the first 80 whitespace-separated words.
- LIME: 64 perturbation samples, up to 10 features, random seed 42.
- SHAP: evaluation budget of 64, prediction batch size 16.
- Cache: at most 128 entries by default, evicting least recently used entries.

The smaller sampling budgets trade explanation precision for speed.

## Observed timings

Measured locally on Windows with Python 3.10 and CPU inference.
Model loading was excluded. These are individual observations,
not averages or guarantees.

| Scenario                                                     |     Time |
| ------------------------------------------------------------ | -------: |
| LIME, short sentence, first call before caching              |   4.53 s |
| LIME, same sentence, second uncached call                    |   0.77 s |
| LIME, short sentence, cache miss in a separate run           | 3.1045 s |
| LIME, repeated sentence, cache hit                           | 0.0001 s |
| LIME, 49-word paragraph after warm-up                        |   4.56 s |
| SHAP, short sentence, first call before optimization         |  31.24 s |
| SHAP, same sentence after warm-up before optimization        |   2.35 s |
| SHAP, 49-word paragraph before optimization                  |  34.98 s |
| SHAP, same paragraph after limiting evaluations and batching |   4.81 s |

The optimized paragraph measurements were below the five-second target.
First-call setup, longer inputs, hardware, and system load can increase
latency. Performance across the full supported input range is not yet
established.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_xai.py -q
```

Nine tests passed. Coverage includes SHAP/LIME attribution on a controlled
classifier, empty input, invalid methods, heuristic fallback rejection,
long-input truncation, LIME repeatability, non-English input handling,
and cache reuse with protection against result mutation.

These tests do not establish detector accuracy or multilingual reliability.

## Limitations

- Explanations describe model behavior; they do not establish authorship.
- The explained score applies to the truncated text when truncation occurs.
- The adapter also limits model input to 512 tokenizer tokens.
- Short-text predictions may be highly confident without being reliable.
- Reduced sampling can change feature rankings.
- Non-English handling tests use a demo classifier.
- This module does not yet connect explanations to the backend API or UI.
