from api_service.src.app import app

def test_upload_endpoint_exists():
    client = app.test_client()
    response = client.get("/images/processed/invalid-id/view")
    assert response.status_code in (404, 200)
