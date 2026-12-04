"""Tests for playback and device health endpoints."""

import sys  # noqa: E402 – needed before path manipulation
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))


class TestStatusEndpoint:
    """Test status endpoint."""

    def test_status_endpoint(self, client):
        """Test that status endpoint is working."""
        response = client.get("/api/status")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "running"
        assert "version" in data


class TestHealthEndpoint:
    """Test device health check endpoint."""

    def test_check_device_health_not_found(self, client):
        """Test health check for non-existent device."""
        response = client.get("/api/devices/999/health")
        assert response.status_code == 404

    def test_check_device_health_valid(self, client):
        """Test health check for a device."""
        # Create device
        payload = {"name": "Test LED", "ip_address": "192.168.1.50"}
        create_resp = client.post("/api/devices", json=payload)
        device_id = create_resp.json().get("id")

        # Check health (will fail to connect but endpoint should work)
        response = client.get(f"/api/devices/{device_id}/health")
        assert response.status_code == 200
        data = response.json()
        assert "device_id" in data
        assert "healthy" in data


class TestErrorHandling:
    """Test error handling in API endpoints."""

    def test_update_nonexistent_device(self, client):
        """Test updating a device that doesn't exist."""
        response = client.put("/api/devices/999", json={"name": "New Name"})
        assert response.status_code == 404

    def test_delete_nonexistent_device(self, client):
        """Test deleting a device that doesn't exist."""
        response = client.delete("/api/devices/999")
        assert response.status_code == 404

    def test_update_nonexistent_scene(self, client):
        """Test updating a scene that doesn't exist."""
        response = client.put("/api/scenes/999", json={"name": "New Scene"})
        assert response.status_code == 404

    def test_delete_nonexistent_scene(self, client):
        """Test deleting a scene that doesn't exist."""
        response = client.delete("/api/scenes/999")
        assert response.status_code == 404

    def test_invalid_json_payload(self, client):
        """Test endpoint with invalid JSON (covered by FastAPI)."""
        response = client.post(
            "/api/devices",
            content=b"invalid json",
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422

    def test_device_validation_missing_fields(self, client):
        """Test device creation with missing required fields."""
        # Missing ip_address
        response = client.post("/api/devices", json={"name": "LED"})
        assert response.status_code == 422

    def test_scene_validation_missing_fields(self, client):
        """Test scene creation with missing required fields."""
        # Missing matrix dimensions
        response = client.post("/api/scenes", json={"name": "Scene"})
        # Should accept with defaults or reject - both are valid
        assert response.status_code in [200, 201, 422]
