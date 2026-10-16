# backend/app/services/short_code.py
# Pure function that turns a Destination URL and a counter into a 7-character Short Code.
import hashlib
import string

ALPHABET = string.digits + string.ascii_lowercase + string.ascii_uppercase
LENGTH = 7


def generate_short_code(destination_url: str, counter: int) -> str:
    """Hash the URL with the counter, Base62-encode the hash bytes, keep 7 characters (ADR 0002)."""
    number = int.from_bytes(hashlib.sha256(f"{destination_url}{counter}".encode()).digest())
    # The last digits of a Base62 number are evenly spread, so keeping them loses no randomness.
    # Taking exactly 7 digits (leading zeros included) keeps the length fixed at 7.
    digits: list[str] = []
    for _ in range(LENGTH):
        number, remainder = divmod(number, len(ALPHABET))
        digits.append(ALPHABET[remainder])
    return "".join(reversed(digits))
