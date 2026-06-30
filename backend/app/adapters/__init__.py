"""Source adapters and the name -> adapter registry."""

from __future__ import annotations

from .attackerkb import AttackerKBAdapter
from .base import Adapter, RawItem
from .exploitdb import ExploitDBAdapter
from .packetstorm import PacketStormAdapter

# Names match the dashboard's Source.name values exactly so health rows line up.
REGISTRY: dict[str, Adapter] = {
    ExploitDBAdapter.name: ExploitDBAdapter(),
    AttackerKBAdapter.name: AttackerKBAdapter(),
    PacketStormAdapter.name: PacketStormAdapter(),
}

__all__ = ["REGISTRY", "Adapter", "RawItem"]
