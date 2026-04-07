"""Parser für GAEB DA XML Dateien (.x81–.x85)."""

import xml.etree.ElementTree as ET
from typing import List, Optional, Tuple

from ..models import GAEBItem, GAEBProject


def _strip_ns(tag: str) -> str:
    """XML-Namespace aus Tag entfernen."""
    return tag.split("}")[-1] if "}" in tag else tag


def _find(element, local_name: str):
    """Erstes Kind-Element nach lokalem Namen finden (namespace-unabhängig)."""
    for child in element:
        if _strip_ns(child.tag) == local_name:
            return child
    return None


def _findall(element, local_name: str):
    """Alle Kind-Elemente nach lokalem Namen finden."""
    return [c for c in element if _strip_ns(c.tag) == local_name]


def _text(element, *path: str) -> str:
    """Entlang eines Pfades navigieren und einfachen Text zurückgeben."""
    current = element
    for name in path:
        current = _find(current, name)
        if current is None:
            return ""
    return (current.text or "").strip()


def _safe_float(value: str) -> Optional[float]:
    if not value:
        return None
    try:
        return float(value.replace(",", "."))
    except ValueError:
        return None


def _extract_text_from_html(element) -> str:
    """Plaintext aus HTML-formatiertem XML-Element extrahieren.

    GAEB DA XML speichert Texte als HTML in <p><span>-Strukturen.
    Diese Funktion sammelt alle Texte aus <span>-Elementen und
    trennt Absätze mit Leerzeilen.
    """
    if element is None:
        return ""

    paragraphs: List[str] = []
    for p in element.iter():
        if _strip_ns(p.tag) == "span":
            t = (p.text or "").strip()
            if t:
                paragraphs.append(t)

    # Zusammenhängende Spans mit Leerzeichen verbinden,
    # aber <p>-Grenzen als Zeilenumbruch behandeln ist durch
    # einfaches Zusammenfügen aller spans ausreichend für Kurztext.
    return " ".join(paragraphs).strip()


def _extract_paragraphs_from_html(element) -> str:
    """Mehrzeiligen Plaintext aus HTML-Element extrahieren.

    Gibt den Inhalt mit Zeilenumbrüchen je <p>-Element zurück.
    <br/> innerhalb von <span>-Elementen wird als Zeilenumbruch behandelt.
    """
    if element is None:
        return ""

    lines: List[str] = []
    for p in element.iter():
        if _strip_ns(p.tag) != "p":
            continue

        # Direkte Textknoten und Kind-Elemente traversieren
        p_parts: List[str] = []
        current_line_parts: List[str] = []

        direct = (p.text or "").strip()
        if direct:
            current_line_parts.append(direct)

        for child in p:
            child_tag = _strip_ns(child.tag)
            if child_tag == "br":
                # <br/> → aktuelle Zeile abschließen
                line = " ".join(current_line_parts).strip()
                p_parts.append(line)
                current_line_parts = []
                tail = (child.tail or "").strip()
                if tail:
                    current_line_parts.append(tail)
            elif child_tag == "span":
                t = (child.text or "").strip()
                if t:
                    current_line_parts.append(t)
                # <br/> innerhalb des span
                for sub in child:
                    if _strip_ns(sub.tag) == "br":
                        line = " ".join(current_line_parts).strip()
                        p_parts.append(line)
                        current_line_parts = []
                        tail = (sub.tail or "").strip()
                        if tail:
                            current_line_parts.append(tail)
                tail = (child.tail or "").strip()
                if tail:
                    current_line_parts.append(tail)

        if current_line_parts:
            p_parts.append(" ".join(current_line_parts).strip())

        # Alle Teilzeilen des <p> als einzelne Zeilen hinzufügen
        lines.extend(p_parts)

    # Leere Zeilen am Anfang/Ende entfernen, aber intern beibehalten
    result = "\n".join(lines).strip()
    return result


def _parse_description(desc_elem) -> Tuple[str, str]:
    """Kurz- und Langtext aus einem Description-Element extrahieren.

    Struktur in GAEB DA XML (neuere iTWO-Exporte):
      Description/CompleteText/OutlineText/OutlTxt/TextOutlTxt  → Kurztext
      Description/CompleteText/DetailTxt/Text                   → Langtext (HTML)
    """
    if desc_elem is None:
        return "", ""

    complete_text = _find(desc_elem, "CompleteText")
    if complete_text is None:
        return "", ""

    # --- Kurztext: OutlineText → OutlTxt → TextOutlTxt ---
    short_text = ""
    outline_container = _find(complete_text, "OutlineText")
    if outline_container is not None:
        outl_txt = _find(outline_container, "OutlTxt")
        if outl_txt is not None:
            text_outl = _find(outl_txt, "TextOutlTxt")
            short_text = _extract_text_from_html(text_outl)
        if not short_text:
            # Fallback: direkter Text in OutlineText
            short_text = _extract_text_from_html(outline_container)

    # --- Langtext: DetailTxt → Text (HTML) ---
    long_text = ""
    detail_txt = _find(complete_text, "DetailTxt")
    if detail_txt is not None:
        text_elem = _find(detail_txt, "Text")
        if text_elem is not None:
            long_text = _extract_paragraphs_from_html(text_elem)

    # Fallback: wenn kein Kurztext, ersten Satz des Langtexts nehmen
    if not short_text and long_text:
        first_line = long_text.splitlines()[0].strip()
        short_text = first_line[:120]

    return short_text, long_text


