"""
Ship Switcher rule engine (pure logic: no GUI and no other kcauto modules, so it can be tested alone).

Pipeline:  JSON rules --parse--> Profile --plan(ctx)--> target fleet (compact list)
                                         --diff(current, target)--> GUI actions to execute

See RULES_GUIDE.md for the full description. Summary of the JSON format:

{
  "<profile name>": [                          # a profile is a list of variants
    {                                          # first variant whose "when" holds wins; no "when" = default
      "name": "optional, used in logs",
      "when": <fleet condition>,
      "slots": {                               # key: "1" / "2-6" / "3,4"
        "1": {
          "required": true,                    # no suitable ship -> abort the whole switch
          "from": "any" | "fleet" | "port",    # candidate source, default "any"
          "where": <ship condition>,           # default: everything matches
          "order_by": [{"by": "production_id", "order": "asc"}],  # default: in-game list order
          "prefer_current": true               # keep the current ship if it already matches "where"
        }
      }
    }
  ]
}
Slots not listed keep their current ship. A fleet cannot have holes: empty slots are filled
by the ships behind them (the target fleet is compacted).

Ship condition:  {"all":[..]} {"any":[..]} {"not":{..}} {"field":"morale","op":"<=","value":53}
  field: level morale damage ship_type ship_id production_id locked ringed name
  damage / ship_type values are DamageStateEnum / ShipTypeEnum member names (case-insensitive) or numbers
  ship_id is Ship.api_id (master ship id); ship_type supports only == != in not_in
  op   : < <= > >= == != in not_in
Fleet condition: all/any/not, plus
                 {"fleet":"repairing_count","op":"<=","value":4}      ships in the repair docks
                 {"fleet":"has_ship","from":"fleet","where":<ship condition>}
                 {"fleet":"count","from":"any","where":<ship condition>,"op":"<=","value":4}
                                                                      how many selectable ships match
"""
import json
import operator
from dataclasses import dataclass, field as dc_field
from enum import Enum
from typing import TYPE_CHECKING, Callable, Optional

from kca_enums.damage_states import DamageStateEnum
from kca_enums.ship_types import ShipTypeEnum

if TYPE_CHECKING:  # type hints only; the engine reads Ship attributes by duck typing
    from ships.ship import Ship


class RuleError(ValueError):
    pass


def _plain(v):
    return v.value if isinstance(v, Enum) else v


# Field name -> getter on a Ship. Ship.api_id is the master ship id (api_mst_ship.api_id, i.e.
# "api_ship_id" in owned-ship data); it differs between remodel forms.
FIELDS = {
    "level": lambda s: s.level,
    "morale": lambda s: s.morale,
    "damage": lambda s: _plain(s.damage),
    "ship_type": lambda s: _plain(s.ship_type),
    "ship_id": lambda s: s.api_id,
    "production_id": lambda s: s.production_id,
    "locked": lambda s: bool(s.locked),
    "ringed": lambda s: bool(s.ringed),
    "name": lambda s: s.name,
}

OPS = {
    "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge,
    "==": operator.eq, "!=": operator.ne,
    "in": lambda a, b: a in b, "not_in": lambda a, b: a not in b,
}

SOURCES = ("any", "fleet", "port")


# ───────────────────────── context ─────────────────────────
class PlanContext:
    """
    fleet: ships currently in the active fleet, in slot order
    pool : selectable ships, already sorted in the in-game ship list order. Must contain the
           ships of `fleet`, and must exclude ships in other fleets and ships under repair
    """

    def __init__(self, fleet: "list[Ship]", pool: "list[Ship]", repairing_count: int):
        self.fleet = list(fleet)
        self.pool = list(pool)
        self.repairing_count = repairing_count
        self._index = {s.production_id: i for i, s in enumerate(self.pool)}
        fleet_ids = {s.production_id for s in self.fleet}
        self.port = [s for s in self.pool if s.production_id not in fleet_ids]

    def index(self, ship):
        return self._index.get(ship.production_id, 10 ** 9)

    def candidates(self, source):
        if source == "fleet":
            return sorted(self.fleet, key=self.index)
        if source == "port":
            return list(self.port)
        return list(self.pool)


