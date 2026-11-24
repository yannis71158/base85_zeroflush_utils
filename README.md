# base85_zeroflush_utils

A small, dependency-free implementation of Z85, the Base85 variant used by
ZeroMQ, with strict decoding.

```python
from base85_zeroflush_utils import encode, decode, Z85Error

encoded = encode(b"\x86\x4F\xD2\x6F\xB5\x59\xF7\x5B")
assert encoded == "HelloWorld"

raw = decode("HelloWorld")
assert raw == b"\x86\x4F\xD2\x6F\xB5\x59\xF7\x5B"

try:
    decode("0000 ")
except Z85Error as exc:
    print(exc)
```

## Why this exists

Z85 packs four binary bytes into five printable characters, which is
useful in text channels that cannot carry arbitrary bytes. The ZeroMQ
specification fixes the alphabet and the group size, but it does not say
what a decoder should do with malformed input. This library chooses to be
strict: wrong lengths, unknown characters, and out-of-range groups all
raise `Z85Error`. Silent truncation would hide corruption, and in a
protocol context that is worse than a loud failure.

The trade-off is that this decoder is not a general Ascii85 decoder. It
will not accept the `<~ ... ~>` framing, it will not skip whitespace, and
it will not pad short final groups. Those are deliberate omissions, not
bugs.

## The awkward edge

Z85 has no padding. If your byte string is not a multiple of four bytes,
`encode` raises `Z85Error` rather than inventing a padding convention.
Callers who need to encode arbitrary-length payloads must frame the length
somewhere themselves.

## API

- `encode(data: bytes) -> str` — encode a bytes-like object whose length is
a multiple of 4.
- `decode(text: str) -> bytes` — decode a Z85 string whose length is a
multiple of 5.
- `Z85Error(ValueError)` — raised for malformed input.

## Design notes

The window stores values eagerly rather than keeping running aggregates. Running
sums drift with floating point over long streams, and recomputing from a small
buffer is cheap enough that the drift is not worth the speed.

