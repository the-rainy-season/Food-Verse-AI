"""Image upload validation and normalization utilities using Pillow."""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from fastapi import UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
ALLOWED_IMAGE_MIME_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "image/bmp",
    "image/gif",
}
MIN_IMAGE_DIMENSION = 16
MAX_RESIZED_DIMENSION = 1600


class ImageValidationError(Exception):
    """Raised when an uploaded image fails format, size, or integrity checks."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class PreparedImage:
    """Validated and normalized image ready for AI or CV analysis."""

    data: bytes
    mime_type: str
    filename: str
    original_format: str
    width: int
    height: int
    size_bytes: int


def _validate_extension_and_mime(filename: str, content_type: str | None) -> None:
    """Ensure the upload declares a supported image extension or MIME type."""
    ext = Path(filename).suffix.lower()
    mime = (content_type or "").split(";")[0].strip().lower()

    if ext and ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ImageValidationError(
            f"Unsupported file extension '{ext}'. Allowed formats: JPEG, PNG, WEBP, BMP, GIF.",
            status_code=415,
        )

    if mime and mime != "application/octet-stream" and mime not in ALLOWED_IMAGE_MIME_TYPES:
        raise ImageValidationError(
            f"Unsupported media type '{mime}'. Allowed types: image/jpeg, image/png, image/webp, image/bmp, image/gif.",
            status_code=415,
        )

    if not ext and (not mime or mime == "application/octet-stream"):
        raise ImageValidationError(
            "Unable to determine image format. Please upload a valid JPEG, PNG, WEBP, BMP, or GIF file.",
            status_code=415,
        )


async def validate_and_prepare_image(
    file: UploadFile,
    max_size_mb: int = 10,
) -> PreparedImage:
    """Validate an uploaded image file and normalize it to RGB JPEG bytes."""
    filename = file.filename or "upload"
    _validate_extension_and_mime(filename, file.content_type)

    max_bytes = max_size_mb * 1024 * 1024
    raw_bytes = await file.read()

    if not raw_bytes:
        raise ImageValidationError("Uploaded image file is empty.", status_code=400)

    size_bytes = len(raw_bytes)
    if size_bytes > max_bytes:
        raise ImageValidationError(
            f"Image size ({size_bytes / (1024 * 1024):.2f} MB) exceeds the {max_size_mb} MB limit.",
            status_code=413,
        )

    # First pass: verify file structure without decoding full pixel buffer.
    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            original_format = (img.format or "UNKNOWN").upper()
            img.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise ImageValidationError(
            "Uploaded file is not a valid or readable image.",
            status_code=400,
        ) from exc

    if original_format not in {"JPEG", "PNG", "WEBP", "BMP", "GIF"}:
        raise ImageValidationError(
            f"Unsupported decoded image format '{original_format}'. Allowed formats: JPEG, PNG, WEBP, BMP, GIF.",
            status_code=415,
        )

    # Second pass: decode pixels, normalize EXIF orientation, resize if oversized, and export RGB JPEG.
    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            normalized = ImageOps.exif_transpose(img)
            width, height = normalized.size

            if width < MIN_IMAGE_DIMENSION or height < MIN_IMAGE_DIMENSION:
                raise ImageValidationError(
                    f"Image dimensions ({width}x{height}) are too small. Minimum is {MIN_IMAGE_DIMENSION}x{MIN_IMAGE_DIMENSION} pixels.",
                    status_code=400,
                )

            if normalized.mode in ("RGBA", "LA") or (
                normalized.mode == "P" and "transparency" in normalized.info
            ):
                rgba = normalized.convert("RGBA")
                background = Image.new("RGB", rgba.size, (255, 255, 255))
                background.paste(rgba, mask=rgba.split()[3])
                rgb_image = background
            elif normalized.mode != "RGB":
                rgb_image = normalized.convert("RGB")
            else:
                rgb_image = normalized

            if max(rgb_image.size) > MAX_RESIZED_DIMENSION:
                rgb_image.thumbnail((MAX_RESIZED_DIMENSION, MAX_RESIZED_DIMENSION), Image.Resampling.LANCZOS)

            output_buffer = BytesIO()
            rgb_image.save(output_buffer, format="JPEG", quality=90, optimize=True)
            prepared_bytes = output_buffer.getvalue()
    except ImageValidationError:
        raise
    except (OSError, ValueError) as exc:
        raise ImageValidationError(
            "Failed to decode uploaded image pixels.",
            status_code=400,
        ) from exc

    return PreparedImage(
        data=prepared_bytes,
        mime_type="image/jpeg",
        filename=filename,
        original_format=original_format,
        width=width,
        height=height,
        size_bytes=size_bytes,
    )
