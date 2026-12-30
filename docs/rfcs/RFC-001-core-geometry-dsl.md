# RFC-001: Core Geometry, Part Catalog, Compact DSL, Online Validator & LDraw Export

- **Status**: `Approved` (2026-12-30, by Marcus)
- **Scope**: Week 1 (`PR #0`–`PR #4`: `lego/catalog.py`, `lego/dsl.py`, `lego/validator.py`, `lego/export_ldr.py`)
- **Tech Stack**: Python `3.11+`; core `lego/` package depends only on standard-library `dataclasses(frozen=True, slots=True)` + `numpy`; CI gates: `ruff` + `pytest`

---

## 1. Goals & Non-Goals

**Goals:** Build a deterministic, zero-GPU rule engine as the single geometric source of truth for procedural data generation (W2), stateful constrained decoding (W3), `LP` equilibrium / `DPO` (W5), and 3D web preview (W7).

**Non-Goals (out of scope for v1):** SNOT sideways building, Technic pins/axles, curved/angled baseplates, separate nested glass inside hollow frames, and full-build `LP` static equilibrium (deferred to `RFC-005`).

---

## 2. World Coordinate System & Rotation Contract

### 2.1 Spatial Bounds
- Horizontal grid: `x in [0, 15]`, `z in [0, 15]` (units: `stud`, implicit 16×16 studded baseplate).
- Vertical height: `y in [0, 47]` (units: `plate`, `Y_MAX = 48`, `1 brick = 3 plates`).
- Part count limit: `MAX_PARTS = 200` (implicit baseplate at `y = 0` is excluded).
- Origin convention: every part is anchored by the integer **minimum corner `(min_x, min_y, min_z)`** of its rotated bounding box, eliminating `.5` half-stud coordinates.

### 2.2 Rotation & LDraw Conversion
- **Handedness & axes:** LDraw (`+X` right, `+Y` down, `+Z` away from viewer) is **right-handed**, whereas the internal grid (`+X` right, `+y` up, `+Z` away from viewer) is **left-handed** because only the vertical axis is flipped (`1 stud = 20 LDU`, `1 plate = 8 LDU`).
- Both frames share the same **clockwise top-down horizontal rotation** (`+X -> -Z -> -X -> +Z`), matching the local voxel transform table and the proper (`det = +1`) LDraw 3×3 rotation matrices `R(rot)` below.
- Local voxel `(dx, dz)` (`0..W_x-1`, `0..W_z-1`) under `rot in {0, 90, 180, 270}`, re-anchored to `(0, 0)`:

| `rot` | Local Voxel `(dx', dz')` | Rotated Footprint `(R_x, R_z)` | LDraw 3×3 Matrix `R(rot)` (row-major, `det = +1`) |
| --- | --- | --- | --- |
| `r0` | `(dx, dz)` | `(W_x, W_z)` | `1 0 0  0 1 0  0 0 1` |
| `r90` | `(dz, W_x - 1 - dx)` | `(W_z, W_x)` | `0 0 1  0 1 0  -1 0 0` |
| `r180` | `(W_x - 1 - dx, W_z - 1 - dz)` | `(W_x, W_z)` | `-1 0 0  0 1 0  0 0 -1` |
| `r270` | `(W_z - 1 - dz, dx)` | `(W_z, W_x)` | `0 0 -1  0 1 0  1 0 0` |

- Standard bounding-box top-center LDraw world position `center_pos_ldu = (X_ldu, Y_ldu, Z_ldu)`:
  - `X_ldu = (min_x + R_x / 2.0) * 20.0`
  - `Y_ldu = -(min_y + H_plates) * 8.0`
  - `Z_ldu = (min_z + R_z / 2.0) * 20.0`