def _extract_lbltx(element) -> str:
    """LblTx-Element (HTML-formatierter Titel) aus einem BoQCtgy extrahieren."""
    lbl_tx = _find(element, "LblTx")
    if lbl_tx is not None:
        return _extract_text_from_html(lbl_tx)
    return ""


def _build_oz(parent_oz: str, rno_part: str) -> str:
    """OZ aus Eltern-OZ und aktuellem RNoPart zusammensetzen."""
    rno_part = rno_part.strip()
    if not parent_oz:
        return rno_part
    return f"{parent_oz}.{rno_part}"


def _parse_item(item_elem, oz: str, level: int) -> GAEBItem:
    """Ein einzelnes Item-Element zu GAEBItem konvertieren."""
    desc = _find(item_elem, "Description")
    short_text, long_text = _parse_description(desc)

    qty = _safe_float(_text(item_elem, "Qty"))
    qu = _text(item_elem, "QU") or None
    unit_price = (
        _safe_float(_text(item_elem, "UnitPrice"))
        or _safe_float(_text(item_elem, "UP"))
    )
    total_price = (
        _safe_float(_text(item_elem, "TotalPrice"))
        or _safe_float(_text(item_elem, "TP"))
    )

    return GAEBItem(
        oz=oz,
        item_type="position",
        short_text=short_text,
        long_text=long_text,
        quantity=qty,
        unit=qu,
        unit_price=unit_price,
        total_price=total_price,
        level=level,
    )


def _parse_body(body_elem, parent_oz: str, level: int) -> List[GAEBItem]:
    """BoQBody-Element rekursiv parsen."""
    items: List[GAEBItem] = []

    for child in body_elem:
        tag = _strip_ns(child.tag)

        if tag == "BoQCtgy":
            rno = child.get("RNoPart", "")
            oz = _build_oz(parent_oz, rno)
            short_text = _extract_lbltx(child)

            item = GAEBItem(
                oz=oz,
                item_type="title",
                short_text=short_text,
                level=level,
            )

            nested_body = _find(child, "BoQBody")
            if nested_body is not None:
                item.children = _parse_body(nested_body, oz, level + 1)

            items.append(item)

        elif tag == "Itemlist":
            # Positionen sind in <Itemlist><Item> verpackt
            for item_elem in _findall(child, "Item"):
                rno = item_elem.get("RNoPart", "")
                oz = _build_oz(parent_oz, rno)
                items.append(_parse_item(item_elem, oz, level))

        elif tag in ("BoQItem", "Item"):
            # Direkte Item-Elemente (andere Varianten)
            rno = child.get("RNoPart", "")
            oz = _build_oz(parent_oz, rno)
            items.append(_parse_item(child, oz, level))

    return items


def parse(filepath: str) -> GAEBProject:
    """GAEB DA XML Datei einlesen und als GAEBProject zurückgeben."""
    tree = ET.parse(filepath)
    root = tree.getroot()

    project = GAEBProject()

    # Projektname aus PrjInfo (bevorzugt) oder BoQInfo
    prj_info = _find(root, "PrjInfo")
    if prj_info is not None:
        project.name = _text(prj_info, "LblPrj") or _text(prj_info, "NamePrj")

    award = _find(root, "Award")
    if award is None:
        raise ValueError("Kein 'Award'-Element in der GAEB-XML-Datei gefunden.")

    boq = _find(award, "BoQ")
    if boq is None:
        raise ValueError("Kein 'BoQ'-Element gefunden.")

    boq_info = _find(boq, "BoQInfo")
    if boq_info is not None:
        lbl_boq = _text(boq_info, "LblBoQ")
        if not project.name:
            project.name = lbl_boq
        else:
            project.label = lbl_boq
        project.description = (
            _text(boq_info, "Descr")
            or _text(boq_info, "Description")
        )

    boq_body = _find(boq, "BoQBody")
    if boq_body is not None:
        project.items = _parse_body(boq_body, "", 0)

    return project