# ───────────────────────── condition compiler ─────────────────────────
# Fields whose values are written as enum member names (case-insensitive) or as numbers.
FIELD_ENUMS = {"damage": DamageStateEnum, "ship_type": ShipTypeEnum}
# Enums without a meaningful order only support these operators.
EQUALITY_OPS = ("==", "!=", "in", "not_in")
EQUALITY_ONLY_FIELDS = ("ship_type",)


def _enum_value(enum_cls, v, path):
    if isinstance(v, str):
        try:
            return enum_cls[v.upper()].value
        except KeyError:
            valid = [m.name.lower() for m in enum_cls]
            raise RuleError(f"{path}: unknown {enum_cls.__name__} member '{v}'; valid: {valid}")
    return int(v)


def _cmp_parts(node, path):
    op = node.get("op", "==")
    if op not in OPS:
        raise RuleError(f"{path}: unknown op '{op}'")
    if "value" not in node:
        raise RuleError(f"{path}: missing 'value'")
    return OPS[op], op, node["value"]


def compile_cond(node, fleet_level=False, path="$"):
    """Return fn(ctx, ship) -> bool. When fleet_level is True, ship is None."""
    if not isinstance(node, dict):
        raise RuleError(f"{path}: condition must be an object")

    if "all" in node or "any" in node:
        key = "all" if "all" in node else "any"
        fns = [compile_cond(n, fleet_level, f"{path}.{key}[{i}]")
               for i, n in enumerate(node[key])]
        agg = all if key == "all" else any
        return lambda c, s: agg(f(c, s) for f in fns)

    if "not" in node:
        inner = compile_cond(node["not"], fleet_level, f"{path}.not")
        return lambda c, s: not inner(c, s)

    if "field" in node:
        if fleet_level:
            raise RuleError(f"{path}: ship field condition not allowed here")
        fname = node["field"]
        if fname not in FIELDS:
            raise RuleError(f"{path}: unknown field '{fname}'")
        fn, op, value = _cmp_parts(node, path)
        if fname in EQUALITY_ONLY_FIELDS and op not in EQUALITY_OPS:
            raise RuleError(f"{path}: field '{fname}' only supports {list(EQUALITY_OPS)}")
        enum_cls = FIELD_ENUMS.get(fname)
        if enum_cls is not None:
            value = ([_enum_value(enum_cls, v, path) for v in value]
                     if isinstance(value, list) else _enum_value(enum_cls, value, path))
        if op in ("in", "not_in") and not isinstance(value, list):
            raise RuleError(f"{path}: '{op}' needs a list value")
        getter = FIELDS[fname]
        return lambda c, s: fn(getter(s), value)

    if "fleet" in node:
        if not fleet_level:
            raise RuleError(f"{path}: fleet condition not allowed in a ship condition")
        metric = node["fleet"]
        if metric == "repairing_count":
            fn, _, value = _cmp_parts(node, path)
            return lambda c, s: fn(c.repairing_count, value)
        if metric == "has_ship":
            src = node.get("from", "fleet")
            if src not in SOURCES:
                raise RuleError(f"{path}: bad 'from' '{src}'")
            where = compile_cond(node.get("where", {"all": []}), False, f"{path}.where")
            return lambda c, s: any(where(c, x) for x in c.candidates(src))
        if metric == "count":
            fn, _, value = _cmp_parts(node, path)
            src = node.get("from", "any")
            if src not in SOURCES:
                raise RuleError(f"{path}: bad 'from' '{src}'")
            where = compile_cond(node.get("where", {"all": []}), False, f"{path}.where")
            return lambda c, s: fn(sum(1 for x in c.candidates(src) if where(c, x)), value)
        raise RuleError(f"{path}: unknown fleet metric '{metric}'")

    raise RuleError(f"{path}: unrecognised condition {sorted(node)}")


# ───────────────────────── rule model ─────────────────────────
@dataclass
class SlotSpec:
    required: bool = False
    source: str = "any"
    where: Callable = lambda c, s: True
    order_by: list = dc_field(default_factory=list)   # [(getter, reverse)]
    prefer_current: bool = False


@dataclass
class Variant:
    name: str
    when: Optional[Callable]
    slots: dict


