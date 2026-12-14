_千里の行も一歩から。_

---

## ダッシュボード (Dashboard)

`kcauto_cui` を実行すると、ダッシュボードが表示されます：

![ダッシュボード全体（広いターミナル：左にカード、右にログ）](assets/dashboard_overview_wide.png)
***ダッシュボード全体***

* 上部バー：kcauto の状態（停止 / 実行中 / 一時停止）と、kcauto プロセスの CPU・メモリ・稼働時間
* カード：モジュールごとに 1 枚。現在の設定の概要が表示されます
* ログ：kcauto の出力
* 下部バー：現在使えるキー

レイアウトはターミナルのサイズに合わせて変わります。幅が足りない場合、ログはカードの下に表示されます。

| | |
|---|---|
| ![狭いターミナルのダッシュボード（ログ非表示 / ログ全画面）](assets/dashboard_overview_narrow.png) | ![狭いターミナルでのログ全画面表示](assets/log_overview_narrow.png) |
***狭い画面でのダッシュボード***

### 操作方法

* 決定：`Enter` キー / マウス左クリック
* キャンセル：`Esc` キー / マウス右クリック
* 移動：`矢印キー`
* 一時停止 / 再開：スペースキー (`Space`)

---

### 出撃 (Combat)

カード上で `Enter` を押す（またはクリックする）と、そのカードの編集画面が開きます。

![ダッシュボード上の Combat カード](assets/card_combat.png)

#### 手動出撃モード (Manual sortie mode)

まず、sortie map で出撃する海域を選択します。  
初心者ガイドでは `auto` モードは利用できませんのでご注意ください。

![出撃海域ダイアログ](assets/card_combat_manual_sortie.png)

次に、艦これゲーム内の編成記録を選択します  
（現在の艦隊をそのまま使用する場合は `disable` を選択）。

![編成記録ダイアログ](assets/card_combat_fleet_preset.png)

---

### 遠征 (Expedition)

![ダッシュボード上の Expedition カード](assets/card_expedition.png)

カードには、第 2 / 3 / 4 艦隊の遠征設定と、`auto assign`（自動編成）が有効かどうかが表示されます。

まず、`auto assign` をオフにします。初心者ガイドでは自動編成機能は利用できません。

![遠征編集画面：fleet preset を disable に設定](assets/card_expedition_set_fleets_assign_disable.png)

次に、**fleets 2 / 3 / 4 at once**（第 2 / 3 / 4 艦隊を一括設定）を選択します。  
遠征のプリセットは `.\data\expedition\expedition_preset.json` に配置されています。  
必要に応じて遠征 ID を変更できます。
```
{
               #2(長距離練習航海)        #3(警備任務)     #6(防空射撃演習)
  "active":         [[2],                 [3],              [6]],
  "passive":      [[5],[21],[38]],
  "overnight":    [[11],[24],[38]],
  "user":  [[],[],[21]]
}
```

![遠征編集画面：「全艦隊」の行とそのダイアログ](assets/card_expedition_set_all_fleets.png)

---

#### 艦船ローテーション (Ship rotation：明石修理 / nozaki farm)

ship rotation カードでは、明石修理 / nozaki farm を有効化できます  
（これを使用するには 明石改 / nozaki 改 が必要です）

![Ship rotation カード](assets/card_ship_rotation.png)
![Ship rotation ルール選択](assets/card_ship_rotation_rule.png)

---

### 演習 (PVP)

カードのスイッチで演習を有効にし、編集画面を開いて、演習用の艦これゲーム内編成記録を選択します（または `disable`）。

![PVP カード](assets/card_pvp.png)
![PVP 編成記録ダイアログ](assets/card_pvp_fleet_preset.png)

---

### スケジューラー (Scheduler)

![Scheduler カード](assets/card_scheduler.png)

#### 終了時間 (End time)
`kcauto_custom` を終了する時間。  
（`kcauto_custom` を 7/24 動かし続けるのはやめましょう）

![Scheduler 終了時間](assets/card_scheduler_end_time.png)

#### 出撃回数 (Sortie count)
指定した出撃回数に達すると、`kcauto_custom` は出撃を停止します。

![Scheduler 出撃回数](assets/card_scheduler_sortie_count.png)

---

### 任務 (Quests)

![ダッシュボード上の Quest カード](assets/card_quest.png)

![任務ダイアログ：カテゴリタブと頻度の列](assets/card_quest_select.png)

* ここで、`kcauto_custom` に実行させる任務を選択できます

---

### kcauto_custom の起動 (Start kcauto_custom)

#### 初回起動時は、スプラッシュ画面から kcauto を起動する必要があります

![???](assets/569605507.png)

ログパネルを選択し、設定ファイルを読み込みます。

![ログパネルにフォーカス](assets/dashboard_focus_log.png)

![kcauto 実行中のダッシュボード：ステータスバーとログ](assets/dashboard_startup.png)

設定は `configs/config_cui.json` に保存されます。

初回起動時には、このようなエラーが発生する場合があります：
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

これは `kcauto_custom` が艦これから必要なデータをまだ取得していないためです。  
初回起動後に `data/temp` フォルダに以下のファイルが生成されていれば、  
そのまま `kcauto_custom` を再起動してください。

<img width="870" height="256" alt="image" src="https://github.com/user-attachments/assets/0be41038-5a54-4f44-a7e8-60657589a91c" />

***`kcauto_custom` が艦これから取得したすべてのキャッシュファイル***

~~***Windows ゲーマーへ：***~~  
~~Windows 環境において `kcauto_custom` が `chrome_driver` モードで正常に動作しないとの報告があります。~~  
~~マウス操作に問題が発生する場合は、~~  
~~`direct_control` モードへの切り替えを推奨します。~~  

~~**手順：**~~  
~~1. `kcauto_custom` を 1回実行~~  
~~2. `kcauto_custom` を終了~~  
~~3. `configs/config_cui.json` を開く~~  
~~4. `"general.interaction_mode": "chrome_driver",` => `"general.interaction_mode": "direct_control",` に編集~~  
~~5. 保存して閉じる~~  

Windows のマウス問題は最新バージョンで修正済みです (2026/07/28)。
