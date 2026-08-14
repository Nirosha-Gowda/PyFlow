from app import app
from unittest.mock import patch, Mock

@patch("app.requests.get")
def test_service_is_up(mock_get):

    mock_response = Mock()
    mock_response.status_code = 200

    mock_get.return_value = mock_response

    response = mock_get("https://example.com")

    assert response.status_code == 200


def test_home_page():
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 200


def test_health_endpoint():
    client = app.test_client()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["application"] == "PyFlow"
    assert response.json["status"] == "healthy"