"""Parser für GAEB 90 Dateien (.d81–.d85).

GAEB 90 ist ein zeilenbasiertes Fixed-Width-Format (ISO 8859-1 / CP1252).
Jede Zeile beginnt mit einem 2-stelligen Record-Typ-Code, gefolgt von
einer 6-stelligen OZ (Ordnungszahl) und den eigentlichen Daten.

Unterstützte Record-Typen:
  00  Datenträger-Kennsatz (Datei-Header)
  01  LV-Identifikation (Projektname)
  02  Abschnitt / Titel (Beginn)
  03  Abschnitt-Ende
  11  Positions-OZ
  12  Menge + Einheit
  13  EP + GP
  21  Kurztext Zeile 1
  22  Kurztext Folgezeile
  31  Langtext-Zeile
  99  Dateiende
"""

from typing import List, Optional

from ..models import GAEBItem, GAEBProject


def _safe_float(s: str) -> Optional[float]:
    s = s.strip().replace(",", ".")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _format_oz(raw_oz: str) -> str:
    """6-stellige OZ in lesbare Form konvertieren, z.B. '010020' → '01.020'."""
    raw = raw_oz.strip().zfill(6)
    # Heuristik: erste 2 Stellen = Abschnitt, nächste 4 = Position
    section = raw[:2].lstrip("0") or "0"
    pos = raw[2:].lstrip("0") or "0"
    if pos == "0":
        return section
    return f"{section}.{pos}"


def _read_lines(filepath: str) -> List[str]:
    for enc in ("iso-8859-1", "cp1252", "utf-8"):
        try:
            with open(filepath, "r", encoding=enc) as f:
                return f.readlines()
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Datei '{filepath}' konnte nicht gelesen werden (Encoding unbekannt).")


def parse(filepath: str) -> GAEBProject:
    """GAEB 90 Datei einlesen und als GAEBProject zurückgeben."""
    lines = _read_lines(filepath)
    project = GAEBProject()
    items: List[GAEBItem] = []
    current_item: Optional[GAEBItem] = None

    for line in lines:
        # Zeilenende entfernen, aber Länge prüfen
        raw = line.rstrip("\r\n")
        if len(raw) < 2:
            continue

        record_type = raw[:2]
        oz_raw = raw[2:8] if len(raw) >= 8 else ""
        data = raw[8:].strip() if len(raw) > 8 else ""

        if record_type == "00":
            # Datenträger-Header, kein Projektname hier
            pass

        elif record_type == "01":
            # LV-Identifikation: Projektname in den ersten ~40 Zeichen nach OZ
            project.name = data[:40].strip()

        elif record_type == "02":
            # Abschnitt / Titel
            oz = _format_oz(oz_raw)
            level = oz.count(".")  # Tiefe aus OZ-Punkten ableiten
            current_item = GAEBItem(
                oz=oz,
                item_type="title",
                short_text=data,
                level=level,
            )
            items.append(current_item)

        elif record_type == "03":
            # Abschnitt-Ende — keinen neuen Item anlegen, current_item schließen
            current_item = None

        elif record_type == "11":
            # Positions-OZ → neue Position
            oz = _format_oz(oz_raw)
            current_item = GAEBItem(
                oz=oz,
                item_type="position",
                short_text="",
                level=1,
            )
            items.append(current_item)

        elif record_type == "12" and current_item is not None:
            # Menge und Einheit: "<menge> <einheit>"
            parts = data.split(None, 1)
            if parts:
                current_item.quantity = _safe_float(parts[0])
            if len(parts) > 1:
                current_item.unit = parts[1].strip() or None

        elif record_type == "13" and current_item is not None:
            # EP und GP: "<ep> <gp>"
            parts = data.split(None, 1)
            if parts:
                current_item.unit_price = _safe_float(parts[0])
            if len(parts) > 1:
                current_item.total_price = _safe_float(parts[1])

        elif record_type == "21" and current_item is not None:
            # Kurztext erste Zeile
            current_item.short_text = data

        elif record_type in ("22", "23", "24", "25") and current_item is not None:
            # Kurztext Folgezeilen
            current_item.short_text = (current_item.short_text + " " + data).strip()

        elif record_type == "31" and current_item is not None:
            # Langtext-Zeile akkumulieren
            if current_item.long_text:
                current_item.long_text += "\n" + data
            else:
                current_item.long_text = data

        elif record_type == "99":
            break

    project.items = items
    return project
