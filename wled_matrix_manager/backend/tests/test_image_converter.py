"""
Comprehensive tests for image to LED pixel converter.

Tests image loading, resizing, color quantization, and pixel generation
for LED matrix displays.
"""

import io
from unittest.mock import patch

import numpy as np
from PIL import Image

from app.image_converter import ImageToPixelConverter

# Test image path (mocked, so S108 is acceptable)
TEST_IMAGE_PATH = "/tmp/test.png"  # noqa: S108


class TestImageToPixelConverterBasics:
    """Test basic image conversion functionality."""

    def test_convert_simple_rgb_image(self):
        """Should convert a simple RGB image to pixel data."""
        # Create a simple test image (2x2 red image)
        img = Image.new("RGB", (2, 2), color=(255, 0, 0))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 2, 2)

            assert result is not None
            assert "pixels" in result
            assert "width" in result
            assert "height" in result
            assert result["width"] == 2
            assert result["height"] == 2
            assert len(result["pixels"]) == 4

    def test_convert_preserves_dimensions(self):
        """Should respect requested width and height."""
        img = Image.new("RGB", (10, 10), color=(128, 128, 128))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 8, 4)

            assert result["width"] == 8
            assert result["height"] == 4
            assert len(result["pixels"]) == 32

    def test_convert_pixel_indexing(self):
        """Should generate sequential pixel indices."""
        img = Image.new("RGB", (3, 3), color=(100, 50, 25))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 3, 3)

            pixels = result["pixels"]
            for i, pixel in enumerate(pixels):
                assert pixel["index"] == i
                assert "color" in pixel
                assert isinstance(pixel["color"], list)
                assert len(pixel["color"]) == 3

    def test_convert_preserves_rgb_values(self):
        """Should preserve RGB color values in pixel data."""
        img = Image.new("RGB", (1, 1), color=(200, 100, 50))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 1, 1)

            pixel = result["pixels"][0]
            r, g, b = pixel["color"]
            assert r == 200
            assert g == 100
            assert b == 50

    def test_convert_various_sizes(self):
        """Should handle various image dimensions."""
        sizes = [(1, 1), (8, 8), (16, 1), (32, 32)]

        for width, height in sizes:
            img = Image.new("RGB", (width, height), color=(128, 128, 128))
            with patch("app.image_converter.Image.open") as mock_open:
                mock_open.return_value = img

                result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, width, height)

                assert len(result["pixels"]) == width * height


class TestImageToPixelConverterBytes:
    """Test image conversion from bytes."""

    def test_convert_bytes_basic(self):
        """Should convert image bytes to pixel data."""
        # Create image in memory
        img = Image.new("RGB", (2, 2), color=(255, 0, 0))
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        img_bytes.seek(0)

        result = ImageToPixelConverter.convert_bytes(img_bytes.getvalue(), 2, 2)

        assert result is not None
        assert "pixels" in result
        assert len(result["pixels"]) == 4

    def test_convert_bytes_preserves_dimensions(self):
        """Should respect dimensions when converting bytes."""
        img = Image.new("RGB", (10, 10), color=(100, 100, 100))
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        img_bytes.seek(0)

        result = ImageToPixelConverter.convert_bytes(img_bytes.getvalue(), 5, 5)

        assert result["width"] == 5
        assert result["height"] == 5
        assert len(result["pixels"]) == 25

    def test_convert_bytes_various_formats(self):
        """Should handle various image formats."""
        formats = ["PNG", "JPEG", "BMP"]

        for fmt in formats:
            img = Image.new("RGB", (2, 2), color=(128, 128, 128))
            img_bytes = io.BytesIO()
            img.save(img_bytes, format=fmt)
            img_bytes.seek(0)

            result = ImageToPixelConverter.convert_bytes(img_bytes.getvalue(), 2, 2)
            assert result is not None
            assert len(result["pixels"]) == 4


class TestColorQuantization:
    """Test color quantization functionality."""

    def test_quantize_reduces_color_palette(self):
        """Should reduce colors when quantization is requested."""
        # Create gradient image
        arr = np.array([[[255, 0, 0], [200, 0, 0]], [[150, 0, 0], [100, 0, 0]]], dtype=np.uint8)

        result = ImageToPixelConverter._quantize(arr, 2)

        assert result is not None
        assert result.shape == arr.shape
        assert isinstance(result, np.ndarray)

    def test_quantize_preserves_shape(self):
        """Should preserve array shape after quantization."""
        arr = np.random.randint(0, 256, (10, 10, 3), dtype=np.uint8)

        result = ImageToPixelConverter._quantize(arr, 16)

        assert result.shape == (10, 10, 3)

    def test_quantize_different_cluster_counts(self):
        """Should handle various cluster counts."""
        arr = np.random.randint(0, 256, (5, 5, 3), dtype=np.uint8)

        for num_colors in [2, 8, 16, 128, 256]:
            result = ImageToPixelConverter._quantize(arr, num_colors)
            assert result is not None
            assert result.shape == arr.shape

    def test_convert_with_quantization(self):
        """Should apply quantization when colors < 256."""
        img = Image.new("RGB", (2, 2), color=(255, 128, 64))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 2, 2, colors=8)

            assert result is not None
            assert len(result["pixels"]) == 4

    def test_convert_no_quantization_full_palette(self):
        """Should not quantize when colors=256."""
        img = Image.new("RGB", (2, 2), color=(200, 100, 50))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 2, 2, colors=256)

            assert result is not None
            # RGB values should be close to original
            pixel = result["pixels"][0]
            assert pixel["color"][0] > 190


