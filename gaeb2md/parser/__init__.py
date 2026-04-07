"""Format-Erkennung und zentraler Parse-Einstiegspunkt."""

from pathlib import Path
from typing import Optional

from ..models import GAEBProject


_GAEB_XML_SUFFIXES = {".x81", ".x82", ".x83", ".x84", ".x85"}
_GAEB_90_SUFFIXES = {".d81", ".d82", ".d83", ".d84", ".d85"}


def detect_format(path: Path) -> Optional[str]:
    """Dateiformat anhand der Endung ermitteln; Fallback: XML-Header prüfen."""
    suffix = path.suffix.lower()
    if suffix in _GAEB_XML_SUFFIXES:
        return "xml"
    if suffix in _GAEB_90_SUFFIXES:
        return "gaeb90"

    # Fallback: erste Bytes lesen
    try:
        header = path.read_bytes()[:5]
        if header.startswith(b"<?xml") or header.startswith(b"\xef\xbb\xbf<"):
            return "xml"
    except OSError:
        pass

    return None


def parse(path: Path, fmt: str) -> GAEBProject:
    """GAEB-Datei einlesen und als GAEBProject zurückgeben."""
    if fmt == "xml":
        from .gaeb_xml import parse as _parse
    else:
        from .gaeb90 import parse as _parse  # type: ignore[assignment]
    return _parse(str(path))
