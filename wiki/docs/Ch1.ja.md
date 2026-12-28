## 事前準備 (Common)
_You need to do this no matter what_

* `debug` モードで POI を起動します（Brave も Manifest V2 のサポートを終了したため、KC3 とはお別れです QAQ）
  * ***必要に応じて、タスクマネージャーからすべての POI プロセスを終了してください。***   
    このデバッグ起動の POI は、POI の *最初の* インスタンスである必要があります。他に開いている POI ウィンドウがある場合は、すべて閉じてから `remote-debugging` を有効にして再起動してください。
  * 例：`poi --remote-debugging-port=9222 --remote-allow-origins=*`  
    （Windows ユーザーへ：オプション付きで POI を起動する方法がわからない場合は [こちら](https://stackoverflow.com/a/56457835) を参照）  
    （現時点では `--remote-allow-origins=*` の指定が必要です(2023/05/04) [参照](https://github.com/XVs32/kcauto_custom/issues/19)）
  * `debug` モードが有効になっているかどうかの確認方法：
    * :heavy_check_mark:`127.0.0.1:9222` にアクセスし、以下の画面が表示されれば成功です：  
![debug_port_success](./assets/debug_port_success.png)  
    * :x: 以下のような画面が表示された場合は、すべての POI プロセスを終了してやり直してください：  
![debug_port_fail](./assets/debug_port_fail.png)  

* プラグイン `poi-plugin-noro6-exporter`、`poi-plugin-forwarder`、`poi-plugin-interaction` をインストールします
    * 注意：Noro6 Exporter は**元の** Noro6 サイトには設定をエクスポートしません。  
      XVs32 のカスタム版にエクスポートします  

![image](./assets/poi-plugin-tab.png)  
![image](./assets/poi-plugin-noro6-exporter.png)  
![image](./assets/poi-plugin-forwarder.png)  
![image](./assets/poi-plugin-interaction.png)  

* **Linux (Ubuntu) ユーザーへ**：  
  Ubuntu の Wayland は `kcauto` との相性がよくありません（他のソフトでも同様です、lol）  
  X-windows 環境で Ubuntu を実行することをお勧めします。  
  ![image](https://github.com/user-attachments/assets/696ed225-09da-4254-9a1c-956c4c1f87f9)  

---

## 起動手順 (Start Up)
**Beginner**（初心者）、**Gamer**（ゲーマー）、**Developer**（開発者）のいずれかから選択してください。

### Beginner (初心者)  
*機能は制限されますが、最も簡単なインストールと設定方法です。*

* Windows
    * `kcauto_cui.exe` をダブルクリックします
* Linux
    * `./kcauto_cui` を実行します

以上！

### Gamer (ゲーマー)  
*制空権シミュレータ (Noro6) の設定が必要ですが、すべての機能にアクセスできます。*

* Windows
    * Powershell で `.\kcauto_cui.exe` を実行することを推奨します
    * または、`.\bin/kcauto_custom\kcauto_custom.exe --cfg <設定ファイル名>` を実行して自作の設定ファイルを指定します  
      （注：末尾の `.json` は入力不要です）
* Linux
    * `./kcauto_cui` を実行します
    * または、`./kcauto.bin --cfg <設定ファイル名>` を実行して自作の設定ファイルを指定します  
      （注：末尾の `.json` は入力不要です）

### アップデート (Updating)
新しいバージョンが公開されると、`kcauto_cui` がインストールするかどうかを確認します。

* `Install and quit`：ダウンロードとインストールを行い、終了します。  
  **自動では再起動しません。もう一度 `kcauto_cui` を起動してください。**
* `Later`：次回の起動時にもう一度確認します
* `Skip this version`：次のバージョンが出るまで確認しません
* `Do not ask again`：更新チェックをオフにします。ダッシュボードで `i` を押せば手動で確認できます  
  （再びオンにするには `configs/cui_prefs.json` で `"update_check": true` に設定してください）

自分の設定と、編集した設定ファイルはそのまま残ります。  
編集したファイルが新バージョンでも変更されていた場合、新しい内容は `<ファイル名>.new` として隣に保存されます。  
その他の編集済みファイル（例：`data/quests/quests.json`）は置き換えられますが、元のファイルは `update_backup` にあります。

v4.1.0 以前のバージョンは自動更新に対応していません。最後に一度だけ、新しいバージョンを手動でダウンロードしてください。

### Expert (エキスパート)
*設定ファイルからあらゆる設定を微調整することが可能です。上級者向けです。*

常にバックアップを保持してください。  
仕組みを理解していない場合は使用をお控えください。

詳細は第 4 章を参照してください。

### Developer (開発者)
*独自の Python 環境で、ツールの編集や修正を自由に行えます。*

* Python 3.13 と pip をインストールします
* `pip install pipenv` で `pipenv` をインストールします
* `.venv` を作成します（作成方法を忘れた場合は [こちら](https://gist.github.com/ryumada/c22133988fd1c22a66e4ed1b23eca233) を参照）
* `source .venv/bin/activate` で仮想環境を有効化します
* 依存関係をインストールします：
  * ```pip install -r requirements.txt```
* ライブラリが不足している場合は `requirements.txt` の詳細指示を確認してください

* Windows
    * `python .\kcauto\kcauto_cui.py` を実行します
    * または、`python kcauto --cfg <設定ファイル名>` を実行して自作の設定ファイルを指定します  
      （注：末尾の `.json` は入力不要です）
* Linux
    * `python3 ./kcauto/kcauto_cui.py` を実行します
    * または、`python3 kcauto --cfg <設定ファイル名>` を実行して自作の設定ファイルを指定します  
      （注：末尾の `.json` は入力不要です）
