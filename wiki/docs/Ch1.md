## Common
_You need to do this no matter what_

* Run POI(Brave stopped supporting V2 manifest too... farewell KC3) with `debug` mode
  * ***Use task manager to kill all POI process if needed.***   
This debug instance of POI must be the *first* instance for POI to run. If you have other POI windows open,  
close all of them before re-starting with `remote-debugging` enabled. 
  * Example: `poi --remote-debugging-port=9222 --remote-allow-origins=*`  
(For Windows user: If you don't know how to start POI with options, read [this](https://stackoverflow.com/a/56457835))  
(`--remote-allow-origins=*` is needed at the moment (2023/05/04)[ref](https://github.com/XVs32/kcauto_custom/issues/19)):
  * How do I know if the `debug` mode is on?
    * :heavy_check_mark:Access `127.0.0.1:9222`, you should see a screen like this:  
![debug_port_success](./assets/debug_port_success.png)  
    * :x:Kill ALL POI process and retry if you see this:  
![debug_port_fail](./assets/debug_port_fail.png)  

* Install plugin `poi-plugin-noro6-exporter`, `poi-plugin-forwarder` and `poi-plugin-interaction`
    * please be noted that Noro6 Exporter does **NOT** export config to original Noro6 site,  
  it export to XVs32's customize version instead  
(noro6 takes forever to review the pull request so... had no choice but to setup my own)

![image](./assets/poi-plugin-tab.png)  
![image](./assets/poi-plugin-noro6-exporter.png)  
![image](./assets/poi-plugin-forwarder.png)  
![image](./assets/poi-plugin-interaction.png)  

* **For Linux(Ubuntu) users**:  
Wayland in Ubuntu does not work well with kcauto(and a lot of other stuffs, lol)  
You would want to run your Ubuntu with the good old X-windows  
![image](https://github.com/user-attachments/assets/696ed225-09da-4254-9a1c-956c4c1f87f9)  

---

## Start Up
Pick one from **Beginner**, **Gamer** or **Developer**

### Beginner  
_You have limited features but easiest installation and setup._

* Windows
    * Double click `kcauto_cui.exe` 
* Linux
    * Run `./kcauto_cui`

That's it!

### Gamer  
_You have to deal with Noro6 but full access to all features._

* Windows
    * run `.\kcauto_cui.exe` in Powershell for better user experience
    * or, run `.\bin/kcauto_custom\kcauto_custom.exe --cfg <your_config_name>` to specify your own config file  
      (note that you do not need to add `.json` here)
* Linux
    * Run `./kcauto_cui`
    * or, run `./kcauto.bin --cfg <your_config_name>` to specify your own config file  
      (note that you do not need to add `.json` here)

### Updating
When a new version is out, `kcauto_cui` asks whether you want to install it.

* `Install and quit`: downloads and installs it, then closes.  
  **It does not restart by itself, please start `kcauto_cui` again.**
* `Later`: asks again next time
* `Skip this version`: stays quiet until the next version
* `Do not ask again`: turns the check off, press `i` on the dashboard to check by yourself  
  (to turn it back on, set `"update_check": true` in `configs/cui_prefs.json`)

Your settings and the config files you edited are kept.  
If we changed a file you edited as well, our version is saved next to it as `<file name>.new`.  
Other edited files (ex. `data/quests/quests.json`) are replaced, you can find yours in `update_backup`.

v4.1.0 and older can't update by themselves, please download the new version one last time.

### Expert
_Tweak everything from config file like a pro. Not for kid._

Always keep your backup.  
Do not join if you don't know what you're doing.

See Ch4 for detail

### Developer
_Your own Python environment, free to edit/fix the tool yourself._

* Install Python 3.13 and pip
* Install `pipenv` using `pip install pipenv`
* Create your `.venv`, quick [ref](https://gist.github.com/ryumada/c22133988fd1c22a66e4ed1b23eca233) if you forgot how to make one
* Activate venv by `source .venv/bin/activate`
* Install dependencies:
  * ```pip install -r requirements.txt```
* Check `requirements.txt` for more instructions if you find yourself missing library

* Windows
    * run `python .\kcauto\kcauto_cui.py`
    * or, run `python kcauto --cfg <your_config_name>` to specify your own config file  
      (note that you do not need to add `.json` here)
* Linux
    * Run `python3 ./kcauto/kcauto_cui.py`
    * or, run `python3 kcauto --cfg <your_config_name>` to specify your own config file  
      (note that you do not need to add `.json` here)

---



