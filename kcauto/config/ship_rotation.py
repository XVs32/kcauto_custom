from config.config_base import ConfigBase


class ConfigShipRotation(ConfigBase):
    _enabled = False
    _profile = ""

    def __init__(self, config):
        super().__init__(config)
        self.enabled = config["ship_rotation.enabled"]
        self.profile = config["ship_rotation.profile"]

        # Whether the profile exists in configs/ship_rotation_profiles.json is checked
        # when the profiles are loaded (fleet_switcher logs an error and does nothing).
        if self.enabled and self.profile == "":
            raise ValueError(
                "ship_rotation.profile must name a profile of ship_rotation_profiles.json "
                "when ship rotation is enabled."
            )

    @property
    def enabled(self):
        return self._enabled

    @enabled.setter
    def enabled(self, value):
        if type(value) is not bool:
            raise ValueError(
                "Specified value for ship rotation enabled is not a boolean."
            )
        self._enabled = value

    @property
    def profile(self):
        return self._profile

    @profile.setter
    def profile(self, value):
        if type(value) is not str:
            raise ValueError("Specified value for ship rotation profile is not a string.")
        self._profile = value.strip()
