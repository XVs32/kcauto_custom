"""Builds the PlanContext of Ship Rotation from the live game state.

This is the only place that reads fleet / repair data for the rotation, so that the
ship_rotation package itself stays pure.
"""

import fleet.fleet_core as flt
import repair.repair_core as rep
import ship_switcher.ship_switcher_core as ssw
from ship_rotation.engine import PlanContext


def build_plan_context() -> PlanContext:
    """
    fleet: the ships of the active fleet, in slot order
    pool : every ship that can be selected (in-game ship list order): the ships of the active
           fleet, plus the ships that are neither in another fleet nor in a repair dock
    """
    fleet_ships = list(flt.fleets.fleets[flt.fleets.ACTIVE_FLEET_KEY][1].ships)
    active_ids = {s.production_id for s in fleet_ships}
    other_ids = {s.production_id for s in flt.fleets.ships_in_fleets} - active_ids
    repairing = set(rep.repair.ships_under_repair)

    pool = [
        s
        for s in ssw.ship_switcher.ships_in_list_order()
        if s.production_id in active_ids
        or (s.production_id not in other_ids and s.production_id not in repairing)
    ]
    return PlanContext(fleet_ships, pool, len(repairing))
