# backend/tests/test_short_code.py
# Unit tests for the Short Code generator (deterministic, 7 chars, Base62 alphabet).
import string

import pytest

from app.services.short_code import generate_short_code

ALPHABET = set(string.digits + string.ascii_letters)


# Worked examples, calculated outside the app: SHA-256 of the URL followed by the counter as text,
# the whole hash written in Base62 (digits, then a-z, then A-Z), last 7 characters kept.
@pytest.mark.parametrize(
    ("url", "counter", "expected"),
    [
        ("https://example.com/a", 1, "LDUlABb"),
        ("https://example.com/a", 2, "sht1iQJ"),
        ("https://example.com/b", 1, "RL9siMF"),
        ("https://example.com/some/long/path", 0, "LvLQY5x"),
        ("https://example.com/some/long/path", 12345, "swsxItz"),
    ],
)
def test_known_inputs_give_known_codes(url: str, counter: int, expected: str) -> None:
    assert generate_short_code(url, counter) == expected


def test_same_input_gives_same_code() -> None:
    assert generate_short_code("https://example.com/a", 1) == generate_short_code(
        "https://example.com/a", 1
    )


def test_code_is_seven_base62_characters() -> None:
    for counter in range(200):
        code = generate_short_code("https://example.com/a", counter)
        assert len(code) == 7
        assert set(code) <= ALPHABET


def test_different_counter_gives_different_code() -> None:
    codes = {generate_short_code("https://example.com/a", counter) for counter in range(200)}
    assert len(codes) == 200


def test_different_url_gives_different_code() -> None:
    codes = {generate_short_code(f"https://example.com/{n}", 1) for n in range(200)}
    assert len(codes) == 200


def test_codes_use_the_whole_alphabet_not_a_few_characters() -> None:
    # 2000 codes x 7 characters: a generator stuck on a few characters would miss most of the 62.
    seen = {
        char for counter in range(2000) for char in generate_short_code("https://x.com", counter)
    }
    assert seen == ALPHABET
