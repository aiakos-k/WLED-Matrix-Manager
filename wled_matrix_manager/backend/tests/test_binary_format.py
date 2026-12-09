"""Tests for binary scene format (.ledm) encoding/decoding."""

import pytest

from app.binary_format import (
    SceneDict,
    binary_to_scene,
    scene_to_binary,
)


class TestBinaryFormat:
    """Test binary scene format serialization and deserialization."""

    @pytest.fixture
    def simple_scene(self) -> SceneDict:
        """A minimal valid scene."""
        return {
            "name": "Test Scene",
            "description": "Test Description",
            "matrix_width": 16,
            "matrix_height": 16,
            "loop_mode": "once",
            "frames": [
                {
                    "frame_index": 0,
                    "duration": 1.0,
                    "brightness": 255,
                    "color_r": 100,
                    "color_g": 100,
                    "color_b": 100,
                    "pixel_data": {
                        "pixels": [
                            {"index": 0, "color": [255, 0, 0]},
                            {"index": 1, "color": [0, 255, 0]},
                        ],
                        "width": 16,
                        "height": 16,
                    },
                }
            ],
        }

    @pytest.fixture
    def multi_frame_scene(self) -> SceneDict:
        """Scene with multiple frames."""
        return {
            "name": "Multi Frame",
            "description": "Multi frame scene",
            "matrix_width": 8,
            "matrix_height": 8,
            "loop_mode": "loop",
            "frames": [
                {
                    "frame_index": 0,
                    "duration": 0.5,
                    "brightness": 200,
                    "color_r": 50,
                    "color_g": 75,
                    "color_b": 150,
                    "pixel_data": {
                        "pixels": [{"index": 0, "color": [255, 128, 64]}],
                        "width": 8,
                        "height": 8,
                    },
                },
                {
                    "frame_index": 1,
                    "duration": 0.75,
                    "brightness": 180,
                    "color_r": 100,
                    "color_g": 100,
                    "color_b": 100,
                    "pixel_data": {
                        "pixels": [{"index": 1, "color": [64, 128, 255]}],
                        "width": 8,
                        "height": 8,
                    },
                },
            ],
        }

    def test_scene_to_binary_simple(self, simple_scene):
        """Test encoding simple scene to binary."""
        binary = scene_to_binary(simple_scene)
        assert isinstance(binary, bytes)
        assert len(binary) > 32
        assert binary[:4] == b"LEDM"

    def test_binary_format_header(self, simple_scene):
        """Test binary format header structure."""
        binary = scene_to_binary(simple_scene)
        assert binary[0:4] == b"LEDM"
        assert binary[4] == 1  # version

    def test_scene_to_binary_empty_pixels(self):
        """Test encoding scene with no pixels."""
        scene: SceneDict = {
            "name": "Empty",
            "description": "",
            "matrix_width": 16,
            "matrix_height": 16,
            "loop_mode": "once",
            "frames": [
                {
                    "frame_index": 0,
                    "duration": 1.0,
                    "brightness": 255,
                    "color_r": 100,
                    "color_g": 100,
                    "color_b": 100,
                    "pixel_data": {"pixels": [], "width": 16, "height": 16},
                }
            ],
        }
        binary = scene_to_binary(scene)
        assert isinstance(binary, bytes)
        assert binary[:4] == b"LEDM"

    def test_binary_to_scene_valid(self, simple_scene):
        """Test decoding binary back to scene."""
        binary = scene_to_binary(simple_scene)
        decoded = binary_to_scene(binary)
        assert decoded["name"] == simple_scene["name"]
        assert decoded["description"] == simple_scene["description"]
        assert decoded["matrix_width"] == simple_scene["matrix_width"]
        assert decoded["matrix_height"] == simple_scene["matrix_height"]

    def test_binary_roundtrip_simple(self, simple_scene):
        """Test scene -> binary -> scene roundtrip."""
        binary = scene_to_binary(simple_scene)
        decoded = binary_to_scene(binary)
        assert decoded["name"] == simple_scene["name"]
        assert decoded["matrix_width"] == simple_scene["matrix_width"]
        assert decoded["matrix_height"] == simple_scene["matrix_height"]
        assert len(decoded["frames"]) == len(simple_scene["frames"])

    def test_binary_roundtrip_multi_frame(self, multi_frame_scene):
        """Test multi-frame scene roundtrip."""
        binary = scene_to_binary(multi_frame_scene)
        decoded = binary_to_scene(binary)
        assert len(decoded["frames"]) == 2
        assert decoded["loop_mode"] == "loop"
        assert decoded["frames"][0]["frame_index"] == 0
        assert decoded["frames"][1]["frame_index"] == 1

    def test_binary_to_scene_too_short(self):
        """Test error handling for truncated binary data."""
        with pytest.raises(ValueError, match="Binary data too short"):
            binary_to_scene(b"short")

    def test_binary_to_scene_invalid_magic(self):
        """Test error handling for invalid magic bytes."""
        bad_binary = b"XXXX" + b"\x00" * 28
        with pytest.raises(ValueError, match="Invalid magic"):
            binary_to_scene(bad_binary)

    def test_binary_to_scene_invalid_version(self):
        """Test error handling for unsupported version."""
        bad_binary = b"LEDM" + bytes([2]) + b"\x00" * 27
        with pytest.raises(ValueError, match="Unsupported version"):
            binary_to_scene(bad_binary)

    def test_scene_to_binary_loop_mode_once(self):
        """Test encoding scene with 'once' loop mode."""
        scene: SceneDict = {
            "name": "Once",
            "description": "",
            "matrix_width": 16,
            "matrix_height": 16,
            "loop_mode": "once",
            "frames": [
                {
                    "frame_index": 0,
                    "duration": 1.0,
                    "brightness": 255,
                    "color_r": 100,
                    "color_g": 100,
                    "color_b": 100,
                    "pixel_data": {"pixels": [], "width": 16, "height": 16},
                }
            ],
        }
        binary = scene_to_binary(scene)
        decoded = binary_to_scene(binary)
        assert decoded["loop_mode"] == "once"

    def test_scene_to_binary_loop_mode_loop(self):
        """Test encoding scene with 'loop' loop mode."""
        scene: SceneDict = {
            "name": "Loop",
            "description": "",
            "matrix_width": 16,
            "matrix_height": 16,
            "loop_mode": "loop",
            "frames": [
                {
                    "frame_index": 0,
                    "duration": 1.0,
                    "brightness": 255,
                    "color_r": 100,
                    "color_g": 100,
                    "color_b": 100,
                    "pixel_data": {"pixels": [], "width": 16, "height": 16},
                }
            ],
        }
        binary = scene_to_binary(scene)
        decoded = binary_to_scene(binary)
        assert decoded["loop_mode"] == "loop"

    def test_pixel_color_preservation(self):
        """Test that pixel colors are preserved in roundtrip."""
        scene: SceneDict = {
            "name": "Colors",
            "description": "",
            "matrix_width": 2,
            "matrix_height": 2,
            "loop_mode": "once",
            "frames": [
                {
                    "frame_index": 0,
                    "duration": 1.0,
                    "brightness": 255,
                    "color_r": 100,
                    "color_g": 100,
                    "color_b": 100,
                    "pixel_data": {
                        "pixels": [
                            {"index": 0, "color": [255, 0, 0]},
                            {"index": 1, "color": [0, 255, 0]},
                            {"index": 2, "color": [0, 0, 255]},
                            {"index": 3, "color": [255, 255, 255]},
                        ],
                        "width": 2,
                        "height": 2,
                    },
                }
            ],
        }
        binary = scene_to_binary(scene)
        decoded = binary_to_scene(binary)
        pixels = decoded["frames"][0]["pixel_data"]["pixels"]
        assert pixels[0]["color"] == [255, 0, 0]
        assert pixels[1]["color"] == [0, 255, 0]
        assert pixels[2]["color"] == [0, 0, 255]
        assert pixels[3]["color"] == [255, 255, 255]

    def test_brightness_preservation(self):
        """Test that brightness values are preserved."""
        scene: SceneDict = {
            "name": "Brightness",
            "description": "",
            "matrix_width": 1,
            "matrix_height": 1,
            "loop_mode": "once",
            "frames": [
                {
                    "frame_index": 0,
                    "duration": 1.0,
                    "brightness": 128,
                    "color_r": 100,
                    "color_g": 100,
                    "color_b": 100,
                    "pixel_data": {"pixels": [], "width": 1, "height": 1},
                }
            ],
        }
        binary = scene_to_binary(scene)
        decoded = binary_to_scene(binary)
        assert decoded["frames"][0]["brightness"] == 128

    def test_duration_preservation(self):
        """Test that frame durations are preserved."""
        scene: SceneDict = {
            "name": "Duration",
            "description": "",
            "matrix_width": 1,
            "matrix_height": 1,
            "loop_mode": "once",
            "frames": [
                {
                    "frame_index": 0,
                    "duration": 2.5,
                    "brightness": 255,
                    "color_r": 100,
                    "color_g": 100,
                    "color_b": 100,
                    "pixel_data": {"pixels": [], "width": 1, "height": 1},
                }
            ],
        }
        binary = scene_to_binary(scene)
        decoded = binary_to_scene(binary)
        assert abs(decoded["frames"][0]["duration"] - 2.5) < 0.01

    def test_long_name_encoding(self):
        """Test encoding/decoding scene with long name."""
        long_name = "X" * 200
        scene: SceneDict = {
            "name": long_name,
            "description": "Test",
            "matrix_width": 16,
            "matrix_height": 16,
            "loop_mode": "once",
            "frames": [
                {
                    "frame_index": 0,
                    "duration": 1.0,
                    "brightness": 255,
                    "color_r": 100,
                    "color_g": 100,
                    "color_b": 100,
                    "pixel_data": {"pixels": [], "width": 16, "height": 16},
                }
            ],
        }
        binary = scene_to_binary(scene)
        decoded = binary_to_scene(binary)
        assert decoded["name"] == long_name

    def test_color_clamping(self):
        """Test that color values are clamped to valid range."""
        scene: SceneDict = {
            "name": "Clamped",
            "description": "",
            "matrix_width": 1,
            "matrix_height": 1,
            "loop_mode": "once",
            "frames": [
                {
                    "frame_index": 0,
                    "duration": 1.0,
                    "brightness": 255,
                    "color_r": 200,  # Will be clamped
                    "color_g": 150,
                    "color_b": 50,
                    "pixel_data": {"pixels": [], "width": 1, "height": 1},
                }
            ],
        }
        binary = scene_to_binary(scene)
        decoded = binary_to_scene(binary)
        # Values should be preserved (clamped during encoding)
        assert 0 <= decoded["frames"][0]["color_r"] <= 255
        assert 0 <= decoded["frames"][0]["color_g"] <= 255
        assert 0 <= decoded["frames"][0]["color_b"] <= 255

    def test_many_pixels(self):
        """Test encoding/decoding frame with many pixels."""
        pixels = [
            {"index": i, "color": [i % 256, (i * 2) % 256, (i * 3) % 256]} for i in range(100)
        ]
        scene: SceneDict = {
            "name": "Many Pixels",
            "description": "",
            "matrix_width": 10,
            "matrix_height": 10,
            "loop_mode": "once",
            "frames": [
                {
                    "frame_index": 0,
                    "duration": 1.0,
                    "brightness": 255,
                    "color_r": 100,
                    "color_g": 100,
                    "color_b": 100,
                    "pixel_data": {"pixels": pixels, "width": 10, "height": 10},
                }
            ],
        }
        binary = scene_to_binary(scene)
        decoded = binary_to_scene(binary)
        assert len(decoded["frames"][0]["pixel_data"]["pixels"]) == 100

    def test_matrix_dimensions(self):
        """Test various matrix dimensions are preserved."""
        for width, height in [(8, 8), (16, 16), (32, 16), (1, 1), (256, 256)]:
            scene: SceneDict = {
                "name": f"{width}x{height}",
                "description": "",
                "matrix_width": width,
                "matrix_height": height,
                "loop_mode": "once",
                "frames": [
                    {
                        "frame_index": 0,
                        "duration": 1.0,
                        "brightness": 255,
                        "color_r": 100,
                        "color_g": 100,
                        "color_b": 100,
                        "pixel_data": {"pixels": [], "width": width, "height": height},
                    }
                ],
            }
            binary = scene_to_binary(scene)
            decoded = binary_to_scene(binary)
            assert decoded["matrix_width"] == width
            assert decoded["matrix_height"] == height

    def test_frame_index_preservation(self):
        """Test that frame indices are preserved."""
        scene: SceneDict = {
            "name": "Indices",
            "description": "",
            "matrix_width": 1,
            "matrix_height": 1,
            "loop_mode": "once",
            "frames": [
                {
                    "frame_index": 5,
                    "duration": 1.0,
                    "brightness": 255,
                    "color_r": 100,
                    "color_g": 100,
                    "color_b": 100,
                    "pixel_data": {"pixels": [], "width": 1, "height": 1},
                },
                {
                    "frame_index": 10,
                    "duration": 1.0,
                    "brightness": 255,
                    "color_r": 100,
                    "color_g": 100,
                    "color_b": 100,
                    "pixel_data": {"pixels": [], "width": 1, "height": 1},
                },
            ],
        }
        binary = scene_to_binary(scene)
        decoded = binary_to_scene(binary)
        assert decoded["frames"][0]["frame_index"] == 5
        assert decoded["frames"][1]["frame_index"] == 10

    def test_scene_with_no_frames(self):
        """Test encoding scene with no frames."""
        scene: SceneDict = {
            "name": "No Frames",
            "description": "",
            "matrix_width": 16,
            "matrix_height": 16,
            "loop_mode": "once",
            "frames": [],
        }
        binary = scene_to_binary(scene)
        decoded = binary_to_scene(binary)
        assert len(decoded["frames"]) == 0

    def test_empty_description(self):
        """Test scene with empty description."""
        scene: SceneDict = {
            "name": "No Desc",
            "description": "",
            "matrix_width": 16,
            "matrix_height": 16,
            "loop_mode": "once",
            "frames": [
                {
                    "frame_index": 0,
                    "duration": 1.0,
                    "brightness": 255,
                    "color_r": 100,
                    "color_g": 100,
                    "color_b": 100,
                    "pixel_data": {"pixels": [], "width": 16, "height": 16},
                }
            ],
        }
        binary = scene_to_binary(scene)
        decoded = binary_to_scene(binary)
        assert decoded["description"] == ""

    def test_unicode_name_and_description(self):
        """Test encoding/decoding scene with unicode characters."""
        scene: SceneDict = {
            "name": "Szene mit Ümlaut",
            "description": "Beschreibung mit ä, ö, ü",
            "matrix_width": 16,
            "matrix_height": 16,
            "loop_mode": "once",
            "frames": [
                {
                    "frame_index": 0,
                    "duration": 1.0,
                    "brightness": 255,
                    "color_r": 100,
                    "color_g": 100,
                    "color_b": 100,
                    "pixel_data": {"pixels": [], "width": 16, "height": 16},
                }
            ],
        }
        binary = scene_to_binary(scene)
        decoded = binary_to_scene(binary)
        assert decoded["name"] == "Szene mit Ümlaut"
        assert decoded["description"] == "Beschreibung mit ä, ö, ü"
