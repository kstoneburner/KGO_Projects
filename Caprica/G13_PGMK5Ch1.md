# Set Source: G13 → PGM Key 5, Channel 1

**Diskset:** `00_Ultrix_PCR2_Primary_v028_WindowsToTheWorld` (extracted `custct`)

## Reference control

| UI bank | Btn | XML file | Label |
|--------:|----:|----------|-------|
| **29** | **21** | `cc28_20.xml` | **SHORT OPEN** |

**Macro item #2** (after DVE recall `0x2d2e` / item #1):

| Step | Area | cmd | Data (hex) |
|------|------|-----|------------|
| Stage | 19 | **154** | `3501010000000400006c` |
| Run | 53 | **162** | `010000000400006c` |

**Caprica action (operator):** **Set Source** — assign **G13** to **PGM Key 5, Channel 1**.

**Binary signature:** `3501` wrapper, opcode **`01`** → area 53 cmd **`162`**. Full staged payload:

```text
35 01 01 00 00 00 04 00 00 6c
│  │  └─ parameter block (Set Source target)
│  └──── opcode 01 (Set Source)
└─────── staged command prefix (154); stripped for 162 run step
```

On this diskset, **`…0000000400006c`** is the specific assignment for **G13 / PGM Key 5 / Ch 1**. Other Set Source actions change the trailing bytes (e.g. `…0f`, `…62`, `…16`) for different keys, buses, or sources.

**UI bank / button** = XML `bank` + 1 and `macro` + 1.

---

## All custom controls using this command

**Criterion:** Macro contains **`3501010000000400006c`** (and paired **`010000000400006c`** on cmd 162).

**Total:** 32 custom controls

| UI bank | Btn | XML file | Label |
|--------:|----:|----------|-------|
| 3 | 40 | `cc2_39.xml` | PROMO CLOSE |
| 25 | 45 | `cc24_44.xml` | SPECIAL OPEN |
| 29 | 5 | `cc28_04.xml` | WIPE 1 LOGO 1 |
| 29 | 6 | `cc28_05.xml` | WIPE 2 LOGO2 |
| 29 | 7 | `cc28_06.xml` | WIPE3 CIRCLE1 |
| 29 | 8 | `cc28_07.xml` | WIPE4 CIRCLE2 |
| 29 | 9 | `cc28_08.xml` | WIPE5 LOGO3 |
| 29 | 10 | `cc28_09.xml` | WIPE6 SWIPE1 |
| 29 | 11 | `cc28_10.xml` | WIPE7 MONDRN |
| 29 | 12 | `cc28_11.xml` | WIPE8 SWIPE2 |
| 29 | 13 | `cc28_12.xml` | TZ WIPE 1 |
| 29 | 14 | `cc28_13.xml` | TZ WIPE 2 |
| 29 | 15 | `cc28_14.xml` | TZ WIPE 3 |
| 29 | 16 | `cc28_15.xml` | TZ WIPE 4 |
| 29 | 17 | `cc28_16.xml` | TZ WIPE 5 |
| 29 | 18 | `cc28_17.xml` | TZ WIPE 6 |
| 29 | 21 | `cc28_20.xml` | SHORT OPEN |
| 29 | 22 | `cc28_21.xml` | STNG CLR CCT |
| 29 | 23 | `cc28_22.xml` | STNG K1 CCT |
| 29 | 24 | `cc28_23.xml` | STING TZ CCT |
| 29 | 25 | `cc28_24.xml` | MINI IN OUT |
| 29 | 32 | `cc28_31.xml` | MINI INOUT TZ |
| 32 | 28 | `cc31_27.xml` | WIPE1 OD |
| 32 | 29 | `cc31_28.xml` | WIPE6 OD |
| 32 | 31 | `cc31_30.xml` | K5 G13 On |
| 42 | 1 | `cc41_00.xml` | VVP Bump IN |
| 42 | 2 | `cc41_01.xml` | VVP Bump Out |
| 43 | 47 | `cc42_46.xml` | ATG SHORTOPEN |
| 44 | 2 | `cc43_01.xml` | PRIDE REJOIN1 |
| 44 | 3 | `cc43_02.xml` | PRIDE REJOIN2 |
| 44 | 9 | `cc43_08.xml` | PRIDE REJOIN3 |
| 44 | 47 | `cc43_46.xml` | PRIDE OPEN |

## Notes

- This step is often **item #2** in longer WIPE / OPEN macros (after a DVE/preset priming pair). Position in the macro can vary.
- Controls listed here may also contain **other** Set Source variants or unrelated steps; inclusion is based solely on this **exact** hex pattern.
- **`cc28_24.xml`** and **`cc28_31.xml`** also include a **different** Set Source (`350101000001ff000067` / `…6c`) elsewhere in the macro; they still contain the G13 PGM K5 Ch1 pattern at least once.
- Related index: [G13_CG.md](./G13_CG.md) (XPression 4 **channel 2** play commands, token `01bb1f3e`).

## Regenerate (grep)

From `caprica\data\flash\custct`:

```powershell
rg -l "3501010000000400006c" --glob "*.xml"
```