"""CLI Entry-Point für gaeb2md."""

import argparse
import sys
from pathlib import Path
from typing import List, Tuple

from .converter.markdown import convert
from .parser import detect_format, parse

_GAEB_GLOB_PATTERNS = ["*.x8[1-5]", "*.X8[1-5]", "*.d8[1-5]", "*.D8[1-5]"]


def _collect_gaeb_files(directory: Path) -> List[Path]:
    """Alle GAEB-Dateien in einem Verzeichnis (nicht rekursiv) sammeln."""
    files: List[Path] = []
    for pattern in _GAEB_GLOB_PATTERNS:
        files.extend(directory.glob(pattern))
    # Duplikate entfernen (case-insensitive Überschneidungen) und sortieren
    seen = set()
    result = []
    for f in sorted(files):
        if f.resolve() not in seen:
            seen.add(f.resolve())
            result.append(f)
    return result


def _convert_file(input_path: Path, out_path: Path) -> Tuple[bool, str]:
    """Eine einzelne GAEB-Datei konvertieren. Gibt (Erfolg, Meldung) zurück."""
    fmt = detect_format(input_path)
    if fmt is None:
        return False, f"Unbekanntes Format: {input_path.suffix}"
    try:
        project = parse(input_path, fmt)
        md = convert(project)
        out_path.write_text(md, encoding="utf-8")
        return True, str(out_path)
    except Exception as exc:
        return False, str(exc)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="gaeb2md",
        description="Konvertiert GAEB-Dateien (DA XML und GAEB 90) zu Markdown.",
    )
    parser.add_argument(
        "input",
        metavar="EINGABE",
        help="Pfad zur GAEB-Datei oder zu einem Verzeichnis mit GAEB-Dateien",
    )
    parser.add_argument(
        "-o", "--output",
        metavar="AUSGABE",
        help=(
            "Ausgabedatei (bei Einzeldatei) oder Ausgabeverzeichnis (bei Verzeichnis). "
            "Standard: gleiches Verzeichnis wie Eingabe"
        ),
    )
    parser.add_argument(
        "--stdout", action="store_true", help="Markdown auf stdout ausgeben (nur Einzeldatei)"
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Fehler: '{input_path}' nicht gefunden.", file=sys.stderr)
        sys.exit(1)

    # --- Verzeichnis-Modus ---
    if input_path.is_dir():
        out_dir = Path(args.output) if args.output else input_path
        out_dir.mkdir(parents=True, exist_ok=True)

        files = _collect_gaeb_files(input_path)
        if not files:
            print(f"Keine GAEB-Dateien in '{input_path}' gefunden.", file=sys.stderr)
            sys.exit(1)

        ok, failed = 0, 0
        for f in files:
            out_path = out_dir / f.with_suffix(".md").name
            success, msg = _convert_file(f, out_path)
            if success:
                print(f"  OK  {f.name} → {out_path.name}")
                ok += 1
            else:
                print(f"FEHLER  {f.name}: {msg}", file=sys.stderr)
                failed += 1

        print(f"\n{ok} Datei(en) konvertiert" + (f", {failed} Fehler" if failed else "") + ".")
        if failed:
            sys.exit(1)
        return

    # --- Einzeldatei-Modus ---
    fmt = detect_format(input_path)
    if fmt is None:
        print(
            f"Fehler: Unbekanntes Dateiformat '{input_path.suffix}'. "
            "Unterstützt: .x81–.x85 (GAEB DA XML), .d81–.d85 (GAEB 90).",
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        project = parse(input_path, fmt)
    except Exception as exc:
        print(f"Fehler beim Lesen der Datei: {exc}", file=sys.stderr)
        sys.exit(1)

    md = convert(project)

    if args.stdout:
        print(md, end="")
        return

    if args.output:
        out_path = Path(args.output)
        if out_path.is_dir():
            out_path = out_path / input_path.with_suffix(".md").name
    else:
        out_path = input_path.with_suffix(".md")

    out_path.write_text(md, encoding="utf-8")
    print(f"Gespeichert: {out_path}")


if __name__ == "__main__":
    main()
