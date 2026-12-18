import pytest

from tower_inspection.domain import BoundingBox, Detection


def test_detection_validates_and_serializes():
    item = Detection("panel_antenna", 0.91, BoundingBox(1, 2, 20, 30))
    item.validate(100, 100)
    assert item.to_dict()["class_name"] == "panel_antenna"


@pytest.mark.parametrize("bbox", [
    BoundingBox(-1, 0, 10, 10), BoundingBox(0, 0, 0, 10),
    BoundingBox(0, 0, 101, 10), BoundingBox(0, 0, 10, 101),
])
def test_invalid_boxes_are_rejected(bbox):
    with pytest.raises(ValueError):
        bbox.validate(100, 100)


def test_unknown_classes_and_bad_confidence_are_rejected():
    with pytest.raises(ValueError):
        Detection("safe_tower", 0.9, BoundingBox(1, 1, 10, 10)).validate(20, 20)
    with pytest.raises(ValueError):
        Detection("corrosion", 1.1, BoundingBox(1, 1, 10, 10)).validate(20, 20)
