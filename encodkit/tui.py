from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from encodkit import __version__
from encodkit.core import (
    SUPPORTED_FORMATS,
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
    console.print(Panel(result, title=f"Encoded ({fmt.upper()})", border_style="green"))


def _handle_decode_text() -> None:
    encoded = Prompt.ask("[bold cyan]Enter encoded string[/bold cyan]")
    fmt = Prompt.ask("[bold cyan]Source format[/bold cyan]", choices=_TARGET_FORMATS, default="hex")
    result = decode_text(encoded, fmt)
    console.print(Panel(result, title=f"Decoded from {fmt.upper()} (UTF-8)", border_style="green"))


def _handle_encode_file() -> None:
    file_path = Prompt.ask("[bold cyan]Enter file path[/bold cyan]").strip('"')
    fmt = Prompt.ask("[bold cyan]Target format[/bold cyan]", choices=_TARGET_FORMATS, default="hex")
    spaced = False
    if fmt == "hex":
        spaced = Confirm.ask("[bold cyan]Separate hex bytes with spaces?[/bold cyan]", default=False)

    result = encode_file(file_path, fmt, spaced=spaced)
    if Confirm.ask("[bold cyan]Save encoded output to a file?[/bold cyan]", default=False):
        out_path = Prompt.ask("[bold cyan]Output file path[/bold cyan]", default=f"encoded.{fmt}.txt").strip('"')
        Path(out_path).write_text(result, encoding="utf-8")
        console.print(f"[bold green]Saved encoded output to:[/bold green] {out_path}")
    else:
        console.print(Panel(result, title=f"File Encoded ({fmt.upper()})", border_style="green"))


def _handle_decode_file() -> None:
    encoded_input = Prompt.ask("[bold cyan]Enter encoded string (or path to file containing it)[/bold cyan]").strip('"')
    candidate = Path(encoded_input)
    if candidate.exists() and candidate.is_file():
        encoded = candidate.read_text(encoding="utf-8")
    else:
        encoded = encoded_input

    fmt = Prompt.ask("[bold cyan]Source format[/bold cyan]", choices=_TARGET_FORMATS, default="hex")
    out_path = Prompt.ask("[bold cyan]Output file path[/bold cyan]", default="decoded.bin").strip('"')
    saved = decode_to_file(encoded, fmt, out_path)
    console.print(f"[bold green]Decoded bytes written to:[/bold green] {saved}")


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
        table.add_row(item["format"].upper(), item["decoded"])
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
    title = " → ".join(s.upper() for s in steps)
    console.print(Panel(result, title=f"Chain Result ({title})", border_style="green"))


def _handle_hexdump() -> None:
    source = Prompt.ask("[bold cyan]View hexdump of[/bold cyan]", choices=["text", "file"], default="file")
    if source == "text":
        text = Prompt.ask("[bold cyan]Enter text[/bold cyan]")
        data = text.encode("utf-8")
        title = "Hex Dump (Text - UTF-8)"
    else:
        file_path = Prompt.ask("[bold cyan]Enter file path[/bold cyan]").strip('"')
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        if not path.is_file():
            raise ValueError(f"Path is not a file: {path}")
        data = path.read_bytes()
        title = f"Hex Dump ({path.name})"

    if not data:
        console.print("[yellow]Input is empty (0 bytes).[/yellow]")
        return

    rows = generate_hexdump(data, width=16)
    table = Table(title=title, show_header=True, header_style="bold magenta")
    table.add_column("Offset", style="cyan", no_wrap=True)
    table.add_column("Hex", style="white")
    table.add_column("ASCII", style="green", no_wrap=True)

    for offset, hex_part, ascii_part in rows:
        table.add_row(offset, hex_part, ascii_part)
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
        except (FileNotFoundError, PermissionError, ValueError, OSError) as exc:
            console.print(f"[bold red][ERROR][/bold red] {exc}")
