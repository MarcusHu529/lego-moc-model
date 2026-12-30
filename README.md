# lego-moc-model

> **Status:** Actively in development (`v1` micro-architecture track).

A specialized small autoregressive model for generating and completing micro-architecture brick MOCs (My-Own-Creations).

Built on `Qwen3-0.6B` LoRA (scalable to `1.7B`), the model operates on a `16×16` baseplate (`60–200` parts) using a compact semantic DSL. Stateful token-level constrained decoding and two-tier physics verification guarantee buildable outputs that export directly to BrickLink Studio (`.ldr`), BrickLink Wanted Lists (`.xml`), and CSV bills of materials.

---

## Why a Brick-by-Brick Model Instead of LLM → Procedural JSON?

A pure parametric generator can always produce valid houses, so any learned model must justify its existence beyond memorizing templates. This project is designed around four pillars:

1. **Dual-task formulation** — Supports both **Text-to-MOC** (generation from scratch) and **Partial-Build Completion** (extending an existing prefix of bricks with natural-language instructions), which fixed template generators cannot handle.
2. **Real multi-part geometry** — Goes beyond single-height cuboid grids by modeling `brick`, `plate`, `tile`, `slope`, and pre-assembled atomic doors/windows with explicit `top_studs` and `bottom_antistuds` masks.
3. **Procedural cold-start + real-set transfer** — Uses a high-variety modular micro-architecture generator to bootstrap, then mixes in filtered real architectural sets and sub-assemblies from the LDraw Official Model Repository (`OMR`).
4. **Verifiable physics alignment** — Combines fast online voxel/stud checks with a simplified `scipy` HiGHS linear-programming (`LP`) static equilibrium solver to automatically label preference pairs for offline `DPO`.

---

## Architecture Overview

```text
Prompt (+ optional partial-build brick prefix)
  -> Qwen3-0.6B LoRA (optional scale-up to 1.7B)
  -> Compact semantic DSL (<part> <color> <rot> <y> <x> <z>)
  -> Stateful token-level LogitsProcessor (grammar trie + live legal y/x/z mask)
  -> Online validator O(1)/brick (collision, stud bonding, cantilever, connectivity)
  -> Dead-end / post-hoc LP rollback (+ optional Best-of-N)
  -> Simplified LP static equilibrium check (scipy HiGHS) + wall-interlocking ratio
  -> Export: .ldr (0 STEP) + BrickLink XML + CSV BOM
  -> Preview / Eval: LDView CLI batch renders + Three.js LDrawLoader 3D web app
```

---

## Compact Semantic DSL

Each brick occupies one line, sorted bottom-up in canonical raster order (`y → x → z`), using integer minimum-corner coordinates (`x/z` in studs, `y` in plates; `1 brick = 3 plates`) with rotation placed before coordinates so decoding can mask illegal placements exactly:

```text
# <part> <color> <rot> <y> <x> <z>
b2x4 red r0 0 2 3
p2x4 white r90 3 5 3
s2x2 dark_red r180 9 2 3
door1x4x6 brown r0 0 6 2
```

- **Why semantic short codes?** Tokens like `b2x4` and `door1x4x6` preserve part-size semantics for small language models and keep a 200-brick build within ~`1.6k–2.0k` tokens (roughly half the length of verbose LDraw IDs with key-value tags).
- **Why pre-assembled doors/windows?** Doors and windows act as atomic solid blocks in the DSL and occupancy grid (preventing nested frame/glass false collisions) and expand into frame + leaf/transparent glass on `.ldr` and BOM export.

---

## v1 Scope & Non-Goals

| Dimension | v1 Specification |
| --- | --- |
| Theme | Unified micro-architecture: small houses, cottages, storefronts/cafes |
| Baseplate | `16×16` studs |
| Part count | `60–200` parts (`≤ 200`) |
| Part catalog | ~30 basic parts (`brick`, `plate`, `tile`, `slope`, atomic door/window, arch, fence) |
| Color palette | 12 common colors (`trans_clear` reserved for window glass on export) |
| Tasks | Text-to-MOC + Partial-Build Completion |
| Prompt input | Short natural-language descriptions (text-to-MOC & completion instructions) |
| Target compute | Local RTX 3070 Laptop (8 GB) + Colab/Kaggle free GPU (`Qwen3-0.6B`) |

**Out of scope for v1:** Technic mechanisms, SNOT sideways building, curved/organic sculptures, large buildings, detailed interiors, and image-to-MOC input.

---

## Roadmap

Built in two phases (~5–7 hours/week over 7 weeks):

- **Phase 1 — Core Loop (Weeks 1–3)**
  - **Week 1 (`RFC-001`):** Part catalog, compact DSL, online voxel/stud validator, `.ldr`/BOM export, and BrickLink Studio verification.
  - **Week 2 (`RFC-002`):** Modular micro-architecture generator (`5k` subset) + `LDView` CLI inspection pipeline.
  - **Week 3 (`RFC-003`):** Stage A `Qwen3-0.6B` LoRA SFT + stateful token-level `LogitsProcessor` with rollback.
- **Phase 2 — Differentiation & Showcase (Weeks 4–7)**
  - **Week 4 (`RFC-004`):** `20k–30k` dual-task dataset (with Partial-Build Completion), 4-style prompt paraphrasing, and filtered `OMR` architectural sub-assemblies.
  - **Week 5 (`RFC-005`):** Simplified `scipy` HiGHS `LP` static equilibrium checker + offline verifiable-physics `DPO`.
  - **Week 6 (`RFC-006`):** Fixed 50-prompt benchmark, internal ablations (`SFT` vs. `SFT+DPO` vs. `SFT+DPO+Constrained`), and external baselines (LLM direct, BrickGPT, procedural random).
  - **Week 7 (`RFC-007`):** Gradio + embedded Three.js `LDrawLoader` 3D preview app (step-by-step slider, physics health panel, `.ldr`/`.xml` export) deployed to Hugging Face Spaces + Studio gallery.

---

## Engineering Workflow

Every change follows five quality gates:

1. **RFC / Tech Spec** — Written design with interfaces, invariants, edge cases, and acceptance criteria; explicitly approved before branching.
2. **Atomic PR Tickets** — Each feature/fix broken into single-purpose PRs targeting `200–400` lines of effective code.
3. **Feature Branch + Tests + CI** — Dedicated branch, `pytest` unit tests, green `ruff check` / `ruff format --check` / `pytest` CI, and structured PR description.
4. **Context-Isolated Code Review** — Separate clean Reviewer session inspecting only the approved RFC and `git diff main...HEAD`, triaged by `P0 Blocker` / `P1 Major` / `P2 Nit`.
5. **ML Eval Gate** — Quantitative comparison table on fixed evaluation sets archived under `eval/reports/` for every data, training, or decoding change.

---

## License & Legal Notice

- Licensed under the [MIT License](LICENSE).
- This is an unofficial personal/research project. It is **not** affiliated with, sponsored by, or endorsed by the LEGO Group.
- Any real-set architectural data derived from the LDraw Official Model Repository (`OMR`) will carry CC BY attribution when incorporated in Phase 2.
