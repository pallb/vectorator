from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps


def load_rgba(path: Path) -> Image.Image:
    image = Image.open(path)
    image.load()
    return image.convert("RGBA")


def composite_for_processing(image: Image.Image, background: int = 255) -> Image.Image:
    base = Image.new("RGBA", image.size, (background, background, background, 255))
    return Image.alpha_composite(base, image).convert("RGB")


def _odd_kernel(value: int) -> int:
    value = max(0, int(value))
    return value if value % 2 == 1 else value + 1


def _morph(binary: np.ndarray, open_amount: int, close_amount: int) -> np.ndarray:
    if open_amount > 0:
        kernel = np.ones((_odd_kernel(open_amount),) * 2, np.uint8)
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
    if close_amount > 0:
        kernel = np.ones((_odd_kernel(close_amount),) * 2, np.uint8)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
    return binary


def threshold_mask(
    source: Path,
    threshold: int = 128,
    invert: bool = False,
    blur: int = 0,
    despeckle: int = 0,
    morph_open: int = 0,
    morph_close: int = 0,
) -> Image.Image:
    rgb = composite_for_processing(load_rgba(source))
    gray = np.array(ImageOps.grayscale(rgb))
    if blur > 0:
        gray = cv2.GaussianBlur(gray, (_odd_kernel(blur),) * 2, 0)
    mode = cv2.THRESH_BINARY_INV if invert else cv2.THRESH_BINARY
    _, binary = cv2.threshold(gray, int(threshold), 255, mode)
    binary = _morph(binary, morph_open, morph_close)
    image = Image.fromarray(binary, mode="L")
    if despeckle > 0:
        size = _odd_kernel(despeckle)
        image = image.filter(ImageFilter.MedianFilter(size=size))
    return image


def line_art_mask(
    source: Path,
    method: str = "adaptive",
    contrast: float = 1.8,
    invert: bool = False,
    blur: int = 1,
    canny_low: int = 60,
    canny_high: int = 160,
    edge_width: int = 2,
    morph_open: int = 0,
    morph_close: int = 2,
) -> Image.Image:
    rgb = composite_for_processing(load_rgba(source))
    gray_pil = ImageOps.grayscale(rgb)
    gray_pil = ImageEnhance.Contrast(gray_pil).enhance(float(contrast))
    gray = np.array(gray_pil)
    if blur > 0:
        gray = cv2.GaussianBlur(gray, (_odd_kernel(blur),) * 2, 0)

    if method == "canny":
        edges = cv2.Canny(gray, int(canny_low), int(canny_high))
        edges = _morph(edges, morph_open, morph_close)
        if edge_width > 0:
            kernel_size = max(1, int(edge_width))
            kernel = np.ones((kernel_size, kernel_size), np.uint8)
            edges = cv2.dilate(edges, kernel, iterations=1)
        binary = 255 - edges
    else:
        binary = cv2.adaptiveThreshold(
            gray,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            7,
        )
        binary = _morph(binary, morph_open, morph_close)
    if invert:
        binary = 255 - binary
    return Image.fromarray(binary, mode="L")


def simplify_colors(
    source: Path,
    color_count: int = 8,
    blur: int = 0,
    preserve_transparency: bool = True,
) -> Image.Image:
    image = load_rgba(source)
    alpha = image.getchannel("A")
    rgb = image.convert("RGB")
    if blur > 0:
        rgb = rgb.filter(ImageFilter.GaussianBlur(radius=blur / 2))
    pixels = np.array(rgb)
    hsv = cv2.cvtColor(pixels, cv2.COLOR_RGB2HSV)
    chromatic = (hsv[:, :, 1] >= 45) & (hsv[:, :, 2] >= 45)
    total_colors = max(2, min(64, int(color_count)))

    if chromatic.any() and (~chromatic).any():
        chromatic_colors = max(1, min(total_colors - 1, round(total_colors * 0.25)))
        neutral_colors = total_colors - chromatic_colors
        result = np.empty_like(pixels)
        result[chromatic] = _quantize_pixels(
            pixels[chromatic], chromatic_colors
        )
        result[~chromatic] = _quantize_pixels(
            pixels[~chromatic], neutral_colors
        )
    else:
        result = _quantize_pixels(
            pixels.reshape(-1, 3), total_colors
        ).reshape(pixels.shape)

    quantized = Image.fromarray(result, mode="RGB").convert("RGBA")
    if preserve_transparency:
        quantized.putalpha(alpha)
    return quantized


def _quantize_pixels(pixels: np.ndarray, color_count: int) -> np.ndarray:
    if len(pixels) == 0:
        return pixels
    unique = np.unique(pixels, axis=0)
    clusters = min(max(1, int(color_count)), len(unique))
    if clusters == len(unique):
        return pixels.copy()

    sample = pixels
    if len(sample) > 100_000:
        indices = np.linspace(0, len(sample) - 1, 100_000, dtype=np.int64)
        sample = sample[indices]
    sample_values = np.float32(sample)
    criteria = (
        cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER,
        30,
        0.5,
    )
    cv2.setRNGSeed(42)
    _, _, centers = cv2.kmeans(
        sample_values,
        clusters,
        None,
        criteria,
        3,
        cv2.KMEANS_PP_CENTERS,
    )

    centers = np.uint8(np.clip(np.rint(centers), 0, 255))
    output = np.empty_like(pixels)
    for start in range(0, len(pixels), 100_000):
        chunk = pixels[start : start + 100_000].astype(np.int32)
        distances = np.sum(
            (chunk[:, None, :] - centers[None, :, :].astype(np.int32)) ** 2,
            axis=2,
            dtype=np.int32,
        )
        output[start : start + len(chunk)] = centers[
            np.argmin(distances, axis=1)
        ]
    return output


def save_potrace_bitmap(image: Image.Image, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    image.convert("1").save(destination, format="BMP")
    return destination
