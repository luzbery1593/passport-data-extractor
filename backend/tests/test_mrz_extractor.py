from app.services.mrz_extractor import (
    calculate_mrz_check_digit,
    extract_mrz_fields,
    format_mrz_name,
    normalize_mrz_document_number,
    parse_mrz_birth_date,
    parse_mrz_expiration_date,
    resolve_country_name,
)


def test_resolve_country_name_from_iso_alpha_3_code():
    assert resolve_country_name("ECU") == "Ecuador"
    assert resolve_country_name("ESP") == "Spain"
    assert resolve_country_name("USA") == "United States"


def test_format_mrz_name_from_passport_name_line():
    raw_name = "ZAMBRANO<RODRIGUEZ<<LUISA<BERNARDITA"

    assert format_mrz_name(raw_name) == "Luisa Bernardita Zambrano Rodriguez"


def test_parse_mrz_birth_date_uses_past_century_for_adults():
    assert parse_mrz_birth_date("930415") == "1993-04-15"


def test_parse_mrz_expiration_date_uses_current_century():
    assert parse_mrz_expiration_date("350425") == "2035-04-25"


def test_calculate_mrz_check_digit_for_passport_number():
    assert calculate_mrz_check_digit("B0700768<") == "7"


def test_normalize_mrz_document_number_uses_check_digit_candidate():
    assert normalize_mrz_document_number("B00700768", "7") == "B0700768"
    assert normalize_mrz_document_number("O0700768<", "7") == "B0700768"


def test_extract_mrz_fields_from_noisy_passport_text():
    text = """
    PASSPORT
    P<ECUZAMBRANO<RODRIGUEZ<<LUISA<BERNARDITA
    B0700768<7ECU9304158F3504255<<<<<<<<<<<<<<06
    """

    fields = extract_mrz_fields(text)

    assert fields["document_number"] == "B0700768"
    assert fields["date_of_birth"] == "1993-04-15"
    assert fields["nationality"] == "Ecuador"
    assert fields["expiration_date"] == "2035-04-25"
    assert "Luisa" in fields["full_name"]
    assert "Zambrano Rodriguez" in fields["full_name"]
