# G13 (XPression 4 Ch2) — custom control index

**Diskset:** `00_Ultrix_PCR2_Primary_v028_WindowsToTheWorld` (extracted `custct`)

Central index for Ross Caprica macros that touch **G13** on **XPression 4, channel 2**. This file lists every custom control whose macro data includes device token **`01bb1f3e`** (XPression cue / play to Ch2).

| Token | Meaning (this facility) |
|-------|---------------------------|
| `01 bb 1f 3e` | Remote **31** → **XPression 4**; suffix **`3e`** → **channel 2** (G13 / video input **63**) |

**UI bank / button** = XML `<bank>` + 1 and `<macro>` + 1 → file `cc{bank}_{macro}.xml`.

### Related command indexes

| File | Command / pattern |
|------|-------------------|
| [G13_PGMK5Ch1.md](./G13_PGMK5Ch1.md) | Set Source G13 → PGM Key 5 Ch1 — `3501010000000400006c` |
| [G13_LockOff.md](./G13_LockOff.md) | Lock Audio Channel G13 off — `13a601003e00` |
| [G13_take.md](./G13_take.md) | XPression 4 Ch2 TAKE — `135c01d51f3e` / `01d51f3e` |
| [G13_CG.md](./G13_CG.md) | Same `01bb1f3e` list (legacy filename) |

---

## Custom controls containing `01bb1f3e`

**Criterion:** Any macro `<data>` includes substring **`01bb1f3e`** (typically staged as **`135e01bb1f3e…`** on cmd **154**, run on cmd **174** with page ID in the ASCII tail).

**Total:** 33 custom controls

| UI bank | Btn | XML file | Label | Page ID |
|--------:|----:|----------|-------|---------|
| 25 | 45 | `cc24_44.xml` | SPECIAL OPEN | 9812 |
| 29 | 5 | `cc28_04.xml` | WIPE 1 LOGO 1 | 9101 |
| 29 | 6 | `cc28_05.xml` | WIPE 2 LOGO2 | 9102 |
| 29 | 7 | `cc28_06.xml` | WIPE3 CIRCLE1 | 9103 |
| 29 | 8 | `cc28_07.xml` | WIPE4 CIRCLE2 | 9104 |
| 29 | 9 | `cc28_08.xml` | WIPE5 LOGO3 | 9105 |
| 29 | 10 | `cc28_09.xml` | WIPE6 SWIPE1 | 9106 |
| 29 | 11 | `cc28_10.xml` | WIPE7 MONDRN | 9107 |
| 29 | 12 | `cc28_11.xml` | WIPE8 SWIPE2 | 9108 |
| 29 | 13 | `cc28_12.xml` | TZ WIPE 1 | 9101 |
| 29 | 14 | `cc28_13.xml` | TZ WIPE 2 | 9102 |
| 29 | 15 | `cc28_14.xml` | TZ WIPE 3 | 9103 |
| 29 | 16 | `cc28_15.xml` | TZ WIPE 4 | 9104 |
| 29 | 17 | `cc28_16.xml` | TZ WIPE 5 | 9105 |
| 29 | 18 | `cc28_17.xml` | TZ WIPE 6 | 9106 |
| 32 | 28 | `cc31_27.xml` | WIPE1 OD | 9101 |
| 32 | 29 | `cc31_28.xml` | WIPE6 OD | 9106 |
| 42 | 1 | `cc41_00.xml` | VVP Bump IN | 9810 |
| 42 | 2 | `cc41_01.xml` | VVP Bump Out | 9811 |
| 43 | 23 | `cc42_22.xml` | ATG BUMP IN | 3810 |
| 44 | 2 | `cc43_01.xml` | PRIDE REJOIN1 | C101 |
| 44 | 3 | `cc43_02.xml` | PRIDE REJOIN2 | C102 |
| 44 | 4 | `cc43_03.xml` | SPCL TRAN1 | 9815 |
| 44 | 5 | `cc43_04.xml` | SPCL TRAN2 | C119 |
| 44 | 6 | `cc43_05.xml` | SPCL TRAN3 | C121 |
| 44 | 7 | `cc43_06.xml` | SPCL TRAN4 | C121 |
| 44 | 9 | `cc43_08.xml` | PRIDE REJOIN3 | C121 |
| 44 | 11 | `cc43_10.xml` | DB SPCL TRAN1 | 9815 |
| 44 | 12 | `cc43_11.xml` | DB SPCL TRAN2 | C118 |
| 44 | 22 | `cc43_21.xml` | CNYP OPEN | C111 |
| 44 | 34 | `cc43_33.xml` | DB SPCL TRAN3 | C120 |
| 44 | 35 | `cc43_34.xml` | DB SPCL TRAN3 | C121 |
| 44 | 47 | `cc43_46.xml` | PRIDE OPEN | C107 |

### Page ID families

| Range / pattern | Typical macros |
|-----------------|----------------|
| **9101–9108** | WIPE bank, TZ WIPE, WIPE OD |
| **9810–9815**, **9812** | VVP, SPECIAL OPEN, SPCL / DB SPCL |
| **C101–C121**, **C107**, **C111**, **C118–C120** | PRIDE, CNYP, parade transitions |
| **3810** | ATG bump |

### Notes

- Page IDs are decoded from the hex ASCII tail after `135e01bb1f3e040000000004` (length-prefixed string).
- **`cc43_33`** and **`cc43_34`** share the label **DB SPCL TRAN3** but cue **C120** vs **C121**.
- **XPression 4 channel 1** (e.g. G12) uses **`01bb1f3c`**, not listed here.
- For **TAKE** without a page payload, see [G13_take.md](./G13_take.md) (`01d51f3e`, not `01bb1f3e`).

### Regenerate

```powershell
rg -l "01bb1f3e" caprica\data\flash\custct --glob "*.xml"
```