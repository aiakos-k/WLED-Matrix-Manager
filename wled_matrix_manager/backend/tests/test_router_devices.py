"""Tests for device API endpoints."""

import sys  # noqa: E402 – needed before path manipulation
from pathlib import Path

from fastapi.testclient import TestClient

# Add backend directory to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

# noqa: E402 – imports after sys.path manipulation
from main import app  # noqa: E402

client = TestClient(app)


class TestDeviceEndpoints:
    """Test device CRUD endpoints."""

    def test_get_devices_empty(self):
        """Test listing devices when empty."""
        response = client.get("/api/devices")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_device_valid(self):
        """Test creating a valid device."""
        payload = {"name": "Test LED", "ip_address": "192.168.1.50"}
        response = client.post("/api/devices", json=payload)
        assert response.status_code in [200, 201]
        data = response.json()
        assert data["name"] == "Test LED"
        assert data["ip_address"] == "192.168.1.50"

    def test_create_device_missing_name(self):
        """Test that device name is required."""
        payload = {"ip_address": "192.168.1.75"}
        response = client.post("/api/devices", json=payload)
        assert response.status_code == 422

    def test_get_status(self):
        """Test status endpoint."""
        response = client.get("/api/status")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "running"
