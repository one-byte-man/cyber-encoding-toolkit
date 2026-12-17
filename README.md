# Cyber Encoding Toolkit (`encodkit`)

Cross-platform Python CLI and interactive **Rich** TUI toolkit for UTF-8-aware encoding and decoding (Binary, Hex, Decimal), automatic format detection, chained conversions, and hex dumps.

> **Note:** Encoding is **not** encryption. This tool converts data representations for learning, debugging, and CTF workflows—it does not hide or secure sensitive information.

## Requirements & Compatibility

- **Python Version:** Python **3.10 or higher** (developed and tested on Python **3.13.0**)
- **Supported Operating Systems:**
  - **Windows** (Windows 10 / 11 — PowerShell, CMD, Windows Terminal)
  - **Linux** (Ubuntu, Debian, Fedora, Arch, Kali, etc.)
  - **macOS** (Intel & Apple Silicon)
- **Dependencies:**
  - `rich >= 13.0.0` (interactive terminal UI, tables, and colored output)
  - `pytest` (optional, for running the unit test suite)
- **Encoding Standard:** Full UTF-8 support (including multi-byte Unicode and Turkish characters `ç, ğ, ı, İ, ö, ş, ü`).

## Features

- **UTF-8 Native Conversions:** Lossless round-trips powered by a raw `bytes` central hub:
  - Text ↔ Binary (8-bit grouped)
  - Text ↔ Hex (compact or space-separated, `0x` prefix supported)
  - Text ↔ Decimal (UTF-8 byte values `0–255`)
- **File Support:** Encode raw bytes from any file (including binary files like PNG, PDF, ZIP) and decode directly back to binary output files.
- **Auto Format Detection (`detect`):** Inspects an unknown string and previews valid UTF-8 decoding candidates.
- **Chained Conversions (`chain`):** Pipe multiple formats in sequence (e.g., `text,hex,binary`).
- **Hex Dump Viewer (`hexdump`):** Classic `Offset | Hex | ASCII` view for files or text with customizable line width.
- **Dual Mode:** Pipe-friendly CLI subcommands (`stdout` clean, errors to `stderr`) + interactive Rich TUI when launched without arguments.

## Project Structure

```text
cyber-encoding-toolkit/
├── pyproject.toml          # Packaging, dependencies, and 'encodkit' entry point
├── .gitignore
├── README.md
├── LICENSE                 # MIT License
├── encodkit/
│   ├── __init__.py         # Package metadata and version
│   ├── core.py             # Pure Python conversion, detection, chaining, and hexdump engine
│   ├── cli.py              # argparse subcommands and TUI launcher
│   └── tui.py              # Rich interactive terminal interface
└── tests/
    └── test_core.py        # Pytest unit tests (UTF-8, edge cases, files, chain, detect)
```

## Installation

```bash
git clone https://github.com/one-byte-man/cyber-encoding-toolkit.git
cd cyber-encoding-toolkit

# Create and activate a virtual environment
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1

# Linux / macOS
# source .venv/bin/activate

# Install in editable mode
python -m pip install -e .
```

## Usage

### Interactive TUI

Run with no arguments to open the interactive menu:

```bash
encodkit
```

_(Tip: On Windows, you can drag and drop files directly into the terminal prompt—surrounding quotes are automatically stripped.)_

### CLI Examples

```bash
# Check version
encodkit --version

# Encode / Decode text
encodkit encode "Merhaba çğıİöşü!" -t hex
encodkit encode "Hello" -t hex --spaced
encodkit decode "48656c6c6f" -f hex

# Encode / Decode files
encodkit encode sample.png -t hex --file -o sample.hex.txt
encodkit decode sample.hex.txt -f hex --file -o restored.png

# Auto-detect format
encodkit detect "48656c6c6f"

# Chained conversion
encodkit chain "Hello" text,hex,binary

# Hex dump
encodkit hexdump sample.bin
encodkit hexdump "Hello!" --text -w 16
```

### Exit Codes

| Code | Meaning                                                                        |
| ---- | ------------------------------------------------------------------------------ |
| `0`  | Success                                                                        |
| `1`  | `detect` found no valid UTF-8 decoding candidates                              |
| `2`  | Error (invalid input, unsupported format, file not found, or permission error) |

## Running Tests

```bash
python -m pip install pytest
pytest -v
```

## License

MIT License — Ahmet Akpınar
