import argparse
import sys
from pathlib import Path

from encodkit import __version__
from encodkit.core import (
    SUPPORTED_FORMATS,
    _validate_and_read_bytes,
    _validate_and_read_text,
    decode_text,
    decode_to_file,
    detect_format,
    encode_file,
    encode_text,
    generate_hexdump,
    run_chain,
)
from encodkit.tui import run_tui

_CODEC_FORMATS = ("binary", "hex", "decimal")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="encodkit",
        description=(
            "Cross-platform UTF-8 encoding/decoding toolkit (Binary, Hex, Decimal) "
            "with auto-detection, chained conversions, and hex dump. "
            "Run without arguments to launch the interactive TUI."
        ),
    )
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    enc_parser = subparsers.add_parser(
        "encode", help="Encode text or a file into binary, hex, or decimal."
    )
    enc_parser.add_argument("value", help="Text string to encode (or file path with --file).")
    enc_parser.add_argument(
        "-t", "--to", dest="target", required=True, choices=_CODEC_FORMATS,
        help="Target encoding format.",
    )
    enc_parser.add_argument(
        "-f", "--file", action="store_true",
        help="Treat the input value as a file path and encode its raw bytes.",
    )
    enc_parser.add_argument(
        "--spaced", action="store_true",
        help="Separate hex bytes with spaces (only applies to hex output).",
    )
    enc_parser.add_argument(
        "-o", "--output", help="Optional output file path to save the encoded result.",
    )
    enc_parser.add_argument(
        "--overwrite", action="store_true",
        help="Allow overwriting an existing output file.",
    )

    dec_parser = subparsers.add_parser(
        "decode", help="Decode binary, hex, or decimal back to UTF-8 text or raw bytes."
    )
    dec_parser.add_argument(
        "value", help="Encoded string (or file path containing encoded text with --file)."
    )
    dec_parser.add_argument(
        "-f", "--from", dest="source", required=True, choices=_CODEC_FORMATS,
        help="Source encoding format.",
    )
    dec_parser.add_argument(
        "--file", action="store_true", help="Read the encoded input from a file path.",
    )
    dec_parser.add_argument(
        "-o", "--output",
        help="Write decoded raw bytes to an output file instead of stdout.",
    )
    dec_parser.add_argument(
        "--overwrite", action="store_true",
        help="Allow overwriting an existing output file.",
    )

    det_parser = subparsers.add_parser(
        "detect", help="Auto-detect possible encoding formats for an unknown string."
    )
    det_parser.add_argument("value", help="Encoded string to inspect.")

    chain_parser = subparsers.add_parser(
        "chain", help="Apply a chained sequence of formats (e.g., text,hex,binary)."
    )
    chain_parser.add_argument("value", help="Input string to transform.")
    chain_parser.add_argument(
        "steps",
        help=f"Comma-separated format sequence (available: {', '.join(SUPPORTED_FORMATS)}).",
    )

    dump_parser = subparsers.add_parser(
        "hexdump", help="Display a classic Offset | Hex | ASCII hex dump."
    )
    dump_parser.add_argument("value", help="File path or text string (with --text).")
    dump_parser.add_argument(
        "--text", action="store_true",
        help="Treat the input value as a UTF-8 text string instead of a file path.",
    )
    dump_parser.add_argument(
        "-w", "--width", type=int, default=16,
        help="Number of bytes per line (default: 16, max: 64).",
    )

    return parser


def main() -> int:
    if len(sys.argv) == 1:
        run_tui()
        return 0

    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.command == "encode":
            result = (
                encode_file(args.value, args.target, spaced=args.spaced)
                if args.file
                else encode_text(args.value, args.target, spaced=args.spaced)
            )
            if args.output:
                out = Path(args.output)
                if out.is_symlink():
                    raise ValueError(f"Refusing to write through a symlink: {out}")
                if out.exists():
                    if out.is_dir():
                        raise ValueError(f"Output path is a directory: {out}")
                    if not args.overwrite:
                        raise FileExistsError(
                            f"Output file already exists: {out}. Pass --overwrite to replace it."
                        )
                out.write_text(result, encoding="utf-8")
            else:
                print(result)

        elif args.command == "decode":
            encoded_input = _validate_and_read_text(args.value) if args.file else args.value
            if args.output:
                saved = decode_to_file(
                    encoded_input, args.source, args.output, overwrite=args.overwrite
                )
                print(f"Decoded raw bytes written to {saved}")
            else:
                print(decode_text(encoded_input, args.source))

        elif args.command == "detect":
            candidates = detect_format(args.value)
            if not candidates:
                print("[INFO] No valid UTF-8 decoding candidates detected.")
                return 1
            for item in candidates:
                print(f"{item['format'].upper():<8} -> {item['decoded']}")

        elif args.command == "chain":
            steps = [s.strip() for s in args.steps.split(",") if s.strip()]
            print(run_chain(args.value, steps))

        elif args.command == "hexdump":
            if args.width <= 0 or args.width > 64:
                raise ValueError("Hexdump width must be between 1 and 64.")
            data = (
                args.value.encode("utf-8")
                if args.text
                else _validate_and_read_bytes(args.value)
            )
            if not data:
                print("[INFO] Input is empty (0 bytes).")
                return 0
            for offset, hex_part, ascii_part in generate_hexdump(data, width=args.width):
                print(f"{offset}  {hex_part:<{args.width * 3 - 1}}  |{ascii_part}|")

        return 0

    except (FileNotFoundError, FileExistsError, PermissionError, ValueError, OSError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
