"""Tests for database models and operations."""

import sys  # noqa: E402 – needed before path manipulation
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

# noqa: E402 – imports after sys.path manipulation


class TestDeviceModel:
    """Test Device model and database operations."""

    def test_device_creation(self, client):
        """Test creating a device via API."""
        payload = {"name": "Test LED Strip", "ip_address": "192.168.1.100"}
        response = client.post("/api/devices", json=payload)
        assert response.status_code in [200, 201]
        data = response.json()
        assert data["name"] == "Test LED Strip"
        assert data["ip_address"] == "192.168.1.100"

    def test_device_query(self, client):
        """Test querying devices from API."""
        # Create
        create_payload = {"name": "Query Test", "ip_address": "192.168.1.101"}
        create_response = client.post("/api/devices", json=create_payload)
        device_id = create_response.json().get("id")

        # Query list
        response = client.get("/api/devices")
        devices = response.json()
        ids = [d.get("id") for d in devices]
        assert device_id in ids

    def test_device_soft_delete(self, client):
        """Test soft-deleting a device (is_active=False)."""
        # Create
        create_payload = {"name": "Device to Delete", "ip_address": "192.168.1.102"}
        create_response = client.post("/api/devices", json=create_payload)
        device_id = create_response.json().get("id")

        # Delete
        delete_response = client.delete(f"/api/devices/{device_id}")
        assert delete_response.status_code == 200

        # Verify not in list
        list_response = client.get("/api/devices")
        devices = list_response.json()
        ids = [d.get("id") for d in devices]
        assert device_id not in ids


class TestSceneModel:
    """Test Scene model and database operations."""

    def test_scene_creation(self, client):
        """Test creating a scene."""
        payload = {
            "name": "Test Animation",
            "description": "A test animation",
            "matrix_width": 32,
            "matrix_height": 32,
            "default_frame_duration": 100,
            "loop_mode": "repeat",
        }
        response = client.post("/api/scenes", json=payload)
        assert response.status_code in [200, 201]
        data = response.json()
        assert data["name"] == "Test Animation"
        assert data["matrix_width"] == 32

    def test_scene_list(self, client):
        """Test listing scenes."""
        # Create
        payload = {
            "name": "List Test Scene",
            "matrix_width": 16,
            "matrix_height": 16,
        }
        client.post("/api/scenes", json=payload)

        # List
        response = client.get("/api/scenes")
        assert response.status_code == 200
        scenes = response.json()
        assert isinstance(scenes, list)
        names = {s.get("name") for s in scenes}
        assert "List Test Scene" in names

    def test_scene_query_active(self, client):
        """Test that only active scenes are returned."""
        # Create scene
        payload = {"name": "Active Scene", "matrix_width": 32, "matrix_height": 32}
        response = client.post("/api/scenes", json=payload)
        scene_id = response.json().get("id")

        # Verify in list
        list_response = client.get("/api/scenes")
        scene_ids = [s.get("id") for s in list_response.json()]
        assert scene_id in scene_ids

        # Delete (soft delete)
        client.delete(f"/api/scenes/{scene_id}")

        # Verify not in list
        list_response2 = client.get("/api/scenes")
        scene_ids2 = [s.get("id") for s in list_response2.json()]
        assert scene_id not in scene_ids2


class TestFrameModel:
    """Test Frame model."""

    def test_scene_with_frames_via_api(self, client):
        """Test scene endpoint returns frame data."""
        # Create scene
        payload = {
            "name": "Scene with Frames",
            "matrix_width": 8,
            "matrix_height": 8,
        }
        response = client.post("/api/scenes", json=payload)
        scene_data = response.json()
        assert scene_data["frame_count"] == 0
        assert scene_data.get("frames") is not None
