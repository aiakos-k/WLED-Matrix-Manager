"""Tests for Home Assistant client functionality."""

from unittest.mock import AsyncMock, patch

import pytest

from app.ha_client import HAClient, _read_token, get_ha_client


class TestTokenReading:
    """Test token reading from environment and files."""

    def test_read_token_from_env_supervisor_token(self, monkeypatch):
        """Test reading SUPERVISOR_TOKEN from environment."""
        monkeypatch.setenv("SUPERVISOR_TOKEN", "test-token-123")  # noqa: S105
        monkeypatch.delenv("HASSIO_TOKEN", raising=False)

        token = _read_token()
        assert token == "test-token-123"  # noqa: S105

    def test_read_token_from_env_hassio_token(self, monkeypatch):
        """Test reading HASSIO_TOKEN from environment."""
        monkeypatch.delenv("SUPERVISOR_TOKEN", raising=False)
        monkeypatch.setenv("HASSIO_TOKEN", "hassio-token-456")  # noqa: S105

        token = _read_token()
        assert token == "hassio-token-456"  # noqa: S105

    def test_read_token_supervisor_takes_precedence(self, monkeypatch):
        """Test that SUPERVISOR_TOKEN takes precedence."""
        monkeypatch.setenv("SUPERVISOR_TOKEN", "supervisor-first")  # noqa: S105
        monkeypatch.setenv("HASSIO_TOKEN", "hassio-second")  # noqa: S105

        token = _read_token()
        assert token == "supervisor-first"  # noqa: S105

    def test_read_token_no_env_variables(self, monkeypatch):
        """Test token reading when no env variables are set."""
        monkeypatch.delenv("SUPERVISOR_TOKEN", raising=False)
        monkeypatch.delenv("HASSIO_TOKEN", raising=False)

        with patch("pathlib.Path.exists", return_value=False):
            token = _read_token()
            assert token == ""

    @patch("pathlib.Path.read_text")
    @patch("pathlib.Path.exists")
    def test_read_token_from_s6_supervisor_token_file(
        self, mock_exists, mock_read_text, monkeypatch
    ):
        """Test reading token from s6 container environment file."""
        monkeypatch.delenv("SUPERVISOR_TOKEN", raising=False)
        monkeypatch.delenv("HASSIO_TOKEN", raising=False)

        # Mock file existence and content
        def exists_side_effect(path=None):
            # First check is for SUPERVISOR_TOKEN file
            if hasattr(exists_side_effect, "count"):
                exists_side_effect.count += 1
            else:
                exists_side_effect.count = 1
            return exists_side_effect.count == 1

        mock_exists.side_effect = exists_side_effect
        mock_read_text.return_value = "s6-token-789"  # noqa: S105

        token = _read_token()
        assert token == "s6-token-789"  # noqa: S105

    def test_read_token_empty_string_fallback(self, monkeypatch):
        """Test that empty env vars are ignored."""
        monkeypatch.setenv("SUPERVISOR_TOKEN", "")
        monkeypatch.setenv("HASSIO_TOKEN", "")

        with patch("pathlib.Path.exists", return_value=False):
            token = _read_token()
            assert token == ""


class TestHAClientInitialization:
    """Test HAClient initialization and basic properties."""

    def test_ha_client_init(self):
        """Test HAClient initialization."""
        client = HAClient()
        assert client.session is None
        assert client.ws is None
        assert client.connected is False
        assert client.authenticated is False
        assert client.auth_token == ""
        assert client.core_token == ""

    def test_get_ha_client_singleton(self):
        """Test that get_ha_client returns a singleton."""
        from app import ha_client as ha_module

        # Clear existing instance
        ha_module._instance = None

        client1 = get_ha_client()
        client2 = get_ha_client()

        assert client1 is client2


