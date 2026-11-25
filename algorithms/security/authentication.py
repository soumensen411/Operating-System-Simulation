"""Password strength estimates and salted hashing, for demonstration only."""
from __future__ import annotations

import hashlib
import hmac
import math
import os
import string

ITERATIONS = 100_000
COMMON = {"password", "123456", "12345678", "qwerty", "abc123", "letmein", "admin",
          "welcome", "iloveyou", "monkey", "dragon", "111111", "passw0rd", "football"}
# Guesses per second for three attackers.
ATTACKERS = (
    ("Online, throttled", 100.0),
    ("Offline, slow hash", 20_000.0),
    ("Offline, fast hash", 10_000_000_000.0),
)


def charset_size(password: str) -> int:
    size = 0
    if any(c in string.ascii_lowercase for c in password):
        size += 26
    if any(c in string.ascii_uppercase for c in password):
        size += 26
    if any(c in string.digits for c in password):
        size += 10
    if any(c in string.punctuation or c == " " for c in password):
        size += 33
    if any(ord(c) > 127 for c in password):
        size += 100
    return size


def entropy_bits(password: str) -> float:
    """Upper bound: length x log2(alphabet). Real passwords are usually weaker."""
    if not password:
        return 0.0
    if password.lower() in COMMON:
        return math.log2(len(COMMON))
    return len(password) * math.log2(charset_size(password))


def crack_seconds(bits: float, guesses_per_second: float) -> float:
    """Average time to find the password: half the key space."""
    try:
        return (2.0 ** max(bits - 1, 0)) / guesses_per_second
    except OverflowError:          # key space beyond float range (~1024 bits)
        return float("inf")


def format_duration(seconds: float) -> str:
    if seconds < 1:
        return "under a second"
    for unit, size in (("year", 31_557_600), ("day", 86_400), ("hour", 3_600),
                       ("minute", 60), ("second", 1)):
        if seconds >= size:
            n = seconds / size
            if unit == "year" and n >= 1e9:
                return "over a billion years"
            n = int(n)
            return f"{n:,} {unit}{'s' * (n != 1)}"
    return "under a second"


def strength(bits: float) -> str:
    if bits < 28:
        return "Very weak"
    if bits < 36:
        return "Weak"
    if bits < 60:
        return "Fair"
    if bits < 80:
        return "Strong"
    return "Very strong"


def hash_password(password: str, salt: bytes | None = None,
                  iterations: int = ITERATIONS) -> tuple[str, str]:
    salt = salt if salt is not None else os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return salt.hex(), digest.hex()


def verify_password(password: str, salt_hex: str, digest_hex: str,
                    iterations: int = ITERATIONS) -> bool:
    _, digest = hash_password(password, bytes.fromhex(salt_hex), iterations)
    return hmac.compare_digest(digest, digest_hex)
