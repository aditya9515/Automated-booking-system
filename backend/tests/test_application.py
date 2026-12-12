from fastapi.testclient import TestClient

from app import main


def test_health_endpoint_returns_ok():
    with TestClient(main.app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_openapi_is_available_and_documents_health_endpoint():
    with TestClient(main.app) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    assert schema["openapi"].startswith("3.")
    assert "get" in schema["paths"]["/health"]
