from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_list_documents_endpoint():
    response = client.get("/api/documents")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_export_json_endpoint():
    response = client.get("/api/documents/export/json")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")


def test_export_csv_endpoint():
    response = client.get("/api/documents/export/csv")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "passport_number" in response.text
