from fastapi.testclient import TestClient
from main import app, verify_session
from unittest.mock import patch
import io
import pytest

client = TestClient(app)

def create_dummy_png():
    # Minimal 1x1 PNG
    return b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82'

@pytest.fixture(autouse=True)
def bypass_auth():
    app.dependency_overrides[verify_session] = lambda: "mock_token"
    yield
    app.dependency_overrides = {}

def test_img2sgf_endpoint():
    # Use real image
    with open("image2sgf_lib/example/1.jpg", "rb") as f:
        image_bytes = f.read()

    response = client.post(
        "/img2sgf",
        files={"file": ("1.jpg", image_bytes, "image/jpeg")}
    )
    
    # Assert
    assert response.status_code == 200
    data = response.json()
    assert "sgf" in data
    assert data["sgf"].startswith("(;")