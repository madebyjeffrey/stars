#!/usr/bin/env python3
"""Recover the German 2.7j RC3 text and map it to the reconstructed Stars! tables."""

import argparse
import ast
import csv
import hashlib
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIGEST = "d4bab47df72ed06ff127f41afddf346dc918c6f2ee9a73628a6d289cba16b731"
ENCODING = "cp1252"
C_STRING = r'"(?:[^"\\]|\\.)*"'


def word(data, pos):
    return struct.unpack_from("<H", data, pos)[0]


def write_csv(out, name, columns, rows):
    with (out / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n", quoting=csv.QUOTE_ALL)
        writer.writerow(columns.split())
        writer.writerows(rows)


def source_table(tag, enum, filename):
    # Later revisions keep these same IDs in text/*.txt.
    path = ROOT / "text" / filename
    if path.exists():
        result = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith(("#", "@")):
                continue
            fields, _, tail = line.partition('"')
            fields = fields.split()
            index = int(fields[0], 0) if fields else len(result)
            result[index] = (fields[1] if fields else "", tail[:tail.rindex('"')])
        return result

    source = (ROOT / "strings_uncompressed.c").read_text()
    body = source.split(f"a{tag}Uncompressed[] = {{")[1].split("\n};")[0]
    symbols = {}
    if enum:
        enums = (ROOT / "enums.h").read_text().split(f"enum {enum} {{")[1].split("};")[0]
        for name, value in re.findall(r"(\w+)\s*=\s*(\w+)", enums):
            symbols[int(value, 0)] = name
    entries = re.split(r"/\*\s*(\d+) \(0x[\da-f]+\) \*/", body)
    return {int(i): (symbols.get(int(i), ""), "".join(ast.literal_eval(q) for q in re.findall(C_STRING, value)))
            for i, value in zip(entries[1::2], entries[2::2])}


def string_map():
    # Half-open ranges (German start, native start, count). Stinger and
    # Gater moved out of the tutorial-name block. Credits have different spacers.
    ranges = [(0, 0, 518), (518, 520, 142), (660, 663, 2), (662, 666, 1),
              (663, 668, 41), (721, 709, 525), (1246, 518, 1), (1247, 1234, 1),
              (1248, 519, 1), (1249, 1235, 126), (1377, 1361, 53)]
    return {de + n: en + n for de, en, count in ranges for n in range(count)}


def indexed_rows(exe, seg):
    specs = [
        ("STR", "StringId", "strings.txt", 3, 0x42, 0xB6E, 0x1104),
        ("MSG", "MessageId", "messages.txt", 7, 0x1063, 0x1369, 0x14EC),
        ("TUT", "TutorId", "tutorial.txt", 33, 0x51, 0x551, 0x7D1),
    ]
    mapping = string_map()
    for tag, enum, filename, segment, offsets, lengths, pool in specs:
        source = source_table(tag, enum, filename)
        base = seg[segment]
        end = 0
        for i in range(pool - lengths):
            start = word(exe, base + offsets + 2 * i)
            if start != end:
                raise ValueError(f"discontinuous {tag} pool at {i}")
            end += exe[base + lengths + i]
            offset = base + pool + start
            de = exe[offset:base + pool + end].decode(ENCODING)
            native = mapping.get(i) if tag == "STR" else i
            symbol, en = source.get(native, ("", ""))
            argc = exe[base + 0xEE0 + i] if tag == "MSG" else None
            note = ""
            if native is None:
                note = "German edition only"
            elif native not in source:
                note = "Historical ID absent from this source revision"
            elif tag == "MSG" and i == 385:
                note = "Different event wording and argument count; use native contract"
            elif tag == "TUT":
                note = f"Page {i // 8 + 1}, fragment {i % 8 + 1}"
            yield tag, i, native, symbol, hex(offset), argc, en, de, note


def planets(exe, base):
    source = source_table("PN", None, "planets.txt")
    lookup = exe[base + 0x38:base + 0x38 + 52]
    for i in range(999):
        if i % 64 == 0:
            nibble = 2 * word(exe, base + 0x6C + 2 * (i // 64))
        start = nibble
        rank = 0
        name = bytearray()
        for _ in range(exe[base + 0x8C + i]):
            pair = exe[base + 0x473 + nibble // 2]
            digit = pair & 15 if nibble % 2 else pair >> 4
            nibble += 1
            rank += digit
            if digit != 15:
                name.append(lookup[rank])
                rank = 0
        if rank or name.decode("ascii") != source[i][1]:
            raise ValueError(f"planet table differs at {i}")
        yield i, hex(base + 0x473 + start // 2), start % 2, name.decode("ascii")


# First name field, record size, and number of records in the parts segment.
PARTS = [
    ("rgspecialSB", 0x17, 56, 16), ("rgshdefSBT", 0x397, 147, 4),
    ("rghuldefSB", 0x5E3, 143, 5), ("rgshdefT", 0x8AE, 147, 22),
    ("rghuldef", 0x1550, 143, 32), ("rgbeam", 0x2730, 60, 24),
    ("rgtorp", 0x2CD0, 60, 12), ("rgbomb", 0x2FA0, 58, 15),
    ("rgterra", 0x3306, 54, 20), ("rgplanetary", 0x373E, 54, 15),
    ("rgmining", 0x3A68, 54, 8), ("rgmines", 0x3C18, 54, 10),
    ("rgspecialM", 0x3E34, 54, 11), ("rgspecialE", 0x4086, 54, 17),
    ("rgshield", 0x441C, 54, 10), ("rgscanner", 0x4638, 56, 16),
    ("rgarmor", 0x49B8, 54, 12), ("rgengine", 0x4C40, 78, 16),
]


def names(exe, seg):
    for symbol, pos, stride, count in PARTS + [("rgbtlplanT", 0x1279, 36, 5)]:
        base = seg[16 if symbol == "rgbtlplanT" else 2]
        field = "szName"
        if symbol.startswith(("rgshdef", "rghuldef")):
            field = "hul.szClass"
        for i in range(count):
            offset = base + pos + i * stride
            name = exe[offset:offset + 32].split(b"\0", 1)[0].decode(ENCODING)
            yield f"{symbol}[{i}].{field}", hex(offset), name

    # Near-pointer arrays in DGROUP point to NUL-terminated strings.
    base = seg[38]
    for symbol, pos, count in [
        ("rgszPlanetAttr", 0x440, 3), ("rgszPlanetAttrAbbr", 0x456, 3),
        ("rgszMinerals", 0x498, 6), ("rgszMineField", 0x4BE, 3),
        ("rgszZipOrder", 0x8D2, 4), ("vrgszComputerPlayers", 0xA4A, 7),
        ("vrgszComputerLevel", 0xA7C, 5),
    ]:
        for i in range(count):
            offset = base + word(exe, base + pos + 2 * i)
            yield f"{symbol}[{i}]", hex(offset), exe[offset:exe.index(0, offset)].decode(ENCODING)
    for key, pos in [("create.c: Choose New Game Name", 0xA90),
                     ("Factory (singular)", 0xBA9), ("Factory (plural)", 0xBB0),
                     ("Mine (singular)", 0xBB9), ("Mine (plural)", 0xBC2),
                     ("report.c: %s  %dy", 0x1595), ("report.c: %s  %dly", 0x159D)]:
        offset = base + pos
        yield key, hex(offset), exe[offset:exe.index(0, offset)].decode(ENCODING)


class Template:
    def __init__(self, data):
        self.data = data
        self.pos = 0

    def unpack(self, fmt):
        result = struct.unpack_from("<" + fmt, self.data, self.pos)
        self.pos += struct.calcsize("<" + fmt)
        return result

    def string(self):
        end = self.data.index(0, self.pos)
        text = self.data[self.pos:end].decode(ENCODING)
        self.pos = end + 1
        return text

    def name(self):
        if self.data[self.pos] != 255:
            return self.string()
        _, ordinal = self.unpack("BH")
        return f"#{ordinal}"


def menu(t, resource, parent=""):
    i = 0
    while True:
        path = f"{parent}/{i}"
        flags, = t.unpack("H")
        popup = bool(flags & 16)
        cmd = None if popup else t.unpack("H")[0]
        pos = t.pos
        text = t.string()
        yield ("popup" if popup else "menuitem", resource, path, cmd, pos, "", "", text)
        if popup:
            yield from menu(t, resource, path)
        if flags & 128:
            return
        i += 1


def dialog(t, resource):
    style, count, *rect = t.unpack("IB4h")
    t.name()    # menu
    t.string()  # dialog class
    pos = t.pos
    yield "dialog", resource, "", "", pos, "", " ".join(map(str, rect)), t.string()
    if style & 64:
        t.unpack("H")
        t.string()  # font face
    classes = ["Button", "Edit", "Static", "ListBox", "ScrollBar", "ComboBox"]
    for i in range(count):
        x, y, w, h, control, _ = t.unpack("4hHI")
        kind = t.data[t.pos]
        if 0x80 <= kind <= 0x85:
            cls = classes[kind - 0x80]
            t.pos += 1
        else:
            cls = t.string()
        pos = t.pos
        title = t.name()
        yield "control", resource, i, control, pos, cls, f"{x} {y} {w} {h}", title
        size, = t.unpack("B")
        t.pos += size


def resources(exe, ne):
    header = (ROOT / "res/resource.h").read_text()
    dialogs = {int(value): name for name, value in re.findall(r"^#define (IDD_\w+) (\d+)$", header, re.M)}
    table = ne + word(exe, ne + 0x24)
    shift = word(exe, table)
    pos = table + 2
    while word(exe, pos):
        kind, count = struct.unpack_from("<HH", exe, pos)
        pos += 8
        for _ in range(count):
            block, size, _, rid, _, _ = struct.unpack_from("<6H", exe, pos)
            pos += 12
            if kind not in (0x8004, 0x8005, 0x8009):
                continue
            if rid & 0x8000:
                resource = rid & 0x7FFF
            else:
                start = table + rid
                resource = exe[start + 1:start + 1 + exe[start]].decode(ENCODING)
            start = block << shift
            t = Template(exe[start:start + (size << shift)])
            if kind == 0x8009:
                while True:
                    offset = t.pos
                    flags, key, cmd = t.unpack("BHH")
                    yield "accelerator", resource, "", offset // 5, cmd, hex(start + offset), "", "", f"flags=0x{flags:02x} key=0x{key:04x}"
                    if flags & 128:
                        break
            else:
                if kind == 0x8004:
                    if t.unpack("HH") != (0, 0):
                        raise ValueError("unexpected menu header")
                    rows = menu(t, resource)
                else:
                    rows = dialog(t, resource)
                for role, r, index, cmd, offset, cls, rect, title in rows:
                    yield role, r, dialogs.get(r, "") if kind == 0x8005 else "", index, cmd, hex(start + offset), cls, rect, title
            if any(t.data[t.pos:]):
                raise ValueError(f"unparsed bytes in resource {resource}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    exe = args.exe.read_bytes()
    if hashlib.sha256(exe).hexdigest() != DIGEST:
        parser.error("expected the German stars27jrc3 executable (see README.md)")
    ne = struct.unpack_from("<I", exe, 0x3C)[0]
    table = ne + word(exe, ne + 0x22)
    seg = {i + 1: word(exe, table + 8 * i) << word(exe, ne + 0x32)
           for i in range(word(exe, ne + 0x1C))}
    outputs = [
        ("tables.csv", "table german_id native_id native_symbol file_offset german_arg_words english german note", indexed_rows(exe, seg)),
        ("resources.csv", "kind resource_id native_dialog index command_or_control_id file_offset class rect german", resources(exe, ne)),
        ("names.csv", "source file_offset german", names(exe, seg)),
        ("planets.csv", "planet_id file_offset first_nibble name", planets(exe, seg[9])),
    ]
    # Validate every table before replacing an existing catalogue.
    outputs = [(name, header, list(rows)) for name, header, rows in outputs]
    args.out.mkdir(parents=True, exist_ok=True)
    for name, header, rows in outputs:
        write_csv(args.out, name, header, rows)
        print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
