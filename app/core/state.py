import asyncio

from dataclasses import dataclass, field

@dataclass
class SearchState:
    count: int = 0
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
