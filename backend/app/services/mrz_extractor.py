import re
from datetime import date

import pycountry


MRZ_COUNTRY_OVERRIDES = {
    "D": "Germany",
    "D<<": "Germany",
    "GBD": "British Overseas Territories Citizen",
    "GBN": "British National Overseas",
    "GBO": "British Overseas Citizen",
    "GBP": "British Protected Person",
    "GBR": "United Kingdom",
    "GBS": "British Subject",
    "UNA": "United Nations Specialized Agency",
    "UNK": "United Nations Interim Administration Mission in Kosovo",
    "UNO": "United Nations Organization",
    "XBA": "African Development Bank",
    "XCC": "Caribbean Community",
    "XCO": "Common Market for Eastern and Southern Africa",
    "XEC": "Economic Community of West African States",
    "XOM": "Sovereign Military Order of Malta",
    "XPO": "International Criminal Police Organization",
    "XIM": "African Export-Import Bank",
    "XDC": "Diplomatic Courier",
    "XXA": "Stateless Person",
    "XXB": "Refugee",
    "XXC": "Refugee",
    "XXX": "Unspecified Nationality",
}


def normalize_mrz_text(text: str) -> str:
    return (
        text.upper()
        .replace(" ", "")
        .replace("\n", "")
        .replace("\r", "")
        .replace("?", "<")
    )


def resolve_country_name(code: str | None) -> str | None:
    if not code:
        return None

    cleaned_code = code.replace("<", "").upper()

    if not cleaned_code:
        return None

    if cleaned_code in MRZ_COUNTRY_OVERRIDES:
        return MRZ_COUNTRY_OVERRIDES[cleaned_code]

    country = pycountry.countries.get(alpha_3=cleaned_code)

    if country:
        return country.name

    return cleaned_code


def mrz_character_value(character: str) -> int:
    if character == "<":
        return 0

    if character.isdigit():
        return int(character)

    if "A" <= character <= "Z":
        return ord(character) - ord("A") + 10

    return 0


def calculate_mrz_check_digit(value: str) -> str:
    weights = [7, 3, 1]
    total = 0

    for index, character in enumerate(value):
        total += mrz_character_value(character) * weights[index % len(weights)]

    return str(total % 10)


def normalize_document_field_candidate(value: str) -> str:
    cleaned = value.replace("<", "").upper()

    if not cleaned:
        return cleaned

    first_character = cleaned[0]
    remaining_characters = cleaned[1:]

    digit_corrections = {
        "O": "0",
        "Q": "0",
        "I": "1",
        "L": "1",
        "S": "5",
    }

    normalized_remaining_characters = "".join(
        digit_corrections.get(character, character) for character in remaining_characters
    )

    return f"{first_character}{normalized_remaining_characters}"


def build_document_number_candidates(raw_field: str) -> list[str]:
    normalized = normalize_document_field_candidate(raw_field)
    candidates: list[str] = []

    if not normalized:
        return candidates

    first_character_options = [normalized[0]]

    if normalized[0] in {"0", "O", "8", "B"}:
        first_character_options.extend(["B", "O"])

    for first_character in first_character_options:
        candidate = f"{first_character}{normalized[1:]}"
        candidates.append(candidate)

        if len(candidate) == 9 and candidate.startswith("B00"):
            candidates.append(f"B{candidate[2:]}")

        if len(candidate) == 9:
            candidates.append(candidate[:8])

    unique_candidates: list[str] = []

    for candidate in candidates:
        if candidate and candidate not in unique_candidates:
            unique_candidates.append(candidate)

    return unique_candidates


def normalize_mrz_document_number(raw_field: str | None, check_digit: str | None) -> str | None:
    if not raw_field:
        return None

    candidates = build_document_number_candidates(raw_field)

    for candidate in candidates:
        padded_candidate = candidate.ljust(9, "<")

        if check_digit and calculate_mrz_check_digit(padded_candidate) == check_digit:
            return candidate

    return candidates[0] if candidates else None


def format_mrz_name(raw_name: str) -> str | None:
    name_parts = raw_name.split("<<", maxsplit=1)

    if len(name_parts) != 2:
        return None

    surnames = name_parts[0].replace("<", " ").strip()
    given_names = name_parts[1].replace("<", " ").strip()

    full_name = f"{given_names} {surnames}".strip()

    return re.sub(r"\s+", " ", full_name).title()


def parse_mrz_birth_date(value: str) -> str | None:
    if not re.fullmatch(r"\d{6}", value):
        return None

    year = int(value[:2])
    month = int(value[2:4])
    day = int(value[4:6])

    current_year = date.today().year % 100
    century = 1900 if year > current_year else 2000

    try:
        parsed = date(century + year, month, day)
    except ValueError:
        return None

    return parsed.isoformat()


def parse_mrz_expiration_date(value: str) -> str | None:
    if not re.fullmatch(r"\d{6}", value):
        return None

    year = int(value[:2])
    month = int(value[2:4])
    day = int(value[4:6])

    try:
        parsed = date(2000 + year, month, day)
    except ValueError:
        return None

    return parsed.isoformat()


def extract_mrz_fields(text: str) -> dict[str, str | None]:
    normalized = normalize_mrz_text(text)

    name_match = re.search(r"P<([A-Z]{3})([A-Z<]{8,})", normalized)
    mrz_line_match = re.search(
        r"([A-Z0-9<]{9})(\d)([A-Z]{3})(\d{6})\d?([MF<])(\d{6})",
        normalized,
    )

    country_code = name_match.group(1) if name_match else None
    nationality_code = mrz_line_match.group(3) if mrz_line_match else country_code
    raw_document_field = mrz_line_match.group(1) if mrz_line_match else None
    document_check_digit = mrz_line_match.group(2) if mrz_line_match else None

    return {
        "full_name": format_mrz_name(name_match.group(2)) if name_match else None,
        "document_number": normalize_mrz_document_number(raw_document_field, document_check_digit),
        "date_of_birth": parse_mrz_birth_date(mrz_line_match.group(4)) if mrz_line_match else None,
        "nationality": resolve_country_name(nationality_code),
        "expiration_date": parse_mrz_expiration_date(mrz_line_match.group(6)) if mrz_line_match else None,
    }
