"""Pure helper: the GUI actions that turn the current fleet into a target fleet."""

from dataclasses import dataclass


@dataclass
class Action:
    slot: int  # 1-based
    ship: object  # None = remove the ship in this slot


def diff(current, target):
    """
    Minimal action list that turns `current` into `target`, simulating the game's behaviour:
      - choosing a ship that is in another slot of the same fleet = swap the two slots
      - choosing a ship that is not in the fleet = replace that slot / append at the end
      - removing a slot = the ships behind it move forward
    """
    cur, actions = list(current), []
    for i, want in enumerate(target):
        if i < len(cur) and cur[i].production_id == want.production_id:
            continue
        ids = [s.production_id for s in cur]
        if want.production_id in ids:
            j = ids.index(want.production_id)
            cur[i], cur[j] = cur[j], cur[i]
        elif i < len(cur):
            cur[i] = want
        else:
            cur.append(want)
        actions.append(Action(i + 1, want))
    while len(cur) > len(target):
        actions.append(Action(len(target) + 1, None))
        cur.pop(len(target))
    return actions
