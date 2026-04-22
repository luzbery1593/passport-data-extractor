import cv2
import numpy as np
import pytesseract
from PIL import Image


MRZ_TESSERACT_CONFIG = (
    "--oem 3 --psm 6 "
    "-c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789<"
)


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


def _preprocess_mrz_image(image: np.ndarray) -> np.ndarray:
    grayscale = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(grayscale, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    equalized = cv2.equalizeHist(resized)
    blurred = cv2.GaussianBlur(equalized, (3, 3), 0)
    thresholded = cv2.threshold(
        blurred,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU,
    )[1]

    return thresholded


def extract_text_from_image_array(image: np.ndarray, language: str = "spa+eng") -> str:
    processed_image = _preprocess_image(image)
    pil_image = Image.fromarray(processed_image)
    text = pytesseract.image_to_string(pil_image, lang=language)

    return text.strip()


def extract_mrz_text_from_image_array(image: np.ndarray) -> str:
    processed_image = _preprocess_mrz_image(image)
    pil_image = Image.fromarray(processed_image)
    text = pytesseract.image_to_string(
        pil_image,
        lang="eng",
        config=MRZ_TESSERACT_CONFIG,
    )

    return text.strip()


def extract_text_from_image_bytes(file_bytes: bytes, language: str = "spa+eng") -> str:
    image = _load_image_from_bytes(file_bytes)
    general_text = extract_text_from_image_array(image, language)
    mrz_text = extract_mrz_text_from_image_array(image)

    return "\n".join(part for part in [general_text, mrz_text] if part)
