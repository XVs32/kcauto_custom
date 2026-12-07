"""Loads the Ship Rotation profiles (the only part of this package that touches files).

The user's copy lives in ``configs/ship_rotation_profiles.json``. When it does not exist it is
created from ``template/configs/ship_rotation_profiles.json``, so later official updates to the
template never touch the user's file.
"""

from ship_rotation.engine import RuleSet, parse_rules
from util.json_data import JsonData
from util.logger import Log

# JsonData paths ('|' separates the folders)
PROFILES_FILE = "configs|ship_rotation_profiles.json"
TEMPLATE_PROFILES_FILE = "template|configs|ship_rotation_profiles.json"


def load_ruleset() -> RuleSet:
    """Read and validate every profile. Raises RuleError (a ValueError) or OSError on failure."""
    try:
        data = JsonData.load_json(PROFILES_FILE)
    except FileNotFoundError:
        Log.log_warn("ship_rotation_profiles.json not found, creating it from the template.")
        data = JsonData.load_json(TEMPLATE_PROFILES_FILE)
        JsonData.dump_json(data, PROFILES_FILE)
    return parse_rules(data)
