import re
from pathlib import Path

SUPPORTED_FORMATS = ("text", "binary", "hex", "decimal")
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB safety limit to prevent OOM
MAX_CHAIN_STEPS = 20
MAX_HEXDUMP_WIDTH = 64
MAX_INPUT_LENGTH = 1_000_000  # 1M chars safety limit for string-based operations


def _clean_whitespace(value: str) -> str:
    return re.sub(r"\s+", "", value)


def _validate_and_read_bytes(file_path: str | Path, max_size: int = MAX_FILE_SIZE) -> bytes:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    if not path.is_file():
        raise ValueError(f"Path is not a file: {path}")
    size = path.stat().st_size
    if size > max_size:
        raise ValueError(
            f"File is too large ({size:,} bytes). Maximum allowed size is {max_size:,} bytes."
        )
    return path.read_bytes()


def _validate_and_read_text(file_path: str | Path, max_size: int = MAX_FILE_SIZE) -> str:
    raw = _validate_and_read_bytes(file_path, max_size=max_size)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Input file is not valid UTF-8 text: {exc}") from exc


def bytes_to_binary(data: bytes) -> str:
    return " ".join(f"{byte:08b}" for byte in data)


def binary_to_bytes(binary_str: str) -> bytes:
    cleaned = _clean_whitespace(binary_str)
    if not cleaned:
        raise ValueError("Binary input cannot be empty.")
    if not re.fullmatch(r"[01]+", cleaned):
        raise ValueError("Invalid binary input: only '0', '1', and whitespace are allowed.")
    if len(cleaned) % 8 != 0:
        raise ValueError(
            f"Invalid binary length ({len(cleaned)} bits): must be a multiple of 8."
        )
    return bytes(int(cleaned[i : i + 8], 2) for i in range(0, len(cleaned), 8))


def bytes_to_hex(data: bytes, spaced: bool = False) -> str:
    hex_str = data.hex()
    if spaced:
        return " ".join(hex_str[i : i + 2] for i in range(0, len(hex_str), 2))
    return hex_str


def hex_to_bytes(hex_str: str) -> bytes:
    cleaned = _clean_whitespace(hex_str)
    if not cleaned:
        raise ValueError("Hex input cannot be empty.")
    if cleaned.lower().startswith("0x"):
        cleaned = cleaned[2:]
    if not cleaned or not re.fullmatch(r"[0-9a-fA-F]+", cleaned):
        raise ValueError("Invalid hex input: only hexadecimal characters (0-9, a-f) are allowed.")
    if len(cleaned) % 2 != 0:
        raise ValueError(
            f"Invalid hex length ({len(cleaned)} chars): must be an even number of characters."
        )
    return bytes.fromhex(cleaned)


def bytes_to_decimal(data: bytes) -> str:
    return " ".join(str(byte) for byte in data)


def decimal_to_bytes(dec_str: str) -> bytes:
    tokens = dec_str.strip().split()
    if not tokens:
        raise ValueError("Decimal input cannot be empty.")
    values: list[int] = []
    for token in tokens:
        if not token.isdigit():
            raise ValueError(f"Invalid decimal value: '{token}'. Expected integers 0-255.")
        num = int(token)
        if not 0 <= num <= 255:
            raise ValueError(f"Decimal value out of byte range (0-255): {num}")
        values.append(num)
    return bytes(values)


def encode_bytes(data: bytes, fmt: str, spaced: bool = False) -> str:
    target = fmt.strip().lower()
    if spaced and target != "hex":
        raise ValueError("The 'spaced' option is only valid for the 'hex' format.")
    if target == "text":
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"Decoded bytes are not valid UTF-8: {exc}") from exc
    if target == "binary":
        return bytes_to_binary(data)
    if target == "hex":
        return bytes_to_hex(data, spaced=spaced)
    if target == "decimal":
        return bytes_to_decimal(data)
    raise ValueError(f"Unsupported format: '{fmt}'. Supported: {', '.join(SUPPORTED_FORMATS)}")


