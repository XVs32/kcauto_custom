_千里之行，始於足下。_

---

## 主頁面 (Dashboard)

執行 `kcauto_cui` 後，你會看到主頁面：

![主頁面總覽（寬終端機：卡片在左、Log 在右）](assets/dashboard_overview_wide.png)
***主頁面總覽***

* 上方狀態列：kcauto 的狀態（停止 / 執行中 / 暫停），以及 kcauto 行程的 CPU、記憶體與運行時間
* 卡片：每個模組一張，顯示目前設定的簡短摘要
* Log：kcauto 的輸出
* 下方提示列：目前可以使用的按鍵

版面會依終端機大小自動調整：空間不夠時，Log 會移到卡片下方。

| | |
|---|---|
| ![窄終端機的主頁面（Log 隱藏 / Log 全螢幕）](assets/dashboard_overview_narrow.png) | ![窄終端機的 Log 全螢幕](assets/log_overview_narrow.png) |
***窄版主頁面***

### 操作方式

* 確認：`Enter` 鍵 / 滑鼠左鍵
* 取消：`Esc` 鍵 / 滑鼠右鍵
* 移動選項：`方向鍵`
* 暫停 / 繼續：空白鍵 (`Space`)

---

### 出擊 (Combat)

在卡片上按下 `Enter`（或用滑鼠點擊）即可開啟該卡片的編輯畫面。

![主頁面上的 Combat 卡片](assets/card_combat.png)

#### 手動出擊模式 (Manual sortie mode)

首先，在 sortie map 選擇要出擊的地圖，  
請注意：初學者指南中不提供 `auto` 模式。

![出擊地圖對話框](assets/card_combat_manual_sortie.png)

接著選擇你在艦隊Collection 遊戲內的編成記錄（選擇 `disable` 則代表直接使用當前艦隊）。

![編成記錄對話框](assets/card_combat_fleet_preset.png)

---

### 遠征 (Expedition)

![主頁面上的 Expedition 卡片](assets/card_expedition.png)

卡片上會顯示第 2 / 3 / 4 艦隊的遠征設定，以及 `auto assign`（自動分配）是否開啟。

首先，請先關閉 `auto assign`，初學者指南中不提供此功能。

![遠征編輯畫面：fleet preset 設為 disable](assets/card_expedition_set_fleets_assign_disable.png)

接著，選擇 **fleets 2 / 3 / 4 at once**（一次設定第 2 / 3 / 4 艦隊）。  
遠征組合位於 `.\data\expedition\expedition_preset.json`，  
請根據需求自行修改遠征 ID。
```
{
               #2(長距離練習航海)        #3(警備任務)     #6(防空射撃演習)
  "active":         [[2],                 [3],              [6]],
  "passive":      [[5],[21],[38]],
  "overnight":    [[11],[24],[38]],
  "user":  [[],[],[21]]
}
```

![遠征編輯畫面：「全部艦隊」那一列與它的對話框](assets/card_expedition_set_all_fleets.png)

---

#### 艦船輪替 (Ship rotation：明石維修 / nozaki farm)

在 ship rotation 卡片中，可以選擇開啟明石維修 / nozaki farm  
（此功能需要明石改 / nozaki 改才能使用）

![Ship rotation 卡片](assets/card_ship_rotation.png)
![Ship rotation 規則選擇](assets/card_ship_rotation_rule.png)

---

### 演習 (PVP)

用卡片上的開關開啟演習功能，再開啟編輯畫面，選擇遊戲內用於演習的編成記錄（或選擇 `disable`）。

![PVP 卡片](assets/card_pvp.png)
![PVP 編成記錄對話框](assets/card_pvp_fleet_preset.png)

---

### 排程器 (Scheduler)

![Scheduler 卡片](assets/card_scheduler.png)

#### 結束時間 (End time)
關閉 kcauto_custom 的時間。  
（請絕對不要 24 小時全天候運作 bot，後果自負，LOL）

![Scheduler 結束時間](assets/card_scheduler_end_time.png)

#### 出擊次數 (Sortie count)
達到指定的出擊次數後，kcauto_custom 就會停止出擊。

![Scheduler 出擊次數](assets/card_scheduler_sortie_count.png)

---

### 任務 (Quests)

![主頁面上的 Quest 卡片](assets/card_quest.png)

![任務對話框：分類分頁與頻率欄位](assets/card_quest_select.png)

* 在這裡可以選擇 kcauto_custom 要嘗試完成哪些任務

---

### 啟動 kcauto_custom

#### 第一次執行時，請從啟動畫面開始運行 kcauto

![???](assets/569605507.png)

選擇 Log 面板，並重新載入你的設定檔。

![聚焦在 Log 面板](assets/dashboard_focus_log.png)

![kcauto 執行中的主頁面：狀態列與 Log](assets/dashboard_startup.png)

你的設定會儲存在 `configs/config_cui.json`。

你在首次運行時可能會撞到以下錯誤：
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

這是因為 kcauto_custom 還沒從艦隊Collection 那裡取得所需的資料。  
只要在第一次運行後，你的 `data/temp` 資料夾裡有生成以下檔案，  
就可以直接重啟 kcauto_custom。

<img width="870" height="256" alt="image" src="https://github.com/user-attachments/assets/0be41038-5a54-4f44-a7e8-60657589a91c" />

***kcauto_custom 從艦隊Collection 取得的所有暫存檔***

~~***Windows 使用者請注意：***~~  
~~有回報指出 kcauto_custom 在 Windows 上使用 `chrome_driver` 模式時運作得不太順暢。~~  
~~如果你遇到滑鼠控制方面的問題，~~  
~~建議切換至 `direct_control` 模式。~~  

~~**設定方法：**~~  
~~1. 運行 kcauto_custom 一次~~  
~~2. 關閉 kcauto_custom~~  
~~3. 開啟 `configs/config_cui.json`~~  
~~4. 修改 `"general.interaction_mode": "chrome_driver",` => `"general.interaction_mode": "direct_control",`~~  
~~5. 存檔並關閉~~  

Windows 的滑鼠問題應已在最新版本中修復 (2026/07/28)。
