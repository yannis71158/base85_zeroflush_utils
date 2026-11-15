import unittest

from base85_zeroflush_utils import Z85Error, decode, encode


class RoundTripTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(encode(b""), "")
        self.assertEqual(decode(""), b"")

    def test_single_group(self):
        # 0x00000000 -> "00000"
        self.assertEqual(encode(b"\x00\x00\x00\x00"), "00000")
        self.assertEqual(decode("00000"), b"\x00\x00\x00\x00")

    def test_known_vector_from_spec(self):
        # The canonical example from the ZeroMQ Z85 specification.
        raw = b"\x86\x4F\xD2\x6F\xB5\x59\xF7\x5B"
        self.assertEqual(encode(raw), "HelloWorld")
        self.assertEqual(decode("HelloWorld"), raw)

    def test_roundtrip_all_byte_values(self):
        data = bytes(range(256))
        self.assertEqual(decode(encode(data)), data)

    def test_roundtrip_four_byte_max(self):
        raw = b"\xff\xff\xff\xff"
        encoded = encode(raw)
        self.assertEqual(len(encoded), 5)
        self.assertEqual(decode(encoded), raw)


class EncodeErrorTests(unittest.TestCase):
    def test_length_not_multiple_of_four(self):
        for n in (1, 2, 3, 5, 7):
            with self.subTest(n=n):
                with self.assertRaises(Z85Error):
                    encode(b"\x00" * n)

    def test_rejects_non_bytes(self):
        with self.assertRaises(TypeError):
            encode("not bytes")  # type: ignore[arg-type]

    def test_accepts_bytearray_and_memoryview(self):
        self.assertEqual(encode(bytearray(b"\x00\x00\x00\x00")), "00000")
        self.assertEqual(encode(memoryview(b"\x00\x00\x00\x00")), "00000")


class DecodeErrorTests(unittest.TestCase):
    def test_length_not_multiple_of_five(self):
        for n in (1, 2, 3, 4, 6, 9):
            with self.subTest(n=n):
                with self.assertRaises(Z85Error):
                    decode("0" * n)

    def test_invalid_character(self):
        # Space is not in the Z85 alphabet.
        with self.assertRaises(Z85Error):
            decode("0000 ")

    def test_invalid_character_reports_position(self):
        with self.assertRaises(Z85Error) as ctx:
            decode("0000\n")
        self.assertIn("\\n", str(ctx.exception))

    def test_group_exceeding_uint32(self):
        # "#####" is the largest 5-char group in the alphabet; its value is
        # 84 * (85**4 + 85**3 + 85**2 + 85 + 1) = 4437053124 > 2**32-1.
        with self.assertRaises(Z85Error):
            decode("#####")

    def test_rejects_non_str(self):
        with self.assertRaises(TypeError):
            decode(b"00000")  # type: ignore[arg-type]


class EdgeCaseTests(unittest.TestCase):
    def test_exact_uint32_boundary(self):
        # 0xFFFFFFFF is the largest representable value; make sure it decodes.
        self.assertEqual(decode(encode(b"\xff\xff\xff\xff")), b"\xff\xff\xff\xff")


if __name__ == "__main__":
    unittest.main()
