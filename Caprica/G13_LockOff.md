# Lock Audio Channel: G13 Off

**Diskset:** `00_Ultrix_PCR2_Primary_v028_WindowsToTheWorld` (extracted `custct`)

## Reference control

| UI bank | Btn | XML file | Label |
|--------:|----:|----------|-------|
| **29** | **21** | `cc28_20.xml` | **SHORT OPEN** |

**Macro item #4** (logical operator step; after DVE, Set Source, and Key 2 priming at items 1–3):

| Step | Area | cmd | Data (hex) |
|------|------|-----|------------|
| Stage | 19 | **154** | `13a601003e00` |
| Run | 19 | **26** | `01003e00` |

**Caprica action (operator):** **Lock Audio Channel** — **G13 off** (unlock / release audio lock on G13).

**Binary signature:**

```text
13 a6 01 00 3e 00
│  │  │     │  └─ lock state: 00 = off, 01 = on (see `cc7_40.xml` **G13 ON** → `…3e01`)
│  │  │     └──── audio channel token (G13 on this diskset)
│  │  └────────── sub-op / qualifier
│  └───────────── Lock Audio Channel (staged via 154; run via cmd 26)
└──────────────── short macro prefix (area 19)
```

Paired run step drops the `13a6` wrapper and leading `01`, leaving **`01003e00`** on cmd **26**.

**UI bank / button** = XML `bank` + 1 and `macro` + 1.

---

## All custom controls using this command

**Criterion:** Macro contains **`13a601003e00`** (typically followed by **`01003e00`** on cmd **26** in the same logical step).

**Total:** 23 custom controls

| UI bank | Btn | XML file | Label |
|--------:|----:|----------|-------|
| 8 | 3 | `cc7_02.xml` | UnlockAllMics |
| 8 | 41 | `cc7_40.xml` | G13 ON |
| 18 | 5 | `cc17_04.xml` | ALL DSK OFF |
| 25 | 45 | `cc24_44.xml` | SPECIAL OPEN |
| 29 | 21 | `cc28_20.xml` | SHORT OPEN |
| 29 | 22 | `cc28_21.xml` | STNG CLR CCT |
| 29 | 23 | `cc28_22.xml` | STNG K1 CCT |
| 29 | 24 | `cc28_23.xml` | STING TZ CCT |
| 29 | 25 | `cc28_24.xml` | MINI IN OUT |
| 29 | 32 | `cc28_31.xml` | MINI INOUT TZ |
| 43 | 23 | `cc42_22.xml` | ATG BUMP IN |
| 43 | 47 | `cc42_46.xml` | ATG SHORTOPEN |
| 44 | 2 | `cc43_01.xml` | PRIDE REJOIN1 |
| 44 | 3 | `cc43_02.xml` | PRIDE REJOIN2 |
| 44 | 4 | `cc43_03.xml` | SPCL TRAN1 |
| 44 | 5 | `cc43_04.xml` | SPCL TRAN2 |
| 44 | 6 | `cc43_05.xml` | SPCL TRAN3 |
| 44 | 7 | `cc43_06.xml` | SPCL TRAN4 |
| 44 | 9 | `cc43_08.xml` | PRIDE REJOIN3 |
| 44 | 11 | `cc43_10.xml` | DB SPCL TRAN1 |
| 44 | 12 | `cc43_11.xml` | DB SPCL TRAN2 |
| 44 | 34 | `cc43_33.xml` | DB SPCL TRAN3 |
| 44 | 35 | `cc43_34.xml` | DB SPCL TRAN3 |

## Notes

- **`cc7_40.xml` (G13 ON)** uses the companion pattern **`13a601003e01`** / **`01003e01`** — same channel, lock **on**.
- **`cc7_02.xml` (UnlockAllMics)** includes this G13-off step among broader unlock logic.
- Several macros repeat **`13a601003e00`** at the end (e.g. **`cc28_20.xml`**) as a cleanup; the index counts any occurrence.
- Unlike the WIPE bank macros, controls that only route G13 to PGM Key 5 ([G13_PGMK5Ch1.md](./G13_PGMK5Ch1.md)) do **not** necessarily include this lock-off unless listed above.
- Related: other audio channels use the same `13a6` framing with different channel bytes (e.g. `…2f00` / `…3c00` / `…3b00`).

## Regenerate (grep)

From `caprica\data\flash\custct`:

```powershell
rg -l "13a601003e00" --glob "*.xml"
```