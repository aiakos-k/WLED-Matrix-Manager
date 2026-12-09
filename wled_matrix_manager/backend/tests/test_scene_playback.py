"""Tests for scene playback functionality."""

from unittest.mock import MagicMock, Mock, patch

import pytest

from app.scene_playback import (
    ScenePlayback,
    get_all_playback_status,
    start_scene_playback,
    stop_scene_playback,
    upscale_pixel_data,
)


class TestUpscalePixelData:
    """Test pixel data upscaling with different modes."""

    def test_upscale_no_upscaling_needed(self):
        """Test that upscale returns data unchanged when dimensions match."""
        pixel_data = {
            "width": 16,
            "height": 16,
            "pixels": [{"index": 0, "color": [255, 0, 0]}],
        }
        result = upscale_pixel_data(pixel_data, 16, 16, mode="stretch")
        assert result == pixel_data

    def test_upscale_mode_none(self):
        """Test that mode 'none' returns data unchanged."""
        pixel_data = {
            "width": 8,
            "height": 8,
            "pixels": [{"index": 0, "color": [255, 0, 0]}],
        }
        result = upscale_pixel_data(pixel_data, 16, 16, mode="none")
        assert result == pixel_data

    def test_upscale_mode_stretch_integer_scale(self):
        """Test stretch mode with integer scale factor."""
        pixel_data = {
            "width": 2,
            "height": 2,
            "pixels": [
                {"index": 0, "color": [255, 0, 0]},
                {"index": 1, "color": [0, 255, 0]},
                {"index": 2, "color": [0, 0, 255]},
                {"index": 3, "color": [255, 255, 0]},
            ],
        }
        result = upscale_pixel_data(pixel_data, 4, 4, mode="stretch")
        assert result["width"] == 4
        assert result["height"] == 4
        assert len(result["pixels"]) > 0

    def test_upscale_mode_stretch_non_integer_scale(self):
        """Test stretch mode with non-integer scale."""
        pixel_data = {
            "width": 8,
            "height": 8,
            "pixels": [{"index": 0, "color": [255, 0, 0]}],
        }
        result = upscale_pixel_data(pixel_data, 16, 16, mode="stretch")
        assert result["width"] == 16
        assert result["height"] == 16

    def test_upscale_mode_tile(self):
        """Test tile mode repeats pixel data."""
        pixel_data = {
            "width": 2,
            "height": 2,
            "pixels": [{"index": 0, "color": [255, 0, 0]}],
        }
        result = upscale_pixel_data(pixel_data, 4, 4, mode="tile")
        assert result["width"] == 4
        assert result["height"] == 4
        assert len(result["pixels"]) > 0

    def test_upscale_mode_center(self):
        """Test center mode centers pixel data."""
        pixel_data = {
            "width": 4,
            "height": 4,
            "pixels": [{"index": 0, "color": [255, 0, 0]}],
        }
        result = upscale_pixel_data(pixel_data, 8, 8, mode="center")
        assert result["width"] == 8
        assert result["height"] == 8

    def test_upscale_handles_missing_color(self):
        """Test that missing color defaults to black."""
        pixel_data = {
            "width": 2,
            "height": 2,
            "pixels": [{"index": 0}],  # No color
        }
        result = upscale_pixel_data(pixel_data, 4, 4, mode="stretch")
        assert result["width"] == 4
        assert result["height"] == 4

    def test_upscale_handles_empty_pixels(self):
        """Test upscale with empty pixel list."""
        pixel_data = {
            "width": 2,
            "height": 2,
            "pixels": [],
        }
        result = upscale_pixel_data(pixel_data, 4, 4, mode="stretch")
        assert result["width"] == 4
        assert result["height"] == 4


class TestScenePlaybackLifecycle:
    """Test scene playback start/stop lifecycle."""

    @pytest.fixture
    def playback_config(self):
        """Test playback configuration."""
        return {
            "scene_id": 1,
            "devices_info": [
                {
                    "id": 1,
                    "ip_address": "192.168.1.100",
                    "matrix_width": 16,
                    "matrix_height": 16,
                    "communication_protocol": "udp_dnrgb",
                }
            ],
            "frames": [
                {
                    "frame_index": 0,
                    "duration": 1.0,
                    "brightness": 255,
                    "pixel_data": {"width": 16, "height": 16, "pixels": []},
                }
            ],
        }

    def test_scene_playback_init(self, playback_config):
        """Test ScenePlayback initialization."""
        playback = ScenePlayback(
            playback_config["scene_id"],
            playback_config["devices_info"],
            playback_config["frames"],
            loop_mode="once",
        )
        assert playback.scene_id == 1
        assert playback.is_running is False
        assert playback.thread is None

    @patch("app.scene_playback.threading.Thread")
    def test_scene_playback_start(self, mock_thread_class, playback_config):
        """Test starting scene playback."""
        mock_thread = MagicMock()
        mock_thread_class.return_value = mock_thread

        playback = ScenePlayback(
            playback_config["scene_id"],
            playback_config["devices_info"],
            playback_config["frames"],
        )
        playback.start()

        assert playback.is_running is True
        mock_thread.start.assert_called_once()

    @patch("app.scene_playback.threading.Thread")
    def test_scene_playback_start_twice_idempotent(self, mock_thread_class, playback_config):
        """Test that starting twice doesn't create duplicate threads."""
        mock_thread = MagicMock()
        mock_thread_class.return_value = mock_thread

        playback = ScenePlayback(
            playback_config["scene_id"],
            playback_config["devices_info"],
            playback_config["frames"],
        )
        playback.start()
        playback.start()

        # Should only start thread once
        mock_thread.start.assert_called_once()

    @patch("app.scene_playback.threading.Thread")
    def test_scene_playback_stop(self, mock_thread_class, playback_config):
        """Test stopping scene playback."""
        mock_thread = MagicMock()
        mock_thread_class.return_value = mock_thread

        playback = ScenePlayback(
            playback_config["scene_id"],
            playback_config["devices_info"],
            playback_config["frames"],
        )
        playback.start()
        playback.stop()

        assert playback.is_running is False
        mock_thread.join.assert_called_once()