@dataclass
class RuleSet:
    profiles: dict   # profile name -> list[Variant]

    def get(self, name):
        if name not in self.profiles:
            raise RuleError(f"profile '{name}' not found; available: {list(self.profiles)}")
        return self.profiles[name]


def _expand_slot_keys(key, path):
    slots = []
    try:
        for part in str(key).split(","):
            if "-" in part:
                a, b = part.split("-")
                slots.extend(range(int(a), int(b) + 1))
            else:
                slots.append(int(part))
    except ValueError:
        raise RuleError(f"{path}: bad slot key '{key}'")
    if any(s < 1 or s > 7 for s in slots):
        raise RuleError(f"{path}: slot out of range in '{key}'")
    return slots


def _compile_slot(node, path):
    spec = SlotSpec(required=bool(node.get("required", False)),
                    prefer_current=bool(node.get("prefer_current", False)))
    spec.source = node.get("from", "any")
    if spec.source not in SOURCES:
        raise RuleError(f"{path}: bad 'from' '{spec.source}'")
    if "where" in node:
        spec.where = compile_cond(node["where"], False, f"{path}.where")
    for i, o in enumerate(node.get("order_by", [])):
        by, order = o.get("by"), o.get("order", "asc")
        if by not in FIELDS or order not in ("asc", "desc"):
            raise RuleError(f"{path}.order_by[{i}]: invalid")
        spec.order_by.append((FIELDS[by], order == "desc"))
    return spec


def parse_rules(data):
    if not isinstance(data, dict):
        raise RuleError("top level must be an object of {profile name: [variants]}")
    profiles = {}
    for pname, vlist in data.items():
        if not isinstance(vlist, list) or not vlist:
            raise RuleError(f"{pname}: a profile must be a non-empty list of variants")
        variants = []
        for vi, vnode in enumerate(vlist):
            vpath = f"{pname}[{vi}]"
            when = (compile_cond(vnode["when"], True, f"{vpath}.when")
                    if "when" in vnode else None)
            slots = {}
            for key, snode in vnode.get("slots", {}).items():
                for sid in _expand_slot_keys(key, vpath):
                    slots[sid] = _compile_slot(snode, f"{vpath}.slots.{key}")
            variants.append(Variant(vnode.get("name", f"variant{vi}"), when, slots))
        profiles[pname] = variants
    return RuleSet(profiles)


def load_rules(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return parse_rules(json.load(f))
    except json.JSONDecodeError as e:
        raise RuleError(f"{path}: invalid JSON ({e})")


# ───────────────────────── planner ─────────────────────────
def _ordered(cands, spec, ctx):
    out = sorted(cands, key=ctx.index)               # base order = in-game ship list order
    for getter, reverse in reversed(spec.order_by):  # sort is stable: apply from the least to the most significant key
        out.sort(key=getter, reverse=reverse)
    return out


def _pick(spec, cur, ctx, used):
    if (spec.prefer_current and cur is not None and spec.source != "port"
            and cur.production_id not in used and spec.where(ctx, cur)):
        return cur
    for s in _ordered(ctx.candidates(spec.source), spec, ctx):
        if s.production_id not in used and spec.where(ctx, s):
            return s
    return None


def plan(variants, ctx, max_slots=6):
    """
    Return (variant_name, target).
    target is the compacted target fleet list. None means "do nothing this time"
    (no variant matched, or a required slot could not be filled).
    """
    variant = next((v for v in variants
                    if v.when is None or v.when(ctx, None)), None)
    if variant is None:
        return None, None

    used, target = set(), []
    for slot in range(1, max_slots + 1):
        spec = variant.slots.get(slot)
        cur = ctx.fleet[slot - 1] if slot <= len(ctx.fleet) else None
        if spec is None:
            ship = cur if cur is not None and cur.production_id not in used else None
        else:
            ship = _pick(spec, cur, ctx, used)
            if ship is None and spec.required:
                return variant.name, None
        if ship is not None:
            used.add(ship.production_id)
            target.append(ship)
    return variant.name, target


@dataclass
class Action:
    slot: int          # 1-based
    ship: object       # None = remove the ship in this slot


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
