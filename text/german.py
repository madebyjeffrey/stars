#!/usr/bin/env python3
"""Build the German Windows client tables and resources from localization/de/."""

import csv
import re
import sys
from pathlib import Path

import textgen

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "res"
DE = HERE.parent / "localization" / "de"


def read_csv(name):
    with (DE / name).open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            if None in row or None in row.values():
                raise textgen.TextError(f"{name}: malformed CSV row {row}")
            yield row


def indexed(name):
    result = {}
    for row in read_csv(name):
        if not row["native_id"]:  # German-only credits and labels
            continue
        key = row["table"], int(row["native_id"])
        if key in result or key[0] not in {"STR", "MSG", "TUT"}:
            raise textgen.TextError(f"{name}: invalid or duplicate key {key}")
        result[key] = row
    return result


def parameters(template, count):
    """Resolve both sequential and one-based references to native 16-bit words."""
    word = 1
    result = []
    for token in template.split("\\")[1:]:
        match = re.match(r"([1-7]?)([A-Za-z])", token)
        if not match:
            raise textgen.TextError(f"bad message escape in {template!r}")
        index, code = match.groups()
        if index:
            word = int(index)
        result.append((word, code))
        word += 2 if code in "knvVU" else 1
        # V also looks ahead at the mineral in the following word.
        if word - 1 + (code == "V") > count:
            raise textgen.TextError(f"argument exceeds {count} words in {template!r}")
    return sorted(result)


def checked_text(tag, row, value):
    if tag == "MSG":
        if parameters(value, row.args) != parameters(row.text, row.args):
            raise textgen.TextError(f"MSG {row.id}: wrong parameter words or types")
    if tag == "STR":
        # File escapes expand globals, even when the caller passes NULL.
        value = re.sub(r"\\1([wfhrty])", r"\\\1", value)
        if re.findall(r"\\.", value) != re.findall(r"\\.", row.text):
            raise textgen.TextError(f"STR {row.id}: file escapes changed")
        if "|" in row.text and value.split("|")[1::2] != row.text.split("|")[1::2]:
            raise textgen.TextError(f"STR {row.id}: file patterns changed")
        # A few German plurals omit the final English 's' argument.
        fmt = re.compile(r"%(?:%|[-+0-9.]*l?[diuxXcsnpf])")
        english = fmt.findall(row.text)
        german = fmt.findall(value)
        if not english:
            # Percentages in prose ("75%ige") are never interpreted as formats.
            german = re.findall(r"%(?!%)[-+0-9.]*l?[duscxXnp]", value)
        if german != english and not (english and english[-1] == "%c" and german == english[:-1]):
            raise textgen.TextError(f"STR {row.id}: expected {english}, got {german}")
    if tag == "TUT" and (len(value) == 1) != (len(row.text) == 1):
        raise textgen.TextError(f"TUT {row.id}: page terminator changed")
    if any(ord(ch) < 32 for ch in value):
        raise textgen.TextError(f"{tag} {row.id}: unexpected control character")
    # textgen ranks individual byte values. Map CP1252 bytes one-to-one.
    return value.encode("cp1252").decode("latin1")


def generate(out, catalogue="german.csv"):
    translations = indexed(catalogue)
    fixes = indexed("fixes.csv")
    shortcuts = {}

    def translate(tag, rows):
        used = 0
        for row in rows:
            key = tag, row.id
            entry = translations.get(key)
            if not entry or not entry["german"]:
                continue
            if tag == "STR" and (144 <= row.id <= 204 or row.id == 486 or 1335 <= row.id <= 1338):
                continue  # Stars.ini keys, font settings and tutorial basename
            if entry["native_symbol"] != row.name:
                raise textgen.TextError(f"{tag} {row.id}: expected {row.name}")
            english = entry["english"].strip()
            if tag == "STR":
                # The spreadsheet exported 00 and (30) as numbers.
                english = {(767, "0"): "00", (1311, "-30"): "(30)"}.get((row.id, english), english)
            if english != row.text.strip():
                raise textgen.TextError(f"{tag} {row.id}: English source changed, review German text")
            value = entry["german"]
            fix = fixes.get(key)
            if fix and value == fix["imported"]:
                value = fix["replacement"]
            if tag == "STR" and 479 <= row.id <= 482:
                mnemonic = re.search(r"&([a-zA-Z])", value)
                if not mnemonic or mnemonic[1].upper() in shortcuts.values():
                    raise textgen.TextError(f"STR {row.id}: expected a distinct title button shortcut")
                shortcuts["NOCX"[row.id - 479]] = mnemonic[1].upper()
            row.text = checked_text(tag, row, value)
            used += 1
        print(f"{tag}: {used} German rows, {len(rows) - used} native rows")

    textgen.Generate(str(out), translate)
    resources(out, shortcuts)
    labels(out)


