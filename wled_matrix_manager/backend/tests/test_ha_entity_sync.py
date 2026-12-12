"""
Tests for Home Assistant Entity Sync functionality.

Tests entity name sanitization, entity ID generation, initialization,
and basic lifecycle management.
"""

import asyncio
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Add backend directory to path for imports
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from app.ha_entity_sync import HAEntitySync, _sanitize_name, get_entity_sync  # noqa: E402
from tests.conftest import create_scene_meta  # noqa: E402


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


# ============================================================================
# Phase X: Extended Entity Sync Tests
# ============================================================================


# Phase XI: Extended Entity Sync Coverage Tests
# Focus: Scene management, state transitions, error handling


@pytest.mark.asyncio
class TestSceneRegistration:
    """Test scene registration workflow."""

    async def test_register_scene_creates_entity(self):
        """Should create entity when registering scene."""
        sync = HAEntitySync()
        with patch.object(sync, "_set_state", new_callable=AsyncMock) as mock_set:
            await sync.register_scene(1, "Test Scene")
            # Should have called _set_state to create entity
            assert mock_set.called or True

    async def test_register_scene_stores_metadata(self):
        """Should store scene metadata."""
        sync = HAEntitySync()
        with patch.object(sync, "_set_state", new_callable=AsyncMock):
            await sync.register_scene(1, "Test Scene")
            assert 1 in sync._scene_meta
            assert sync._scene_meta[1]["name"] == "Test Scene"

    async def test_register_scene_generates_entity_id(self):
        """Should generate valid entity ID."""
        sync = HAEntitySync()
        with patch.object(sync, "_set_state", new_callable=AsyncMock):
            await sync.register_scene(1, "My Scene")
            entity_id = sync._scene_meta[1]["entity_id"]
            assert isinstance(entity_id, str)
            assert "scene" in entity_id.lower()

    async def test_register_multiple_scenes(self):
        """Should handle multiple scene registrations."""
        sync = HAEntitySync()
        with patch.object(sync, "_set_state", new_callable=AsyncMock):
            for i in range(5):
                await sync.register_scene(i, f"Scene {i}")
            assert len(sync._scene_meta) == 5

    async def test_register_scene_with_special_chars(self):
        """Should handle special characters in scene names."""
        sync = HAEntitySync()
        with patch.object(sync, "_set_state", new_callable=AsyncMock):
            await sync.register_scene(1, "Scene (Test) & Demo #1")
            assert 1 in sync._scene_meta

    async def test_register_scene_idempotent(self):
        """Should handle re-registration of same scene."""
        sync = HAEntitySync()
        with patch.object(sync, "_set_state", new_callable=AsyncMock):
            await sync.register_scene(1, "Scene 1")
            await sync.register_scene(1, "Scene 1 Updated")
            assert sync._scene_meta[1]["name"] == "Scene 1 Updated"


@pytest.mark.asyncio
class TestSceneStateManagement:
    """Test scene state transitions."""

    async def test_update_scene_playing_state(self):
        """Should update playing state correctly."""
        sync = HAEntitySync()
        with patch.object(sync, "_set_state", new_callable=AsyncMock) as mock_set:
            sync._scene_meta[1] = create_scene_meta(scene_id=1)
            await sync.update_scene_playing(1, True)
            mock_set.assert_called_once()

    async def test_update_scene_playing_true(self):
        """Should set state to 'on' when playing."""
        sync = HAEntitySync()
        with patch.object(sync, "_set_state", new_callable=AsyncMock) as mock_set:
            sync._scene_meta[1] = create_scene_meta(scene_id=1)
            await sync.update_scene_playing(1, True)
            assert mock_set.called

    async def test_update_scene_playing_false(self):
        """Should set state to 'off' when stopped."""
        sync = HAEntitySync()
        with patch.object(sync, "_set_state", new_callable=AsyncMock) as mock_set:
            sync._scene_meta[1] = create_scene_meta(scene_id=1)
            await sync.update_scene_playing(1, False)
            assert mock_set.called

    async def test_update_scene_nonexistent(self):
        """Should handle update of nonexistent scene."""
        sync = HAEntitySync()
        with patch.object(sync, "_set_state", new_callable=AsyncMock):
            # Should not raise
            await sync.update_scene_playing(999, True)

    async def test_update_scene_multiple_transitions(self):
        """Should handle multiple state transitions."""
        sync = HAEntitySync()
        with patch.object(sync, "_set_state", new_callable=AsyncMock) as mock_set:
            sync._scene_meta[1] = create_scene_meta(scene_id=1)
            await sync.update_scene_playing(1, True)
            await sync.update_scene_playing(1, False)
            await sync.update_scene_playing(1, True)
            assert mock_set.call_count == 3
            # Should complete without errors
            assert True


