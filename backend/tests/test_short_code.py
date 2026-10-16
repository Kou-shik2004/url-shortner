# backend/tests/test_short_code.py
# Unit tests for the Short Code generator (deterministic, 7 chars, Base62 alphabet).
import string

from app.services.short_code import generate_short_code

ALPHABET = set(string.digits + string.ascii_letters)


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
