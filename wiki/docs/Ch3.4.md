_Automation is good, so long as you know exactly where to put the machine._

---

## Overview -- `Factory module`

**Factory module automatically handle daily develop and construction for you. Simple.**

To make sure user notice they have to setup `Factory module` before enabling it,  
factory module is **disabled by default**.  

You can enable it with the switch on the factory card.  

![Factory card with the ON/OFF switch](assets/card_factory.png)

***Enabling factory module***

---

## Factory recipe

You can setup the recipe and secretary ship for construction (`build`) and development (`develop`), respectively.  

![Factory editor](assets/card_factory_editor.png)

---

## Setting the recipe

Select `build recipe` (or `develop recipe`) and press `Enter`.

![Recipe dialog](assets/card_factory_recipe.png)

* `Arrow` keys: choose a resource (fuel / ammo / steel / bauxite), `Enter` to edit it, `Tab` for the next one
* While editing a number: `←` `→` change digit, `↑` `↓` scroll, `Enter` confirm, `Esc` undo
* Then select `OK` to apply (`Esc` to cancel)

***Decide how many resources to invest***

### Recipe presets

Recipe presets are listed next to the wheels.  
Press `←` / `↑` to move to the list, `Enter` to apply a preset.  
A preset sets the four numbers, and also the secretary ship if the preset specifies one.

![Recipe presets](assets/card_factory_presets.png)

Presets are read from `data/factory/construct_recipe_preset.json` and  
`data/factory/develop_recipe_preset.json`.  

You can find the details in Ch4.

---

## Selecting secretary ship by id
The id of secretary ship can be found in [plugin-ship-info](https://github.com/poooi/plugin-ship-info),  
it is the production id of the ship.  

<img width="398" height="174" alt="image" src="https://github.com/user-attachments/assets/6f8a1e75-54ae-4996-a68a-bb81d2525322" />
 
<img width="206" height="62" alt="image" src="https://github.com/user-attachments/assets/acb251f4-e88e-4171-b1c3-bf0e2401b08f" />

*Production id show in ship girls info*

So the id of this samidare is ```1```  
Now we could setup the secretary ship.   

Select `build secretary` (or `develop secretary`) and press `Enter`,  
then choose `Production ID…` at the bottom of the list and enter the id with the wheels.

![Secretary dialog](assets/card_factory_secretary.png)
![Secretary dialog: Production ID](assets/card_factory_secretary_id.png)

***Specify secretary ship***

---

## Selecting secretary ship by ship type

Beside using ID,  
user can assign secretary ship by ship type: choose one from the list (`DE`, `DD`, `CL`, ... `AO`).

![Secretary dialog: ship type list](assets/card_factory_secretary_type.png)

---

## Disable specifying secretary ship

When secretary ship id is set to `0`,  
kcauto_custom would not switch secretary ship before committing for construction or development.  

![Secretary ship set to 0](assets/card_factory_secretary_disable.png)

***Do not switch for specific secretary ship***

---
