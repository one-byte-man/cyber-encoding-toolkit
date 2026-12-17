import pytest

from encodkit.core import (
    decode_text,
    decode_to_file,
    detect_format,
    encode_file,
    encode_text,
    generate_hexdump,
    run_chain,
)


class TestBasicConversions:
    def test_text_hex_roundtrip_ascii(self):
        encoded = encode_text("Hello", "hex")
        assert encoded == "48656c6c6f"
        assert decode_text(encoded, "hex") == "Hello"

    def test_text_hex_spaced(self):
        encoded = encode_text("Hi", "hex", spaced=True)
        assert encoded == "48 69"
        assert decode_text(encoded, "hex") == "Hi"
        assert decode_text("0x4869", "hex") == "Hi"

    def test_text_binary_roundtrip(self):
        encoded = encode_text("A", "binary")
        assert encoded == "01000001"
        assert decode_text(encoded, "binary") == "A"

    def test_text_decimal_roundtrip(self):
        encoded = encode_text("Hi", "decimal")
        assert encoded == "72 105"
        assert decode_text(encoded, "decimal") == "Hi"


class TestUTF8TurkishSupport:
    @pytest.mark.parametrize("sample", ["çğıİöşü", "Merhaba Dünya!", "Şifre123_ğüşöç"])
    @pytest.mark.parametrize("fmt", ["binary", "hex", "decimal"])
    def test_utf8_turkish_roundtrip(self, sample: str, fmt: str):
        encoded = encode_text(sample, fmt)
        assert decode_text(encoded, fmt) == sample


class TestInvalidInputs:
    def test_invalid_binary_chars(self):
        with pytest.raises(ValueError):
            decode_text("01020101", "binary")

    def test_invalid_binary_length(self):
        with pytest.raises(ValueError):
            decode_text("0101", "binary")

    def test_invalid_hex_chars(self):
        with pytest.raises(ValueError):
            decode_text("zzzz", "hex")

    def test_invalid_hex_odd_length(self):
        with pytest.raises(ValueError):
            decode_text("abc", "hex")

    def test_invalid_decimal_range(self):
        with pytest.raises(ValueError):
            decode_text("256 10", "decimal")

    def test_unsupported_format(self):
        with pytest.raises(ValueError):
            encode_text("test", "base99")


class TestFileOperations:
    def test_encode_and_decode_file(self, tmp_path):
        src = tmp_path / "sample.bin"
        out = tmp_path / "restored.bin"
        raw = b"\x00\x01\x02Hello \xc3\xa7\xc4\x9f"
        src.write_bytes(raw)

        hex_data = encode_file(src, "hex")
        decode_to_file(hex_data, "hex", out)
        assert out.read_bytes() == raw


class TestDetectChainHexdump:
    def test_detect_hex(self):
        candidates = detect_format("48656c6c6f")
        assert any(c["format"] == "hex" and c["decoded"] == "Hello" for c in candidates)

    def test_detect_empty(self):
        assert detect_format("   ") == []

    def test_chain_text_hex_binary(self):
        result = run_chain("A", ["text", "hex", "binary"])
        # 'A' -> hex '41' -> decoded back to byte 0x41 -> binary '01000001'
        assert result == "01000001"


    def test_chain_requires_two_steps(self):
        with pytest.raises(ValueError):
            run_chain("Hello", ["text"])

    def test_hexdump_output(self):
        rows = generate_hexdump(b"Hello!", width=16)
        assert len(rows) == 1
        offset, hex_part, ascii_part = rows[0]
        assert offset == "00000000"
        assert hex_part == "48 65 6c 6c 6f 21"
        assert ascii_part == "Hello!"
