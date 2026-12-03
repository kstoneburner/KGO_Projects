# Custom controls using XPression 4 — Channel 2 (G13)

**Diskset:** `00_Ultrix_PCR2_Primary_v028_WindowsToTheWorld` (extracted `custct`)

**Selection criterion:** Macro payload contains device token **`01bb1f3e`**
- `0x1f` = Remote **31** / `panelComport` **31** → **XPression 4**
- `0x3e` = channel suffix → **Channel 2** (per facility input map: G13 / video input **63**)

**UI bank / button** = XML `bank` + 1 and `macro` + 1 (file `cc{bank}_{macro}.xml`).

**Total:** 34 custom controls

| UI bank | Btn | XML file | Label | XPression Ch2 page ID |
|--------:|----:|----------|-------|---------------------|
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

## Page families

| Pattern | Typical use |
|---------|----------------|
| **9101–9108** | WIPE / TZ WIPE (G13-style show graphics) |
| **9810–9815, 9812** | VVP / SPECIAL / SPCL transitions |
| **C101–C121, C107, C111, C118–C120** | Parade / PRIDE / CNYP macros |
| **3810** | ATG bump |

## Notes

- Listed if **any** macro step contains `01bb1f3e`; long macros may include other command types as well.
- **`cc43_33`** and **`cc43_34`** share the label **DB SPCL TRAN3** but cue pages **C120** vs **C121**.
- **Channel 1** on XPression 4 uses token **`01bb1f3c`** (e.g. **G12** / input **61**).

## Regenerate (grep)

From `caprica\data\flash\custct`:

```powershell
rg -l "01bb1f3e" --glob "*.xml"
```