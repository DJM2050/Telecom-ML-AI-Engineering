"""Image usability gates; these measure evidence quality, not asset condition."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from io import BytesIO
from PIL import Image, ImageStat, UnidentifiedImageError


@dataclass(frozen=True)
class QualityReport:
    width: int
    height: int
    format: str
    mean_luminance: float
    contrast_stddev: float
    quality_status: str
    flags: tuple[str, ...]

    def to_dict(self):
        result = asdict(self)
        result["flags"] = list(self.flags)
        return result


def assess_image(data: bytes, min_dimension: int = 256, max_pixels: int = 40_000_000) -> QualityReport:
    if not data:
        raise ValueError("Image payload is empty")
    if min_dimension < 1 or max_pixels < 1:
        raise ValueError("Image quality limits must be positive")
    try:
        with Image.open(BytesIO(data)) as source:
            source.verify()
        with Image.open(BytesIO(data)) as source:
            if source.format not in {"JPEG", "PNG", "WEBP"}:
                raise ValueError("Only JPEG, PNG, and WEBP images are accepted")
            width, height = source.size
            if width < 1 or height < 1 or width * height > max_pixels:
                raise ValueError("Image dimensions exceed supported limits")
            image = source.convert("L")
            stats = ImageStat.Stat(image)
            mean, stddev = float(stats.mean[0]), float(stats.stddev[0])
            image_format = source.format
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Payload is not a valid supported image") from exc

    flags = []
    if min(width, height) < min_dimension:
        flags.append("low_resolution")
    if mean < 35:
        flags.append("underexposed")
    elif mean > 225:
        flags.append("overexposed")
    if stddev < 18:
        flags.append("low_contrast")
    status = "review_required" if flags else "usable_for_human_review"
    return QualityReport(width, height, image_format, round(mean, 2), round(stddev, 2), status, tuple(flags))
