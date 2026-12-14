# German Stars! text catalogue

## Windows builds

From the source root, run the following commands with the usual MinGW build
dependencies, including Python and PyYAML.

```sh
cmake --preset mingw-release
cmake --build --preset mingw-release --target stars stars-de
```

Each target works independently. The default build includes the English
`stars.exe`. The explicit `stars-de` target produces `stars-de.exe` in the same
`dist/mingw-release/bin` directory. Text is embedded at build time. Both clients
use the same game code and the native message IDs and argument counts.

Edit the **german** column of [german.csv](german.csv) in UTF-8. Preserve spaces,
placeholders and the single-space tutorial page terminators. Leave the ID,
symbol and English columns intact. Rebuild `stars-de` after each edit.
To use a catalogue shared between checkouts, pass
`-DSTARS_GERMAN_CSV=/absolute/path/to/german.csv` when configuring CMake.

- [fixes.csv](fixes.csv) restores spreadsheet formatting and corrects known
  translation discrepancies. Each replacement applies only while the imported
  German text still matches the recorded value. A new translation takes priority.
- [captions.csv](captions.csv) pairs menu and dialog text with the current
  Windows templates by resource and English caption. Keep control IDs in the
  source resource. [names.csv](names.csv) supplies selected display labels.
- The generator checks native symbols, English text, message word positions,
  file patterns, format arguments and decoded byte lengths. It uses Windows-1252.
  English supplies missing text, configuration keys, font names and the tutorial
  filename. Historical IDs absent from the native build are skipped.

The German build is a preview. Component and hull names, some hard-coded UI
text and the help file are still English. Dialog fit and the German tutorial
walkthrough need testing on Windows.

## Historical extraction

These UTF-8 CSV files contain the text recovered from the supplied German Stars! 2.7j RC3 Win16 executable. The bilingual table maps the German edition to the native IDs and symbols in reconstruction revision `05aca66`. The catalogue is source material for a German client. The game does not load these files at runtime.

| File | Contents | Lookup key |
| --- | --- | --- |
| `tables.csv` | 1,430 general strings, 387 player messages, 640 tutorial fragments | Table and native ID or symbol. German ID and original byte offset are retained. |
| `resources.csv` | 36 dialogs, 347 controls, 9 menu popups, 58 menu items including separators, and 22 keyboard accelerators | Dialog and control ID, or menu command ID. For repeated static IDs (65535), use the control index, class, and rectangle to identify the label. |
| `names.csv` | 265 component, hull, and preset design names, 5 battle-plan names, and 38 additional labels and format strings | Native array and member where available, otherwise the source literal or description. |
| `planets.csv` | All 999 planet names, verified equal to the reconstructed English table | Planet index. Names preserve the stored case before the display routine capitalizes words. |

The text preserves original spelling, abbreviations, menu mnemonics, tab characters, and leading and trailing spaces. In the tutorial, a single space can end a page. Some labels in the German edition are English. The inventory covers the indexed tables and the interface resources. The additional executable literals are selected, and the distribution ZIP contains only the executable. It supplies no separate German help file.

## English–German correspondence review

[correspondence.csv](correspondence.csv) records one assessment per entry from the German catalogue and adds five English-only entries. It compares the recovered wording with the English reconstruction at `05aca66`. Filter by `assessment` to see discrepancies. Both texts and IDs are on each row.

| Paired indexed text | Identical or corresponding | Partial meaning | Material difference | Total |
| --- | ---: | ---: | ---: | ---: |
| General strings | 1,359 | 36 | 16 | 1,411 |
| Player messages | 357 | 26 | 4 | 387 |
| Tutorial fragments | 628 | 7 | 5 | 640 |
| **Total** | **2,344** | **69** | **25** | **2,438** |

The semantic comparison considers what action to take, which object is affected, what happened, and which quantities or restrictions matter. “Partial” means the same subject or event is recognizable but a qualification, quantity, or instruction is missing or less precise. “Different” means the wording could tell the player a different fact, action, or outcome. Identical rows include spacers, numerical formats, names, and some visible English labels. These categories describe correspondence, rather than fluency or completeness of German-language coverage.

- **Battle outcome.** MSG 28 reports a costly victory in English. The German says the fleet won “ohne große Verluste” (without major losses).
- **Object substitution.** MSG 86 selects the fleet from argument word 1 in both languages. Its German planet placeholder also selects word 1. The English planet comes from word 2. Comparing argument counts alone misses this error.
- **Fleet orders.** MSG 189 reports the completion of remote terraforming in English and orbital mining in German.
- **Tutorial.** TUT 108 changes the additional mine-building time from a couple of years to ten. TUT 381 retains the target of 60 factories but omits the 60 mines. TUT 478 and 537 tell players to click Insert, while the recovered fleet button says “Sammeln” (Merge).
- **Reports.** STR 1240–1243 append an extension to an already complete export filename. STR 1375 labels the weighted-average mineral sort “Durchschnittsgewicht” (average weight).

