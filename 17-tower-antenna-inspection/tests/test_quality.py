from io import BytesIO
import pytest
from PIL import Image
from tower_inspection.quality import assess_image


def image_bytes(color, size=(640, 480), fmt="PNG"):
    buffer = BytesIO()
    Image.new("RGB", size, color).save(buffer, format=fmt)
    return buffer.getvalue()


def test_valid_image_is_assessed():
    report = assess_image(image_bytes((120, 120, 120)))
    assert report.width == 640 and report.height == 480
    assert report.quality_status == "review_required"


def test_small_image_is_flagged():
    report = assess_image(image_bytes((100, 100, 100), (100, 100)))
    assert "low_resolution" in report.flags


def test_dark_image_is_flagged():
    report = assess_image(image_bytes((0, 0, 0)))
    assert "underexposed" in report.flags


def test_invalid_payload_rejected():
    with pytest.raises(ValueError):
        assess_image(b"not an image")


def test_empty_payload_rejected():
    with pytest.raises(ValueError):
        assess_image(b"")


def test_unsupported_image_format_rejected():
    buffer = BytesIO()
    Image.new("RGB", (300, 300)).save(buffer, format="BMP")
    with pytest.raises(ValueError, match="Only JPEG"):
        assess_image(buffer.getvalue())


def test_excessive_dimensions_rejected():
    with pytest.raises(ValueError, match="dimensions"):
        assess_image(image_bytes((100, 100, 100), size=(40, 40)), max_pixels=1000)
