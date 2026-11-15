"""Z85 (ZeroMQ Base85) encoding and decoding.

This package exposes a minimal, dependency-free implementation of the Z85
encoding described in the ZeroMQ RFC (rfc.zeromq.org/spec:32).
"""

from .core import Z85Error, encode, decode

__all__ = ["Z85Error", "encode", "decode"]
