from datetime import datetime, timedelta
from util.pyvisauto import Region

import api.api_core as api
import combat.combat_core as com
import pvp.pvp_core as pvp
import config.config_core as cfg
import fleet.fleet_core as flt
from fleet.fleet import Fleet
import fleet_switcher.fleet_switcher_core as fsw
import nav.nav as nav
import ships.ships_core as shp
import ships.equipment_core as equ
import stats.stats_core as sts
import util.kca as kca_u
from kca_enums.damage_states import DamageStateEnum
from kca_enums.kcsapi_paths import KCSAPIEnum
from kca_enums.fleet import FleetEnum
from util.kc_time import KCTime
from util.logger import Log


class RepairCore(object):
    complete_times = []
    ships_under_repair = []
    repair_end_times = {}
    docks_count = 0
    docks_available_count = 0
    current_repair_list_page = 1

    BUCKET_NOT_USED = 0
    BUCKET_USED = 1
    UNLOAD_NEEDED = 2

    def __init__(self):
        pass

    def goto(self):
        nav.navigate.to("repair")
        self.current_repair_list_page = 1

    @property
    def docks_are_available(self):
        self._clean_timers()
        if self.docks_available_count > 0:
            return True
        return False

    @property
    def can_conduct_repairs(self):
        if self.docks_are_available:
            if self.is_combat_repair_needed:
                return True
            if self.is_passive_repair_needed:
                if (
                    cfg.config.passive_repair.slots_to_reserve
                    >= self.docks_available_count
                ):
                    Log.log_debug_1(
                        f"Not enough docks ({self.docks_available_count}) without the reserve ({cfg.config.passive_repair.slots_to_reserve})."
                    )

                    return False
                return True
        return False

    @property
    def soonest_complete_time(self):
        self._clean_timers()
        sorted_timers = sorted(self.complete_times)
        if len(sorted_timers) == 0:
            Log.log_warn("kcauto thinks there are ships in repair, but there are none.")
            return 0
        else:
            return sorted_timers[0]

    def _clean_timers(self):
        # ships_under_repair will go out of sync with this until port check
        new_complete_times = []
        for timer in self.complete_times:
            if timer > datetime.now():
                new_complete_times.append(timer)
            else:
                self.docks_available_count += 1
        self.complete_times = new_complete_times

    def update_repair_data(self, data):
        Log.log_debug_1("Updating Repair data from API.")
        self.docks_count = 0
        self.docks_available_count = 0
        self.complete_times = []
        self.ships_under_repair = []
        self.repair_end_times = {}
        for dock_data in data:
            if dock_data["api_state"] > -1:
                self.docks_count += 1
            if dock_data["api_state"] == 0:
                self.docks_available_count += 1
            if dock_data["api_state"] == 1:
                complete_time = KCTime.convert_epoch(dock_data["api_complete_time"])
                self.complete_times.append(complete_time)
                self.ships_under_repair.append(dock_data["api_ship_id"])
                self.repair_end_times[dock_data["api_ship_id"]] = complete_time

    def repair_ships(self):
        repair_list = self._local_ships_sorted_by_repair
        idx_of_combat_ships = {}
        idx_of_passive_ships = {}

        count = 0
        in_equipment_page = False
        for idx, ship in enumerate(repair_list):
            if ship.production_id in self.ships_under_repair:
                continue

            if count >= self.docks_available_count:
                break

            elif ship in flt.fleets.combat_ships and (
                com.combat.enabled or pvp.pvp.enabled
            ):
                if ship.damage >= cfg.config.combat.repair_limit:
                    if not self._bucket_threshold():
                        if ship.has_equipment():
                            if not in_equipment_page:
                                in_equipment_page = True
                                equ.equipment.goto()

                            fsw.fleet_switcher.unload_ship(ship)

                    idx_of_combat_ships[idx] = ship
                    count += 1

            elif cfg.config.passive_repair.enabled:
                if (
                    count
                    >= self.docks_available_count
                    - cfg.config.passive_repair.slots_to_reserve
                ):
                    continue

                if ship.damage >= cfg.config.passive_repair.repair_threshold:
                    if ship not in flt.fleets.active_ships:
                        if ship.has_equipment() == True:
                            if in_equipment_page == False:
                                in_equipment_page = True
                                equ.equipment.goto()

                            fsw.fleet_switcher.unload_ship(ship)

                        idx_of_passive_ships[idx] = ship
                        count += 1

        if count > 0:
            self.goto()

        while self.can_conduct_repairs:
            if len(idx_of_combat_ships) + len(idx_of_passive_ships) == 0:
                Log.log_debug_1("No combat or passive ships to repair.")
                return False
            Log.log_debug_1(f"Combat repair index: {idx_of_combat_ships.keys()}")
            Log.log_debug_1(f"Passive repair index: {idx_of_passive_ships.keys()}")

            idx, ship, context = self._select_idx_and_ship(
                idx_of_combat_ships, idx_of_passive_ships
            )

            status = None
            while True:
                self._select_dock()
                self._check_repair_sort()
                self._select_ship(idx, ship)

                status = self._start_repair(ship, context)

                if idx in idx_of_combat_ships:
                    com.combat.set_next_sortie_time(
                        idx_of_combat_ships[idx].repair_time_delta
                    )
                    del idx_of_combat_ships[idx]
                elif idx in idx_of_passive_ships:
                    del idx_of_passive_ships[idx]

                if status == self.BUCKET_USED:
                    ship.repair()
                    idx_of_combat_ships = self._shift_idx_list_based_on_idx(
                        idx_of_combat_ships, idx
                    )
                    idx_of_passive_ships = self._shift_idx_list_based_on_idx(
                        idx_of_passive_ships, idx
                    )
                    sts.stats.repair.buckets_used += 1

                kca_u.kca.wait("left", "nav|side_menu_home.png")
                kca_u.kca.sleep(0.5)
                break

    def bucket_fleet_under_repair(self, ship_ids=None):
        """
        Use buckets on ships that are already being repaired in a dock, so the
        fleet can sortie right away.

        Only ships that qualify get a bucket (eligible ship, damage >=
        repair_limit, remaining time over the repair time limit, bucket stock
        over the threshold). Other ships in the docks, such as passive repair
        ones, are left alone: the dock of each target is found from the order
        of the docks, and nothing is clicked if the bucket buttons on screen
        do not match the docks in use.

        Args:
            ship_ids (iterable of int, optional): production ids of the ships
                that may be bucketed, defaults to the current combat fleet ships

        Returns:
            bool: True if at least one bucket was used
        """
        if ship_ids is None:
            ship_ids = [ship.production_id for ship in flt.fleets.combat_ships]
        eligible_ids = set(ship_ids)

        if not self._bucket_threshold():
            Log.log_msg(
                f"Not using bucket: stock {sts.stats.rsc.bucket} is not above "
                f"the threshold {cfg.config.combat.repair_bucket_threshold}."
            )
            return False

        docked_ships = [
            ship
            for ship in shp.ships.ship_pool.values()
            if ship.production_id in self.ships_under_repair
        ]
        if len(docked_ships) == 0:
            Log.log_msg("Not using bucket: no ship found in the repair docks.")
            return False

        repair_timelimit = timedelta(
            hours=cfg.config.combat.repair_timelimit_hours,
            minutes=cfg.config.combat.repair_timelimit_minutes,
        )
        targets = []
        for ship in docked_ships:
            remaining = self._remaining_repair_time(ship)
            if ship.production_id not in eligible_ids:
                continue  # e.g. a passive repair ship, leave it alone
            if ship.damage < cfg.config.combat.repair_limit:
                reason = (
                    f"damage {ship.damage.display_name} is below the repair limit "
                    f"{cfg.config.combat.repair_limit.display_name}"
                )
            elif not self._ship_needs_bucket(ship, remaining):
                reason = (
                    f"{KCTime.timedelta_to_str(remaining)} left is within the "
                    f"repair time limit {KCTime.timedelta_to_str(repair_timelimit)}"
                )
            else:
                targets.append(ship)
                continue
            Log.log_msg(f"Not using bucket on {ship.name}: {reason}.")

        if len(targets) == 0:
            Log.log_msg("Not using bucket: no ship in the docks qualifies.")
            return False

        self.goto()
        # production ids of the ships in the docks, in dock order (top to
        # bottom on screen), kept up to date as docks are emptied
        occupied_docks = list(self.ships_under_repair)
        buckets_left = sts.stats.rsc.bucket
        used = 0
        for ship in targets:
            if buckets_left <= cfg.config.combat.repair_bucket_threshold:
                Log.log_debug_1("Bucket threshold reached, stop using buckets.")
                break
            dock_idx = occupied_docks.index(ship.production_id)
            Log.log_msg(
                f"Using bucket on {ship.name} under repair "
                f"({KCTime.timedelta_to_str(self._remaining_repair_time(ship))} left)."
            )
            if not self._use_bucket_on_dock(dock_idx, len(occupied_docks)):
                break
            occupied_docks.pop(dock_idx)
            ship.repair()
            buckets_left -= 1
            used += 1
            sts.stats.repair.buckets_used += 1

        if used > 0:
            kca_u.kca.wait("left", "nav|side_menu_home.png")
            kca_u.kca.sleep(0.5)
        return used > 0

    @staticmethod
    def _match_top(match):
        """Vertical position of an image match, None if it cannot be read."""
        for attr in ("y", "top"):
            value = getattr(match, attr, None)
            if isinstance(value, (int, float)):
                return value
        return None

    def _use_bucket_on_dock(self, dock_idx, occupied_count):
        """
        Click the bucket button of one dock, then confirm.

        Args:
            dock_idx (int): position of the dock among the docks in use, from
                the top of the screen, starting at 0
            occupied_count (int): how many docks are in use right now
        """
        kca_u.kca.r["top"].hover()
        buttons = kca_u.kca.find_all("left", "repair|use_bucket.png")
        tops = [self._match_top(button) for button in buttons]
        if None not in tops:
            buttons = [button for _, button in sorted(zip(tops, buttons), key=lambda x: x[0])]

        if len(buttons) != occupied_count:
            Log.log_warn(
                f"Found {len(buttons)} bucket buttons but {occupied_count} docks "
                "are in use, not clicking to avoid using a bucket on the wrong ship."
            )
            return False

        kca_u.kca.click(buttons[dock_idx])
        kca_u.kca.r["top"].hover()
        kca_u.kca.wait_and_click("lower", "repair|repair_confirm_2.png")
        kca_u.kca.r["top"].hover()
        api.api.update_from_api({KCSAPIEnum.REPAIR_DOCKS}, timeout=5)
        kca_u.kca.sleep(1)
        return True

    def _select_idx_and_ship(self, idx_of_combat_ships, idx_of_passive_ships):
        if len(idx_of_combat_ships) > 0:
            idx = list(idx_of_combat_ships.keys())[0]
            ship = idx_of_combat_ships.pop(idx)
            return (idx, ship, "combat")
        if len(idx_of_passive_ships) > 0:
            idx = list(idx_of_passive_ships.keys())[0]
            ship = idx_of_passive_ships.pop(idx)
            return (idx, ship, "passive")

    def _shift_idx_list_based_on_idx(self, idx_list, idx):
        new_idx_list = {}
        for lidx in idx_list:
            if lidx > idx:
                new_idx_list[lidx - 1] = idx_list[lidx]
            else:
                new_idx_list[lidx] = idx_list[lidx]
        return new_idx_list

    def _select_dock(self):
        kca_u.kca.wait_and_click("left", "repair|empty_dock.png")
        kca_u.kca.sleep(1)

    def _check_repair_sort(self):
        if not kca_u.kca.exists("upper_right", "repair|repairlist_icon.png"):
            Log.log_msg("Changing repair list sort.")
            sort_button = Region(1125, 155, 58, 26)
            while not kca_u.kca.exists("upper_right", "repair|repairlist_icon.png"):
                sort_button.click()

    def _select_ship(self, idx, ship):
        page = (idx // 10) + 1 if idx > 9 else 1
        Log.log_msg(f"Selecting lvl{ship.level} {ship.name} (pg{page}#{idx}).")
        if page > 1:
            tot_pages = shp.ships.ship_count // 10
            nav.navigate_list.to_page(
                tot_pages,
                self.current_repair_list_page,
                page,
                nav.navigate_list.OP_MODE_REPAIR,
            )
            self.current_repair_list_page = page
        repair_list_region = Region(596, 187 + (idx % 10 * 48), 500, 31)
        kca_u.kca.click(repair_list_region)
        kca_u.kca.r["top"].hover()
        kca_u.kca.wait("right", "repair|repair_confirm_1.png")

    def _start_repair(self, ship, context):
        status = self.BUCKET_NOT_USED
        Log.log_msg(
            f"Ship repair time of {KCTime.timedelta_to_str(ship.repair_time_delta)}."
        )
        if (
            context == "combat"
            and self._ship_needs_bucket(ship)
            and self._bucket_threshold()
        ):
            Log.log_msg("Using bucket to repair.")
            kca_u.kca.click_existing("right", "repair|bucket_switch.png", cached=True)
            status = self.BUCKET_USED

        kca_u.kca.click_existing("right", "repair|repair_confirm_1.png", cached=True)
        kca_u.kca.r["top"].hover()
        kca_u.kca.wait_and_click("lower", "repair|repair_confirm_2.png")
        kca_u.kca.r["top"].hover()
        api.api.update_from_api({KCSAPIEnum.REPAIR_DOCKS})
        sts.stats.repair.repairs_done += 1
        if context == "passive":
            sts.stats.repair.passive_repairs_done += 1
        return status

    def _ship_needs_bucket(self, ship, repair_time=None):
        repair_timelimit = timedelta(
            hours=cfg.config.combat.repair_timelimit_hours,
            minutes=cfg.config.combat.repair_timelimit_minutes,
        )
        if repair_time is None:
            repair_time = ship.repair_time_delta
        if repair_time > repair_timelimit:
            return True
        return False

    def _remaining_repair_time(self, ship):
        """
        Time left on a ship that is already in a repair dock.
        Falls back to the ship's full repair time if the dock data is missing.
        """
        end_time = self.repair_end_times.get(ship.production_id)
        if end_time is None:
            return ship.repair_time_delta
        return max(end_time - datetime.now(), timedelta(0))

    def _bucket_threshold(self):
        if sts.stats.rsc.bucket > cfg.config.combat.repair_bucket_threshold:
            Log.log_debug_1(f"bucket threshold pass")
            return True
        else:
            Log.log_debug_1(f"bucket threshold fail")
            return False

    @property
    def _local_ships_sorted_by_repair(self):
        return sorted(
            shp.ships.ship_pool.values(),
            key=lambda ship: (ship.hp_p, ship.sort_id, ship.production_id),
        )

    @property
    def is_combat_repair_needed(self):
        if com.combat.enabled or pvp.pvp.enabled:
            # @todo this function do not know if combat fleet or pvp fleet needs repair

            for fleet in flt.fleets.combat_fleets:
                if fleet.under_repair:
                    return False
                if fleet.needs_repair:
                    return True
        return False

    @property
    def is_passive_repair_needed(self):
        if cfg.config.passive_repair.enabled:
            for id in shp.ships.ship_pool:
                if shp.ships.ship_pool[id].production_id in self.ships_under_repair:
                    continue
                if (
                    shp.ships.ship_pool[id].damage
                    >= cfg.config.passive_repair.repair_threshold
                ):
                    if shp.ships.ship_pool[id] not in flt.fleets.active_ships:
                        return True
        return False


repair = RepairCore()
