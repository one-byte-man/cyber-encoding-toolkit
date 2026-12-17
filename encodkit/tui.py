from pathlib import Path

from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text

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

console = Console()
_TARGET_FORMATS = ["binary", "hex", "decimal"]


def _handle_encode_text() -> None:
    text = Prompt.ask("[bold cyan]Enter text to encode[/bold cyan]")
    fmt = Prompt.ask("[bold cyan]Target format[/bold cyan]", choices=_TARGET_FORMATS, default="hex")
    spaced = False
    if fmt == "hex":
        spaced = Confirm.ask("[bold cyan]Separate hex bytes with spaces?[/bold cyan]", default=False)
    result = encode_text(text, fmt, spaced=spaced)
    console.print(Panel(Text(result), title=f"Encoded ({fmt.upper()})", border_style="green"))

def decode_text(encoded: str, fmt: str) -> str:
    """Decode an encoded string into UTF-8 text.

    Raises ValueError if the decoded bytes are not valid UTF-8.
    Use decode_to_file() to write raw bytes without UTF-8 validation.
    """
    raw = decode_to_bytes(encoded, fmt)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Decoded bytes are not valid UTF-8: {exc}") from exc


def _handle_encode_file() -> None:
    file_path = Prompt.ask("[bold cyan]Enter file path[/bold cyan]").strip('"')
    fmt = Prompt.ask("[bold cyan]Target format[/bold cyan]", choices=_TARGET_FORMATS, default="hex")
    spaced = False
    if fmt == "hex":
        spaced = Confirm.ask("[bold cyan]Separate hex bytes with spaces?[/bold cyan]", default=False)

    result = encode_file(file_path, fmt, spaced=spaced)
    if Confirm.ask("[bold cyan]Save encoded output to a file?[/bold cyan]", default=False):
        out_path = Prompt.ask("[bold cyan]Output file path[/bold cyan]", default=f"encoded.{fmt}.txt").strip('"')
        out = Path(out_path)
        if out.exists() and not Confirm.ask(
            f"[yellow]'{escape(str(out))}' already exists. Overwrite?[/yellow]", default=False
        ):
            console.print("[dim]Operation cancelled.[/dim]")
            return
        out.write_text(result, encoding="utf-8")
        console.print(f"[bold green]Saved encoded output to:[/bold green] {escape(out_path)}")
    else:
        console.print(Panel(Text(result), title=f"File Encoded ({fmt.upper()})", border_style="green"))


def _handle_decode_file() -> None:
    encoded_input = Prompt.ask("[bold cyan]Enter encoded string (or path to file containing it)[/bold cyan]").strip('"')

    candidate = Path(encoded_input)
    is_file = False
    try:
        is_file = candidate.exists() and candidate.is_file()
    except (OSError, ValueError):
        is_file = False

    if is_file:
        use_file = Confirm.ask(
            f"[yellow]'{escape(encoded_input)}' exists as a file. Read from this file?[/yellow]",
            default=True,
        )
        encoded = _validate_and_read_text(encoded_input) if use_file else encoded_input
    else:
        encoded = encoded_input

    fmt = Prompt.ask("[bold cyan]Source format[/bold cyan]", choices=_TARGET_FORMATS, default="hex")
    out_path = Prompt.ask("[bold cyan]Output file path[/bold cyan]", default="decoded.bin").strip('"')

    out_path_obj = Path(out_path)
    if out_path_obj.is_symlink():
        raise ValueError(f"Refusing to write through a symlink: {out_path_obj}")

    overwrite = False
    if out_path_obj.exists():
        overwrite = Confirm.ask(
            f"[yellow]'{escape(out_path)}' already exists. Overwrite?[/yellow]", default=False
        )
        if not overwrite:
            console.print("[dim]Operation cancelled.[/dim]")
            return

    saved = decode_to_file(encoded, fmt, out_path, overwrite=overwrite)
    console.print(f"[bold green]Decoded bytes written to:[/bold green] {escape(str(saved))}")


