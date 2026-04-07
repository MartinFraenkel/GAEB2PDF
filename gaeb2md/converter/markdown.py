"""Konvertiert ein GAEBProject in einen Markdown-String."""

from typing import List, Optional

from ..models import GAEBItem, GAEBProject


def _fmt_number(value: float, decimals: int = 3) -> str:
    """Zahl im deutschen Format formatieren (Komma als Dezimalzeichen)."""
    formatted = f"{value:.{decimals}f}"
    int_part, dec_part = formatted.split(".")
    # Tausender-Trenner (Punkt)
    chunks: List[str] = []
    while len(int_part) > 3:
        chunks.append(int_part[-3:])
        int_part = int_part[:-3]
    chunks.append(int_part)
    int_str = ".".join(reversed(chunks))
    return f"{int_str},{dec_part}"


def _fmt_currency(value: Optional[float]) -> str:
    if value is None:
        return ""
    return f"{_fmt_number(value, 2)} €"


def _flatten(items: List[GAEBItem], result: Optional[List[GAEBItem]] = None) -> List[GAEBItem]:
    """Baum-Struktur in flache Liste umwandeln (Tiefensuche)."""
    if result is None:
        result = []
    for item in items:
        result.append(item)
        if item.children:
            _flatten(item.children, result)
    return result


def _heading(level: int, oz: str, text: str) -> str:
    """Markdown-Überschrift der passenden Tiefe erzeugen."""
    # level=0 → ##, level=1 → ###, level=2 → ####, …
    depth = min(level + 2, 6)
    prefix = "#" * depth
    title = f"{oz} {text}".strip() if oz else text
    return f"{prefix} {title}"


def _render_item(item: GAEBItem, lines: List[str]) -> None:
    if item.item_type == "title":
        lines.append("")
        lines.append(_heading(item.level, item.oz, item.short_text))
        if item.long_text:
            lines.append("")
            lines.append(item.long_text)

    elif item.item_type == "position":
        lines.append("")
        heading_level = min(item.level + 2, 6)
        prefix = "#" * heading_level
        lines.append(f"{prefix} {item.oz} {item.short_text}".rstrip())

        if item.long_text:
            lines.append("")
            lines.append("**Langtext:**")
            lines.append("")
            for lt_line in item.long_text.splitlines():
                lines.append(lt_line)

        # Preistabelle nur wenn relevante Daten vorhanden
        has_qty = item.quantity is not None
        has_price = item.unit_price is not None or item.total_price is not None

        if has_qty or has_price:
            lines.append("")
            lines.append("| Menge | Einheit | EP | GP |")
            lines.append("|------:|---------|---:|---:|")
            qty_str = _fmt_number(item.quantity, 3) if item.quantity is not None else "—"
            unit_str = item.unit or "—"
            ep_str = _fmt_currency(item.unit_price) if item.unit_price is not None else "—"
            gp_str = _fmt_currency(item.total_price) if item.total_price is not None else "—"
            lines.append(f"| {qty_str} | {unit_str} | {ep_str} | {gp_str} |")

        lines.append("")
        lines.append("---")


def convert(project: GAEBProject) -> str:
    """GAEBProject als Markdown-String ausgeben."""
    lines: List[str] = []

    # Projekt-Header
    title = project.name or project.label or "Leistungsverzeichnis"
    lines.append(f"# {title}")

    if project.label and project.label != title:
        lines.append("")
        lines.append(f"_{project.label}_")

    if project.description:
        lines.append("")
        lines.append(project.description)

    lines.append("")
    lines.append("---")

    # Alle Items flach rendern (Baum wurde bereits beim Parsen aufgebaut)
    all_items = _flatten(project.items)
    for item in all_items:
        _render_item(item, lines)

    # Abschließende Leerzeile entfernen
    while lines and lines[-1] == "":
        lines.pop()

    return "\n".join(lines) + "\n"
