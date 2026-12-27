import os
from sys import exit
from time import sleep

import args.args_core as arg
from config.macro import *
from config.combat import ConfigCombat
from config.event_reset import ConfigEventReset
from config.expedition import ConfigExpedition
from config.general import ConfigGeneral
from config.passive_repair import ConfigPassiveRepair
from config.pvp import ConfigPvP
from config.quest import ConfigQuest
from config.factory import ConfigFactory
from config.scheduler import ConfigScheduler
from config.ship_rotation import ConfigShipRotation
from config.system import ConfigSystem, system_keys_only
from util.json_data import JsonData
from util.logger import Log
from util.template_file import load_user_json


class Config(object):
    cfg_path = None
    last_cfg_update_time = None
    general = None
    expedition = None
    pvp = None
    combat = None
    event_reset = None
    ship_rotation = None
    passive_repair = None
    quest = None
    factory = None
    scheduler = None
    system = None

    def __init__(self):
        Log.log_success("Initializing kcauto.")
        if arg.args.parsed_args.cfg_path:
            self.cfg_path = arg.args.parsed_args.cfg_path
        else:
            cfg_file = arg.args.parsed_args.cfg
            self.cfg_path = JsonData.create_path(f"configs|{cfg_file}.json")
        self.initialize_config()
        if not self.general:
            Log.log_error("Error loading config.")
            exit(1)

    def load_json(self, path):
        return JsonData.load_json(path)

    def initialize_config(self):
        update = False
        config_json = self.load_json(self.cfg_path)
        initial_load = True

        # Fix the user config before the system keys are added, as it may be written back
        self.compatibility_fix(config_json)
        try:
            config_json.update(system_keys_only(load_user_json(CONFIG_SYSTEM)))
        except (OSError, ValueError) as e:
            Log.log_error(f"Cannot read the system config: {e}")
            return False
        new_update_time = self._get_update_time()

        if self.general:
            initial_load = False
            if config_json != self.general._config:
                Log.log_msg("Changes detected from previous config load.")
            else:
                Log.log_debug_1("No change from previous config load.")
                self.last_cfg_update_time = new_update_time
                return False
        try:
            new_general = ConfigGeneral(config_json)
            new_expedition = ConfigExpedition(config_json)
            new_pvp = ConfigPvP(config_json)
            new_combat = ConfigCombat(config_json)
            new_event_reset = ConfigEventReset(config_json)
            new_ship_rotation = ConfigShipRotation(config_json)
            new_passive_repair = ConfigPassiveRepair(config_json)
            new_quest = ConfigQuest(config_json)
            new_factory = ConfigFactory(config_json)
            new_scheduler = ConfigScheduler(config_json)
            new_system = ConfigSystem(config_json)
            update = True
        except Exception as e:
            Log.log_error(e)

        if update:
            Log.log_success("Config successfully loaded.")
            if not initial_load:
                Log.log_success("Hot-reloading config in 3...")
                sleep(1)
                Log.log_success("2...")
                sleep(1)
                Log.log_success("1...")
                sleep(1)
            self.general = new_general
            self.expedition = new_expedition
            self.pvp = new_pvp
            self.combat = new_combat
            self.event_reset = new_event_reset
            self.ship_rotation = new_ship_rotation
            self.passive_repair = new_passive_repair
            self.quest = new_quest
            self.factory = new_factory
            self.scheduler = new_scheduler
            self.system = new_system
            self.last_cfg_update_time = new_update_time
            return True

    def compatibility_fix(self, current_config):
        """Check if the config is compatible with the current version of kcauto."""

        default_config = self.load_json(CONFIG_DEFAULT)

        write_back_needed = False
        for key in default_config:
            if key not in current_config:
                Log.log_error(
                    f"Missing item {key} in config, use value {default_config[key]} from default config."
                )
                current_config[key] = default_config[key]
                write_back_needed = True
        if write_back_needed:
            JsonData.dump_json(current_config, self.cfg_path)

        return True

    def _get_update_time(self):
        """Last modification times of the user config and the system config."""
        system_path = JsonData.create_path(CONFIG_SYSTEM)
        return (
            os.path.getmtime(self.cfg_path),
            os.path.getmtime(system_path) if os.path.exists(system_path) else None,
        )

    @property
    def config_changed(self):
        cfg_update_time = self._get_update_time()
        if cfg_update_time != self.last_cfg_update_time:
            Log.log_msg("Config last modification time changed.")
            return True
        return False

    def set_combat(self, obj):
        self.combat = obj


config = Config()