def _handle_detect() -> None:
    value = Prompt.ask("[bold cyan]Enter unknown encoded string[/bold cyan]")
    candidates = detect_format(value)
    if not candidates:
        console.print("[yellow]No valid UTF-8 decoding candidates detected.[/yellow]")
        return

    table = Table(title="Detected Format Candidates")
    table.add_column("Format", style="cyan")
    table.add_column("Decoded Preview (UTF-8)", style="white")
    for item in candidates:
        table.add_row(item["format"].upper(), Text(item["decoded"]))
    console.print(table)


def _handle_chain() -> None:
    value = Prompt.ask("[bold cyan]Enter input value[/bold cyan]")
    steps_raw = Prompt.ask(
        f"[bold cyan]Enter chain steps comma-separated[/bold cyan] "
        f"[dim](available: {', '.join(SUPPORTED_FORMATS)})[/dim]",
        default="text,hex,binary",
    )
    steps = [s.strip() for s in steps_raw.split(",") if s.strip()]
    result = run_chain(value, steps)
    title = " → ".join(escape(s.upper()) for s in steps)
    console.print(Panel(Text(result), title=f"Chain Result ({title})", border_style="green"))


def _handle_hexdump() -> None:
    source = Prompt.ask("[bold cyan]View hexdump of[/bold cyan]", choices=["text", "file"], default="file")
    if source == "text":
        text = Prompt.ask("[bold cyan]Enter text[/bold cyan]")
        data = text.encode("utf-8")
        title = "Hex Dump (Text - UTF-8)"
    else:
        file_path = Prompt.ask("[bold cyan]Enter file path[/bold cyan]").strip('"')
        data = _validate_and_read_bytes(file_path)
        title = f"Hex Dump ({escape(Path(file_path).name)})"

    if not data:
        console.print("[yellow]Input is empty (0 bytes).[/yellow]")
        return

    rows = generate_hexdump(data, width=16)
    table = Table(title=title, show_header=True, header_style="bold magenta")
    table.add_column("Offset", style="cyan", no_wrap=True)
    table.add_column("Hex", style="white")
    table.add_column("ASCII", style="green", no_wrap=True)

    for offset, hex_part, ascii_part in rows:
        table.add_row(offset, hex_part, Text(ascii_part))
    console.print(table)


def run_tui() -> None:
    """Launch the interactive Rich terminal user interface."""
    console.print(
        Panel(
            f"[bold white]Cyber Encoding Toolkit (encodkit) v{__version__}[/bold white]\n"
            "[dim]UTF-8 Binary / Hex / Decimal • Detect • Chain • Hex Dump[/dim]",
            border_style="cyan",
        )
    )

    while True:
        console.print(
            "\n[bold]Choose an action:[/bold]\n"
            "  [cyan]1[/cyan]. Encode text\n"
            "  [cyan]2[/cyan]. Decode text\n"
            "  [cyan]3[/cyan]. Encode a file\n"
            "  [cyan]4[/cyan]. Decode to a file\n"
            "  [cyan]5[/cyan]. Auto-detect format\n"
            "  [cyan]6[/cyan]. Run chained conversion\n"
            "  [cyan]7[/cyan]. View hex dump (text or file)\n"
            "  [cyan]0[/cyan]. Exit"
        )
        choice = Prompt.ask(
            "\n[bold cyan]Selection[/bold cyan]",
            choices=["0", "1", "2", "3", "4", "5", "6", "7"],
        )

        try:
            if choice == "0":
                console.print("[dim]Goodbye![/dim]")
                break
            elif choice == "1":
                _handle_encode_text()
            elif choice == "2":
                _handle_decode_text()
            elif choice == "3":
                _handle_encode_file()
            elif choice == "4":
                _handle_decode_file()
            elif choice == "5":
                _handle_detect()
            elif choice == "6":
                _handle_chain()
            elif choice == "7":
                _handle_hexdump()
        except (FileNotFoundError, FileExistsError, PermissionError, ValueError, OSError) as exc:
            console.print(f"[bold red][ERROR][/bold red] {escape(str(exc))}")