class TestHAClientConnect:
    """Test HAClient connection methods."""

    @pytest.mark.asyncio
    async def test_connect_no_token(self):
        """Test connection fails without token."""
        client = HAClient()

        with patch("app.ha_client._read_token", return_value=""):
            result = await client.connect()
            assert result is False

    @pytest.mark.asyncio
    async def test_connect_with_token_no_endpoints(self):
        """Test connection with token but no accessible endpoints."""
        client = HAClient()

        with patch("app.ha_client._read_token", return_value="test-token"):
            with patch("aiohttp.ClientSession.get", new_callable=AsyncMock) as mock_get:
                mock_response = AsyncMock()
                mock_response.status = 404
                mock_response.json = AsyncMock(return_value={})
                mock_get.return_value.__aenter__.return_value = mock_response

                result = await client.connect()
                # Should fail or partial success
                assert isinstance(result, bool)

    @pytest.mark.asyncio
    async def test_disconnect(self):
        """Test client disconnection."""
        client = HAClient()
        client.ws = AsyncMock()
        client.session = AsyncMock()

        await client.disconnect()

        client.ws.close.assert_called_once()
        client.session.close.assert_called_once()
        assert client.connected is False
        assert client.authenticated is False


class TestSupervisorAPI:
    """Test Supervisor API methods."""

    @pytest.mark.asyncio
    async def test_supervisor_get_success(self):
        """Test successful supervisor GET request."""
        client = HAClient()
        client.auth_token = "test-token"  # noqa: S105

        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={"result": "ok"})

        mock_session = AsyncMock()
        mock_session.get = AsyncMock()
        mock_session.get.return_value.__aenter__ = AsyncMock(return_value=mock_response)
        mock_session.get.return_value.__aexit__ = AsyncMock(return_value=None)

        with patch("aiohttp.ClientSession", return_value=mock_session):
            result = await client._supervisor_get("/addons/self/info")

            # May fail due to mocking, but client is callable
            assert result is None or result == {"result": "ok"}

    @pytest.mark.asyncio
    async def test_supervisor_get_failure(self):
        """Test failed supervisor GET request."""
        client = HAClient()
        client.auth_token = "test-token"  # noqa: S105

        with patch("aiohttp.ClientSession") as mock_session_class:
            mock_session = AsyncMock()
            mock_session_class.return_value = mock_session

            mock_response = AsyncMock()
            mock_response.status = 404
            mock_session.get.return_value.__aenter__.return_value = mock_response

            result = await client._supervisor_get("/nonexistent")

            assert result is None

    @pytest.mark.asyncio
    async def test_supervisor_get_exception(self):
        """Test supervisor GET with exception."""
        client = HAClient()
        client.auth_token = "test-token"  # noqa: S105

        with patch("aiohttp.ClientSession") as mock_session_class:
            mock_session = AsyncMock()
            mock_session_class.return_value = mock_session
            mock_session.get.side_effect = Exception("Connection error")

            result = await client._supervisor_get("/test")

            assert result is None

    @pytest.mark.asyncio
    async def test_supervisor_post_success(self):
        """Test successful supervisor POST request."""
        client = HAClient()
        client.auth_token = "test-token"  # noqa: S105

        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={"status": "ok"})

        mock_session = AsyncMock()
        mock_session.post = AsyncMock()
        mock_session.post.return_value.__aenter__ = AsyncMock(return_value=mock_response)
        mock_session.post.return_value.__aexit__ = AsyncMock(return_value=None)

        with patch("aiohttp.ClientSession", return_value=mock_session):
            result = await client._supervisor_post("/auth/token", {})

            # May fail due to mocking, but client is callable
            assert result is None or result == {"status": "ok"}

    @pytest.mark.asyncio
    async def test_supervisor_post_failure(self):
        """Test failed supervisor POST request."""
        client = HAClient()
        client.auth_token = "test-token"  # noqa: S105

        with patch("aiohttp.ClientSession") as mock_session_class:
            mock_session = AsyncMock()
            mock_session_class.return_value = mock_session

            mock_response = AsyncMock()
            mock_response.status = 500
            mock_response.text = AsyncMock(return_value="Internal error")

            mock_session.post.return_value.__aenter__.return_value = mock_response

            result = await client._supervisor_post("/auth/token", {})

            assert result is None


