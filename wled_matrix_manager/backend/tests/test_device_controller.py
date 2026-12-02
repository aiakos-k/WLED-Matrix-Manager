"""Tests for device controller."""

import sys  # noqa: E402 – needed before path manipulation
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

# Add backend directory to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

# noqa: E402 – imports after sys.path manipulation
from app.device_controller import DeviceController  # noqa: E402


class TestDeviceControllerBasics:
    """Test basic device controller functionality."""

    @patch("app.device_controller.aiohttp.ClientSession")
    async def test_check_health_success(self, mock_session_class):
        """Test successful health check."""
        # Mock the response
        mock_response = AsyncMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.__aenter__ = AsyncMock(return_value=mock_response)
        mock_response.__aexit__ = AsyncMock(return_value=None)

        # Mock the session
        mock_session = AsyncMock()
        mock_session.get = MagicMock()
        mock_session.get.return_value = mock_response
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)
        mock_session_class.return_value = mock_session

        result = await DeviceController.check_health("192.168.1.100")
        assert result is True

    @patch("app.device_controller.aiohttp.ClientSession")
    async def test_check_health_failure(self, mock_session_class):
        """Test health check when device is unreachable."""
        # Mock a failed response
        mock_response = AsyncMock()
        mock_response.raise_for_status = MagicMock(side_effect=Exception("Connection failed"))
        mock_response.__aenter__ = AsyncMock(return_value=mock_response)
        mock_response.__aexit__ = AsyncMock(return_value=None)

        mock_session = AsyncMock()
        mock_session.get = MagicMock()
        mock_session.get.return_value = mock_response
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)
        mock_session_class.return_value = mock_session

        result = await DeviceController.check_health("192.168.1.100")
        assert result is False

    @patch("app.device_controller.aiohttp.ClientSession")
    async def test_send_json_command_success(self, mock_session_class):
        """Test sending JSON command to device."""
        mock_response = AsyncMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.__aenter__ = AsyncMock(return_value=mock_response)
        mock_response.__aexit__ = AsyncMock(return_value=None)

        mock_session = AsyncMock()
        mock_session.post = MagicMock()
        mock_session.post.return_value = mock_response
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)
        mock_session_class.return_value = mock_session

        command = {"on": True, "bri": 255}
        result = await DeviceController.send_json_command("192.168.1.100", command)
        assert result is True

    @patch("app.device_controller.aiohttp.ClientSession")
    async def test_turn_off_device(self, mock_session_class):
        """Test turning off a device."""
        mock_response = AsyncMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.__aenter__ = AsyncMock(return_value=mock_response)
        mock_response.__aexit__ = AsyncMock(return_value=None)

        mock_session = AsyncMock()
        mock_session.post = MagicMock()
        mock_session.post.return_value = mock_response
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)
        mock_session_class.return_value = mock_session

        result = await DeviceController.turn_off("192.168.1.100")
        assert result is True

    @patch("app.device_controller.socket.socket")
    def test_send_udp_cancel_success(self, mock_socket_class):
        """Test sending UDP cancel packet."""
        mock_socket = MagicMock()
        mock_socket_class.return_value = mock_socket

        result = DeviceController.send_udp_cancel("192.168.1.100")
        assert result is True
        # Verify socket methods were called
        mock_socket.settimeout.assert_called()
        mock_socket.sendto.assert_called()
        mock_socket.close.assert_called()

    @patch("app.device_controller.socket.socket")
    def test_send_udp_cancel_failure(self, mock_socket_class):
        """Test UDP cancel when socket fails."""
        mock_socket = MagicMock()
        mock_socket.sendto = MagicMock(side_effect=Exception("Socket error"))
        mock_socket_class.return_value = mock_socket

        result = DeviceController.send_udp_cancel("192.168.1.100")
        assert result is False


class TestDeviceControllerCommandGeneration:
    """Test WLED command generation."""

    def test_generate_wled_command_basic(self):
        """Test basic WLED command generation."""
        pixel_data = {"0": [255, 0, 0], "1": [0, 255, 0]}
        command = DeviceController.generate_wled_command(pixel_data, brightness=200, on=True)
        assert command is not None
        assert isinstance(command, dict)

    def test_generate_wled_command_off(self):
        """Test generating off command."""
        pixel_data = {}
        command = DeviceController.generate_wled_command(pixel_data, brightness=0, on=False)
        assert command is not None
        assert command.get("on") is False

    def test_generate_wled_command_various_brightness(self):
        """Test command generation with different brightness levels."""
        pixel_data = {"0": [100, 100, 100]}
        for brightness in [0, 64, 128, 255]:
            command = DeviceController.generate_wled_command(pixel_data, brightness=brightness)
            assert command is not None
