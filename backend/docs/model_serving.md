# Model Serving Architecture

## Overview
For the backend, I've decided to go with **ONNX Runtime** instead of raw PyTorch to serve our fine-tuned RoBERTa/DeBERTa models. It's much faster for inference and easier to deploy in our Docker containers without pulling in the massive PyTorch dependencies. 

## Directory Structure
I've set it up so we drop our model files into the `backend/models/` directory (you can change this in the `.env` via `MODEL_DIR` if needed). I organized it by versions so we can easily swap them out. Make sure you include both the `model.onnx` file and the HuggingFace tokenizer configs, or the service will crash on startup.

Here's how it should look:
```
backend/
└── models/
    ├── v1/
    │   ├── model.onnx             # The exported ONNX model
    │   ├── config.json            # Tokenizer config
    │   ├── tokenizer.json         # Tokenizer vocabulary
    │   ├── tokenizer_config.json
    │   └── special_tokens_map.json
    └── v2/
        └── ...
```

## How I Built It
1. **Startup:** When the FastAPI server boots up (in `app/main.py`), I fire up `ModelService` in a background thread to load whatever version is specified in `MODEL_DEFAULT_VERSION`.
2. **Warm-up:** To avoid that annoying latency spike on the first API call, I added a quick dummy inference right after loading. This pre-warms the ONNX session and loads the weights into memory.
3. **Inference:** When someone hits `/api/v1/analyze`, I use the HuggingFace `transformers` tokenizer to process the raw text and feed it straight into our ONNX session.
4. **Health Check:** I added `model_loaded` and `model_version` flags to the `/health` endpoint so we can monitor if the model successfully spun up.

## Model Hot-Swapping (Future)
Right now, I have the model loading on startup. However, I wrote the `load_model(version)` method so that down the line we can add an admin endpoint to hot-swap model versions on the fly without having to restart the whole backend.

## Exporting Your Models to ONNX
If you guys (Member 2/4) have your PyTorch models ready, you'll need to export them to ONNX before dropping them into the backend. I found the `optimum` CLI is the easiest way to do this:

```bash
pip install optimum[exporters]
optimum-cli export onnx --model path/to/local/model --task sequence-classification models/v1/
```