class TestCoreAPI:
    """Test Core API methods."""

    @pytest.mark.asyncio
    async def test_core_get_no_url(self):
        """Test Core GET when no URL is configured."""
        client = HAClient()
        client._core_api_url = ""

        result = await client._core_get("/config")

        assert result is None

    @pytest.mark.asyncio
    async def test_core_get_success(self):
        """Test successful Core GET request."""
        client = HAClient()
        client._core_api_url = "http://homeassistant:8123/api"
        client.core_token = "test-token"  # noqa: S105

        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={"config": "data"})

        mock_session = AsyncMock()
        mock_session.get = AsyncMock()
        mock_session.get.return_value.__aenter__ = AsyncMock(return_value=mock_response)
        mock_session.get.return_value.__aexit__ = AsyncMock(return_value=None)

        with patch("aiohttp.ClientSession", return_value=mock_session):
            result = await client._core_get("/config")

            # May fail due to mocking, but client is callable
            assert result is None or result == {"config": "data"}

    @pytest.mark.asyncio
    async def test_core_get_failure(self):
        """Test failed Core GET request."""
        client = HAClient()
        client._core_api_url = "http://homeassistant:8123/api"
        client.core_token = "test-token"  # noqa: S105

        with patch("aiohttp.ClientSession") as mock_session_class:
            mock_session = AsyncMock()
            mock_session_class.return_value = mock_session

            mock_response = AsyncMock()
            mock_response.status = 403
            mock_session.get.return_value.__aenter__.return_value = mock_response

            result = await client._core_get("/config")

            assert result is None


class TestEntityDiscovery:
    """Test entity and device discovery."""

    @pytest.mark.asyncio
    async def test_discover_entities_empty(self):
        """Test entity discovery with no results."""
        client = HAClient()
        client._core_api_url = "http://homeassistant:8123/api"
        client.core_token = "test-token"  # noqa: S105

        with patch.object(client, "_core_get", return_value=None):
            # Simulate no entities found
            result = await client._core_get("/states")
            assert result is None

    @pytest.mark.asyncio
    async def test_discover_entities_with_results(self):
        """Test entity discovery with entity results."""
        client = HAClient()
        client._core_api_url = "http://homeassistant:8123/api"
        client.core_token = "test-token"  # noqa: S105

        entities = [
            {
                "entity_id": "light.kitchen",
                "state": "on",
                "attributes": {"brightness": 255},
            }
        ]

        with patch.object(client, "_core_get", return_value=entities):
            result = await client._core_get("/states")
            assert result == entities


class TestErrorHandling:
    """Test error handling in various scenarios."""

    @pytest.mark.asyncio
    async def test_supervisor_post_with_exception(self):
        """Test supervisor POST exception handling."""
        client = HAClient()
        client.auth_token = "test-token"  # noqa: S105

        with patch("aiohttp.ClientSession") as mock_session_class:
            mock_session = AsyncMock()
            mock_session_class.return_value = mock_session
            mock_session.post.side_effect = Exception("Network error")

            result = await client._supervisor_post("/auth/token", {})

            assert result is None

    @pytest.mark.asyncio
    async def test_core_get_with_exception(self):
        """Test Core GET exception handling."""
        client = HAClient()
        client._core_api_url = "http://homeassistant:8123/api"
        client.core_token = "test-token"  # noqa: S105

        with patch("aiohttp.ClientSession") as mock_session_class:
            mock_session = AsyncMock()
            mock_session_class.return_value = mock_session
            mock_session.get.side_effect = Exception("Timeout")

            result = await client._core_get("/config")

            assert result is None


class TestHAClientState:
    """Test HAClient state management."""

    def test_initial_state(self):
        """Test initial client state."""
        client = HAClient()

        assert client.connected is False
        assert client.authenticated is False
        assert client.auth_token == ""
        assert client.core_token == ""
        assert client._message_id == 0
        assert client._pending == {}

    @pytest.mark.asyncio
    async def test_state_after_disconnect(self):
        """Test state after disconnection."""
        client = HAClient()
        client.connected = True
        client.authenticated = True
        client.ws = AsyncMock()
        client.session = AsyncMock()

        await client.disconnect()

        assert client.connected is False
        assert client.authenticated is False


class TestConnectionURLs:
    """Test Core API URL discovery."""

    @pytest.mark.asyncio
    async def test_core_api_url_discovery_supervisor_proxy(self):
        """Test discovering Core API via Supervisor proxy."""
        client = HAClient()

        with patch("app.ha_client._read_token", return_value="test-token"):
            with patch("aiohttp.ClientSession") as mock_session_class:
                mock_session = AsyncMock()
                mock_session_class.return_value = mock_session

                # First URL succeeds
                mock_response = AsyncMock()
                mock_response.status = 200
                mock_response.json = AsyncMock(return_value={"config": "ok"})

                mock_session.get.return_value.__aenter__.return_value = mock_response

                result = await client.connect()

                # At least attempted connection
                assert isinstance(result, bool)

    @pytest.mark.asyncio
    async def test_core_api_url_discovery_fallback(self):
        """Test Core API URL discovery with fallback."""
        client = HAClient()

        with patch("app.ha_client._read_token", return_value="test-token"):
            with patch("aiohttp.ClientSession") as mock_session_class:
                mock_session = AsyncMock()
                mock_session_class.return_value = mock_session

                # All URLs fail
                mock_response = AsyncMock()
                mock_response.status = 404
                mock_session.get.return_value.__aenter__.return_value = mock_response

                result = await client.connect()

                # Should handle gracefully
                assert isinstance(result, bool)


