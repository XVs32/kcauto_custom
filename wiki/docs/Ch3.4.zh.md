_善用器者，先審其適。_

---

## 概要 -- `Factory module` (工廠模組)

**Factory module 自動幫你處理每日的開發與建造。樸實無華。**

為了確保提督在開啟它之前確實有做好相關設定，工廠模組**預設是關閉的**。


![帶有 ON/OFF 開關的 Factory 卡片](assets/card_factory.png)

***啟用工廠模組***

---

## 工廠配方 (Factory recipe)

玩家能分別設定建造（`build`）與開發（`develop`）所要使用的配方（Recipe）以及秘書艦。

![Factory 編輯畫面](assets/card_factory_editor.png)

---

## 設定配方 (Setting the recipe)

選擇 `construction recipe`（或 `develop recipe`）並按下 `Enter`。

![配方對話框](assets/card_factory_recipe.png)

* `方向鍵`：選擇資源（fuel / ammo / steel / bauxite），按 `Enter` 編輯
* 編輯數字時：`←` `→` 切換位數，`↑` `↓` 捲動數字，`Enter` 確認，`Esc` 還原
* 最後選擇 `OK` 套用（`Esc` 取消）

***決定要投入多少資源***

### 配方預設 (Recipe presets)

配方預設會列在滾輪旁邊。  
按 `←` / `↑` 移動到清單，再按 `Enter` 即可套用預設。  
預設會設定四項資源的數值，如果該預設有指定秘書艦，也會一併套用。

![配方預設](assets/card_factory_presets.png)

配方 `data/factory/construct_recipe_preset.json` 與  
`data/factory/develop_recipe_preset.json` 讀取的。  

詳細內容請參閱 Ch4。

---

## 透過 ID 選擇秘書艦
秘書艦的 ID 可以透過 [plugin-ship-info](https://github.com/poooi/plugin-ship-info) 外掛查詢，  
該 ID 即為艦娘的生產 ID（Production id）。

<img width="398" height="174" alt="image" src="https://github.com/user-attachments/assets/6f8a1e75-54ae-4996-a68a-bb81d2525322" />
 
<img width="206" height="62" alt="image" src="https://github.com/user-attachments/assets/acb251f4-e88e-4171-b1c3-bf0e2401b08f" />

*艦娘資訊中顯示的生產 ID*

以這五月雨為例，她的 ID 是 ```1```。  
現在我們便可著手設定秘書艦。

選擇 `construction secretary`（或 `develop secretary`）並按下 `Enter`，  
接著選擇清單最下方的 `Production ID…`，再用滾輪輸入 ID。

![秘書艦對話框](assets/card_factory_secretary.png)
![秘書艦對話框：Production ID](assets/card_factory_secretary_id.png)

***指定特定秘書艦***

---

## 依照艦種選擇秘書艦

除了直接指定 ID 以外，玩家也可以指定由哪一類「艦種」來擔任秘書艦：從清單中選擇一個即可（`DE`、`DD`、`CL` … `AO`）。

![秘書艦對話框：艦種清單](assets/card_factory_secretary_type.png)

---

## 停用秘書艦切換

若秘書艦 ID 設為 `0`，  
`kcauto_custom` 在執行建造或開發前就不會特別去切換秘書艦。

![秘書艦設為 0](assets/card_factory_secretary_disable.png)

***不為特定任務切換秘書艦***

---
