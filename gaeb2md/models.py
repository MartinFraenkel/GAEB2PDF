from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class GAEBItem:
    oz: str
    item_type: str  # 'title', 'position', 'note'
    short_text: str
    long_text: str = ""
    quantity: Optional[float] = None
    unit: Optional[str] = None
    unit_price: Optional[float] = None
    total_price: Optional[float] = None
    level: int = 0
    children: List[GAEBItem] = field(default_factory=list)


@dataclass
class GAEBProject:
    name: str = ""
    label: str = ""
    description: str = ""
    items: List[GAEBItem] = field(default_factory=list)
