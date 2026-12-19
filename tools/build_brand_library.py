#!/usr/bin/env python3
"""
build_brand_library.py - turn a filament spreadsheet into the app's multi-brand filament library.

Usage:
    python3 tools/build_brand_library.py My_Filament_List.xlsx

The spreadsheet needs a sheet with these columns (extra columns are ignored):
    Brand | Material Type | Filament Name | Color | Hex Color (approx.)

Output:
    Android/SpoolID/app/src/main/assets/brand_library.json   (shipped inside the app)
    tools/brand_library_ids.json                             (ID register - commit it!)

How it works
  * Size, refill, bundle and "Special Offer" variants of the same filament are merged into one
    entry, because spool weight is a separate field on the tag.
  * Each filament gets a 5-character ID starting with "X" plus a brand letter (e.g. XB001 for
    Bambu Lab). Creality's own IDs are digits, E or P, so X-IDs won't clash with them.
  * IDs are kept in tools/brand_library_ids.json and never reused or renumbered, so tags you
    have already written keep working after you add more filaments and re-run this script.
  * Creality filaments that the printer already knows (Hyper PLA, CR-Silk, ...) are skipped.
  * Each entry names one or more "template" filaments from the printer's own database
    (normally the matching Generic one). The app copies the template's print settings, so
    temperatures and fan settings come from the printer's own profile for that material.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys

import openpyxl

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "Android", "SpoolID", "app", "src", "main", "assets", "brand_library.json")
IDS = os.path.join(ROOT, "tools", "brand_library_ids.json")

# Generic filament IDs in Creality's printer databases, by material type
# (Creality-brand fallbacks such as 10001 HP-TPU for printers with no Generic profile).
# The app uses the first ID in the list that exists in the selected printer's database.
TEMPLATES = {
    "PLA": ["00001"], "PLA+": ["00001"], "PLA-CF": ["00006", "00001"],
    "PETG": ["00003"], "PETG-CF": ["00014", "00003"], "PET-GF": ["00027", "00003"],
    "PET-CF": ["00013"], "ABS": ["00004"], "ABS-GF": ["00004"], "ASA": ["00007", "00004"],
    "ASA-CF": ["00033", "00007"], "TPU": ["00005", "10001", "16001"], "PA": ["00008", "11001"], "PA-CF": ["00009", "00008", "11001"],
    "PA-GF": ["00034", "00008", "11001"], "PC": ["00021"], "PC-ABS": ["00021", "00004"],
    "PP": ["00019"], "PVA": ["00011"], "PVB": ["00001"], "PPA-CF": ["12002", "00009"],
    "Support (ABS)": ["00004"], "Support (PA/PET)": ["00023", "00008", "11001"],
}
# Filaments that can't be used in a 1.75 mm CFS / at Creality K-series temperatures.
SKIP = [
    (r"PEEK", "needs 360-400 C, above the printer's nozzle limit"),
    (r"2\.85", "2.85 mm filament"),
]
# Removed from names so variants of the same filament merge into one entry.
VARIANT_PATTERNS = [
    r"^Special Offer:\s*",
    r"^Spool-Free\s+",
    r"\s*\((?:\d+(?:\.\d+)?\s*k?g|\d+\s*x\s*\d+\s*g)[^)]*\)",      # (3kg Large Spool), (250g Spool)
    r"\s*\((?:\d+k?g\s+)?Pack\)|\s*\(\d+-Pack\)",                  # (2kg Pack), (2-Pack)
    r"\s*\((?:Reusable|Detachable)[^)]*\)",
    r"\s*\d+g Bundle.*$",
    r"\s*Refill(?:\s*\(no spool\))?",
    r"\s*\(no spool\)",
]
# Creality products in the sheet that are already in the printer's own database.
CREALITY_KNOWN = {
    "hyper pla", "hyper pla rfid", "hyper pla rfid lightweight", "hyper pla rfid stardust",
    "hyper pla-cf", "hyper petg", "hyper petg-cf rfid", "hyper abs", "hyper pc", "hp asa",
    "hp-tpu", "cr-pla carbon", "cr-silk pla", "cr-wood", "ender fast pla", "soleyin ultra pla",
    "ppa-cf", "cr petg", "hyper petg-cf",
}


# Same filament listed under two names in a store: (brand, name after cleaning) -> name to use.
ALIASES = {
    ("SUNLU", "PLA-CF15 (Carbon Fiber)"): "PLA Carbon Fiber",
}


def clean_name(name: str) -> str:
    for p in VARIANT_PATTERNS:
        name = re.sub(p, "", name, flags=re.I)
    return re.sub(r"\s+", " ", name).strip()


def templates_for(mtype: str, name: str) -> list[str]:
    t = list(TEMPLATES.get(mtype, []))
    n = name.upper()
    if mtype in ("PLA", "PLA+") and "SILK" in n:
        t = ["00002"] + t                       # Generic PLA-Silk
    if mtype == "PA-CF" and "PA12" in n:
        t = ["00025"] + t                       # Generic PA12-CF
    if mtype == "PA-CF" and "PA6" in n:
        t = ["00015"] + t                       # Generic PA6-CF
    return t


def hexcode(h) -> str | None:
    if not h:
        return None
    m = re.fullmatch(r"#?([0-9A-Fa-f]{6})", str(h).strip())
    return m.group(1).upper() if m else None


def find_sheet(wb):
    for ws in wb.worksheets:
        first = next(ws.iter_rows(max_row=1, values_only=True), None)
        if not first:
            continue
        header = [str(v or "").strip().lower() for v in first]
        if "brand" in header and "filament name" in header:
            return ws, header
    sys.exit("No sheet with 'Brand' and 'Filament Name' columns found.")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    wb = openpyxl.load_workbook(sys.argv[1], read_only=True, data_only=True)
    ws, header = find_sheet(wb)
    col = {k: header.index(k) for k in header}

    reg = {"prefixes": {}, "ids": {}}
    if os.path.exists(IDS):
        with open(IDS) as f:
            reg = json.load(f)

    entries: dict[str, dict] = {}
    skipped = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        brand = str(row[col["brand"]] or "").strip()
        raw = str(row[col["filament name"]] or "").strip()
        mtype = str(row[col.get("material type", -1)] or "").strip() if "material type" in col else "PLA"
        if not brand or not raw:
            continue
        name = clean_name(raw)
        why = next((w for p, w in SKIP if re.search(p, raw, re.I)), None)
        if why:
            skipped[f"{brand} {raw}"] = why
            continue
        name = ALIASES.get((brand, name), name)
        low = name.lower()
        if brand.lower() == "creality" and (low in CREALITY_KNOWN or re.sub(r"\s+rfid$", "", low) in CREALITY_KNOWN):
            skipped[f"{brand} {name}"] = "already in the printer's database"
            continue
        tpl = templates_for(mtype, name)
        if not tpl:
            skipped[f"{brand} {raw}"] = f"no printer profile for material type {mtype!r}"
            continue
        key = f"{brand}|{name}"
        e = entries.setdefault(key, {"brand": brand, "name": name, "type": mtype,
                                     "templates": tpl, "colors": []})
        color = str(row[col["color"]] or "").strip() if "color" in col else ""
        hx = hexcode(row[col["hex color (approx.)"]]) if "hex color (approx.)" in col else None
        if color and hx and [color, hx] not in e["colors"]:
            e["colors"].append([color, hx])

    # "Easy ABS (E-ABS)" and "Easy ABS" from the same brand are one filament: merge a name
    # ending in "(...)" into the same name without it, when both exist.
    for key in list(entries):
        e = entries[key]
        short = re.sub(r"\s*\([^)]*\)$", "", e["name"])
        skey = f"{e['brand']}|{short}"
        if short != e["name"] and skey in entries and key not in reg["ids"]:
            for c in e["colors"]:
                if c not in entries[skey]["colors"]:
                    entries[skey]["colors"].append(c)
            del entries[key]

    # Assign stable IDs.
    used_letters = set(reg["prefixes"].values())
    for key, e in sorted(entries.items()):
        if key in reg["ids"]:
            e["id"] = reg["ids"][key]
            continue
        brand = e["brand"]
        if brand not in reg["prefixes"]:
            letter = next((c for c in (brand.upper() + "ABCDEFGHIJKLMNOPQRSTUVWYZ0123456789")
                           if c.isalnum() and c not in used_letters), None)
            if letter is None:
                sys.exit("Ran out of brand letters.")
            reg["prefixes"][brand] = letter
            used_letters.add(letter)
        prefix = "X" + reg["prefixes"][brand]
        taken = {v for v in reg["ids"].values() if v.startswith(prefix)}
        n = next(i for i in range(1, 1000) if f"{prefix}{i:03d}" not in taken)
        e["id"] = reg["ids"][key] = f"{prefix}{n:03d}"

    out = {
        "source": os.path.basename(sys.argv[1]),
        "built": datetime.date.today().isoformat(),
        "filaments": sorted(entries.values(), key=lambda e: (e["brand"].lower(), e["name"].lower())),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    with open(IDS, "w") as f:
        json.dump(reg, f, indent=1, sort_keys=True)

    from collections import Counter
    print(f"{len(entries)} filaments written to {os.path.relpath(OUT, ROOT)}")
    for b, n in sorted(Counter(e["brand"] for e in entries.values()).items()):
        print(f"  {b}: {n}  (IDs X{reg['prefixes'][b]}...)")
    if skipped:
        print(f"Skipped {len(skipped)}:")
        for k, v in sorted(skipped.items()):
            print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