def decode_to_bytes(value: str, fmt: str) -> bytes:
    source = fmt.strip().lower()
    if source == "text":
        return value.encode("utf-8")
    if source == "binary":
        return binary_to_bytes(value)
    if source == "hex":
        return hex_to_bytes(value)
    if source == "decimal":
        return decimal_to_bytes(value)
    raise ValueError(f"Unsupported format: '{fmt}'. Supported: {', '.join(SUPPORTED_FORMATS)}")


def encode_text(text: str, fmt: str, spaced: bool = False) -> str:
    return encode_bytes(text.encode("utf-8"), fmt, spaced=spaced)


def decode_text(encoded: str, fmt: str) -> str:
    raw = decode_to_bytes(encoded, fmt)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Decoded bytes are not valid UTF-8: {exc}") from exc


def encode_file(file_path: str | Path, fmt: str, spaced: bool = False) -> str:
    return encode_bytes(_validate_and_read_bytes(file_path), fmt, spaced=spaced)


def decode_to_file(
    encoded: str,
    fmt: str,
    output_path: str | Path,
    overwrite: bool = False,
) -> Path:
    raw = decode_to_bytes(encoded, fmt)
    out = Path(output_path)

    if out.is_symlink():
        raise ValueError(f"Refusing to write through a symlink: {out}")

    if out.exists():
        if out.is_dir():
            raise ValueError(f"Output path is a directory: {out}")
        if not overwrite:
            raise FileExistsError(
                f"Output file already exists: {out}. Use overwrite option to replace it."
            )

    out.write_bytes(raw)
    return out


def detect_format(value: str) -> list[dict[str, str]]:
    if len(value) > MAX_INPUT_LENGTH:
        raise ValueError(
            f"Input too large for format detection ({len(value):,} chars). "
            f"Maximum allowed is {MAX_INPUT_LENGTH:,} chars."
        )

    candidates: list[dict[str, str]] = []
    stripped = value.strip()
    if not stripped:
        return candidates

    for fmt in ("binary", "decimal", "hex"):
        try:
            raw = decode_to_bytes(stripped, fmt)
            preview = raw.decode("utf-8")
            if preview.isprintable() or any(ch in preview for ch in "\n\r\t"):
                candidates.append({"format": fmt, "decoded": preview})
        except (ValueError, UnicodeDecodeError):
            continue

    return candidates


def run_chain(value: str, steps: list[str]) -> str:
    if len(steps) < 2:
        raise ValueError("Chain requires at least two formats (e.g., text,hex).")
    if len(steps) > MAX_CHAIN_STEPS:
        raise ValueError(f"Too many chain steps ({len(steps)}). Maximum allowed is {MAX_CHAIN_STEPS}.")

    normalized = [s.strip().lower() for s in steps]
    for step in normalized:
        if step not in SUPPORTED_FORMATS:
            raise ValueError(
                f"Unsupported format in chain: '{step}'. Supported: {', '.join(SUPPORTED_FORMATS)}"
            )

    current = value
    for i in range(len(normalized) - 1):
        src_fmt = normalized[i]
        dst_fmt = normalized[i + 1]
        data = decode_to_bytes(current, src_fmt)
        current = encode_bytes(data, dst_fmt)

    return current


def generate_hexdump(data: bytes, width: int = 16) -> list[tuple[str, str, str]]:
    if width <= 0 or width > MAX_HEXDUMP_WIDTH:
        raise ValueError(f"Hexdump width must be between 1 and {MAX_HEXDUMP_WIDTH}.")

    rows: list[tuple[str, str, str]] = []
    for offset in range(0, len(data), width):
        chunk = data[offset : offset + width]
        offset_str = f"{offset:08x}"
        hex_part = " ".join(f"{b:02x}" for b in chunk)
        ascii_part = "".join(chr(b) if 32 <= b <= 126 else "." for b in chunk)
        rows.append((offset_str, hex_part, ascii_part))

    return rows
