"""Core Z85 encoder/decoder.

Z85 encodes 4 binary bytes into 5 printable ASCII characters. The alphabet
is fixed and includes characters that are awkward in source code (quotes,
backslashes), so it is built from a string literal with explicit escapes.

The decoder is strict: it rejects any input whose length is not a multiple
of 5, any character outside the alphabet, and any group of 5 characters
that decodes to a value larger than 2**32 - 1. This matters because Z85
is used in protocols where silently accepting malformed frames would hide
transport corruption.
"""

from __future__ import annotations

__all__ = ["Z85Error", "encode", "decode"]

# The Z85 alphabet, exactly as specified. Index i maps to the i-th character.
_ALPHABET = (
    "0123456789"
    "abcdefghijklmnopqrstuvwxyz"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    ".-:+=^!/*?&<>()[]{}@%$#"
)

# Sanity check: the alphabet must be exactly 85 distinct characters.
assert len(_ALPHABET) == 85, "Z85 alphabet must have 85 characters"
assert len(set(_ALPHABET)) == 85, "Z85 alphabet must not contain duplicates"

_DECODE_TABLE = {ch: i for i, ch in enumerate(_ALPHABET)}

# 2**32 - 1 is the largest value a 5-character group may decode to.
_MAX_UINT32 = 0xFFFFFFFF


class Z85Error(ValueError):
    """Raised when input cannot be decoded as Z85.

    Subclasses ValueError so callers can catch either the specific error or
the general one.
    """


# Precomputed powers of 85, most significant first, for the 5-digit group.
_POWERS = (85 ** 4, 85 ** 3, 85 ** 2, 85 ** 1, 85 ** 0)


def encode(data: bytes) -> str:
    """Encode *data* as a Z85 string.

    The input length must be a multiple of 4; Z85 has no padding scheme, so
    a partial final group cannot be represented. Raises Z85Error otherwise.

    The result is a str of length ``len(data) // 4 * 5``.
    """
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError("encode() requires a bytes-like object")
    data = bytes(data)
    if len(data) % 4 != 0:
        raise Z85Error(
            "Z85 input length must be a multiple of 4, got %d" % len(data)
        )

    out = []
    for i in range(0, len(data), 4):
        value = (
            (data[i] << 24)
            | (data[i + 1] << 16)
            | (data[i + 2] << 8)
            | data[i + 3]
        )
        group = []
        for power in _POWERS:
            digit = value // power
            value -= digit * power
            group.append(_ALPHABET[digit])
        out.append("".join(group))
    return "".join(out)


def decode(text: str) -> bytes:
    """Decode a Z85 string into bytes.

    *text* must be a str whose length is a multiple of 5 and whose
    characters all appear in the Z85 alphabet. Any deviation raises
    Z85Error. The output length is ``len(text) // 5 * 4``.

    Decoding is strict about the numeric range: a 5-character group whose
    value exceeds 2**32 - 1 is rejected rather than silently truncated.
    """
    if not isinstance(text, str):
        raise TypeError("decode() requires a str")
    if len(text) % 5 != 0:
        raise Z85Error(
            "Z85 input length must be a multiple of 5, got %d" % len(text)
        )

    out = bytearray()
    for i in range(0, len(text), 5):
        value = 0
        for ch in text[i : i + 5]:
            digit = _DECODE_TABLE.get(ch)
            if digit is None:
                raise Z85Error("invalid Z85 character %r" % ch)
            value = value * 85 + digit
        if value > _MAX_UINT32:
            raise Z85Error(
                "Z85 group %r decodes to %d, which exceeds 2**32-1"
                % (text[i : i + 5], value)
            )
        out.append((value >> 24) & 0xFF)
        out.append((value >> 16) & 0xFF)
        out.append((value >> 8) & 0xFF)
        out.append(value & 0xFF)
    return bytes(out)
