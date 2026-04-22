import cv2
import numpy as np
import pytesseract
from PIL import Image


MRZ_TESSERACT_CONFIG = (
    "--oem 3 --psm 6 "
    "-c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789<"
)

MRZ_ALLOWED_CHARACTERS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789<")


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


def _rotate_image(image: np.ndarray, rotation: int) -> np.ndarray:
    if rotation == 90:
        return cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE)

    if rotation == 180:
        return cv2.rotate(image, cv2.ROTATE_180)

    if rotation == 270:
        return cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE)

    return image


def _normalize_mrz_line(line: str) -> str:
    upper_line = line.upper().replace(" ", "")
    return "".join(character for character in upper_line if character in MRZ_ALLOWED_CHARACTERS)


def _score_mrz_line(line: str) -> int:
    score = 0

    if line.startswith("P<"):
        score += 10

    if 30 <= len(line) <= 50:
        score += 5

    if line.count("<") >= 2:
        score += 3

    if sum(character.isdigit() for character in line) >= 6:
        score += 3

    if len(line) >= 20:
        score += 2

    return score


def _clean_mrz_text(raw_text: str) -> str:
    scored_lines: list[tuple[int, int, str]] = []

    for index, raw_line in enumerate(raw_text.splitlines()):
        line = _normalize_mrz_line(raw_line)

        if not line:
            continue

        score = _score_mrz_line(line)

        if score >= 5:
            scored_lines.append((score, index, line))

    if not scored_lines:
        return ""

    name_lines = [line for score, index, line in scored_lines if line.startswith("P<")]
    data_lines = [
        line
        for score, index, line in sorted(scored_lines, reverse=True)
        if not line.startswith("P<")
    ]

    selected_lines: list[str] = []

    if name_lines:
        selected_lines.append(name_lines[0])

    if data_lines:
        selected_lines.append(data_lines[0])

    if not selected_lines:
        selected_lines = [line for score, index, line in sorted(scored_lines, reverse=True)[:2]]

    return "\n".join(selected_lines[:2])


def _score_mrz_text(text: str) -> int:
    return sum(_score_mrz_line(line) for line in text.splitlines() if line.strip())


def extract_text_from_image_array(image: np.ndarray, language: str = "spa+eng") -> str:
    processed_image = _preprocess_image(image)
    pil_image = Image.fromarray(processed_image)
    text = pytesseract.image_to_string(pil_image, lang=language)

    return text.strip()


def extract_mrz_text_from_image_array(image: np.ndarray) -> str:
    best_text = ""
    best_score = -1

    for rotation in [0, 90, 180, 270]:
        rotated_image = _rotate_image(image, rotation)
        processed_image = _preprocess_mrz_image(rotated_image)
        pil_image = Image.fromarray(processed_image)
        raw_text = pytesseract.image_to_string(
            pil_image,
            lang="eng",
            config=MRZ_TESSERACT_CONFIG,
        )
        cleaned_text = _clean_mrz_text(raw_text)
        score = _score_mrz_text(cleaned_text)

        if score > best_score:
            best_text = cleaned_text
            best_score = score

    return best_text


def extract_text_from_image_bytes(file_bytes: bytes, language: str = "spa+eng") -> str:
    image = _load_image_from_bytes(file_bytes)
    general_text = extract_text_from_image_array(image, language)
    mrz_text = extract_mrz_text_from_image_array(image)

    return "\n".join(part for part in [general_text, mrz_text] if part)