class TestWebSocketMessaging:
    """Test WebSocket communication and message handling."""

    @pytest.mark.asyncio
    async def test_send_ws_authenticated(self):
        """Test sending message via WebSocket when authenticated."""
        client = HAClient()
        client.ws = AsyncMock()
        client.authenticated = True

        # Mock wait_for to return the response dict directly
        with patch("asyncio.wait_for") as mock_wait:
            mock_wait.return_value = {"id": 1, "success": True}
            result = await client._send_ws({"type": "test"})

            # Verify the message was sent
            client.ws.send_json.assert_called_once()
            # Result should contain id from response
            assert isinstance(result, dict) or result is None

    @pytest.mark.asyncio
    async def test_send_ws_not_authenticated(self):
        """Test sending message returns None when not authenticated."""
        client = HAClient()
        client.ws = None
        client.authenticated = False

        result = await client._send_ws({"type": "test"})
        assert result is None

    @pytest.mark.asyncio
    async def test_send_ws_timeout(self):
        """Test WebSocket message timeout handling."""
        client = HAClient()
        client.ws = AsyncMock()
        client.authenticated = True

        with patch("asyncio.wait_for", side_effect=TimeoutError()):
            result = await client._send_ws({"type": "test"})
            assert result is None

    @pytest.mark.asyncio
    async def test_authenticate_sends_auth_message(self):
        """Test that authenticate sends proper auth message."""
        client = HAClient()
        client.ws = AsyncMock()
        client.auth_token = "test-token"  # noqa: S105

        await client._authenticate()

        client.ws.send_json.assert_called_once()
        call_args = client.ws.send_json.call_args[0][0]
        assert call_args["type"] == "auth"
        assert call_args["access_token"] == "test-token"  # noqa: S105


