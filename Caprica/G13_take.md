# XPression 4 — Channel 2 TAKE (G13)

**Diskset:** `00_Ultrix_PCR2_Primary_v028_WindowsToTheWorld` (extracted `custct`)

## Reference control

| UI bank | Btn | XML file | Label |
|--------:|----:|----------|-------|
| **29** | **21** | `cc28_20.xml` | **SHORT OPEN** |

**Macro item #14** (after Set Key Rate and related audio/key steps in items 1–13):

| Step | Area | cmd | Data (hex) |
|------|------|-----|------------|
| Stage | 19 | **154** | `135c01d51f3e` |
| Run | 19 | **174** | `01d51f3e` |

**Caprica action (operator):** **XPression 4, Channel 2 — TAKE** (air / execute the loaded graphic on G13’s XPression channel).

**Device token (same engine/channel map as cue macros):**

```text
01  d5  1f  3e
│   │   │   └── channel suffix: Ch 2 (G13 / input 63)
│   │   └────── Remote 0x1f → panelComport 31 → XPression 4
│   └────────── TAKE verb (cue/play macros use 0xbb instead of 0xd5)
└────────────── device address prefix on run step
```

**Opcode contrast (this diskset):**

| Action | Staged (`154`) | Run (`174`) | Notes |
|--------|----------------|-------------|--------|
| **TAKE** | `135c` + `01d5…` | `01d5…` | No page ID in payload |
| Cue / play page | `135e` + `01bb…` | `01bb…` + tail | Page ID in ASCII tail — see [G13_CG.md](./G13_CG.md) |

**UI bank / button** = XML `bank` + 1 and `macro` + 1.

---

## All custom controls using this command

**Criterion:** Macro contains staged payload **`135c01d51f3e`** (paired with **`01d51f3e`** on cmd **174**).

**Total:** 8 custom controls

| UI bank | Btn | XML file | Label |
|--------:|----:|----------|-------|
| 3 | 40 | `cc2_39.xml` | PROMO CLOSE |
| 29 | 21 | `cc28_20.xml` | SHORT OPEN |
| 29 | 22 | `cc28_21.xml` | STNG CLR CCT |
| 29 | 23 | `cc28_22.xml` | STNG K1 CCT |
| 29 | 24 | `cc28_23.xml` | STING TZ CCT |
| 29 | 25 | `cc28_24.xml` | MINI IN OUT |
| 29 | 32 | `cc28_31.xml` | MINI INOUT TZ |
| 43 | 47 | `cc42_46.xml` | ATG SHORTOPEN |

## Notes

- This TAKE is **narrower** than the Ch2 **cue** index: only **`01d51f3e`** / **`135c01d51f3e`**, not every macro that contains **`01bb1f3e`**.
- **`cc28_20.xml`** also issues the same TAKE **again** later in the macro (second `01d51f3e` pair); inclusion is by pattern, not by position.
- Other XPression instances/channels reuse the **`135c` / `01d5`** framing with different suffix bytes (e.g. `…1f3c` = XPression 4 Ch1 TAKE).
- WIPE / OPEN graphics on bank 29 typically **cue** a page first (`135e01bb1f3e…`) in an earlier item, then **TAKE** here to go on air.

## Regenerate (grep)

From `caprica\data\flash\custct`:

```powershell
rg -l "135c01d51f3e" --glob "*.xml"
```

Broader Ch2 cue list (different command):

```powershell
rg -l "01bb1f3e" --glob "*.xml"
```