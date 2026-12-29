# CFS-RFID (jlourcey fork + multi-brand library)

## Multi-brand filaments and more printers

* **Add brand filaments** (Menu → Printer database): pick brands from a bundled library of
  122 filaments (Bambu Lab, SUNLU, Flashforge, MarsWork and extra Creality lines) and they are
  added to the selected printer's filament list. Each one copies the printer's own profile for
  its material (e.g. SUNLU PLA+ 2.0 uses the printer's Generic PLA settings), with the brand and
  name changed. Then use **Upload Database** so the printer itself shows the filament when it
  reads a tag (root access must be turned on in the printer's Settings; keep
  *Prevent updates* ticked so Creality's cloud doesn't replace the list).
  When downloading a new database from the cloud, keep *Preserve custom filaments* ticked, or
  run *Add brand filaments* again afterwards.
* **More printers:** K3 is added to the supported list, and *Settings → Show all Creality
  printers* lists every model from Creality's cloud, so new printers appear without an app update.
* **Library IDs** are 5 characters: `X` + a brand letter + 3 digits (`XB014` = Bambu Lab PLA Basic,
  `XS…` SUNLU, `XF…` Flashforge, `XM…` MarsWork, `XC…` Creality). They never change, so tags
  you have written keep working after the library is updated.
* **Updating the library:** edit or replace the spreadsheet, then run
  `python3 tools/build_brand_library.py My_Filament_List.xlsx` (needs `pip install openpyxl`).
  The sheet needs the columns *Brand*, *Material Type*, *Filament Name*, and optionally
  *Color* and *Hex Color (approx.)*. Commit `tools/brand_library_ids.json` along with the new
  `brand_library.json` - it is what keeps the IDs stable.

## What's new in this fork

* **Tag format documented** – [`docs/TAG_FORMAT.md`](docs/TAG_FORMAT.md) explains exactly what is
  written to a Creality tag (keys, encryption, every field), with a runnable Python reference in
  [`tools/cfs_tag.py`](tools/cfs_tag.py).
* **Android app**
  * New **Creality CFS / OpenSpool** switch at the top of the screen.
    OpenSpool tags use cheap NTAG215/216 stickers and work with OpenSpool-compatible readers.
  * The app **detects the tag type** when you tap it and switches format for you.
  * A **status line** under the Tag ID tells you what to do next
    (e.g. *"Blank NFC sticker. Pick your filament, then tap Write."*) and what was read or written.
  * Clear messages when a feature needs a different tag type, or when your phone can't read
    MIFARE Classic (it needs an NXP NFC chip).
  * **Easier first launch:** a welcome screen lists every supported Creality printer with
    checkboxes, so you can tick all of yours (or *Select all*) and add them in one go.
    You can add more any time from *Menu → Add printers*.
  * **Colour library:** tapping the colour box opens a list of **5,200+ named colours from
    87 manufacturers** (Jayo, Bambu Lab, Creality, eSun, Elegoo, Polymaker, Sunlu, …) plus
    basic colours. Pick the manufacturer, then tap the colour on your spool label, or just
    type to search (e.g. *"mint"* finds Jayo Mint Green, #7FFFD4). *Custom colour…* still
    opens the RGB picker. When you read a tag, the colour's name is shown if it is known.
    Colour data comes from [SpoolmanDB](https://github.com/Donkie/SpoolmanDB) (MIT licence);
    refresh it with `python3 tools/build_filament_colors.py <path to SpoolmanDB clone>`.
  * **The tag's serial is the Spoolman ID.** Pick a spool, type its ID in the Serial box, or add
    it to Spoolman from the app. If you press Write with no ID set, the app asks for it. It no
    longer makes up a random serial, which Spoolman couldn't match to a spool.
  * Fixed the build (view binding was not enabled), and test builds now install as
    `dngsoftware.spoolid.fork`, next to the Play Store app.

### Building the Android app (beginner steps)

1. Install [Android Studio](https://developer.android.com/studio).
2. *File → Open…* and choose the `Android/SpoolID` folder of this repository.
3. Wait for "Gradle sync" to finish (bottom status bar).
4. On your phone enable *Developer options → USB debugging*, plug it in, and press the green ▶ *Run* button.

Or from a terminal with the Android SDK installed: `cd Android/SpoolID && gradle assembleDebug`
— the app is written to `app/build/outputs/apk/debug/app-debug.apk`.

---

## Original project
K2/K1/HI/CFS RFID Programming.<br>

The tags required are <a href=https://en.wikipedia.org/wiki/MIFARE>MIFARE</a> Classic 1k tags.<br>


<br>
<a href=https://github.com/DnG-Crafts/K2-RFID/tree/main/Android/SpoolID>Android Code</a>
<br>
<br>

<a href=https://github.com/DnG-Crafts/K2-RFID/tree/main/Arduino>Arduino Code</a>
<br>
<br>

<a href=https://github.com/DnG-Crafts/K2-RFID/tree/main/Windows>Windows Code</a>
<br>
<br>

[![https://www.youtube.com/watch?v=6EA4t7zgq90](https://img.youtube.com/vi/6EA4t7zgq90/0.jpg)](https://www.youtube.com/watch?v=6EA4t7zgq90)

https://www.youtube.com/watch?v=6EA4t7zgq90<br>


<br><br><br>
The android app is available on google play<br>
<a href="https://play.google.com/store/apps/details?id=dngsoftware.spoolid&hl=en"><img src=https://github.com/DnG-Crafts/K2-RFID/blob/main/docs/gp.webp width="30%" height="30%"></a>
<br>



## Tag Format
```
Creality RFID Tag Data

 AB1240276A21010010FFFFFF0165000001000000
 AB1240276A21010010C12E1F0165000001000000
 9A2240276A210100100000000165000001000000
 AB1240276A21010010C12E1F0165000001000000
 
    date             
|  M DD YY  | venderId | batch | filamentId |  color  | filamentLen | serialNum | reserve |
|           |          |       |            |         |             |           |         |
|  A B1 24  |   0276   |  A2   |   101001   | 0FFFFFF |    0165     |   000001  |  000000 |
|           |          |       |            |         |             |           |         |
|  A B1 24  |   0276   |  A2   |   101001   | 0C12E1F |    0165     |   000001  |  000000 |
|           |          |       |            |         |             |           |         |
|  9 A2 24  |   0276   |  A2   |   101001   | 0000000 |    0165     |   000001  |  000000 |
|           |          |       |            |         |             |           |         |
|  A B1 24  |   0276   |  A2   |   101001   | 0C12E1F |    0165     |   000001  |  000000 |
  
```

<img src=https://github.com/DnG-Crafts/K2-RFID/blob/main/docs/ghi.jpg width=50% height=50%>




## Files of interest
```
 /mnt/UDISK/creality/userdata/box/tn_data.json
 /mnt/UDISK/creality/userdata/box/material_box_info.json
 /mnt/UDISK/creality/userdata/box/material_database.json
 /mnt/UDISK/creality/userdata/box/material_modify_info.json
```


# Arduino

<a href=https://github.com/DnG-Crafts/K2-RFID/tree/main/Arduino/ESP32>Code for ESP32 boards</a><br>
<a href=https://github.com/DnG-Crafts/K2-RFID/tree/main/Arduino/ESP8266>Code for ESP8266 boards</a><br>
<a href=https://github.com/DnG-Crafts/K2-RFID/tree/main/Arduino/Pico_W>Code for Pico W boards</a><br>

<br><br>

Flash Code:

[![https://www.youtube.com/watch?v=WOznbT7NbWI](https://img.youtube.com/vi/WOznbT7NbWI/0.jpg)](https://www.youtube.com/watch?v=WOznbT7NbWI)

https://www.youtube.com/watch?v=WOznbT7NbWI<br>

