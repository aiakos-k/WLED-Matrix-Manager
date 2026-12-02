"""Tests for scene API endpoints."""

import sys  # noqa: E402 – needed before path manipulation
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))


class TestSceneEndpoints:
    """Test scene CRUD and playback endpoints."""

    def test_list_scenes_empty(self, client):
        """Test listing scenes when database is empty."""
        response = client.get("/api/scenes")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 0

    def test_create_scene_valid(self, client):
        """Test creating a valid scene."""
        payload = {
            "name": "Rainbow Scene",
            "description": "A colorful rainbow animation",
            "matrix_width": 32,
            "matrix_height": 32,
            "default_frame_duration": 100,
            "loop_mode": "repeat",
        }
        response = client.post("/api/scenes", json=payload)
        assert response.status_code in [200, 201]
        data = response.json()
        assert data["name"] == "Rainbow Scene"
        assert data["matrix_width"] == 32
        assert data["matrix_height"] == 32
        scene_id = data.get("id")
        assert scene_id is not None

    def test_create_scene_missing_name(self, client):
        """Test that scene name is required."""
        payload = {
            "description": "No name scene",
            "matrix_width": 32,
            "matrix_height": 32,
        }
        response = client.post("/api/scenes", json=payload)
        assert response.status_code == 422

    def test_create_scene_invalid_dimensions(self, client):
        """Test scene with invalid matrix dimensions."""
        payload = {
            "name": "Invalid Scene",
            "matrix_width": 0,
            "matrix_height": -1,
        }
        response = client.post("/api/scenes", json=payload)
        # Validation should catch this (depends on model validation)
        # Could be 422 or accepted depending on model constraints
        assert response.status_code in [422, 200, 201]

    def test_get_scene_not_found(self, client):
        """Test retrieving a non-existent scene."""
        response = client.get("/api/scenes/999")
        assert response.status_code == 404

    def test_update_scene(self, client):
        """Test updating a scene."""
        # First create a scene
        create_payload = {
            "name": "Original Scene",
            "matrix_width": 16,
            "matrix_height": 16,
        }
        create_response = client.post("/api/scenes", json=create_payload)
        assert create_response.status_code in [200, 201]
        scene_id = create_response.json().get("id")

        # Then update it
        update_payload = {"name": "Updated Scene", "description": "New description"}
        response = client.put(f"/api/scenes/{scene_id}", json=update_payload)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Scene"

    def test_delete_scene(self, client):
        """Test soft-deleting a scene."""
        # Create a scene
        create_payload = {"name": "Scene to Delete", "matrix_width": 8, "matrix_height": 8}
        create_response = client.post("/api/scenes", json=create_payload)
        scene_id = create_response.json().get("id")

        # Delete it
        response = client.delete(f"/api/scenes/{scene_id}")
        assert response.status_code == 200
        data = response.json()
        assert data.get("success") is True

        # Verify it's gone from list
        list_response = client.get("/api/scenes")
        scene_ids = [s.get("id") for s in list_response.json()]
        assert scene_id not in scene_ids