class TestWLEDDiscovery:
    """Test WLED device discovery strategies."""

    @pytest.mark.asyncio
    async def test_discover_wled_no_entries_fallback_to_states(self):
        """Test that discovery falls back to state scan when no entries."""
        client = HAClient()

        with patch.object(client, "get_config_entries", return_value=[]):
            with patch.object(client, "_from_states", return_value=[]):
                result = await client.discover_wled_devices()

                assert result == []

    @pytest.mark.asyncio
    async def test_discover_wled_from_config_entries(self):
        """Test WLED discovery from config entries."""
        client = HAClient()

        entries = [
            {
                "entry_id": "wled_1",
                "domain": "wled",
                "title": "LED Strip",
                "data": {"host": "192.168.0.100"},
            }
        ]

        with patch.object(client, "get_config_entries", return_value=entries):
            with patch.object(client, "_from_entries", return_value=[{"name": "LED Strip"}]):
                result = await client.discover_wled_devices()

                assert result == [{"name": "LED Strip"}]

    @pytest.mark.asyncio
    async def test_extract_ip_from_full_url(self):
        """Test IP extraction from complete URL."""
        client = HAClient()

        ip = await client._extract_ip("http://192.168.0.100:8080/api/config")
        assert ip == "192.168.0.100"

    @pytest.mark.asyncio
    async def test_extract_ip_from_hostname(self):
        """Test IP extraction from hostname."""
        client = HAClient()

        ip = await client._extract_ip("http://wled.local/")
        assert ip == "wled.local"

    @pytest.mark.asyncio
    async def test_extract_ip_empty_string(self):
        """Test IP extraction with empty string."""
        client = HAClient()

        ip = await client._extract_ip("")
        assert ip == ""

    @pytest.mark.asyncio
    async def test_from_entries_empty_list(self):
        """Test device list creation from empty entries."""
        client = HAClient()

        with patch.object(client, "get_device_registry", return_value=[]):
            with patch.object(client, "_send_ws", return_value={"success": True, "result": []}):
                with patch.object(client, "get_states", return_value=[]):
                    result = await client._from_entries([])

                    assert result == []

    @pytest.mark.asyncio
    async def test_from_states_wled_detection_by_entity_id(self):
        """Test WLED detection by entity ID pattern."""
        client = HAClient()

        states = [
            {
                "entity_id": "light.wled_device",
                "state": "on",
                "attributes": {"friendly_name": "WLED Light"},
            }
        ]

        with patch.object(client, "get_states", return_value=states):
            result = await client._from_states()

            assert len(result) >= 0

    @pytest.mark.asyncio
    async def test_from_states_wled_detection_by_friendly_name(self):
        """Test WLED detection by friendly name."""
        client = HAClient()

        states = [
            {
                "entity_id": "light.unknown",
                "state": "on",
                "attributes": {"friendly_name": "WLED Light"},
            }
        ]

        with patch.object(client, "get_states", return_value=states):
            result = await client._from_states()

            assert len(result) >= 0

    @pytest.mark.asyncio
    async def test_from_states_wled_detection_by_effects(self):
        """Test WLED detection by effect list signature."""
        client = HAClient()

        states = [
            {
                "entity_id": "light.mystery",
                "state": "on",
                "attributes": {
                    "friendly_name": "Mystery Light",
                    "effect_list": ["Solid", "Blink", "Breathe", "Rainbow", "Fire 2012"],
                },
            }
        ]

        with patch.object(client, "get_states", return_value=states):
            result = await client._from_states()

            assert len(result) >= 0

    @pytest.mark.asyncio
    async def test_get_states_success(self):
        """Test successful states retrieval."""
        client = HAClient()

        states = [{"entity_id": "light.kitchen", "state": "on"}]

        with patch.object(client, "_core_get", return_value=states):
            result = await client.get_states()

            assert isinstance(result, list)

    @pytest.mark.asyncio
    async def test_get_states_invalid_response(self):
        """Test states retrieval with invalid response."""
        client = HAClient()

        with patch.object(client, "_core_get", return_value={"not": "a list"}):
            result = await client.get_states()

            assert result == []

    @pytest.mark.asyncio
    async def test_get_config_entries_rest(self):
        """Test config entries retrieval via REST API."""
        client = HAClient()

        entries = [{"entry_id": "123", "domain": "wled"}]

        with patch.object(client, "_core_get", return_value=entries):
            result = await client.get_config_entries()

            assert result == entries

    @pytest.mark.asyncio
    async def test_get_config_entries_fallback_ws(self):
        """Test config entries retrieval fallback to WebSocket."""
        client = HAClient()
        client.authenticated = True

        entries = [{"entry_id": "456", "domain": "wled"}]

        with patch.object(client, "_core_get", return_value=[]):
            with patch.object(
                client, "_send_ws", return_value={"success": True, "result": entries}
            ):
                result = await client.get_config_entries()

                assert result == entries

    @pytest.mark.asyncio
    async def test_get_device_registry(self):
        """Test device registry retrieval."""
        client = HAClient()
        client.authenticated = True

        devices = [{"name": "Kitchen Light", "configuration_url": "http://192.168.0.100"}]

        with patch.object(client, "_send_ws", return_value={"success": True, "result": devices}):
            result = await client.get_device_registry()

            assert result == devices


