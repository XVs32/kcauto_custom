import os

from config.config_base import ConfigBase

DEFAULT_RULES_FILE = "configs/ship_switcher_rules.json"


class ConfigShipSwitcher(ConfigBase):
    _enabled = False
    _rules_file = DEFAULT_RULES_FILE
    _profile = ""

    def __init__(self, config):
        super().__init__(config)
        self.enabled = config["ship_switcher.enabled"]
        # The two keys below are optional so that configs written before the
        # rule engine was introduced still load while the switcher is disabled.
        self.rules_file = self._get(
            config, "ship_switcher.rules_file", DEFAULT_RULES_FILE
        )
        self.profile = self._get(config, "ship_switcher.profile", "")

        if self.enabled:
            # "ship_switcher.slots" used to hold the per-slot rule strings. Those rules
            # are gone, so fail loudly instead of silently ignoring them.
            if self._get(config, "ship_switcher.slots", {}):
                raise ValueError(
                    "ship_switcher.slots is no longer supported. Write the rules in a "
                    "JSON file and set ship_switcher.rules_file and ship_switcher.profile."
                )
            self._validate_enabled()

    @staticmethod
    def _get(config, key, default):
        return config[key] if key in config else default

    def _validate_enabled(self):
        """Cheap checks only; the rules themselves are validated when the rule file is loaded."""
        if self.profile == "":
            raise ValueError(
                "ship_switcher.profile must name a profile of the rules file "
                "when the ship switcher is enabled."
            )
        if not os.path.isfile(self.rules_file):
            raise ValueError(
                f"ship_switcher.rules_file '{self.rules_file}' does not exist "
                "(relative paths are resolved from the working directory)."
            )

    @property
    def enabled(self):
        return self._enabled

    @enabled.setter
    def enabled(self, value):
        if type(value) is not bool:
            raise ValueError(
                "Specified value for ship switcher enabled is not a boolean."
            )
        self._enabled = value

    @property
    def rules_file(self):
        return self._rules_file

    @rules_file.setter
    def rules_file(self, value):
        if type(value) is not str or value.strip() == "":
            raise ValueError(
                "Specified value for ship switcher rules_file is not a non-empty string."
            )
        self._rules_file = value.strip()

    @property
    def profile(self):
        return self._profile

    @profile.setter
    def profile(self, value):
        if type(value) is not str:
            raise ValueError("Specified value for ship switcher profile is not a string.")
        self._profile = value.strip()
