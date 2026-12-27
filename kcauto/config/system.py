from config.config_base import ConfigBase
from util.logger import Log

# key: (type, minimum, maximum, is a [min, max] range)
SYSTEM_KEYS = {
    "api.timeout": (float, 1, 600, False),
    "expedition.active_interval": (int, 1, 1440, False),
    "expedition.overnight_interval": (int, 1, 1440, False),
    "expedition.passive_interval": (int, 1, 1440, False),
    "expedition.switch_fail_cooldown": (int, 0, 1440, False),
    "fleet_switcher.retry": (int, 1, 10, False),
    "kca.click_timeout": (float, 1, 600, False),
    "kca.loop_interval": (float, 0, 600, False),
    "kca.operation_delay": (float, 0, 60, True),
    "kca.wait_timeout": (float, 1, 600, False),
    "log.keep_days": (int, 1, 36500, False),
    "quest.reset_delay": (int, 0, 59, True),
    "scheduler.random_delay": (int, 0, 1440, True),
}


def system_keys_only(system_json):
    """Drop the unknown keys, so that this file can never override the user config."""
    if not isinstance(system_json, dict):
        raise ValueError("the system config is not a json object.")
    for key in system_json:
        if key not in SYSTEM_KEYS:
            Log.log_warn(f"Unknown item {key} in system config, ignored.")
    return {key: system_json[key] for key in system_json if key in SYSTEM_KEYS}


class ConfigSystem(ConfigBase):
    """Settings for advanced users, read by key: ``cfg.config.system["log.keep_days"]``."""

    def __init__(self, config):
        super().__init__(config)
        self._values = {key: self._validate(key, config[key]) for key in SYSTEM_KEYS}

    def __getitem__(self, key):
        return self._values[key]

    @staticmethod
    def _validate(key, value):
        value_type, minimum, maximum, is_range = SYSTEM_KEYS[key]
        allowed = (int, float) if value_type is float else (int,)
        numbers = value if is_range else [value]
        if (
            not isinstance(numbers, list)
            or len(numbers) != (2 if is_range else 1)
            or any(type(n) not in allowed for n in numbers)
            or not all(minimum <= n <= maximum for n in numbers)
            or numbers != sorted(numbers)
        ):
            kind = "whole number" if value_type is int else "number"
            expected = f"[min, max] of {kind}s" if is_range else f"a {kind}"
            raise ValueError(
                f"Invalid {key} in system config: {value}. "
                f"Expected {expected} from {minimum} to {maximum}."
            )
        return value