def labels(out):
    # The UI and message formatter share these names. Keep player-created
    # designs, battle plans and saved part data out of the translation.
    names = {row["source"]: row["german"] for row in read_csv("names.csv")}
    sizes = {"rgszMinerals": 6, "rgszPlanetAttr": 3, "rgszZipOrder": 4,
             "rgszPlanetAttrAbbr": 3, "vrgszComputerLevel": 5, "vrgszComputerPlayers": 7}
    lines = ['#include "common.h"', ""]
    for name, size in sizes.items():
        values = []
        for i in range(size):
            data = names[f"{name}[{i}]"].encode("cp1252")
            values.append('"' + "".join(f"\\{b:03o}" for b in data) + '"')
        lines.append(f"char *{name}[{size}] = {{ " + ", ".join(values) + " };")
    textgen.WriteIfChanged(out / "labels.c", "\n".join(lines) + "\n")


def resources(out, shortcuts):
    # Use the native layout, command IDs and control IDs. Matching the
    # caption within its dialog also handles repeated IDC_STATIC controls.
    captions = {}
    for row in read_csv("captions.csv"):
        key = row["resource"], row["english"]
        if key in captions:
            raise textgen.TextError(f"duplicate resource caption {key}")
        captions[key] = row["german"]
    ids = dict(re.findall(r"#define\s+(IDD_\w+)\s+(\d+)", (RES / "resource.h").read_text()))
    group = None
    unused = set(captions)
    lines = []
    for line in (RES / "stars.rc").read_text(encoding="cp1252").splitlines():
        if line == "STARSMENU MENU":
            group = "STARSMENU"
        elif " DIALOG " in line:
            group = ids[line.split()[0]]
        match = re.match(r'\s*(?:CAPTION|CONTROL|POPUP|MENUITEM) "([^"]*)"', line)
        if match:
            key = group, match[1].replace(r"\t", "\t")
            if key in captions:
                unused.discard(key)
                value = captions[key].replace("\t", r"\t").replace('"', '""')
                line = line[:match.start(1)] + value + line[match.end(1):]
        if "IDM_TITLE_" in line and "VIRTKEY" in line:
            line = re.sub(r'"([NOCX])"', lambda m: '"' + shortcuts.get(m[1], m[1]) + '"', line)
        line = line.replace('BLOCK "040904E4"', 'BLOCK "040704E4"')
        line = line.replace('"Translation", 0x409', '"Translation", 0x407')
        line = line.replace('"OriginalFilename", "stars.exe"', '"OriginalFilename", "stars-de.exe"')
        if line == '#include "version.h"':
            line += "\n\nLANGUAGE LANG_GERMAN, SUBLANG_GERMAN"
        lines.append(line)
    if unused:
        raise textgen.TextError(f"unmatched resource captions: {sorted(unused)}")
    (out / "stars.rc").write_bytes(("\n".join(lines) + "\n").encode("cp1252"))


if __name__ == "__main__":
    try:
        generate(Path(sys.argv[1]), Path(sys.argv[2]).resolve())
    except (textgen.TextError, ValueError, KeyError) as error:
        sys.exit(f"German text: {error}")
