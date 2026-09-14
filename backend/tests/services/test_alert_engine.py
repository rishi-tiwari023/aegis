import pytest
from unittest.mock import patch, AsyncMock
from app.services.alert_engine import alert_engine

@pytest.fixture
def mock_settings():
    with patch("app.services.alert_engine.settings") as mock:
        mock.RISK_THRESHOLD_LOW = 0
        mock.RISK_THRESHOLD_MEDIUM = 30
        mock.RISK_THRESHOLD_HIGH = 70
        mock.RISK_THRESHOLD_CRITICAL = 90
        yield mock

@pytest.mark.asyncio
async def test_determine_severity(mock_settings):
    assert alert_engine.determine_severity(10) == "LOW"
    assert alert_engine.determine_severity(40) == "MEDIUM"
    assert alert_engine.determine_severity(75) == "HIGH"
    assert alert_engine.determine_severity(95) == "CRITICAL"

@pytest.mark.asyncio
@patch("app.services.alert_engine.email_service")
@patch("app.services.alert_engine.manager")
async def test_process_threat_event_critical(mock_manager, mock_email, mock_settings):
    mock_email.send_alert_email = AsyncMock()
    mock_manager.broadcast_alert = AsyncMock()
    
    event = {
        "id": "123",
        "risk_score": 95,
        "content": "test critical threat",
        "source": "test"
    }
    
    await alert_engine.process_threat_event(event)
    
    mock_manager.broadcast_alert.assert_called_once()
    broadcast_data = mock_manager.broadcast_alert.call_args[0][0]
    assert broadcast_data["severity"] == "CRITICAL"
    
    mock_email.send_alert_email.assert_called_once()
    assert "CRITICAL" in mock_email.send_alert_email.call_args[0][1] # subject

@pytest.mark.asyncio
@patch("app.services.alert_engine.email_service")
@patch("app.services.alert_engine.manager")
async def test_process_threat_event_low(mock_manager, mock_email, mock_settings):
    mock_email.send_alert_email = AsyncMock()
    mock_manager.broadcast_alert = AsyncMock()
    
    event = {
        "id": "124",
        "risk_score": 15,
        "content": "test low threat",
        "source": "test"
    }
    
    await alert_engine.process_threat_event(event)
    
    mock_manager.broadcast_alert.assert_not_called()
    mock_email.send_alert_email.assert_not_called()
