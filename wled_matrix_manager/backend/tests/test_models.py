"""Tests for Pydantic models."""

import pytest
from pydantic import ValidationError

from app.models import DeviceCreate, SceneCreate


class TestDeviceCreate:
    """Test Device creation model."""

    def test_device_create_valid(self):
        """Test creating a valid device."""
        device = DeviceCreate(name="Test LED Matrix", ip_address="192.168.1.100")
        assert device.name == "Test LED Matrix"
        assert device.ip_address == "192.168.1.100"

    def test_device_create_missing_name(self):
        """Test that name is required."""
        with pytest.raises(ValidationError):
            DeviceCreate(ip_address="192.168.1.100")

    def test_device_create_missing_ip(self):
        """Test that IP address is required."""
        with pytest.raises(ValidationError):
            DeviceCreate(name="Test Device")


class TestSceneCreate:
    """Test Scene creation model."""

    def test_scene_create_valid(self):
        """Test creating a valid scene."""
        scene = SceneCreate(name="Sunrise", matrix_width=16, matrix_height=16)
        assert scene.name == "Sunrise"
        assert scene.matrix_width == 16

    def test_scene_create_missing_name(self):
        """Test that scene name is required."""
        with pytest.raises(ValidationError):
            SceneCreate(matrix_width=16, matrix_height=16)