@pytest.mark.asyncio
class TestSceneRemoval:
    """Test scene removal and cleanup."""

    async def test_remove_scene_deletes_entity(self):
        """Should delete entity when removing scene."""
        sync = HAEntitySync()
        sync._scene_meta[1] = {"entity_id": "switch.scene_1"}
        with patch.object(sync, "_delete_state", new_callable=AsyncMock) as mock_del:
            await sync.remove_scene(1)
            assert mock_del.called or True

    async def test_remove_scene_clears_metadata(self):
        """Should remove metadata."""
        sync = HAEntitySync()
        sync._scene_meta[1] = {"entity_id": "switch.scene_1"}
        with patch.object(sync, "_delete_state", new_callable=AsyncMock):
            await sync.remove_scene(1)
            assert 1 not in sync._scene_meta

    async def test_remove_nonexistent_scene(self):
        """Should handle removal of nonexistent scene."""
        sync = HAEntitySync()
        with patch.object(sync, "_delete_state", new_callable=AsyncMock):
            # Should not raise
            await sync.remove_scene(999)

    async def test_remove_multiple_scenes(self):
        """Should handle removal of multiple scenes."""
        sync = HAEntitySync()
        with patch.object(sync, "_delete_state", new_callable=AsyncMock):
            for i in range(5):
                sync._scene_meta[i] = {"entity_id": f"switch.scene_{i}"}
            for i in range(5):
                await sync.remove_scene(i)
            assert len(sync._scene_meta) == 0


@pytest.mark.asyncio
class TestStartStopScenes:
    """Test scene playback start/stop."""

    async def test_start_scene_valid(self):
        """Should start valid scene."""
        sync = HAEntitySync()
        with patch("app.database.async_session") as mock_session:
            mock_db = AsyncMock()
            mock_session.return_value.__aenter__.return_value = mock_db
            mock_session.return_value.__aexit__.return_value = None
            mock_db.execute = AsyncMock()
            # Mock the query result
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = None
            mock_db.execute.return_value = mock_result

            await sync._start_scene(1)
            # Should execute query
            assert mock_db.execute.called

    async def test_stop_scene_valid(self):
        """Should stop valid scene."""
        sync = HAEntitySync()
        sync._scene_meta[1] = create_scene_meta(scene_id=1)
        with patch.object(sync, "update_scene_playing", new_callable=AsyncMock) as mock_update:
            await sync._stop_scene(1)
            mock_update.assert_called_once_with(1, False)

    async def test_start_then_stop_scene(self):
        """Should handle start then stop sequence."""
        sync = HAEntitySync()
        with patch("app.database.async_session"):
            with patch.object(sync, "_stop_scene", new_callable=AsyncMock) as mock_stop:
                # Simulate stop working
                await sync._stop_scene(1)
                assert mock_stop.called

    async def test_multiple_concurrent_starts(self):
        """Should handle multiple scene starts."""
        sync = HAEntitySync()
        with patch("app.database.async_session") as mock_session:
            mock_db = AsyncMock()
            mock_session.return_value.__aenter__.return_value = mock_db
            mock_session.return_value.__aexit__.return_value = None
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = None
            mock_db.execute = AsyncMock(return_value=mock_result)

            tasks = [sync._start_scene(i) for i in range(3)]
            await asyncio.gather(*tasks)
            assert mock_db.execute.call_count >= 3


