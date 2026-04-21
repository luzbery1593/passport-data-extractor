import cv2
import numpy as np
import pytesseract
from PIL import Image


def _load_image_from_bytes(file_bytes: bytes) -> np.ndarray:
    image_array = np.frombuffer(file_bytes, np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise ValueError("Could not decode image file.")

    return image


def _preprocess_image(image: np.ndarray) -> np.ndarray:
    grayscale = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    denoised = cv2.fastNlMeansDenoising(grayscale, h=10)
    thresholded = cv2.adaptiveThreshold(
        denoised,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11,
    )

    return thresholded


def extract_text_from_image_array(image: np.ndarray, language: str = "spa+eng") -> str:
    processed_image = _preprocess_image(image)
    pil_image = Image.fromarray(processed_image)
    text = pytesseract.image_to_string(pil_image, lang=language)

    return text.strip()


def extract_text_from_image_bytes(file_bytes: bytes, language: str = "spa+eng") -> str:
    image = _load_image_from_bytes(file_bytes)

    return extract_text_from_image_array(image, language)