- **Component offset & base-rotation composition:** Any `.dat` whose native origin or default orientation differs from the standard top-center `r0` convention (e.g., corner brick, slopes, doors/windows, fence) declares `local_offset_ldu` (in the `r0` part's LDraw frame, relative to `center_pos_ldu`) and `local_base_rot in {0, 90, 180, 270}`:
  - `world_pos_ldu = center_pos_ldu + R(rot) @ local_offset_ldu`
  - `world_rot_matrix = R((rot + local_base_rot) % 360)`
  - All 30 parts are visually verified in BrickLink Studio on Day 5 (`PR #4`).

---

## 3. 30-Part Catalog & 12-Color Palette (`lego/catalog.py`)

### 3.1 30 Basic Parts (`r0` size `(W_x, H_plates, W_z)`)

| Category | Code | `(W_x, H, W_z)` | LDraw Component(s) | Occupancy & `top_studs` / `bottom_antistuds` |
| --- | --- | --- | --- | --- |
| Brick (9) | `b1x1` | `(1,3,1)` | `3005.dat` | Full box; full top studs & bottom antistuds |
| | `b1x2` | `(2,3,1)` | `3004.dat` | Same |
| | `b1x3` | `(3,3,1)` | `3622.dat` | Same |
| | `b1x4` | `(4,3,1)` | `3010.dat` | Same |
| | `b1x6` | `(6,3,1)` | `3009.dat` | Same |
| | `b2x2` | `(2,3,2)` | `3003.dat` | Same |
| | `b2x3` | `(3,3,2)` | `3002.dat` | Same |
| | `b2x4` | `(4,3,2)` | `3001.dat` | Same |
| | `b2x2c` | `(2,3,2)` | `2357.dat` | **Exact 3-cell L-shape** `{(0,0),(1,0),(0,1)}` (`(1,1)` empty); same 3 cells for top/bottom |
| Plate (8) | `p1x1` | `(1,1,1)` | `3024.dat` | Full box; full top/bottom |
| | `p1x2` | `(2,1,1)` | `3023.dat` | Same |
| | `p1x4` | `(4,1,1)` | `3710.dat` | Same |
| | `p1x6` | `(6,1,1)` | `3666.dat` | Same |
| | `p2x2` | `(2,1,2)` | `3022.dat` | Same |
| | `p2x4` | `(4,1,2)` | `3020.dat` | Same |
| | `p4x4` | `(4,1,4)` | `3031.dat` | Same |
| | `p4x6` | `(6,1,4)` | `3032.dat` | Same |
| Tile (4) | `t1x1` | `(1,1,1)` | `3070b.dat` | Full box; **`top_studs` empty**; full bottom |
| | `t1x2` | `(2,1,1)` | `3069b.dat` | Same |
| | `t1x4` | `(4,1,1)` | `2431.dat` | Same |
| | `t2x2` | `(2,1,2)` | `3068b.dat` | Same |
| Slope (5) | `s1x2` | `(1,3,2)` | `3040b.dat` | Conservative box; `top_studs` flat top strip `{(0,0)}` only; full `1×2` bottom |
| | `s2x2` | `(2,3,2)` | `3039.dat` | Conservative box; `top_studs` `{(0,0),(1,0)}` only; full `2×2` bottom |
| | `s2x4` | `(4,3,2)` | `3037.dat` | Conservative box; `top_studs` `{(0..3,0)}` only; full `4×2` bottom |
| | `sr1x2` | `(1,3,2)` | `3044b.dat` | Conservative box; **`top_studs` empty** (double ridge); full `1×2` bottom |
| | `si2x2` | `(2,3,2)` | `3660.dat` | Conservative box; full `2×2` top; **`bottom_antistuds` base `{(0,0),(1,0)}` only** |
| Accents (4) | `door1x4x6` | `(4,18,1)` | `60596.dat` + `60616.dat` | Atomic solid box; full `4×1` top/bottom; expands to frame + leaf (both inherit color) |
| | `win1x4x3` | `(4,9,1)` | `60594.dat` + `60603.dat` | Atomic solid box; full `4×1` top/bottom; expands to frame (inherit) + glass (`trans_clear` LDraw `47`) |
| | `arch1x4` | `(4,3,1)` | `3659.dat` | Conservative box; full `4×1` top; **`bottom_antistuds` pillar ends `{(0,0),(3,0)}` only** |
| | `fence1x4x2` | `(4,6,1)` | `3185.dat` | Conservative box; **`top_studs` empty**; full `4×1` bottom |

### 3.2 12-Color Palette
`white` (LDraw `15` / BL `1`), `tan` (`19` / `2`), `light_gray` (`71` / `86`), `dark_gray` (`72` / `85`), `black` (`0` / `11`), `brown` (`70` / `88`), `red` (`4` / `5`), `dark_red` (`320` / `59`), `blue` (`1` / `7`), `green` (`2` / `6`), `yellow` (`14` / `3`), `orange` (`25` / `4`).  
(Export-only built-in color: `trans_clear` = LDraw `47` / BL `12`, not part of the DSL vocabulary.)

---

## 4. Compact DSL Contract (`lego/dsl.py`)

- Line format: `<part> <color> <rot> <y> <x> <z>`, lowercase ASCII, single-space separated, `\n` terminated (e.g., `b2x4 red r0 0 2 3`).
- Canonical sort key: `canonical_key(b) = (b.y, b.x, b.z, b.part, b.rot, b.color)`, where `b.rot` is compared as `int` (`0 < 90 < 180 < 270`). Valid canonical sequences are **strictly increasing** on `canonical_key` (no out-of-order or duplicate placements).
- Responsibility split:
  - `parse_dsl(text, *, strict=True)`: validates lexical syntax, catalog vocabulary (`part`, `color`, `rot`), and integer coordinates, raising `DSLParseError(line_no, message)` on failure. It **does not enforce ordering or deduplication**, so unordered or duplicate negative samples can still be parsed and scored by the validator.
    - `strict=True` (default, model evaluation): rejects blank lines, `#` comment lines, leading/trailing/multiple spaces, unknown tokens, or non-integer coordinates.
    - `strict=False` (hand-authored test files): ignores blank lines and `#` comment lines.
  - `serialize_dsl(bricks, *, canonical_sort=True)`: formats bricks into canonical DSL lines; when `canonical_sort=True`, sorts by `canonical_key` without silently dropping duplicates.
  - Out-of-order and duplicate rejections are enforced by `ValidatorState` (`enforce_canonical=True`).

---

## 5. Online Validator Contract (`lego/validator.py`)

Maintains boolean occupancy grid `occupied[48, 16, 16]` and stud grid `top_studs[49, 16, 16]` (`top_studs[0, :, :] = True` represents the implicit 16×16 baseplate).

`ValidatorState.can_place(brick)` / `add(brick)` checks in exact order and returns `ValidationResult(ok, code, brick_index, message)`:

1. `PART_LIMIT_EXCEEDED`: part count already at `MAX_PARTS (200)`.
2. `NON_CANONICAL_ORDER`: `canonical_key(brick) <= canonical_key(last)` when `enforce_canonical=True` (prevents both duplicates and same-anchor ordering ambiguity such as `b2x2c` at `r180` + `b1x1` at `(0, 0, 0)`).
3. `OUT_OF_BOUNDS`: any occupied voxel outside `x in [0, 15]`, `z in [0, 15]`, `y in [0, 47]`.
4. `COLLISION`: any occupied voxel overlaps `occupied`.
5. `NO_SUPPORT`: let `supported = {(x+dx, z+dz) | (dx, dz) in bottom_antistuds(rot) and top_studs[y, x+dx, z+dz]}`; fail if `len(supported) == 0` (guarantees 100% ground connectivity by induction over ascending `y`).
6. `CANTILEVER_EXCEEDED`: for every `(bx, bz) in bottom_antistuds(rot)`, compute minimum Chebyshev distance `min(max(|bx - sx|, |bz - sz|))` to `supported`; fail if any cell exceeds `2`.

**Error & rollback edge behavior:**
- Invalid `Brick` vocabulary passed directly in Python (unknown `part` or `rot not in {0, 90, 180, 270}`) fails fast by raising `KeyError` / `ValueError` rather than returning a physical `ValidationResult`.
- `rollback(steps: int = 1) -> list[Brick]`: raises `ValueError` if `steps < 0` or `steps > len(placed_bricks)`; returns `[]` if `steps == 0`; otherwise undoes the last `steps` placements in `O(volume)` and returns the removed bricks in their **original placement order** (`[b_{n-steps}, ..., b_{n-1}]`).
- Also provides stateless `validate_build(bricks) -> ValidationResult`.

---

## 6. LDraw & BOM Export Contract (`lego/export_ldr.py`)

- **`.ldr` export**:
  - Standard header (`0 Name:`, `0 Author:`, `0 !LDRAW_ORG Unofficial_Model`).
  - `include_baseplate=True` (default): emits a `16×16 plate` (`91405.dat`) at `y = -1` (`Y_ldu = 0`) using `baseplate_color: str = "light_gray"` (LDraw `71` / BL `86`), followed by `0 STEP`.
  - Iterates canonical `bricks`, inserting `0 STEP` whenever `brick.y > prev_y`, expanding each `brick` via `PartSpec.components` into 1 (standard) or 2 (door/window) Type-1 LDraw lines.
- **BOM export**:
  - `export_bom_csv(bricks, *, include_baseplate=False, baseplate_color="light_gray") -> str`: emits CSV with header `bricklink_id,ldraw_id,bl_color_id,color_name,qty`, aggregating counts by expanded `(bricklink_id, ldraw_id, bl_color_id, color_name)` (`ldraw_id` matches `LDrawComponent.ldraw_id`, e.g., `3001.dat`), sorted ascending by `(bricklink_id, bl_color_id)`.
  - `export_bricklink_xml(bricks, *, include_baseplate=False, baseplate_color="light_gray") -> str`: emits standard BrickLink Wanted List `<INVENTORY><ITEM>...</ITEM></INVENTORY>` XML sorted by `(bricklink_id, bl_color_id)`.

---

## 7. Public API Signatures

```python
# lego/catalog.py
@dataclass(frozen=True, slots=True)
class ColorSpec:
    name: str
    ldraw_id: int
    bricklink_id: int


@dataclass(frozen=True, slots=True)
class LDrawComponent:
    ldraw_id: str
    bricklink_id: str
    color_mode: Literal["inherit", "trans_clear"] = "inherit"
    local_offset_ldu: tuple[float, float, float] = (0.0, 0.0, 0.0)
    local_base_rot: int = 0  # 0 | 90 | 180 | 270


@dataclass(frozen=True, slots=True)
class PartSpec:
    code: str
    size_xyz: tuple[int, int, int]  # (W_x, H_plates, W_z) at r0
    voxels: tuple[tuple[int, int, int], ...]  # occupied (dx, dy, dz) at r0
    top_studs: tuple[tuple[int, int], ...]
    bottom_antistuds: tuple[tuple[int, int], ...]
    components: tuple[LDrawComponent, ...]


@dataclass(frozen=True, slots=True)
class RotatedGeometry:
    size_xyz: tuple[int, int, int]  # (R_x, H_plates, R_z)
    voxels: tuple[tuple[int, int, int], ...]
    top_studs: tuple[tuple[int, int], ...]
    bottom_antistuds: tuple[tuple[int, int], ...]


def get_part(code: str) -> PartSpec: ...
def get_rotated_geometry(code: str, rot: int) -> RotatedGeometry: ...  # cached
def get_color(name: str) -> ColorSpec: ...


# lego/dsl.py
class DSLParseError(ValueError):
    line_no: int
    message: str


@dataclass(frozen=True, slots=True)
class Brick:
    part: str
    color: str
    rot: int  # 0 | 90 | 180 | 270
    y: int
    x: int
    z: int


def canonical_key(brick: Brick) -> tuple[int, int, int, str, int, str]: ...
def parse_dsl(text: str, *, strict: bool = True) -> list[Brick]: ...
def serialize_dsl(bricks: Sequence[Brick], *, canonical_sort: bool = True) -> str: ...


# lego/validator.py
class ValidationErrorCode(str, Enum): ...


@dataclass(frozen=True, slots=True)
class ValidationResult:
    ok: bool
    code: ValidationErrorCode | None = None
    brick_index: int | None = None
    message: str = ""


class ValidatorState:
    def can_place(self, brick: Brick, *, enforce_canonical: bool = True) -> ValidationResult: ...
    def add(self, brick: Brick, *, enforce_canonical: bool = True) -> ValidationResult: ...
    def rollback(self, steps: int = 1) -> list[Brick]: ...


def validate_build(bricks: Sequence[Brick]) -> ValidationResult: ...


# lego/export_ldr.py
def export_ldr(
    bricks: Sequence[Brick],
    *,
    name: str = "moc",
    include_baseplate: bool = True,
    baseplate_color: str = "light_gray",
) -> str: ...
def export_bom_csv(
    bricks: Sequence[Brick],
    *,
    include_baseplate: bool = False,
    baseplate_color: str = "light_gray",
) -> str: ...
def export_bricklink_xml(
    bricks: Sequence[Brick],
    *,
    include_baseplate: bool = False,
    baseplate_color: str = "light_gray",
) -> str: ...
```

---

## 8. PR Breakdown & Test Matrix

| PR | Branch | Est. LoC | Required `pytest` Cases |
| --- | --- | --- | --- |
| `PR #0` | `chore/repo-ci-scaffold` | ~150 | CI (`ruff` + `pytest`) green on GitHub Actions; RFC & PR templates in place |
| `PR #1` | `feat/part-catalog` | ~250 | 30 parts & 12 colors completeness; `b2x2c` 4-rotation L-voxels; `tile`/`sr1x2`/`fence` empty `top_studs`; `si2x2`/`arch1x4` exact `bottom_antistuds` |
| `PR #2` | `feat/compact-dsl` | ~200 | Parse/serialize round-trip; `canonical_key` sorting (`rot` as `int`); unordered inputs parse cleanly; invalid tokens/coords/blank lines raise `DSLParseError` with `line_no` in `strict=True` |
| `PR #3` | `feat/online-validator` | ~300 | Bounds/collision/order checks (including `b2x2c` at `r180` + `b1x1` same-anchor ordering); stacking on `tile` or `slope` face returns `NO_SUPPORT`; `b1x6` bridging 4-stud gap passes; single-end diving board & single-pillar `arch1x4` return `CANTILEVER_EXCEEDED`; `rollback()` exact restore & invalid `steps` raise `ValueError` |
| `PR #4` | `feat/ldr-export` | ~250 | LDU/Y-down math, `local_offset_ldu`/`local_base_rot` composition & `det=+1` rotation matrices; door/window expand to 2 LDraw lines & split BOM CSV/XML rows; default `light_gray` baseplate; `0 STEP` on `y` increment; 3 hand-authored builds verified clip-free in BrickLink Studio |
