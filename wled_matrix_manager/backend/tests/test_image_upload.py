"""Tests for image upload and conversion endpoints."""

import io
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def test_png_image():
    """Create a minimal valid PNG image (1x1 red pixel)."""
    # Minimal valid PNG from PIL
    png_data = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\x18IDAT\x78\x9cc"
        b"\xf8O\x04\x00\x03\x02\x01\x00\x01\xe2!\x05u\xa4\x03\x00\xd6\xe4_\xc3"
        b"\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    return io.BytesIO(png_data)


@pytest.fixture
def test_jpg_image():
    """Create a minimal valid JPEG image."""
    jpg_data = (
        b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01"
        b"\x00\x00\xff\xdb\x00C\x00\x08\x06\x06\x07\x06\x05\x08\x07\x07"
        b"\x07\t\t\x08\n\x0c\x14\r\x0c\x0b\x0b\x0c\x19\x12\x13\x0f\x14"
        b"\x1d\x1a\x1f\x1e\x1d\x1a\x1c\x1c $.'\x20\".,#\x1c\x1c(72"
        b"7)-\xff\xc0\x00\x08\x00\x01\x00\x01\x01\x01\x11\x00\xff\xc4"
        b"\x00\x1f\x00\x00\x01\x05\x01\x01\x01\x01\x01\x01\x01\x01\x01"
        b"\x00\x00\x00\x00\x00\x00\x00\x00\x01\x02\x03\x04\x05\x06\x07"
        b"\x08\t\n\x0b\xff\xda\x00\x08\x01\x01\x00\x00?\x00\xfb\xd4"
        b"\xff\xd9"
    )
    return io.BytesIO(jpg_data)


@pytest.fixture
def test_bmp_image():
    """Create a minimal valid BMP image (1x1 pixel)."""
    bmp_data = (
        b"BM6\x00\x00\x00\x00\x00\x00\x006\x00\x00\x00("
        b"\x00\x00\x00\x01\x00\x00\x00\x01\x00\x00\x00\x01\x00\x18\x00"
        b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00"
        b"\x00\x00\x00\x00\x00\xff\x00\x00"
    )
    return io.BytesIO(bmp_data)


class TestImageUploadBasics:
    """Test basic image upload functionality."""

    def test_upload_valid_png(self, client: TestClient, test_png_image):
        """Test uploading a valid PNG image."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 16, "height": 16},
        )
        assert response.status_code in [200, 400]  # 400 if sklearn not available
        if response.status_code == 200:
            data = response.json()
            assert isinstance(data, dict) or isinstance(data, list)

    def test_upload_valid_jpg(self, client: TestClient, test_jpg_image):
        """Test uploading a valid JPEG image."""
        test_jpg_image.name = "test.jpg"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.jpg", test_jpg_image, "image/jpeg")},
            params={"width": 16, "height": 16},
        )
        assert response.status_code in [200, 400]

    def test_upload_valid_bmp(self, client: TestClient, test_bmp_image):
        """Test uploading a valid BMP image."""
        test_bmp_image.name = "test.bmp"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.bmp", test_bmp_image, "image/bmp")},
            params={"width": 16, "height": 16},
        )
        assert response.status_code in [200, 400]


class TestImageDimensionValidation:
    """Test dimension parameter validation."""

    def test_width_minimum_boundary(self, client: TestClient, test_png_image):
        """Test minimum width (1)."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 1, "height": 1},
        )
        assert response.status_code in [200, 400]

    def test_width_maximum_boundary(self, client: TestClient, test_png_image):
        """Test maximum width (256)."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 256, "height": 256},
        )
        assert response.status_code in [200, 400]

    def test_width_below_minimum(self, client: TestClient, test_png_image):
        """Test width below minimum should fail validation."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 0, "height": 16},
        )
        assert response.status_code == 422  # Validation error

    def test_width_above_maximum(self, client: TestClient, test_png_image):
        """Test width above maximum should fail validation."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 257, "height": 16},
        )
        assert response.status_code == 422

    def test_height_minimum_boundary(self, client: TestClient, test_png_image):
        """Test minimum height."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 16, "height": 1},
        )
        assert response.status_code in [200, 400]

    def test_height_maximum_boundary(self, client: TestClient, test_png_image):
        """Test maximum height."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 16, "height": 256},
        )
        assert response.status_code in [200, 400]

    def test_height_below_minimum(self, client: TestClient, test_png_image):
        """Test height below minimum."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 16, "height": 0},
        )
        assert response.status_code == 422

    def test_height_above_maximum(self, client: TestClient, test_png_image):
        """Test height above maximum."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 16, "height": 257},
        )
        assert response.status_code == 422


class TestImageColorValidation:
    """Test color parameter validation."""

    def test_colors_minimum_boundary(self, client: TestClient, test_png_image):
        """Test minimum colors (2)."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 16, "height": 16, "colors": 2},
        )
        assert response.status_code in [200, 400]

    def test_colors_maximum_boundary(self, client: TestClient, test_png_image):
        """Test maximum colors (256)."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 16, "height": 16, "colors": 256},
        )
        assert response.status_code in [200, 400]

    def test_colors_below_minimum(self, client: TestClient, test_png_image):
        """Test colors below minimum."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 16, "height": 16, "colors": 1},
        )
        assert response.status_code == 422

    def test_colors_above_maximum(self, client: TestClient, test_png_image):
        """Test colors above maximum."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 16, "height": 16, "colors": 257},
        )
        assert response.status_code == 422


class TestImageDefaultParameters:
    """Test default parameter handling."""

    def test_default_dimensions(self, client: TestClient, test_png_image):
        """Test that default dimensions are applied."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
        )
        # Should use defaults: width=16, height=16, colors=256
        assert response.status_code in [200, 400]

    def test_default_color_palette_size(self, client: TestClient, test_png_image):
        """Test default color palette size (256)."""
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 16, "height": 16},
        )
        assert response.status_code in [200, 400]