class TestImageResizing:
    """Test image resizing behavior."""

    def test_resize_preserves_color(self):
        """Should preserve color when resizing uniform image."""
        # Create solid color image
        img = Image.new("RGB", (10, 10), color=(100, 150, 200))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 1, 1)

            pixel = result["pixels"][0]
            # Should be close to original due to averaging
            assert 90 < pixel["color"][0] < 110
            assert 140 < pixel["color"][1] < 160
            assert 190 < pixel["color"][2] < 210

    def test_resize_upscaling(self):
        """Should handle upscaling (small to large)."""
        img = Image.new("RGB", (1, 1), color=(128, 128, 128))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 8, 8)

            assert len(result["pixels"]) == 64
            # All pixels should have similar values
            for pixel in result["pixels"]:
                assert 120 < pixel["color"][0] < 136

    def test_resize_downscaling(self):
        """Should handle downscaling (large to small)."""
        img = Image.new("RGB", (16, 16), color=(100, 100, 100))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 4, 4)

            assert len(result["pixels"]) == 16


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_minimum_dimension(self):
        """Should handle minimum 1x1 pixel."""
        img = Image.new("RGB", (10, 10), color=(255, 128, 64))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 1, 1)

            assert len(result["pixels"]) == 1
            assert result["width"] == 1
            assert result["height"] == 1

    def test_large_dimensions(self):
        """Should handle large pixel matrices."""
        img = Image.new("RGB", (5, 5), color=(128, 128, 128))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 32, 32)

            assert len(result["pixels"]) == 1024
            assert result["width"] == 32
            assert result["height"] == 32

    def test_non_square_dimensions(self):
        """Should handle non-square matrices."""
        img = Image.new("RGB", (10, 10), color=(100, 100, 100))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 32, 8)

            assert len(result["pixels"]) == 256
            assert result["width"] == 32
            assert result["height"] == 8

    def test_color_boundaries(self):
        """Should handle color value boundaries (0-255)."""
        # Black
        img_black = Image.new("RGB", (1, 1), color=(0, 0, 0))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img_black

            result_black = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 1, 1)
            pixel_black = result_black["pixels"][0]
            assert pixel_black["color"] == [0, 0, 0]

        # White
        img_white = Image.new("RGB", (1, 1), color=(255, 255, 255))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img_white

            result_white = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 1, 1)
            pixel_white = result_white["pixels"][0]
            assert pixel_white["color"] == [255, 255, 255]


class TestColorSpaceConversion:
    """Test color space handling."""

    def test_convert_grayscale_to_rgb(self):
        """Should convert grayscale to RGB."""
        img = Image.new("L", (2, 2), color=128)  # Grayscale
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 2, 2)

            assert result is not None
            # Each pixel should have RGB values
            for pixel in result["pixels"]:
                r, g, b = pixel["color"]
                # Gray should have equal RGB
                assert r == g == b

    def test_convert_rgba_to_rgb(self):
        """Should handle RGBA images (alpha channel ignored)."""
        img = Image.new("RGBA", (2, 2), color=(255, 0, 0, 255))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 2, 2)

            assert result is not None
            # Should have RGB values despite RGBA input
            for pixel in result["pixels"]:
                assert len(pixel["color"]) == 3


class TestOutputStructure:
    """Test output data structure and format."""

    def test_output_structure(self):
        """Should return correctly structured output."""
        img = Image.new("RGB", (2, 2), color=(100, 100, 100))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 2, 2)

            assert isinstance(result, dict)
            assert set(result.keys()) == {"pixels", "width", "height"}
            assert isinstance(result["pixels"], list)
            assert isinstance(result["width"], int)
            assert isinstance(result["height"], int)

    def test_pixel_structure(self):
        """Each pixel should have index and color."""
        img = Image.new("RGB", (2, 2), color=(200, 150, 100))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 2, 2)

            for pixel in result["pixels"]:
                assert "index" in pixel
                assert "color" in pixel
                assert isinstance(pixel["index"], int)
                assert isinstance(pixel["color"], list)
                assert len(pixel["color"]) == 3

    def test_color_values_are_integers(self):
        """Color values should be integers (0-255)."""
        img = Image.new("RGB", (2, 2), color=(123, 45, 67))
        with patch("app.image_converter.Image.open") as mock_open:
            mock_open.return_value = img

            result = ImageToPixelConverter.convert(TEST_IMAGE_PATH, 2, 2)

            for pixel in result["pixels"]:
                r, g, b = pixel["color"]
                assert isinstance(r, int)
                assert isinstance(g, int)
                assert isinstance(b, int)
                assert 0 <= r <= 255
                assert 0 <= g <= 255
                assert 0 <= b <= 255