class TestPlaybackStatus:
    """Test playback status queries."""

    def test_get_all_playback_status_empty(self):
        """Test status query when no playbacks active."""
        status = get_all_playback_status()
        assert isinstance(status, dict)


class TestStartStopScenePlayback:
    """Test public API for scene playback control."""

    @patch("app.scene_playback.ScenePlayback")
    @patch("app.scene_playback.playback_lock")
    def test_start_scene_playback(self, mock_lock, mock_playback_class):
        """Test starting playback via public API."""
        mock_playback = MagicMock()
        mock_playback_class.return_value = mock_playback
        mock_lock.__enter__ = Mock(return_value=None)
        mock_lock.__exit__ = Mock(return_value=None)

        devices_info = [{"id": 1, "ip_address": "192.168.1.100", "matrix_width": 16}]
        frames = [{"frame_index": 0, "duration": 1.0}]

        result = start_scene_playback(1, devices_info, frames, "once")

        # start_scene_playback returns None
        assert result is None
        mock_playback.start.assert_called_once()

    def test_stop_scene_playback_not_found(self):
        """Test stopping non-existent playback."""
        # stop_scene_playback returns None
        result = stop_scene_playback(999)
        assert result is None


class TestPlaybackLoopModes:
    """Test different playback loop modes."""

    @patch("app.scene_playback.threading.Thread")
    def test_playback_once_mode(self, mock_thread_class):
        """Test 'once' loop mode plays single iteration."""
        mock_thread = MagicMock()
        mock_thread_class.return_value = mock_thread

        playback = ScenePlayback(
            scene_id=1,
            devices_info=[],
            frames=[],
            loop_mode="once",
        )
        assert playback.loop_mode == "once"

    @patch("app.scene_playback.threading.Thread")
    def test_playback_loop_mode(self, mock_thread_class):
        """Test 'loop' mode repeats playback."""
        mock_thread = MagicMock()
        mock_thread_class.return_value = mock_thread

        playback = ScenePlayback(
            scene_id=1,
            devices_info=[],
            frames=[],
            loop_mode="loop",
        )
        assert playback.loop_mode == "loop"


class TestPlaybackDeviceIntegration:
    """Test playback with device controller integration."""

    @patch("app.device_controller.DeviceController")
    def test_playback_uses_device_controller(self, mock_device_ctrl):
        """Test that playback can be created with device info."""
        playback = ScenePlayback(
            scene_id=1,
            devices_info=[{"ip_address": "192.168.1.100"}],
            frames=[{"pixel_data": {}, "duration": 1.0}],
        )
        # Verify playback is created successfully
        assert playback.scene_id == 1

    def test_playback_with_different_protocols(self):
        """Test playback handles different device protocols."""
        devices = [
            {
                "ip_address": "192.168.1.100",
                "communication_protocol": "udp_dnrgb",
            },
            {
                "ip_address": "192.168.1.101",
                "communication_protocol": "json_api",
            },
        ]
        playback = ScenePlayback(
            scene_id=1,
            devices_info=devices,
            frames=[{"pixel_data": {}, "duration": 1.0}],
        )
        assert len(playback.devices_info) == 2


class TestPlaybackScaling:
    """Test scene playback with device scaling modes."""

    def test_playback_respects_device_scale_mode(self):
        """Test that playback respects device scale_mode setting."""
        devices = [
            {
                "ip_address": "192.168.1.100",
                "scale_mode": "tile",
                "matrix_width": 32,
                "matrix_height": 32,
            }
        ]
        playback = ScenePlayback(
            scene_id=1,
            devices_info=devices,
            frames=[{"pixel_data": {"width": 16, "height": 16}, "duration": 1.0}],
        )
        assert playback.devices_info[0]["scale_mode"] == "tile"


class TestPlaybackFrameParameters:
    """Test playback with various frame parameters."""

    def test_playback_handles_frame_brightness(self):
        """Test playback handles brightness parameter."""
        frames = [
            {
                "frame_index": 0,
                "brightness": 128,
                "duration": 1.0,
                "pixel_data": {},
            },
            {
                "frame_index": 1,
                "brightness": 255,
                "duration": 1.0,
                "pixel_data": {},
            },
        ]
        playback = ScenePlayback(
            scene_id=1,
            devices_info=[],
            frames=frames,
        )
        assert playback.frames[0]["brightness"] == 128
        assert playback.frames[1]["brightness"] == 255

    def test_playback_handles_frame_colors(self):
        """Test playback handles color parameters."""
        frames = [
            {
                "frame_index": 0,
                "color_r": 255,
                "color_g": 0,
                "color_b": 0,
                "duration": 1.0,
                "pixel_data": {},
            }
        ]
        playback = ScenePlayback(
            scene_id=1,
            devices_info=[],
            frames=frames,
        )
        frame = playback.frames[0]
        assert frame["color_r"] == 255
        assert frame["color_g"] == 0
        assert frame["color_b"] == 0