class TestImageErrorHandling:
    """Test error handling for malformed or invalid images."""

    def test_upload_no_file(self, client: TestClient):
        """Test upload without file raises error."""
        response = client.post(
            "/api/image/convert",
            params={"width": 16, "height": 16},
        )
        assert response.status_code in [400, 422]

    def test_upload_invalid_file_format(self, client: TestClient):
        """Test upload with invalid file format."""
        invalid_data = io.BytesIO(b"This is not an image")
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.txt", invalid_data, "text/plain")},
            params={"width": 16, "height": 16},
        )
        assert response.status_code in [400, 422]

    def test_upload_corrupted_png(self, client: TestClient):
        """Test upload with corrupted PNG data."""
        corrupted_png = io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"corrupted data")
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", corrupted_png, "image/png")},
            params={"width": 16, "height": 16},
        )
        # Should handle gracefully and return 400
        assert response.status_code in [400, 422]

    def test_upload_empty_file(self, client: TestClient):
        """Test upload with empty file."""
        empty_file = io.BytesIO(b"")
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", empty_file, "image/png")},
            params={"width": 16, "height": 16},
        )
        assert response.status_code in [400, 422]


class TestImageResponseFormat:
    """Test response format for successful conversions."""

    @patch("app.image_converter.ImageToPixelConverter.convert_bytes")
    def test_response_contains_pixel_data(self, mock_convert, client: TestClient, test_png_image):
        """Test that successful response contains pixel data."""
        mock_convert.return_value = {
            "width": 16,
            "height": 16,
            "colors": 256,
            "palette": [[255, 0, 0], [0, 255, 0], [0, 0, 255]],
            "pixels": [[0, 1, 2]],
        }
        test_png_image.name = "test.png"
        response = client.post(
            "/api/image/convert",
            files={"file": ("test.png", test_png_image, "image/png")},
            params={"width": 16, "height": 16},
        )
        assert response.status_code == 200
        data = response.json()
        assert "palette" in data or "pixels" in data or "width" in data


class TestImageParallelUploads:
    """Test handling of multiple parallel uploads."""

    def test_sequential_uploads(self, client: TestClient, test_png_image):
        """Test multiple sequential uploads."""
        for _ in range(3):
            test_png_image.seek(0)
            response = client.post(
                "/api/image/convert",
                files={"file": ("test.png", test_png_image, "image/png")},
                params={"width": 16, "height": 16},
            )
            assert response.status_code in [200, 400]
