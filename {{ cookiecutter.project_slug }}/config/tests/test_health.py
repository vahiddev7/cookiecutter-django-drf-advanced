from django.test import Client


def test_health_endpoint_returns_minimal_liveness_response():
    response = Client().get("/health/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_endpoint_only_accepts_get_requests():
    response = Client().post("/health/")

    assert response.status_code == 405