I compared tutorial fragments in their eight-fragment page context and reviewed split UI sentences together. For example, TUT 293–294 moves “90%” to the next fragment without changing the statement. For all 387 messages I also compared the format code and starting argument word, allowing German reordering and two-word values. The three messages with different argument selections or format codes are 86, 92, and 385. In MSG 92 the German deliberately skips displaying a planet. Ordinary differences in word order do not require remapping IDs.

The review also covers all 999 planet names, all 308 named fields and labels, and all 472 German resource entries including keyboard shortcuts. The planet names are identical. Six design or component names receive a separate “renamed” assessment, including Cheetah Scanner becoming Schimpansen-Scanner (chimpanzee scanner). They occupy the corresponding part slots. Dialog controls were paired by dialog, control ID, class, and order within repeated groups. The About dialog's URL moved to another control. Menu items and shortcuts are compared within their own resource. Local ordering information and changed shortcut keys are recorded as edition details.

The CSV uses decimal IDs for indexed strings, native array members or source descriptions for names, and resource ID plus zero-based child index or menu path for interface text. An empty key identifies the side without a counterpart. An empty text field alongside a populated key is an actual empty string. This is a static review of the wording and substitution arguments. In-game rendering and the localized tutorial walkthrough remain untested.

## Matching the editions

Of the 1,430 general strings, 1,411 map to native IDs. The German-only rows comprise 17 translation and testing credits entries (including spacers), and two labels, “Bergwerke” and “Fabriken”. Three blank native credits entries (662, 665, 667) have no German row. Two tutorial design names moved within the general string table.

| Text | Native StringId | German binary ID |
| --- | ---: | ---: |
| Stinger | 518 | 1246 |
| Gater | 519 | 1248 |
| New turn available, load it? | 709 | 721 |
| Last race name, Kurkonian | 1413 | 1429 |

Index a native translation by `native_id`. Treat an empty native ID as an edition-specific entry. In a checkout that uses `text/*.txt`, the extractor reads those files for the English text and names. That source revision may omit historical rows. It keeps the recovered German text and marks such rows in the note column.

## Original integration constraints at 05aca66

- **Message formatting.** German templates can select parameter words explicitly. In message 305 the German order is `\2e`, `\3p`, `\4i`, `\1I`. Message 0 uses `\1v00`, `\3p`, `\4l` because the value consumes two words. Other templates retain sequential escapes. `PszFormatString` in this checkout expects sequential arguments. A German renderer needs both forms, bounds checks for multiword arguments, and room for the expanded text. Keep the numbered escapes when importing the CSV.
- **One message has a different contract.** Native message 385 (`0x0181`) reports a packet hitting an uninhabited planet and takes four words. The German text at the same ID says the planet was completely destroyed and takes two. Use an English fallback or translate the native event separately. Keep the native `rgcMsgArgs` for reading and writing messages. The other 386 argument counts agree.
- **Text storage.** The German UI, message, and tutorial tables store Windows-1252 bytes with explicit lengths. Their text can be read directly. The English nibble compressor has a 255-nibble limit per row. Applying the frequency ranking from `text/textgen.py` to each complete German table exceeds the limit for 16 general strings, 23 messages, and 4 tutorial fragments. A separate display table can use the original byte lengths. For this checkout's narrow Windows APIs, convert to Windows-1252 when generating native data.
- **Window resources.** Apply captions to the corresponding resources in `res/stars.rc`. The original German rectangles are in dialog units, in x, y, width, height order. They are useful for checking longer labels. Native dialogs have changed in places, including the About dialog. The German control index alone is insufficient to identify a native control. Menu item IDs and keyboard accelerators are recorded separately because they can differ.
- **Display names and persistence.** The stable IDs still identify planets, messages, parts, and hulls. Some names in `names.csv` initialize designs and battle plans that can later be saved or renamed. Use their translations for display or when creating a new default. Preserve player-supplied names on load. General strings also include configuration keys and file filters, so select their use by caller.

## Reproduce the extraction

From the repository root, run with Python 3.

```sh
python3 localization/de/extract.py german/stars.exe localization/de
```

The extractor accepts the executable with SHA-256 `d4bab47df72ed06ff127f41afddf346dc918c6f2ee9a73628a6d289cba16b731`. The copy in `stars27jrc3-german.zip` matches byte for byte.

| Table | NE segment | Word offsets | Byte lengths | Text bytes |
| --- | ---: | ---: | ---: | ---: |
| STR | 3 | 0x0042 | 0x0B6E | 0x1104 |
| MSG | 7 | 0x1063 | 0x1369 | 0x14EC |
| TUT | 33 | 0x0051 | 0x0551 | 0x07D1 |

The offsets in this table are segment-relative. The extractor checks that successive entries exactly cover each text pool. Message argument counts start at segment 7 offset 0x0EE0. Segment 9 retains the original compressed planet dictionary. In `planets.csv`, `first_nibble` is 0 for the high nibble and 1 for the low nibble of the recorded file byte. The extractor walks the NE resource directory and parses menu nesting and dialog control records directly.
