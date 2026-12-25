"""OpenCV image pre-processing and quality heuristics for lab report OCR."""
from dataclasses import dataclass, field
from typing import Any, Dict, List

import numpy as np

from app.core.config import get_settings


@dataclass
class ImageQualityMetrics:
    width: int
    height: int
    blur_score: float
    is_blurry: bool
    is_low_resolution: bool
    deskew_angle_deg: float = 0.0
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "blur_score": round(self.blur_score, 2),
            "is_blurry": self.is_blurry,
            "is_low_resolution": self.is_low_resolution,
            "deskew_angle_deg": round(self.deskew_angle_deg, 2),
            "warnings": self.warnings,
        }


def compute_blur_score(gray_image: np.ndarray) -> float:
    """Estimate image sharpness via variance of the Laplacian.
    Lower values indicate a blurrier image.
    """
    try:
        import cv2

        return float(cv2.Laplacian(gray_image, cv2.CV_64F).var())
    except ImportError:
        # Pure-numpy discrete Laplacian variance fallback
        if gray_image.shape[0] < 3 or gray_image.shape[1] < 3:
            return 0.0
        lap = (
            -4.0 * gray_image[1:-1, 1:-1].astype(np.float64)
            + gray_image[:-2, 1:-1]
            + gray_image[2:, 1:-1]
            + gray_image[1:-1, :-2]
            + gray_image[1:-1, 2:]
        )
        return float(lap.var())


def preprocess_for_ocr(image_bgr_or_gray: np.ndarray) -> tuple[np.ndarray, ImageQualityMetrics]:
    """Apply grayscale -> denoise -> deskew -> adaptive threshold.

    Returns (processed_binary_image, ImageQualityMetrics).
    """
    settings = get_settings()
    height, width = image_bgr_or_gray.shape[:2]
    warnings: List[str] = []

    try:
        import cv2

        if len(image_bgr_or_gray.shape) == 3:
            gray = cv2.cvtColor(image_bgr_or_gray, cv2.COLOR_BGR2GRAY)
        else:
            gray = image_bgr_or_gray.copy()

        blur_score = compute_blur_score(gray)
        is_blurry = blur_score < settings.BLUR_LAPLACIAN_THRESHOLD
        is_low_res = min(width, height) < settings.LOW_RES_MIN_DIM

        if is_blurry:
            warnings.append(
                "Image appears blurry. Please review extracted values carefully against the original."
            )
        if is_low_res:
            warnings.append(
                "Image resolution is low, which may reduce extraction accuracy."
            )

        # Light denoising preserving crisp text edges
        denoised = cv2.fastNlMeansDenoising(gray, None, h=10, templateWindowSize=7, searchWindowSize=21)

        # Deskew via minimum-area bounding box on thresholded text pixels
        deskew_angle = 0.0
        _, otsu = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        coords = np.column_stack(np.where(otsu > 0))
        if len(coords) > 200:
            rect = cv2.minAreaRect(coords[:, ::-1])
            angle = rect[-1]
            if angle < -45:
                angle = 90 + angle
            elif angle > 45:
                angle = angle - 90
            # Only apply deskew for plausible scan tilts (ignore 0/90 layout noise)
            if 0.3 <= abs(angle) <= 15.0:
                deskew_angle = float(angle)
                center = (width // 2, height // 2)
                rot_mat = cv2.getRotationMatrix2D(center, deskew_angle, 1.0)
                denoised = cv2.warpAffine(
                    denoised,
                    rot_mat,
                    (width, height),
                    flags=cv2.INTER_CUBIC,
                    borderMode=cv2.BORDER_REPLICATE,
                )

        # Adaptive thresholding improves OCR on uneven lighting / mobile photos
        processed = cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            blockSize=31,
            C=11,
        )

        metrics = ImageQualityMetrics(
            width=width,
            height=height,
            blur_score=blur_score,
            is_blurry=is_blurry,
            is_low_resolution=is_low_res,
            deskew_angle_deg=deskew_angle,
            warnings=warnings,
        )
        return processed, metrics

    except ImportError:
        # Fallback if OpenCV is unavailable
        if len(image_bgr_or_gray.shape) == 3:
            gray = image_bgr_or_gray.mean(axis=2).astype(np.uint8)
        else:
            gray = image_bgr_or_gray.astype(np.uint8)
        blur_score = compute_blur_score(gray)
        is_blurry = blur_score < settings.BLUR_LAPLACIAN_THRESHOLD
        is_low_res = min(width, height) < settings.LOW_RES_MIN_DIM
        if is_blurry:
            warnings.append("Image appears blurry. Please review extracted values carefully.")
        if is_low_res:
            warnings.append("Image resolution is low.")
        return gray, ImageQualityMetrics(
            width=width,
            height=height,
            blur_score=blur_score,
            is_blurry=is_blurry,
            is_low_resolution=is_low_res,
            warnings=warnings,
        )