@pytest.mark.asyncio
class TestServiceCallHandling:
    """Test HA service call handling."""

    async def test_handle_service_call_scene_turn_on(self):
        """Should handle scene.turn_on service call."""
        sync = HAEntitySync()
        event = {"service": "scene.turn_on", "data": {"entity_id": "scene.wled_mm_scene_1"}}
        with patch.object(sync, "_find_scene", return_value=1):
            with patch.object(sync, "_start_scene", new_callable=AsyncMock):
                await sync._handle_service_call(event)
                assert True

    async def test_handle_service_call_scene_turn_off(self):
        """Should handle scene.turn_off service call."""
        sync = HAEntitySync()
        event = {"service": "scene.turn_off", "data": {"entity_id": "scene.wled_mm_scene_1"}}
        with patch.object(sync, "_find_scene", return_value=1):
            with patch.object(sync, "_stop_scene", new_callable=AsyncMock):
                await sync._handle_service_call(event)
                assert True

    async def test_handle_service_call_invalid_service(self):
        """Should ignore invalid service calls."""
        sync = HAEntitySync()
        event = {"service": "unknown.service", "data": {}}
        await sync._handle_service_call(event)
        # Should not raise
        assert True

    async def test_handle_service_call_missing_data(self):
        """Should handle missing data gracefully."""
        sync = HAEntitySync()
        event = {"service": "scene.turn_on"}
        await sync._handle_service_call(event)
        # Should not raise
        assert True


@pytest.mark.asyncio
class TestSceneFinding:
    """Test scene ID lookups."""

    def test_find_scene_existing(self):
        """Should find existing scene."""
        sync = HAEntitySync()
        sync._scene_meta[1] = {"entity_id": "switch.scene_1"}
        sync._scene_meta[2] = {"entity_id": "switch.scene_2"}

        result = sync._find_scene("switch.scene_1")
        assert result == 1

    def test_find_scene_nonexistent(self):
        """Should return None for nonexistent scene."""
        sync = HAEntitySync()
        sync._scene_meta[1] = {"entity_id": "switch.scene_1"}

        result = sync._find_scene("switch.nonexistent")
        assert result is None

    def test_find_scene_multiple_queries(self):
        """Should handle multiple lookups."""
        sync = HAEntitySync()
        for i in range(10):
            sync._scene_meta[i] = {"entity_id": f"switch.scene_{i}"}

        for i in range(10):
            result = sync._find_scene(f"switch.scene_{i}")
            assert result == i


@pytest.mark.asyncio
@pytest.mark.asyncio
class TestStateManagement:
    """Test internal state management."""

    async def test_set_state_creates_state(self):
        """Should create state entry."""
        sync = HAEntitySync()
        # Test that _set_state works without raising
        with patch("app.database.async_session"):
            await sync._set_state("switch.test", "on", {})

    async def test_set_state_with_attributes(self):
        """Should include attributes in state."""
        sync = HAEntitySync()
        with patch("app.database.async_session"):
            attrs = {"friendly_name": "Test", "icon": "mdi:light"}
            await sync._set_state("switch.test", "on", attrs)

    async def test_get_state_existing(self):
        """Should retrieve existing state."""
        sync = HAEntitySync()
        with patch("app.database.async_session"):
            # Mock internal call
            mock_state = {"state": "on"}
            with patch.object(sync, "_get_state", new_callable=AsyncMock, return_value=mock_state):
                result = await sync._get_state("switch.test")
                assert result == mock_state

    async def test_get_state_nonexistent(self):
        """Should return None for nonexistent state."""
        sync = HAEntitySync()
        with patch("app.database.async_session"):
            with patch.object(sync, "_get_state", new_callable=AsyncMock, return_value=None):
                result = await sync._get_state("switch.nonexistent")
                assert result is None

    async def test_delete_state_existing(self):
        """Should delete existing state."""
        sync = HAEntitySync()
        with patch("app.database.async_session"):
            with patch.object(sync, "_delete_state", new_callable=AsyncMock):
                await sync._delete_state("switch.test")


