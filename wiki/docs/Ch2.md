_Journey of a thousand miles begins with single step._

---

## The dashboard

Run `kcauto_cui` and you will see the dashboard:

![Dashboard overview (wide terminal: cards on the left, log on the right)](assets/dashboard_overview_wide.png)
***A dashboard overview***

* Top bar: kcauto status (stopped / running / paused), CPU, memory and uptime of the kcauto process
* Cards: one box per module, each showing a short summary of its current settings
* Log: the output of kcauto
* Bottom bar: the keys you can use right now

Layout follows the size of your terminal: if there is not enough room, log sits below the cards.

| | |
|---|---|
| ![Dashboard in a narrow terminal (log hidden / full-screen log)](assets/dashboard_overview_narrow.png) | ![TODO-02 Dashboard in a narrow terminal (log hidden / full-screen log)](assets/log_overview_narrow.png) |
***Narrow ver dashboard***

### Controls

* Enter: `Enter` key / Mouse left click
* Cancel: `Esc` key / Mouse right click
* Move around: `Arrow` keys
* Pause / resume: `Space` key

---

### Combat

Press `Enter` (or click) on a card to open its editor.

![Combat card on the dashboard](assets/card_combat.png)

#### Manual sortie mode

First, in sortie map, select the map we are heading to,  
please be noted that `auto` mode is not available in beginner guide.

![Sortie map dialog](assets/card_combat_manual_sortie.png)

Then select your kancolle in-game fleet preset (select `disable` to use the current fleet).

![Fleet preset dialog](assets/card_combat_fleet_preset.png)

---

### Expedition

![Expedition card on the dashboard](assets/card_expedition.png)

The card shows the expedition set of fleet 2 / 3 / 4, and whether `auto assign` is on.

First, let's turn off `auto assign`, this is not available in beginner guide.

![Expedition editor: fleet preset set to disable](assets/card_expedition_set_fleets_assign_diable.png)

Next, select **fleets 2 / 3 / 4 at once**.
Expedition sets are locate in `.\data\expedition\expedition_preset.json`
You can change the expedition Id as needed.
```
{
               #2(長距離練習航海)        #3(警備任務)     #6(防空射撃演習)
  "active":         [[2],                 [3],              [6]],
  "passive":      [[5],[21],[38]],
  "overnight":    [[11],[24],[38]],
  "user":  [[],[],[21]]
}
```

![Expedition editor: the "all fleets" row and its dialog](assets/card_expedition_set_all_fleets.png)

---

#### Ship rotation (Akashi repair / nozaki farm)

In ship rotation card, you could choose to turn on akashi repair / nozaki farm
(you need an akashi kai / nokaki kai to use this)

![ship rotation card](assets/card_ship_rotation.png)
![ship rotation card rules select](assets/card_ship_rotation_rule.png)

---

### PVP

Turn pvp on with the switch on its card, then open the editor and select the kancolle in-game fleet preset for pvp (or `disable`).

![PVP card](assets/card_pvp.png)
![PVP preset dialog](assets/card_pvp_fleet_preset.png)

---

### Scheduler

![Scheduler card](assets/card_scheduler.png)

#### End time
The time to shutdown kcauto_custom.  
(you should never run kcauto_custom 7/24)

![Scheduler end time](assets/card_scheduler_end_time.png)

#### Sortie count
After the specified number of sorties, kcauto_custom will stop sortie.

![Scheduler sortie count](assets/card_scheduler_sortie_count.png)

---

### Quests

![Quest card on the dashboard](assets/card_quest.png)

![Quest dialog: category tabs and frequency columns](assets/card_quest_select.png)

* You can select what quest kcauto_custom will attempt to finish here

---

### Start kcauto_custom

#### On your first run, you would need to start kcauto in splash screen

![](assets/569605507.png)

Select log panel, and reload your config.

![Focus on log panel](assets/dashboard_focus_log.png)

![Dashboard with kcauto running: status bar and log](assets/dashboard_startup.png)

Your settings are saved in `configs/config_cui.json`.

You might get hit by the following error on the first run:
```java
[SUCCESS][2026-02-23 17:35:36] Initializing kcauto.
[DEBUG][2026-02-23 17:35:36] Loading data from 'configs/config_cui.json'.
[DEBUG][2026-02-23 17:35:36] Loading data from 'data/config/config_cui_template.json'.
[DEBUG][2026-02-23 17:35:36] Combat config init called
[DEBUG][2026-02-23 17:35:36] SET _sortie_map_read_only: {MapEnum(value)}
[DEBUG][2026-02-23 17:35:36] _repair_bucket_threshold set 500
[SUCCESS][2026-02-23 17:35:36] Config successfully loaded.
[DEBUG][2026-02-23 17:35:36] Loading data from 'data/temp/reinforce_general_category.json'.
[ERROR][2026-02-23 17:35:36] Reinforce equipment data not found, please start kcauto from splash screen
[ERROR][2026-02-23 17:35:36] [Errno 2] No such file or directory: 'data/temp/reinforce_general_category.json'
[DEBUG][2026-02-23 17:35:36] Loading data from 'data/temp/equipment_list.json'.
[ERROR][2026-02-23 17:35:36] Equipment data not found, please start kcauto from splash screen
[ERROR][2026-02-23 17:35:36] [Errno 2] No such file or directory: 'data/temp/equipment_list.json'
```

This is because kcauto_custom has never get the data it needs from kancolle.  
As long as your `data/temp` folder is fill with the following files after the first run,  
you are fine and can simply run kcauto_custom for second time.

<img width="870" height="256" alt="image" src="https://github.com/user-attachments/assets/0be41038-5a54-4f44-a7e8-60657589a91c" />

***All the temp files kcauto_custom acquire from kancolle***

