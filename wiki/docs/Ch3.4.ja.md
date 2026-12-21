_道具は使いよう。_

---

## 概要 -- `Factory module`

**工廠モジュールは、デイリーの建造と開発を自動的に処理します。単純です。**

`Factory module` を有効にする前に設定が必要であることをユーザーに認識してもらうため、工廠モジュールは **デフォルトで無効** になっています。

factory カードのスイッチで有効にできます。

![ON/OFF スイッチ付きの Factory カード](assets/card_factory.png)

***Factory module を有効にする***

---

## 工場レシピ (Factory recipe)

建造（`build`）と開発（`develop`）それぞれについて、レシピと秘書艦を設定できます。

![Factory 編集画面](assets/card_factory_editor.png)

---

## レシピの設定 (Setting the recipe)

`construction recipe`（または `develop recipe`）を選択して `Enter` を押します。

![レシピダイアログ](assets/card_factory_recipe.png)

* `矢印キー`：資源（fuel / ammo / steel / bauxite）を選択し、`Enter` で編集
* 数値の編集中：`←` `→` で桁を移動、`↑` `↓` でスクロール、`Enter` で確定、`Esc` で元に戻す
* 最後に `OK` を選択して適用（`Esc` でキャンセル）

***リソースの投入量を決定する***

### レシピプリセット (Recipe presets)

レシピのプリセットはホイールの隣に一覧表示されます。  
`←` / `↑` で一覧に移動し、`Enter` でプリセットを適用します。  
プリセットは 4 つの数値を設定し、秘書艦の指定があれば、秘書艦も一緒に設定されます。

![レシピプリセット](assets/card_factory_presets.png)

プリセットは `data/factory/construct_recipe_preset.json` と  
`data/factory/develop_recipe_preset.json` から読み込まれます。  

詳細は Ch4 を参照してください。

---

## ID による秘書艦の選択

秘書艦の ID は [plugin-ship-info](https://github.com/poooi/plugin-ship-info) で確認できます。  
これはその艦娘の製造番号です。

<img width="398" height="174" alt="image" src="https://github.com/user-attachments/assets/6f8a1e75-54ae-4996-a68a-bb81d2525322" />
 
<img width="206" height="62" alt="image" src="https://github.com/user-attachments/assets/acb251f4-e88e-4171-b1c3-bf0e2401b08f" />

*艦娘の情報に表示される製造番号*

この例では、五月雨の製造番号は ```1``` です。これで秘書艦を設定できます。

`construction secretary`（または `develop secretary`）を選択して `Enter` を押し、  
一覧の一番下にある `Production ID…` を選んで、ホイールで ID を入力します。

![秘書艦ダイアログ](assets/card_factory_secretary.png)
![秘書艦ダイアログ：Production ID](assets/card_factory_secretary_id.png)

***秘書艦を指定する***

---

## 艦種による秘書艦の選択

ID を使用する以外に、艦種で秘書艦を割り当てることもできます。一覧から 1 つ選択してください（`DE`、`DD`、`CL` … `AO`）。

![秘書艦ダイアログ：艦種一覧](assets/card_factory_secretary_type.png)

---

## 秘書艦の指定を無効化する

秘書艦 ID を `0` に設定すると、`kcauto_custom` は建造や開発を実行する前に秘書艦を切り替えません。

![秘書艦を 0 に設定](assets/card_factory_secretary_disable.png)

***特定の秘書艦への切り替えを行わない***

---
