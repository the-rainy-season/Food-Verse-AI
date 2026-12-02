
"""Video validation and frame extraction utilities."""

import os
import tempfile
from dataclasses import dataclass

import cv2
import numpy as np
from fastapi import UploadFile


@dataclass
class ExtractedFrame:
    """Represents one extracted video frame."""

    timestamp_seconds: float
    image_bytes: bytes


@dataclass
class PreparedVideo:
    """Contains validated video metadata and extracted frames."""

    filename: str
    duration_seconds: float
    width: int
    height: int
    frames: list[ExtractedFrame]


ALLOWED_VIDEO_TYPES = {
    "video/mp4",
}

MAX_VIDEO_SIZE_MB = 50
MAX_VIDEO_DURATION_SECONDS = 60
FRAME_INTERVAL_SECONDS = 5
MAX_FRAMES = 12
MAX_FRAME_DIMENSION = 1280


class VideoValidationError(Exception):
    """Raised when video validation or processing fails."""


async def validate_and_extract_video(
    file: UploadFile,
) -> PreparedVideo:
    """Validate an uploaded video and extract representative JPEG frames."""

    if file.content_type not in ALLOWED_VIDEO_TYPES:
        raise VideoValidationError(
            "Unsupported video format. Please upload an MP4 video."
        )

    video_bytes = await file.read()

    if not video_bytes:
        raise VideoValidationError("The uploaded video is empty.")

    max_size_bytes = MAX_VIDEO_SIZE_MB * 1024 * 1024

    if len(video_bytes) > max_size_bytes:
        raise VideoValidationError(
            f"Video exceeds the {MAX_VIDEO_SIZE_MB} MB size limit."
        )

    temporary_path = None
    capture = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".mp4",
            delete=False,
        ) as temporary_file:
            temporary_file.write(video_bytes)
            temporary_path = temporary_file.name

        capture = cv2.VideoCapture(temporary_path)

        if not capture.isOpened():
            raise VideoValidationError(
                "Could not open the uploaded video."
            )

        fps = capture.get(cv2.CAP_PROP_FPS)
        frame_count = capture.get(cv2.CAP_PROP_FRAME_COUNT)
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))

        if (
            not np.isfinite(fps)
            or not np.isfinite(frame_count)
            or fps <= 0
            or frame_count <= 0
            or width <= 0
            or height <= 0
        ):
            raise VideoValidationError(
                "The video metadata is invalid or unsupported."
            )

        duration = frame_count / fps

        if duration > MAX_VIDEO_DURATION_SECONDS:
            raise VideoValidationError(
                f"Video exceeds the {MAX_VIDEO_DURATION_SECONDS}-second limit."
            )

        if duration <= 0:
            raise VideoValidationError(
                "The video has an invalid duration."
            )

        frames = []

        timestamps = list(
            np.arange(0, duration, FRAME_INTERVAL_SECONDS)
        )[:MAX_FRAMES]

        for timestamp in timestamps:
            capture.set(
                cv2.CAP_PROP_POS_MSEC,
                float(timestamp * 1000),
            )

            success, frame = capture.read()

            if not success or frame is None:
                continue

            frame_height, frame_width = frame.shape[:2]

            scale = min(
                1.0,
                MAX_FRAME_DIMENSION / max(frame_width, frame_height),
            )

            if scale < 1.0:
                new_width = int(frame_width * scale)
                new_height = int(frame_height * scale)

                frame = cv2.resize(
                    frame,
                    (new_width, new_height),
                    interpolation=cv2.INTER_AREA,
                )

            success, encoded = cv2.imencode(
                ".jpg",
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, 85],
            )

            if not success:
                continue

            frames.append(
                ExtractedFrame(
                    timestamp_seconds=round(float(timestamp), 2),
                    image_bytes=encoded.tobytes(),
                )
            )

        if not frames:
            raise VideoValidationError(
                "No readable frames could be extracted from the video."
            )

        return PreparedVideo(
            filename=file.filename or "uploaded_video.mp4",
            duration_seconds=round(duration, 2),
            width=width,
            height=height,
            frames=frames,
        )

    except VideoValidationError:
        raise

    except (OSError, cv2.error, ValueError, OverflowError) as exc:
        raise VideoValidationError(
            f"Video processing failed: {exc}"
        ) from exc

    finally:
        if capture is not None:
            capture.release()

        if temporary_path and os.path.exists(temporary_path):
            try:
                os.remove(temporary_path)
            except OSError:
                pass
