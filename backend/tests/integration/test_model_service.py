from unittest.mock import MagicMock, patch

import pytest

from app.services.model_service import ModelService


@pytest.fixture
def mock_ort_session():
    mock_session = MagicMock()

    mock_input1 = MagicMock()
    mock_input1.name = "input_ids"
    mock_input2 = MagicMock()
    mock_input2.name = "attention_mask"
    mock_session.get_inputs.return_value = [mock_input1, mock_input2]

    import numpy as np

    mock_session.run.return_value = [np.array([[-1.0, 2.0]])]

    return mock_session


@pytest.fixture
def mock_tokenizer():
    mock_tok = MagicMock()
    mock_tok.return_value = {
        "input_ids": [1, 2, 3],
        "attention_mask": [1, 1, 1],
    }
    return mock_tok


@patch("app.services.model_service.ort.InferenceSession")
@patch("app.services.model_service.AutoTokenizer.from_pretrained")
def test_model_loading_and_inference(
    mock_auto_tokenizer,
    mock_inference_session,
    mock_ort_session,
    mock_tokenizer,
):
    mock_auto_tokenizer.return_value = mock_tokenizer
    mock_inference_session.return_value = mock_ort_session

    service = ModelService(model_dir="/tmp/fake_models")
    assert service.is_loaded is False
    success = service.load_model("v1")
    assert success is True
    assert service.is_loaded is True
    assert service.current_version == "v1"

    mock_auto_tokenizer.assert_called_with(
        r"/tmp/fake_models\v1"
        if "\\" in service.get_tokenizer_path("v1")
        else "/tmp/fake_models/v1"
    )

    result = service.predict("This is a test string.")

    assert "risk_score" in result
    assert "label" in result
    assert "latency_ms" in result

    assert result["risk_score"] > 0.5
    assert result["label"] == "malicious"


@pytest.mark.asyncio
@patch("app.services.model_service.ort.InferenceSession")
@patch("app.services.model_service.AutoTokenizer.from_pretrained")
async def test_async_prediction(
    mock_auto_tokenizer,
    mock_inference_session,
    mock_ort_session,
    mock_tokenizer,
):
    mock_auto_tokenizer.return_value = mock_tokenizer
    mock_inference_session.return_value = mock_ort_session

    service = ModelService(model_dir="/tmp/fake_models")
    service.load_model("v1")

    result = await service.predict_async("Test string")
    assert result["label"] == "malicious"


@pytest.mark.asyncio
async def test_predict_without_loading():
    service = ModelService()

    with pytest.raises(RuntimeError, match="Model is not loaded"):
        service.predict("Test")

    with pytest.raises(RuntimeError, match="Model is not loaded"):
        await service.predict_async("Test")