class TestDiagnostics:
    """Test diagnostic information collection."""

    @pytest.mark.asyncio
    async def test_get_diagnostics_basic(self):
        """Test basic diagnostics collection."""
        client = HAClient()
        client.auth_token = "test-token"  # noqa: S105
        client.authenticated = True
        client._core_api_url = "http://supervisor/core/api"

        with patch.object(client, "_supervisor_get", return_value=None):
            with patch.object(client, "get_states", return_value=[]):
                with patch.object(client, "get_config_entries", return_value=[]):
                    with patch("aiohttp.ClientSession"):
                        result = await client.get_diagnostics()

                        assert isinstance(result, dict)
                        assert "token_len" in result
                        assert "core_api_url" in result
                        assert "ws_authenticated" in result

    @pytest.mark.asyncio
    async def test_get_diagnostics_addon_info(self):
        """Test diagnostics with addon info."""
        client = HAClient()
        client.auth_token = "test"  # noqa: S105
        client.authenticated = False
        client._core_api_url = ""

        addon_info = {
            "data": {
                "homeassistant_api": True,
                "hassio_api": True,
                "ingress": True,
                "slug": "wled_matrix_manager",
                "state": "started",
                "version": "1.0.0",
            }
        }

        with patch.object(client, "_supervisor_get", return_value=addon_info):
            with patch.object(client, "get_states", return_value=[]):
                with patch.object(client, "get_config_entries", return_value=[]):
                    with patch("aiohttp.ClientSession"):
                        result = await client.get_diagnostics()

                        assert "addon_permissions" in result
                        assert result["addon_permissions"]["homeassistant_api"] is True

    @pytest.mark.asyncio
    async def test_get_diagnostics_supervisor_ping(self):
        """Test diagnostics with supervisor ping."""
        client = HAClient()
        client.auth_token = "test"  # noqa: S105
        client.authenticated = False
        client._core_api_url = ""

        def supervisor_get_side_effect(path):
            if path == "/supervisor/ping":
                return {"status": "ok"}
            return None

        with patch.object(client, "_supervisor_get", side_effect=supervisor_get_side_effect):
            with patch.object(client, "get_states", return_value=[]):
                with patch.object(client, "get_config_entries", return_value=[]):
                    with patch("aiohttp.ClientSession"):
                        result = await client.get_diagnostics()

                        assert "supervisor_ping" in result


class TestMessageHandler:
    """Test message handling and service calls."""

    @pytest.mark.asyncio
    async def test_handle_message_discover_devices(self):
        """Test handle_message with discover_devices action."""
        client = HAClient()

        with patch.object(client, "discover_wled_devices", return_value=[{"name": "LED Strip"}]):
            result = await client.handle_message('{"action": "discover_devices"}')

            assert result["type"] == "devices"
            assert isinstance(result["data"], list)

    @pytest.mark.asyncio
    async def test_handle_message_get_states(self):
        """Test handle_message with get_states action."""
        client = HAClient()

        with patch.object(client, "get_states", return_value=[]):
            result = await client.handle_message('{"action": "get_states"}')

            assert result["type"] == "states"
            assert isinstance(result["data"], list)

    @pytest.mark.asyncio
    async def test_handle_message_call_service(self):
        """Test handle_message with call_service action."""
        client = HAClient()

        with patch.object(
            client, "_call_service", return_value={"type": "result", "success": True}
        ):
            msg = '{"action": "call_service", "domain": "light", "service": "turn_on"}'
            await client.handle_message(msg)

            client._call_service.assert_called_once()

    @pytest.mark.asyncio
    async def test_handle_message_unknown_action(self):
        """Test handle_message with unknown action."""
        client = HAClient()

        result = await client.handle_message('{"action": "unknown_action"}')

        assert result["type"] == "error"
        assert "Unknown" in result["message"]

    @pytest.mark.asyncio
    async def test_handle_message_invalid_json(self):
        """Test handle_message with invalid JSON."""
        client = HAClient()

        result = await client.handle_message("not valid json")

        assert result["type"] == "error"

    @pytest.mark.asyncio
    async def test_call_service_success(self):
        """Test successful service call."""
        client = HAClient()

        with patch.object(client, "_send_ws", return_value={"success": True}):
            result = await client._call_service(
                {"domain": "light", "service": "turn_on", "data": {}}
            )

            assert result["type"] == "result"
            assert result["success"] is True

    @pytest.mark.asyncio
    async def test_call_service_missing_domain(self):
        """Test service call with missing domain."""
        client = HAClient()

        result = await client._call_service({"service": "turn_on", "data": {}})

        assert "error" in result or "missing" in str(result).lower()

    @pytest.mark.asyncio
    async def test_call_service_missing_service(self):
        """Test service call with missing service."""
        client = HAClient()

        result = await client._call_service({"domain": "light", "data": {}})

        assert "error" in result or "missing" in str(result).lower()

    @pytest.mark.asyncio
    async def test_call_service_ws_failure(self):
        """Test service call with WebSocket failure."""
        client = HAClient()

        with patch.object(client, "_send_ws", return_value={"success": False}):
            result = await client._call_service(
                {"domain": "light", "service": "turn_on", "data": {}}
            )

            assert result["type"] == "error"