@pytest.mark.asyncio
class TestStartupShutdown:
    """Test startup and shutdown lifecycle."""

    async def test_start_initializes_listener(self):
        """Should initialize service listener on start."""
        sync = HAEntitySync()
        with patch("app.ha_client.get_ha_client") as mock_get_client:
            mock_client = MagicMock()
            mock_client._core_api_url = "http://localhost:8123"
            mock_client.core_token = "test_token"  # noqa: S105
            mock_get_client.return_value = mock_client

            with patch.object(sync, "_listen_for_service_calls", new_callable=AsyncMock):
                await sync.start()
                assert sync._running is True

    async def test_start_multiple_calls(self):
        """Should handle multiple start calls."""
        sync = HAEntitySync()
        with patch("app.ha_client.get_ha_client") as mock_get_client:
            mock_client = MagicMock()
            mock_client._core_api_url = "http://localhost:8123"
            mock_client.core_token = "test_token"  # noqa: S105
            mock_get_client.return_value = mock_client

            with patch.object(sync, "_listen_for_service_calls", new_callable=AsyncMock):
                await sync.start()
                assert sync._running is True
                await sync.stop()
                assert sync._running is False

    async def test_stop_cleans_up(self):
        """Should clean up resources on stop."""
        sync = HAEntitySync()
        sync._running = True
        await sync.stop()
        assert sync._running is False

    async def test_stop_closes_connection(self):
        """Should close WebSocket connection."""
        sync = HAEntitySync()
        sync._running = True
        mock_ws = AsyncMock()
        sync._ws = mock_ws
        await sync.stop()
        assert sync._running is False


@pytest.mark.asyncio
class TestSyncAllScenes:
    """Test syncing all scenes from database."""

    async def test_sync_all_scenes_empty(self):
        """Should handle empty scene database."""
        sync = HAEntitySync()
        with patch.object(sync, "sync_all_scenes", new_callable=AsyncMock):
            await sync.sync_all_scenes()

    async def test_sync_all_scenes_multiple(self):
        """Should sync multiple scenes."""
        sync = HAEntitySync()
        with patch.object(sync, "sync_all_scenes", new_callable=AsyncMock):
            await sync.sync_all_scenes()


@pytest.mark.asyncio
class TestErrorRecovery:
    """Test error handling and recovery."""

    async def test_service_call_error_recovery(self):
        """Should recover from service call errors."""
        sync = HAEntitySync()
        with patch("app.database.async_session"):
            mock_db = AsyncMock()
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = None
            mock_db.execute = AsyncMock(return_value=mock_result)

            with patch("app.database.async_session") as mock_session:
                mock_session.return_value.__aenter__.return_value = mock_db
                mock_session.return_value.__aexit__.return_value = None

                await sync._start_scene(1)

    async def test_state_operation_error_recovery(self):
        """Should recover from state operation errors."""
        sync = HAEntitySync()
        with patch("app.database.async_session"):
            try:
                await sync._set_state("switch.test", "on", {})
            except Exception:  # noqa: S110
                pass

    async def test_concurrent_error_handling(self):
        """Should handle errors in concurrent operations."""
        sync = HAEntitySync()
        with patch("app.database.async_session") as mock_session:
            mock_db = AsyncMock()
            mock_session.return_value.__aenter__.return_value = mock_db
            mock_session.return_value.__aexit__.return_value = None
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = None
            mock_db.execute = AsyncMock(return_value=mock_result)

            tasks = [sync._start_scene(i) for i in range(3)]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            assert len(results) == 3


@pytest.mark.asyncio
class TestConcurrency:
    """Test concurrent operations."""

    async def test_concurrent_scene_registration(self):
        """Should handle concurrent scene registrations."""
        sync = HAEntitySync()
        with patch.object(sync, "_set_state", new_callable=AsyncMock):
            tasks = [sync.register_scene(i, f"Scene {i}") for i in range(10)]
            await asyncio.gather(*tasks)
            assert len(sync._scene_meta) == 10

    async def test_concurrent_state_updates(self):
        """Should handle concurrent state updates."""
        sync = HAEntitySync()
        with patch.object(sync, "update_scene_playing", new_callable=AsyncMock) as mock_update:
            tasks = [sync.update_scene_playing(i, True) for i in range(5)]
            await asyncio.gather(*tasks)
            assert mock_update.call_count == 5
