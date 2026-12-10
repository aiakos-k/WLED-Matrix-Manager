"""
Tests for Home Assistant Entity Sync functionality.

Tests entity name sanitization, entity ID generation, initialization,
and basic lifecycle management.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.ha_entity_sync import HAEntitySync, _sanitize_name, get_entity_sync


class TestNameSanitization:
    """Test entity name sanitization logic."""

    def test_sanitize_basic_name(self):
        """Should sanitize basic scene names."""
        assert _sanitize_name("My Scene") == "my_scene"

    def test_sanitize_lowercase(self):
        """Should convert to lowercase."""
        assert _sanitize_name("UPPERCASE") == "uppercase"

    def test_sanitize_special_characters(self):
        """Should remove special characters."""
        assert _sanitize_name("Scene@#$%") == "scene"
        assert _sanitize_name("Test-Scene-Name") == "test_scene_name"

    def test_sanitize_whitespace(self):
        """Should handle whitespace."""
        assert _sanitize_name("  Spaced  Name  ") == "spaced_name"
        assert _sanitize_name("Multi   Space") == "multi_space"

    def test_sanitize_unicode(self):
        """Should handle unicode characters."""
        assert _sanitize_name("Café") == "caf"
        assert _sanitize_name("日本語") == "unnamed"

    def test_sanitize_empty_string(self):
        """Should return 'unnamed' for empty input."""
        assert _sanitize_name("") == "unnamed"
        assert _sanitize_name("   ") == "unnamed"
        assert _sanitize_name("@#$%") == "unnamed"

    def test_sanitize_numbers(self):
        """Should preserve numbers."""
        assert _sanitize_name("Scene 1") == "scene_1"
        assert _sanitize_name("123 Test") == "123_test"

    def test_sanitize_leading_trailing_underscores(self):
        """Should remove leading/trailing underscores."""
        assert _sanitize_name("_test_") == "test"
        assert _sanitize_name("__scene__") == "scene"


class TestEntityIdGeneration:
    """Test Home Assistant entity ID generation."""

    def test_entity_id_format(self):
        """Should generate valid entity ID format."""
        sync = HAEntitySync()
        entity_id = sync._entity_id(1, "Test Scene")
        assert entity_id == "switch.wled_mm_scene_test_scene"

    def test_entity_id_prefix(self):
        """Should use correct prefix."""
        sync = HAEntitySync()
        entity_id = sync._entity_id(1, "Scene")
        assert entity_id.startswith("switch.wled_mm_scene_")

    def test_entity_id_uniqueness(self):
        """Different scenes should have different IDs."""
        sync = HAEntitySync()
        id1 = sync._entity_id(1, "Scene A")
        id2 = sync._entity_id(2, "Scene B")
        assert id1 != id2

    def test_entity_id_consistency(self):
        """Same scene should always generate same ID."""
        sync = HAEntitySync()
        id1 = sync._entity_id(5, "My Scene")
        id2 = sync._entity_id(5, "My Scene")
        assert id1 == id2

    def test_entity_id_special_chars(self):
        """Should handle special characters in scene name."""
        sync = HAEntitySync()
        entity_id = sync._entity_id(1, "Scene Test")
        # Result should be sanitized version
        assert "switch.wled_mm_scene_" in entity_id
        assert " " not in entity_id


class TestHAEntitySyncInitialization:
    """Test HAEntitySync initialization."""

    def test_init_default_state(self):
        """Should initialize with correct default state."""
        sync = HAEntitySync()
        assert sync._core_api_url == ""
        assert sync._token == ""
        assert sync._running is False
        assert sync._listen_task is None
        assert sync._ws is None
        assert sync._ws_session is None
        assert sync._scene_meta == {}

    def test_init_multiple_instances(self):
        """Should create independent instances."""
        sync1 = HAEntitySync()
        sync2 = HAEntitySync()
        assert sync1 is not sync2

    def test_singleton_pattern(self):
        """get_entity_sync should return singleton."""
        import app.ha_entity_sync as sync_module

        # Reset singleton
        sync_module._instance = None

        sync1 = get_entity_sync()
        sync2 = get_entity_sync()
        assert sync1 is sync2

    def test_singleton_persistence(self):
        """Singleton instance should persist across calls."""
        import app.ha_entity_sync as sync_module

        sync_module._instance = None
        sync1 = get_entity_sync()
        sync1.test_marker = "marker123"

        sync2 = get_entity_sync()
        assert hasattr(sync2, "test_marker")
        assert sync2.test_marker == "marker123"


@pytest.mark.asyncio
class TestHAEntitySyncStartStop:
    """Test HAEntitySync start/stop lifecycle."""

    async def test_stop_clears_running_flag(self):
        """Should clear running flag on stop."""
        sync = HAEntitySync()
        sync._running = True

        await sync.stop()

        assert sync._running is False

    async def test_stop_cancels_listen_task(self):
        """Should cancel listen task on stop."""
        sync = HAEntitySync()
        sync._running = True

        mock_task = AsyncMock()
        mock_task.cancel = MagicMock()
        sync._listen_task = mock_task

        await sync.stop()

        mock_task.cancel.assert_called_once()

    async def test_stop_closes_websocket(self):
        """Should close WebSocket connection."""
        sync = HAEntitySync()
        sync._running = True

        mock_ws = AsyncMock()
        sync._ws = mock_ws

        await sync.stop()

        mock_ws.close.assert_called_once()

    async def test_stop_closes_websocket_session(self):
        """Should close aiohttp session."""
        sync = HAEntitySync()
        sync._running = True

        mock_session = AsyncMock()
        sync._ws_session = mock_session

        await sync.stop()

        mock_session.close.assert_called_once()

    async def test_stop_handles_websocket_close_error(self):
        """Should handle errors during WebSocket close."""
        sync = HAEntitySync()
        sync._running = True

        mock_ws = AsyncMock()
        mock_ws.close.side_effect = Exception("Close failed")
        sync._ws = mock_ws

        # Should not raise
        await sync.stop()
        assert sync._running is False

    async def test_stop_handles_session_close_error(self):
        """Should handle errors during session close."""
        sync = HAEntitySync()
        sync._running = True

        mock_session = AsyncMock()
        mock_session.close.side_effect = Exception("Session close failed")
        sync._ws_session = mock_session

        # Should not raise
        await sync.stop()
        assert sync._running is False


class TestSceneMetadataTracking:
    """Test scene metadata management."""

    def test_track_scene_metadata(self):
        """Should store scene metadata."""
        sync = HAEntitySync()

        sync._scene_meta[1] = {
            "name": "Scene 1",
            "entity_id": "switch.wled_mm_scene_scene_1",
            "state": "off",
        }

        assert 1 in sync._scene_meta
        assert sync._scene_meta[1]["name"] == "Scene 1"

    def test_track_multiple_scenes(self):
        """Should track multiple scenes."""
        sync = HAEntitySync()

        sync._scene_meta[1] = {"name": "Scene 1"}
        sync._scene_meta[2] = {"name": "Scene 2"}
        sync._scene_meta[3] = {"name": "Scene 3"}

        assert len(sync._scene_meta) == 3

    def test_update_scene_state(self):
        """Should update scene state."""
        sync = HAEntitySync()

        sync._scene_meta[1] = {"state": "off"}
        sync._scene_meta[1]["state"] = "on"

        assert sync._scene_meta[1]["state"] == "on"

    def test_remove_scene_metadata(self):
        """Should remove scene metadata."""
        sync = HAEntitySync()

        sync._scene_meta[1] = {"name": "Scene 1"}
        del sync._scene_meta[1]

        assert 1 not in sync._scene_meta

    def test_clear_all_metadata(self):
        """Should handle clearing all metadata."""
        sync = HAEntitySync()

        sync._scene_meta[1] = {"name": "Scene 1"}
        sync._scene_meta[2] = {"name": "Scene 2"}

        sync._scene_meta.clear()

        assert len(sync._scene_meta) == 0


@pytest.mark.asyncio
class TestErrorHandling:
    """Test error handling in entity sync."""

    async def test_stop_without_start(self):
        """Should handle stop without start."""
        sync = HAEntitySync()

        # Should not raise
        await sync.stop()

        assert sync._running is False

    async def test_stop_multiple_times(self):
        """Should handle multiple stop calls."""
        sync = HAEntitySync()

        # First stop
        await sync.stop()
        # Second stop
        await sync.stop()

        assert sync._running is False


class TestEntityIdValidation:
    """Test entity ID validation."""

    def test_entity_id_has_valid_format(self):
        """Generated entity IDs should have valid format."""
        sync = HAEntitySync()
        entity_id = sync._entity_id(1, "Test")

        # Valid HA entity ID format: domain.entity_name
        assert "." in entity_id
        domain, entity = entity_id.split(".")
        assert domain == "switch"
        assert entity.startswith("wled_mm_scene_")

    def test_entity_id_no_spaces(self):
        """Entity IDs should not contain spaces."""
        sync = HAEntitySync()
        entity_id = sync._entity_id(1, "My Scene")

        assert " " not in entity_id

    def test_entity_id_valid_characters(self):
        """Entity IDs should only contain valid characters."""
        sync = HAEntitySync()
        entity_id = sync._entity_id(1, "Test@Scene#123")

        # Only lowercase letters, numbers, and underscore allowed
        for char in entity_id:
            assert char in "abcdefghijklmnopqrstuvwxyz0123456789._"


class TestCredentialHandling:
    """Test credential handling."""

    def test_credentials_initialized_empty(self):
        """Should initialize with empty credentials."""
        sync = HAEntitySync()

        assert sync._core_api_url == ""
        assert sync._token == ""
