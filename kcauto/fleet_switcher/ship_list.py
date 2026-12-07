"""What a fleet has to hold: the input of ``FleetSwitcherCore.apply_ship_list``.

Whoever decides the ships (ship rotation today, perhaps the sortie later) builds one of these,
fleet_switcher only makes the fleet match it. Equipment is not part of it yet; when it is, it
belongs here (for instance an ``EquipmentPlan``) and not in extra arguments.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ships.ship import Ship


@dataclass(frozen=True)
class ShipList:
    fleet_id: int  # 1-based
    ships: tuple["Ship", ...]  # in slot order, no empty slots
