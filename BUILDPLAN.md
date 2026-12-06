# BUILDPLAN.md — GuildDraw · Road to Version 1.0

A focused, open-source 2D drafting application for acetate / horn eyewear design.
Built on Python + PySide6 (Qt 6). Single purpose: give a maker all the tools to
draw a frame front, temples, and hinge pockets, verify them against a face photo,
and export clean DXF for GuildModel — and nothing else.

> **This document is the v1.0 roadmap.** The full v0.x history — every completed
> phase (0–19), the resolved GuildModel intake Q&A, and the detailed feature specs —
> is archived verbatim at **`docs/BUILDPLAN-v0.9-archive.md`**. Sections of the
> archive are referenced below as *(archive §N)*.

---

## Status snapshot *(2026-06-21, v1.0.0-rc2.dev — M1–M9 complete (rc1c); building the **Road to rc2** (M10–M14): generic DXF import, bevel model + lens-locked boxing, auto-resize, drill holes, release engineering. **Road to rc2 (M10–M14) ✅ COMPLETE** (162 tests): M10 generic DXF import, M11
bevel + lens-locked boxing, M12 snap/lock auto-resize (+ chain, DBL, outline-lock),
M13 drill holes + Pockets/Holes library + OMA `DRILLE`, M14 release engineering +
`v1.0.0-rc2` installer. **Uncommitted, pending user review/commit + tag.** 1.0
still gated on GuildModel hardware round-trip)*

**Working:** all drawing tools (line, spline, circle, arc), node/handle editing,
snapping (nodes/handles/midpoints/quadrants/mirror/origin), trim/split/offset,
join/explode/split-at-node, mirror system (ghost, bake, mirror-close), move gizmo +
point move, dimension lines, four tabbed workspaces (Frame Front, Temple R,
Temple L, Hinge Pocket) with Mirror Copy, hinge library, construction/boxing/stock/pad
guides, dark mode, configurable toolbar + hotkeys, `.gdraw` ZIP format, SVG round-trip,
DXF R2000 SPLINE export with validator, PNG render, PyInstaller Windows build,
layers panel + groups, on-curve snap, clipboard + Transform dialog, OMA lens-trace
import/export (TRCFMT format 1), frame fill overlay, ENGRAVING text objects,
print/PDF at 1:1 scale.

**Not yet built:** GuildModel hardware round-trip (blocked on the GuildModel
redevelopment), BRIDGE layer tooling.

**Code health:** ~10,900 lines; geometry core is solid. The M1 bug list is fixed
(v0.9.1), the repo is under git, and data safety landed in v0.9.2 (dirty-flag
guards, atomic saves with .bak, autosave/crash recovery, surfaced load errors,
Recent Files). v0.9.3 added the test suite (65 tests) and a ruff-clean
codebase. v0.9.4 centralized tool switching, document mutations
(`WorkspaceState` primitives), and mirror math (`geometry.mirror_curve`).
v0.9.5–0.9.6 delivered the maker-UX round (Layers panel v2 with eye/padlock
icons as the single layer interface, Group/Ungroup, grouped hinge imports,
Point Move root-cause fixes) and the M6 workflow set (on-curve snapping,
copy/paste/duplicate, Transform dialog, workspace-aware validation + DXF
mirror orientation, select-all). v0.9.7 shipped M7: OMA/DCS lens-trace
interchange (`export/oma.py`, Qt-free, 16 tests incl. the <0.05 mm round-trip
criterion) with File > Import/Export wiring. v0.9.8 shipped M8: frame fill
overlay, re-editable ENGRAVING `TextObject`s (`textpath.py`, Text tool,
DXF-time outline conversion), and 1:1 print/PDF with a 50 mm verification
ruler (suite: 88). Next: M9 GuildModel validation + release.

*2026-10-15.* v1.3.1 is published (`b9bdef7`, 2026-10-05); the tree is clean
but for two of the maintainer's scripts under `scripts/`: `batch_catalog.py`,
rolled into the app in the *Road to 1.4* round below, and `build_archive.py`,
the maintainer's own, never tracked. 738 tests collect. GuildModel's
2026-10-14 round is committed (`05b84bc`, shipping as 1.8.2) and changed what
the handoff assumes; *Road to 1.4* records it and is the next work, released
beside GuildModel 1.8.2 with a video update.

*2026-10-15, later.* Three of the four *Road to 1.4* items landed in one
session and were committed after review: the origin visible and checked
(the temple core line, two validator warnings, the temple blank as a
preference), *File ▸ Export ▸ Catalog PDFs for a Folder…* on an engine the
script now shares, and the `.gdraw` contract test with the layer tooltips.
Item 2, *Open in GuildModel*, was built and dropped the same day: the apps
never launch each other (see the item). The review fixed three faults first
(items 1 and 3). 776 tests.

*2026-10-15, the leap.* There is no 1.4.0: the 1.4 round and GuildModel's
held 1.8.2 work ship inside **2.0.0 on both sides** (*Road to 2.0* below).
GuildModel's side is complete (§8a inlays, M21 to M26). Item 1 here, the
INLAY layer, is committed, with a rule the review added: a seat never
crosses a decorative opening. The maker added two items the same day,
Inlay Fill and View Obverse (items 7 and 8; the obverse turns every tab left
to right). 787 tests. Next: those two, then item 3's writer and item 5;
item 6 is decided after item 5.

*2026-10-15, the evening round.* Items 7, 8 and 5 landed, and item 3's
writer: Inlay Fill, View Obverse, the guide sizes in the `.gdraw` (read back
on open), and the dock's folding sections, committed one item each after
review. The maker passed on item 6, the drafting round. 855 tests. Next:
GuildModel's reader of the `guides` key, in a GuildModel session; items 2
and 4 wait on GuildModel; the release, item 10, comes last, beside
GuildModel's.

*2026-10-15, late.* Separated rims evaluated in both apps (item 9):
GuildDraw's side landed and GuildModel's was handed off, the Ghost in its
reader first. With it landed the folder catalog's Inlay Fill, PNG export
through View Obverse, and a quiet face label on trial; the maker's example of
a bridge mount followed on 2026-10-16. Committed as two commits. 875 tests.
Next: GuildModel's session.

---

## 1. Goal & scope *(unchanged — archive §1)*

Draw a frame half → mirror it → verify on a calibrated face photo → export DXF
that GuildModel machines without manual repair. Temples and hinge pockets get the
same treatment in their own workspaces.

Explicit non-goals: gradients, layers-as-art, filters, general-purpose vector
editing, anything not related to eyewear drafting.

## 2. Export contract (GuildModel — confirmed, do not break)

- **DXF R2000 (AC1015), SPLINE entities** — exact cubic Bézier → B-spline
  (`ezdxf.math.bezier_to_bspline`). Never pre-flatten. GuildModel tessellates at
  0.01 mm.
- **Units: true mm at 1:1.** GuildModel ignores `$INSUNITS`; we set 4 by convention.
- **Closed contours**: endpoints within **0.1 mm** auto-close.
- **Strict layers**: `OUTLINE` ×1, `LENS` ≥1 (*2026-06-17:* at least one lens
  required — the classic pair is two, but aviators and similar carry more, so
  the validator now accepts any positive count rather than exactly two),
  `BRIDGE`/`HINGE` optional (machined), `REF` ignored, `SCULPT` (back-surface),
  `ENGRAVING` (temples).
- **Y-axis**: scene is Y-down; DXF is Y-up — negate Y, swap+negate arc angles.
- Full details and resolved Q&A: archive §4, §13.

**Open contract question (carried over):** asymmetric frames — does importing two
distinct LENS entities set `symmetric = False` in GuildModel, or does it overwrite
the OS lens? Resolve during M8 hardware validation.

**2026-10-15 addendum — the `.gdraw` and the origin.** Since GuildModel 1.8.1
the `.gdraw` itself is the handoff, not only the DXF: GuildModel's
`core/io_import/gdraw.py` reads `front` / `temple_r` / `temple_l`, each with
`curves` (`kind`, `layer`, `closed`, `nodes` of `x`, `y`, `cp_in`, `cp_out`;
`radius`, `start_angle`, `end_angle` for circles and arcs), `texts`,
`forming`, `mirror`, `enabled`, and the file's `active_tab`. These keys are
frozen as the DXF layers are; a rename needs GuildModel's reader changed first
and a round-trip test. GuildModel 1.8.2 places a part by the drawing's origin:
its blank is centered on the design origin, a temple's y = 0 is kept on the
blank's center line (the core), and a front is taken as drawn against that
blank. The stock and pad guides are centered on the origin already; that is
the contract, now stated. ENGRAVING, since 1.8.1: a closed drawn curve is a
filled shape, a closed curve inside it an island, an open curve a traced
stroke, text as stroke centerlines (a `.gdraw` keeps text as text; a DXF
temple is unchanged). GuildModel watches the open drawing for a save;
GuildDraw's save is atomic (a temp file replaced into place beside the
`.bak`), so the watcher sees one complete file. Do not regress it.

**2026-10-15 addendum — INLAY (2.0).** A ninth layer, `INLAY`, on the front
and the temples: a closed seat for a plaque, a laminate or a plate. The
drawing carries geometry only; GuildModel keeps depth, face (the visible face
by default), step-or-island and the floor per inlay. Nested seats are steps;
a seat inside a HINGE curve is a step in the hinge pocket's floor. The
validator refuses a seat outside the profile, one crossing a LENS, DRILL or
HINGE curve or a decorative opening, and two seats that overlap without
nesting. Never mirrored. GuildModel 2.0 reads it, models it in all three
kernels and cuts it (its §8a).

---

# Road to 1.0

Nine milestones. Each is small enough to finish in one or two sessions, ends in
a working app, and gets a version bump + git commit. Order matters: stabilization
and data safety come before features, because every later milestone builds on
being able to trust saves, undo, and the test suite.

> **2026-06-09 replan:** OMA lens-trace import/export was promoted from the
> Tier B candidate list to its own pre-1.0 milestone (M7) — opticians deriving
> frames from traced lenses is a headline workflow, not a nice-to-have.
> Visualization moved to M8; GuildModel validation + release became M9.

## M1 — Stabilization (v0.9.1) · *fix the confirmed bugs* — ✅ DONE 2026-06-09

Findings from the 2026-06-09 full-code review. All verified against source.
**All 14 fixes + the Shapely hard-import landed in v0.9.1** (verified by compile
check, geometry sanity tests, and a GUI launch smoke test). Notable
implementation details: `geometry.point_at_t()` (exact evaluator) and
`geometry.arc_bbox()` were added; `dedup_ts` was replaced by mm-space
`dedup_ts_mm`; ghosts now update in place via `FrameScene._update_ghost_for`;
DimItem drags gained a 4 px threshold and an undo hook
(`FrameScene.set_dim_drag_callback`); hotkeys are suppressed while a
`QLineEdit`/spinbox has focus; zoom is clamped to 1%–10,000% via
`CanvasView.zoom_by`.

| # | Bug | Where | Fix |
|---|---|---|---|
| 1 | Offset live preview crashes (`TypeError`) on every typed digit | `tools/offset.py` `_update_preview` — `CurveItem(off_c, self._scene)` | Drop the second argument |
| 2 | Ctrl+Z crashes in target workspace after Mirror Copy | `app.py` `_copy_temple_to_other` pushes a raw *list* onto the undo stack; `_restore_snapshot` expects `{"curves":…, "dims":…}` | Push a proper snapshot dict (curves + dims) |
| 3 | Restored bookmarks get corrupted by later edits | `_restore_bookmark` installs the snapshot's live objects | `copy.deepcopy` the snapshot on restore |
| 4 | Frame width wrong when only one side is drawn | `_refresh_measurements` doubles the half-bbox width | Use `2 × max(|x − mirror_x|)` |
| 5 | Arcs inflate every bbox (measurements, SVG viewBox) | `_curves_bbox` + `svg._content_bbox` treat arcs as full circles | Compute true arc extents (endpoints + contained quadrant points) |
| 6 | Trim/Split tool switching leaves Offset/PointMove half-active (stale HUD) | `_set_tool_trim` / `_set_tool_split_curve` skip `_deactivate_cursor_tools()` | Call it (or see M4 tool registry, which eliminates the class of bug) |
| 7 | Ghost toggle silently rewrites `mirror_on_startup` pref (incl. programmatic uncheck in Mirror bake) | toggled → `_save_prefs` wiring | Separate "session state" from "startup default"; only the Settings dialog writes startup prefs |
| 8 | Export SVG mis-titles the window / status as "Saved" | `_export_svg` routes through `_do_save` | Give export its own path that doesn't touch title or `_current_path` |
| 9 | Single-key hotkeys fire while HUD text fields have focus | `QShortcut` with `WindowShortcut` context | Guard targets when a `QLineEdit` has focus, or switch to `WidgetWithChildrenShortcut` on the canvas |
| 10 | Unbounded wheel zoom (degenerate transforms) | `CanvasView.wheelEvent` | Clamp zoom to ~1%–10,000% |
| 11 | DimItem offset-drag: no undo snapshot; any left-press starts a drag | `canvas/dim.py` | Snapshot on drag start (threshold the drag like CanvasView does); delete dead `_drag_offset_start` |
| 12 | Trim/split tolerances are fractions of whole-curve t (`_T_TOL = 0.04`, `0.01 < t < 0.99`) — merges/ignores intersections on many-segment outlines | `geometry.py` | Convert tolerances to mm-space using sample spacing |
| 13 | Ghost rebuild churn: `_update_ghosts` destroys/recreates **all** ghosts on every `refresh_curve` (every drag mouse-move) | `canvas/scene.py` | Keep ghost items; `setPath()` only the changed curve's ghost |
| 14 | Hinge import centers circles/arcs by center node only (lands off-center) | `_import_from_library` | Use radius-aware bbox |

**Also in M1:** make Shapely a hard import (it's in requirements; the silent
no-Shapely fallback makes Trim/Split mysteriously dead instead of failing loudly).

## M2 — Data safety (v0.9.2) · *never lose a maker's work again* — ✅ DONE 2026-06-09

1. ✅ **`git init`** + initial commit + `.gitignore` — done at the start of M1;
   tags `v0.9.1`, `v0.9.2`.
2. ✅ **Dirty flag + unsaved-changes guard** — single document-wide flag set by
   `_push_undo_snapshot` (plus calibration, face images, bookmarks, Mirror
   Copy, forming spins, undo/redo); cleared on save/open/new. `closeEvent`,
   File → New, File → Open, and Open Recent all run `_confirm_discard()`
   (Save / Discard / Cancel). Title shows `GuildDraw <ver> — <name>*`.
3. ✅ **Surface load errors** — `load_gdraw` returns an `errors` list; on a
   partial load the app warns, sets `_current_path = None` (forcing Save As so
   the original is never overwritten with empty tabs), and marks dirty.
4. ✅ **Backup-on-save** — `_do_save` writes `<file>.tmp`, moves the previous
   version to `<file>.bak`, then atomic-replaces. A mid-write failure can
   never destroy the existing file.
5. ✅ **Autosave / crash recovery** — 3-minute timer writes
   `~/.guilddraw/autosave/recovery.gdraw` (+ JSON sidecar with source path and
   timestamp) whenever dirty; cleared on save / clean close / New. On launch,
   an existing recovery file triggers a restore prompt; restored content keeps
   the original document path and is marked unsaved.
6. ✅ **Recent Files** — File → Open Recent (8 entries, persisted in prefs,
   full-path tooltips, Clear Recent, missing files pruned on click).

*Also fixed en route (user-reported):* toolbar visibility is now the AND of
Settings prefs and per-workspace rules — the Settings dialog no longer
resurrects workspace-hidden buttons (e.g. Mirror Copy on Front), and tab
switches no longer resurrect pref-hidden ones.

*Known gap (accepted):* dragging an unlocked reference image doesn't mark the
document dirty (image position is saved but the drag bypasses all hooks);
revisit in M4 when document state is centralized.

## M3 — Engineering foundation (v0.9.3) · *tests + tooling* — ✅ DONE 2026-06-09

1. ✅ `pytest` + `ruff` in `requirements-dev.txt`; `pyproject.toml` configures
   pytest (`tests/`) and ruff (F/E9/B — bug rules only, style rules off to
   respect the aligned-assignment house style).
2. ✅ **45 tests, all green, <1 s**: `tests/test_geometry.py` (point_at_t,
   arc_bbox, mm-space dedup incl. the old 0.04-t regression, intersections +
   endpoint filtering, split continuity, segment extraction incl. wrapping,
   offset invariants), `tests/test_svg_roundtrip.py` (every curve kind, handles,
   weights, dims, bookmarks, metadata, mirrored-curve exclusion),
   `tests/test_validate.py` (counts, mirror doubling, closure tolerance),
   `tests/test_gdraw.py` (4-workspace round-trip, corrupt-tab error reporting,
   legacy temple.svg mapping), `tests/test_dxf.py` (entity types/layers, closed
   flag, Y-negation, arc angle swap+negate, mirror-layer duplication).
3. ✅ **Ruff clean** — fixed ~39 findings: dead module/local imports (incl. the
   shadowing re-import block in `WorkspaceState.__init__`), unused locals, a
   latent undefined-name in scene.py's MirrorAxis annotation, `zip(strict=True)`
   on the workspace/tab pairings.
4. ⏭ Mirror-math reflection tests deferred to M4 (written alongside the
   dedupe of the four duplicated implementations they'll be guarding).

## M4 — Architecture cleanup (v0.9.4) · *make the next ten features cheap* — ✅ DONE 2026-06-10

1. ✅ **Single tool-switch path.** `_teardown_tools(clear_selection)` is the one
   place every tool gets deactivated (draw, circle, dim, cursor tools, measure
   bar, optional selection clear); the ten `_set_tool_*` setters are now
   2–4-line activate calls. The per-setter drift bug class (M1 #6) is gone.
2. ✅ **Workspace document primitives.** `WorkspaceState` owns
   `take_snapshot / push_undo_snapshot / add_curve / remove_curve / add_dim /
   remove_dim / clear_geometry / clear_document / restore_snapshot / undo /
   redo` — the single source of truth for snapshot shape and doc↔scene
   consistency. MainWindow's undo/redo, New, file load, Temple Copy, and all
   14 hand-rolled list+scene mutation pairs now go through them; cross-workspace
   code uses the same methods as active-workspace code (the M1 #2 bug class is
   structurally gone). The read-accessor proxy properties remain (deleting them
   is mechanical churn deferred until a milestone needs to touch those lines).
3. ✅ **One mirror transform.** `geometry.mirror_curve(curve, axis_x,
   horizontal)` replaces the four near-identical implementations (scene ghosts,
   DXF export, Mirror bake, Temple Copy) plus a fifth point-mapper in the
   draw-tool preview ghost. Guarded by `tests/test_mirror.py` (13 tests:
   reflection invariants per curve kind/axis, metadata preservation,
   double-mirror identity) — written before the implementation.
4. ✅ **Dead model classes deleted** — `Document` / `WorkspaceDocument` removed
   from `document.py`; `WorkspaceState` + its primitives are the live model.
5. ⏭ `QUndoStack` migration — skipped (optional); snapshot undo behind
   `WorkspaceState.undo()/redo()` is now a one-file swap if ever wanted.

## M5 — Maker UX (v0.9.5–v0.9.6) · *layers, groups, reliable moves* — ✅ DONE 2026-06-10

### Landed 2026-06-10 (v0.9.5) — from the maker session

- ✅ **Layers panel** (sidebar tab 1, Fusion/Inkscape-style): tree of the active
  workspace's layers with every object listed beneath; per-layer **Show** and
  **Lock** checkboxes; clicking an object row selects it on canvas. Hidden
  layers vanish and offer **no snap targets**; locked layers stay visible and
  snappable (reference geometry) but can't be selected, trimmed, split,
  offset, or Alt+click-cycled. States persist in the SVG/.gdraw metadata
  (`"layers"` key) and reset on File > New. Panel auto-refreshes via
  `WorkspaceState.on_document_changed`.
- ✅ **Group / Ungroup** (Ctrl+G / Ctrl+Shift+G, Edit menu): `Curve.group_id`
  (persisted, `"group"` key). Selecting any member selects the whole group;
  grouped curves move as a rigid unit and expose **no node dots** (node insert
  is blocked too).
- ✅ **Hinge-import distortion bug fixed**: imports arrive as a group, so the
  pocket can't be warped by accidental node drags + endpoint-snap onto frame
  geometry at the origin. Root cause: loose curves at origin + 12 px endpoint
  drag-snap onto overlapping frame curves.
- ✅ **Point Move reliability fixed**: root cause — activating the tool strips
  `ItemIsSelectable`, which *clears the Qt selection*; the handler then fell
  back to a stale press-time capture that was only sometimes right. Now the
  selection is captured before activation, and the view's drag capture is
  cleared on every mouse release.

### Landed 2026-06-10 (v0.9.6) — second maker session

- ✅ **Point Move snap fix** — root cause: only draw tools registered curves
  with the SnapEngine, so Point Move had **zero snap targets** until a draw
  tool had been used (the "can't place an imported hinge" bug). The snap
  engine is now wired to the live curve list at workspace creation.
- ✅ **Layers panel v2, consolidated into Properties** — the layer combo is
  gone; the tree is THE layer interface: headerless, eye/padlock icon toggles
  (4 new SVGs: layer-show/hide/lock/unlock, theme-colored), click a layer name
  to set the **active drawing layer** (bold), click an object to select it,
  right-click for *select all on layer* / *move selection to layer* (the
  combo's old reassignment job). Selecting a curve makes its layer active and
  highlights its row.
- ✅ **Tab-switch mid-draw** now explicitly cancels the departing workspace's
  in-progress drawing with a status message (was a silent discard).

### 2026-06-08 demo retest list — resolved

- ✅ Dim drag detaching anchors — fixed in M1 #11 (drag threshold +
  offset-only); code-verified.
- ✅ Frame-width recompute error after mirror+join — fixed by M1 #4/#5.
- ✅ Snap along curve segments — shipped in M6 #1.
- ✅ Tab-switch mid-draw — explicit cancel + message (above).
- ✅ Click selection over Alt+Click — mitigated structurally: lock/hide the
  layers you're not working on; groups select as units.
- ◑ Closed-unless-reobserved (could not reproduce in code): boxing-guide
  asymmetry (`_mirror_on` is unused — both boxes always draw), move-gizmo
  origin (always selection-bbox center), mirror-axis re-snap (endpoint
  drag-snap targets the axis), 2-point calibration (dialog flow present).
  Reopen with repro steps if they resurface in real use.

## M6 — Workflow features (v0.9.6) · *carried-over CAD essentials* — ✅ DONE 2026-06-10

1. ✅ **Snap along curve segments** — nearest-point-on-curve target in
   `SnapEngine`: lowest priority (point targets always win, since every node
   lies on its curve), sample-based with bbox pre-reject, hidden layers
   excluded, hollow steel-blue **diamond** indicator. Unblocks OUTLINE→LENS
   scallop/extrusion connectors.
2. ✅ **Copy / Paste / Duplicate** (Ctrl+C/V/D, Edit menu) — in-memory
   clipboard survives workspace switches; paste lands at +5 mm, selected,
   undo-safe; pasted groups get fresh ids; layers that don't exist in the
   target workspace remap to REF with a status note.
3. ✅ **Transform dialog** (Ctrl+T) — Scale X/Y % with aspect lock, rotation,
   pivot = selection center or origin. Uniform scale keeps circles/arcs
   analytic (radius scales, arc angles shift under rotation); non-uniform
   scale converts via new `geometry.circle_to_spline` / `arc_to_spline`
   (≤0.1% radial error, tested).
4. ✅ **Workspace-aware export + validation** — `validate(curves, mirror_on,
   workspace_type)`: front OUTLINE×1+LENS×2; temple OUTLINE×1, LENS
   forbidden; hinge HINGE≥1, OUTLINE/LENS forbidden. `export_dxf(...,
   horizontal=)` mirrors temple exports across y=0 (was the wrong axis).
   Tested for both.
5. ✅ **Selection & layer QoL** — Ctrl+A select-all (visible + unlocked only);
   select-by-layer and move-to-layer via the Layers panel context menu;
   per-layer show/hide + lock shipped in v0.9.5.

## M7 — OMA lens-trace interchange (v0.9.7) · *traced lenses in, lens shapes out* — ✅ DONE 2026-06-10

**Why pre-1.0:** opticians with a frame tracer can capture a customer's
existing lens shape as OMA data; importing that trace as editable LENS
geometry turns GuildDraw into "derive a frame from a traced lens" — a
headline workflow. Export closes the loop with labs and edgers.

**Format ground truth:** OMA / The Vision Council Data Communication
Standard (DCS). ASCII `LABEL=value;value` records. Lens traces:
`TRCFMT=<fmt>;<n points>;<E|U spacing>;<side R|L>;…` followed by `R=`
records carrying radii in **1/100 mm** at equally spaced angles (format
**1** = ASCII signed integers; format **4** = packed binary). Frame box
records: `HBOX`, `VBOX`, `DBL`, `FED`, `CRIB`. Reference implementation:
[eeng/lens_protocol](https://github.com/eeng/lens_protocol) (Ruby, MIT) —
record parser/builder structure, TRCFMT two-dataset (R then L) handling,
R-records emitted in 10-value chunks; it implements format 1 only, which
confirms format 1 as the safe baseline.

Scope (all landed 2026-06-10):

1. ✅ **`framedraft/export/oma.py`** — standalone, Qt-free module:
   - `parse_oma(text) -> OmaJob` — generic record parser, TRCFMT/R dataset
     extraction per side (format 1, E spacing), 1/100 mm → mm; unknown records
     preserved verbatim through a parse → build round trip; specific
     ValueErrors for format 4 / U spacing / count mismatches / malformed lines.
   - `trace_to_curve(radii_mm) -> Curve` — polar (equal angles, CCW, y-up OMA
     frame) → scene y-down Cartesian → closed Catmull-Rom spline decimated to
     ~32 nodes; non-positive (invalid tracer) radii skipped angle-correctly.
     `compute_catmull_handles` moved from tools/draw.py into geometry.py so
     Qt-free modules can build splines (draw.py re-exports it).
   - `curve_to_trace(curve, n=400) -> radii` + `boxing_center(curve)` —
     θ-unwrap + winding/monotonicity checks reject non-star-shaped contours
     with a clear message; equal-angle resample about the bbox center.
   - `build_oma(job) -> text` — CRLF, R records in 10-value chunks, preserved
     records first.
2. ✅ **Import UI** — File → Import → OMA Lens Trace…: lenses land in Frame
   Front (auto tab-switch) on the LENS layer, boxing centers on y=0, nasal
   edges at DBL from the file (else boxing-guide DBL), side R/OD at negative x;
   undo-safe + dirty; single-side files note that the mirror ghost previews
   the other side.
3. ✅ **Export UI** — File → Export → OMA Trace… (Frame Front only): exactly
   2 LENS contours after mirror doubling, 0.1 mm closure rule, OD/OS assigned
   by boxing-center x; emits HBOX/VBOX/DBL/FED computed from the geometry.
4. ✅ **Tests** — 16 in `tests/test_oma.py` (suite: 81): golden-file parse,
   tolerance cases, error cases, build chunking, circle fidelity both ways,
   invalid-point skipping, non-star rejection, and the release criterion
   import → export → reimport round-trip (< 0.05 mm; measured ~0.02 mm worst
   on a lens-like shape incl. 1/100 mm quantization). Offscreen GUI smoke test
   verified import placement (nasal gap exactly = DBL), undo/redo, and export.
5. ⏭ **Stretch (slipped to 1.x as planned):** TRCFMT format 4 (packed) import,
   Z/curve records, direct serial tracer input.

## M8 — Visualization & engraving (v0.9.8) — ✅ DONE 2026-06-10

1. ✅ **Frame fill / render overlay** *(archive §25)* — `FrameScene` owns one
   `QGraphicsPathItem` (z = −500: above face photos, below geometry) built as
   union of OUTLINE curves + their mirror ghosts minus LENS curves + ghosts;
   hidden layers excluded; rebuilt from `add/remove/refresh_curve`,
   `set_mirror_display`, and `set_layer_visible` (no-op while hidden so
   boolean path ops never run during normal editing). "Frame Fill" group in
   the Guides panel (front + temple): show checkbox, color swatch button,
   opacity slider. Per-workspace state persists in SVG/.gdraw under `"fill"`;
   resets on File > New. Display-only — never exported.
2. ✅ **Text insertion (ENGRAVING)** *(archive §26)* — `TextObject` dataclass
   (re-editable: string/font/size/rotation/anchor); new Qt-GUI-only
   `framedraft/textpath.py` builds outline paths with **true mm cap height**
   (path measured against the font's capHeight, not point-size guessing) and
   converts to closed spline Curves at DXF-export time only. `TextItem` on
   canvas: selectable, threshold-drag to move (undo-safe via the dim-drag
   callback), double-click re-opens the dialog (incl. anchor X/Y for precise
   placement), follows layer show/lock + dark mode. Text tool (`I`, toolbar
   `tool-text.svg`) is temple-only (ENGRAVING isn't a front layer — toolbar
   rule + hotkey guard). Persisted under `"texts"` in SVG/.gdraw; included in
   undo snapshots (`take_snapshot` gained a `texts` key; old bookmark
   snapshots load via `.get`). Stroke/Hershey fonts stay deferred (1.x).
3. ✅ **Print / PDF at 1:1 scale** — File > Print at 1:1 Scale… (QPrintDialog;
   "Microsoft Print to PDF" works) and File > Export > PDF (1:1 scale)….
   Renders `scene.geometry_rect()` (curves + ghosts + texts; guides stay if
   toggled on, face photos and origin cross auto-hidden) centered on the page
   at exactly printer-px-per-mm, cropped 1:1 with a warning if larger than
   the printable area, plus a printed **50 mm verification ruler** so the
   maker can catch a driver's silent fit-to-page.

Tests: 8 in `tests/test_m8.py` (textpath cap-height/rotation/anchoring/
counter-shapes + SVG round-trip of `"texts"`/`"fill"` incl. pre-M8 files;
suite 88). End-to-end smoke verified fill persistence, text
place/undo/delete/edit + DXF ENGRAVING splines, and the 1:1 PDF.
*Known gaps (accepted):* texts don't appear in the Layers-panel object tree
and aren't copied by Ctrl+C/V — revisit on demand.

## M9 — GuildModel validation + release engineering (v1.0.0-rc1 → 1.0)

> **2026-06-10 replan:** GuildModel is not yet built out enough for the hardware
> round-trip, so M9's software scope shipped as **v1.0.0-rc1** (release
> candidate). The rc graduates to `v1.0.0` once a physical frame has been cut
> from GuildDraw DXF on the redeveloped GuildModel.

1. ✅ **Hardware round-trip** (old Phase 8): cut a real frame front + temples
   from exported DXF. *(2026-07-15: maintainer confirms numerous frames cut
   on GuildModel — gate closed. The asymmetric-lens question (§2) resolves
   whenever an asymmetric frame is actually cut; no longer release-blocking.)*
2. ✅ **Batch export** (2026-06-10) — File > Export > "Export All DXF…" writes
   `<name>_front.dxf`, `_temple_r.dxf`, `_temple_l.dxf`, `_hinge.dxf` in one
   go. Qt-free `export/batch.py` (BatchWorkspace/check_batch/write_batch):
   all populated workspaces are validated first and **nothing is written if
   any fails**; empty workspaces are skipped (an empty hinge tab is normal);
   ENGRAVING texts convert at export exactly like single-file export; a
   summary dialog lists what landed. 7 tests in `tests/test_batch.py`
   (suite: 95).
3. ✅ PyInstaller build refresh (spec hidden-imports updated for the modules
   added since 0.9.3: library, textpath, tools.offset/point_move,
   export.oma/batch); version stamped `1.0.0-rc1`; frozen build smoke-tested.
4. ✅ README.md + `docs/USER-GUIDE.md` (workspaces, tool reference, hotkeys,
   snapping/layers/mirror, OMA, 1:1 print, GuildModel handoff + validator
   rules, data-safety notes).
5. ✅ Tag `v1.0.0-rc1`. ⏸ Tag `v1.0.0` after the hardware round-trip.
6. ✅ **rc1b — drag-and-drop layer reassignment** (2026-06-11). Fixes the one
   workflow flaw found in rc1: a curve drawn on the wrong layer (e.g. a lens
   path started on OUTLINE) couldn't be moved without the right-click menu
   being discovered. Object rows in the Layers panel can now be dragged onto
   a layer row (or among its children) to move them there; multi-select drag
   supported; curves on locked layers can't be dragged; the move is
   undoable and shares the same code path as the context-menu action.
   Also fixed two pieces of console noise found while testing rc1b: quit-time
   `RuntimeError (FrameScene already deleted)` tracebacks (scene destruction
   emitted `selectionChanged` into live slots — `closeEvent` now severs those
   connections) and the `QFont::setPointSize(-1)` warning from dim-label
   painting. Version stamped `1.0.0-rc1b`.
7. ✅ **rc1c — "Ready for GuildModel" readiness indicator + drafting round**
   *(2026-06-15)*. Shipped the readiness dot plus a maker-reported drafting
   batch:
   - **Readiness dot** — `framedraft/canvas/readiness_dot.py`: a status-bar
     traffic light (gray/amber/green) driven by `readiness_state()`, which
     reuses the export validator (`export/validate.py`) so the dot and the
     export gate never disagree. Per-workspace, dark-mode aware, non-blocking;
     tooltip names the gap. Tests in `tests/test_readiness.py`. *(The SCULPT
     section-cut check stays as a validator extension for when GuildModel's zone
     partition lands; the dot picks it up automatically once `validate()`
     enforces it.)*
   - **Zoom/pan** — the view now manages its own generous sceneRect
     (`CanvasView._ensure_scroll_room`), so panning reaches geometry drawn
     beyond the face/default extents and `AnchorUnderMouse` scroll-zoom stays
     under the cursor instead of drifting at the old clamp.
   - **Group selection stays rigid** — `EditTool` only shows node/handle dots
     for a *single* selected curve; multi-selects (e.g. the final mirror) no
     longer let a stray drag grab + endpoint-snap a node.
   - **Multi-select overhaul** (maker follow-up) — drag-to-move now only fires
     when the press lands on an *already-selected* item; a plain left-drag from
     empty space or on an unselected curve drives a manual `QRubberBand`
     box-select (`CanvasView._finish_rubber_band`) that works even over dense
     geometry. Layer-panel rows drive canvas selection across layers
     (`_on_layer_tree_selection_changed`); the earlier signal-blocking there
     starved `EditTool`/repaint and left only a stale single curve highlighted —
     fixed. Selected curves now draw a thin amber **highlight halo**
     (`CurveItem.paint`, width `line_weight+3`) so any number of selected curves
     read clearly without relying on node dots.
   - **Join arcs to lines** — `_join_selected_curves` converts arcs to splines
     (real endpoints) before chaining; closed circles are skipped with a note.
   - **New tools** — Start-End-Center arc (`CircleTool` "arc_sec" mode; center
     snaps to the chord bisector for a true circular arc) and a Fillet tool
     (`tools/fillet.py`; tangent arc via `geometry.fillet_lines`, legs trimmed).
   - **Bookmark hotkey** — Ctrl+B → "Bookmark Current State…" (remappable in
     Settings).
   - Tests: `test_arc_fillet.py`, `test_join.py`, `test_trim.py` (arc/circle
     trim reliability confirmed — no fix needed), `test_readiness.py`.
   - Two future-RC features researched and specced (no code): SVG import and a
     BRIDGE layer — see *Post-rc1c feature proposals*.

   *Original spec:* The downstream tool (GuildModel) is gaining a subtle corner
   traffic-light that tells the maker how close a job is to being machinable
   (M5.2 in GuildModel's BUILDPLAN: DXF → 3D model → G-code). We want the
   **upstream mirror**: a small, subtle status dot in GuildDraw that, at a
   glance, says whether the *current drawing* satisfies the GuildModel export
   contract (§2) before the maker exports — green when ready to hand off, amber
   when the design is incomplete for the castle workflow, with the gap named in
   the tooltip. It reuses the checks GuildDraw **already performs** (the handoff
   validator): OUTLINE present + closed; LENS closed (2, or the resolved
   asymmetric case); SCULPT section cuts present (needed for GuildModel's zone
   partition — their absence is the common "why won't it build the castle?"
   trap); HINGE optional; closure within tolerance; units mm. Surface it as a
   non-blocking indicator (export still works; this only *warns*), tooltip e.g.
   *"Ready for GuildModel"* / *"Missing SCULPT section cuts — GuildModel can't
   partition zones"*. Keeps the two apps symmetric: GuildDraw answers "is this
   design ready to send?", GuildModel answers "is this job ready to cut?".

### 1.0 release criteria (definition of done)

- [x] All M1 bugs fixed; M5 demo issues retested and closed
- [x] No data-loss path: dirty-flag guards, atomic saves, autosave recovery, load
      errors surfaced
- [x] Test suite green (geometry, SVG round-trip, validator, DXF, batch) and run
      before every release build *(95 tests at rc1)*
- [x] DXF from all four workspaces imports into GuildModel and **a physical frame
      has been cut** from GuildDraw output *(✅ 2026-07-15: maintainer confirms
      numerous frames cut on GuildModel — the last 1.0 gate is closed)*
- [x] OMA: import → export → reimport round-trips within 0.05 mm *(synthetic;
      a real tracer file should be confirmed when one is available)*
- [x] Repository under git with tagged releases
- [x] Packaged Windows build + written user guide

---

# Road to rc2 (M10–M14)

> **2026-06-21 replan.** Maker feedback after rc1c converges on getting *real
> measurement data* and *real existing work* in and out of the app. Five
> milestones, each ending in a working app + version bump. Full detail and the
> confirmed design decisions live in the approved plan; summarized here.

## M10 — Generic DXF import — ✅ DONE (2026-06-21)

The migration on-ramp: open any DXF and pour its geometry into the active
workspace. New Qt-free `framedraft/export/dxf_import.py` (`import_dxf(path,
active_layer, workspace_type) -> (curves, notes)`) inverts `export/dxf.py` —
Y-negation undone, arc angles swapped+negated back, cubic SPLINE rebuilt exactly
via `bezier_decomposition` (rational/non-cubic splines + ELLIPSE fall back to
flatten→Catmull-Rom). LINE/LWPOLYLINE/POLYLINE → line curves (bulged polylines
expanded via `virtual_entities`); CIRCLE/ARC native. **Layer policy:** a DXF
layer name that is a recognized GuildDraw layer *valid for the target workspace*
is kept; everything else lands on the active layer (ungrouped, so each path can
be re-filed by dragging Layers-panel rows) and is reported in the status note.
`File ▸ Import ▸ DXF…` wired in `app.py` (`_import_dxf`); undo-safe, selected,
dirty. Tests: `tests/test_dxf_import.py` (11) — per-kind round-trips, layer
keep/dump, bulge expansion, ellipse, unsupported-entity reporting. Suite: 133.

## M11 — Bevel model + lens-locked boxing guide — ✅ DONE (2026-06-21)

`document.BevelSpec(preset, depth_mm)` + `BEVEL_PRESETS` — preset dropdown
**Flat/Rimless 0.0**, **Horn/Metal 0.5**, **Acetate 1.0**, **Custom** (free
depth). New Qt-free `framedraft/boxing.py`: `curve_bbox`, `finished_box`
(bare bbox grown by depth), `bevel_outline` (`offset_curve` outward, sign-robust
to winding), `finished_ab`/`finished_dbl`. `BoxingGuide` (construction.py) gains
`set_locked`/`set_lens_provider`/`set_bevel_depth`/`refresh`: in locked mode it
boxes the real LENS curves (+ mirror) at their finished bbox with a center cross
and draws the bevel-offset "full lens depth" outline. Front guides panel adds
**Lock to lens** + **Bevel** combo + **Bevel depth** spin (depth editable only
for Custom); locking disables the A/B/DBL inputs and the Measurements panel
reports finished (beveled) A/B/ED/DBL. Persisted under `"bevel"`
(svg.py/gdraw.py/app save+load); a locked guide re-draws live on lens edits
(`_do_layer_panel_refresh`). Tests: `tests/test_boxing.py` (8) +
bevel SVG round-trip in `test_svg_roundtrip.py` (2). Suite: 143. Ruff clean.

## M12 — Auto-resize from boxing measurements — ✅ DONE (2026-06-21)

Three-state boxing workflow (per maker spec): **free** (A/B/DBL are inputs for
the floating box) → **Snap to lens shape** (guide + bevel fit the real LENS;
A/B/DBL become live read-outs of the finished measurements, updating in real time
as the lens is edited or moved — move changes DBL) → **Lock lens shape** (spline
node-editing frozen but the shape stays movable; size changes only by typing new
A/B, which restretch it accurately — draw once, offer many sizes). New Qt-free
`framedraft/resize.py` (`scale_curve_about`, `size_to_finished_ab` — scales about
the **nasal edge** so DBL is preserved, targets the finished/beveled A/B,
circle/arc→spline under non-uniform scale). Live-follow via a new
`scene.geometry_changed` hook (fires on node edits + drag-moves) coalesced into
one boxing refresh; node-editing frozen via an `EditTool` block predicate
(selectable/movable, no dots — same idea as grouped curves). State
(`boxing_snapped`/`shape_locked`) saved per workspace; A/B/DBL field tri-state
managed in `_apply_boxing_field_modes`. Tests: `tests/test_resize.py` (5). Suite:
148. Ruff clean. **Refinement (2026-06-21):** resize is now **live** (A/B
`valueChanged` with `keyboardTracking` off → commits on Enter/step, not
mid-typing; replaces the flaky editingFinished path) and a **chain toggle**
(`link-chain.svg`, `boxing_chain`, between A and B) switches A/B between
proportional (aspect-locked) and independent resizing. **Accuracy fix
(2026-06-21):** the read-out, the drawn box, and the resizer now all use the
**sampled** `lens_bbox` basis (`boxing.union_bbox` feeds `_refresh_measurements`)
instead of the node+control-point `_curves_bbox` — so a typed A/B lands exactly
on the number; and `size_to_finished_ab` takes **per-axis optional targets**
(None = leave untouched), so changing A never perturbs B (the earlier
"resizes both / lands close" drift, caused by passing the rounded other-axis
read-out as a target on a different measurement basis, is gone).
**DBL-by-typing + outline lock (2026-06-21):** DBL is editable while locked and
translates the lens(es) along X to the target (`_set_dbl_by_move`); a new **Lock
outline to lens** toggle (`outline_locked`) co-resizes the OUTLINE with a
**constant eyewire wall** via an affine scale (`_outline_resize_plan` →
`scale_curve_about`), so flats and corners are preserved (never an offset). It
auto-detects the outline form by axis-straddle (`_outline_is_half`): an OPEN
mirrored half anchors on the bridge edge; a CLOSED finished frame scales
symmetrically about the axis — so archived finished frames resize without being
re-opened. Verified: walls held at 2.00 mm through A-resize and DBL-move.
Suite: 151.

## M13 — Drill holes + Pockets/Holes library split — ✅ DONE (2026-06-21)

`Layer.DRILL` added (enum + front `WORKSPACE_LAYERS` + `MACHINED_LAYERS` +
dxf `_MIRROR_LAYERS` so holes mirror with the lens). A drill hole = a `circle`
Curve on DRILL → exports as a DXF `CIRCLE` for free. `DrillLibrary`
(`framedraft/library.py`, JSON patterns of `{dx,dy,dia}` offsets from the lens
**boxing center** = the OMA datum; per-hole diameter). The Library sidebar tab is
now a **Pockets / Holes** `QTabWidget`: Holes page = coordinate entry (X/Y from
center + Ø → Add Hole) + saved-pattern list (Import re-centers the pattern on the
current lens; Save/Rename/Delete). Tests: `tests/test_drill.py` (5). Suite: 156.
Verified: place-by-coords, save, import onto a repositioned lens (re-centers),
DXF mirror-doubles holes.

**Datum decision:** user said base it on OMA → OMA locates holes in cartesian mm
from the binocular frame center, so the library stores boxing-center offsets.

**OMA `DRILLE` export/import ✅ DONE** — format reverse-engineered from a real
Silhouette drilled file (`HEART_54_0.OMA`):
`DRILLE=<eye B/R/L>;<type C>;x;y;dia;x2;y2;angle;n;flag` — one record per hole,
decimal **mm**, y-UP, origin = binocular frame center (between the lenses); for a
simple round through-hole point 2 == point 1, e.g.
`DRILLE=B;C;-25.00;9.00;1.40;-25.00;9.00;0;1;F`. `oma.py`: `OmaDrill` +
`OmaJob.drills`; `parse_oma` reads populated DRILLE (≥5 fields) while preserving a
bare `DRILLE=0` count; `build_oma` re-emits holes after the traces (raw fields
kept for verbatim round trip). App: `_export_oma` gathers DRILL circles (+ mirror)
into the binocular system; `_import_oma` drops them back onto DRILL. Tests:
golden round trip of the real sample + canonical-format build (`test_oma.py`, 21).
Suite: 161.

## M14 — rc2 release engineering — ✅ DONE (2026-06-21, except tag/commit)

- ✅ **Validator/readiness recognize DRILL** — `Layer.DRILL` is in the enum +
  `MACHINED_LAYERS`, so `validate()` (and the readiness dot, which reuses it)
  accept optional DRILL holes on the front with no error/warning (DRILL circles
  are closed). Test in `tests/test_validate.py`.
- ✅ **PyInstaller hidden-imports** — added `framedraft.boxing`,
  `framedraft.resize`, `framedraft.export.dxf_import` to `build_common.py`
  (shared by both specs).
- ✅ **Docs** — README "New in rc2" section + USER-GUIDE (DXF import, boxing
  snap/lock/resize + bevel, drill holes + OMA `DRILLE`).
- ✅ **Version stamped `1.0.0-rc2`** — `framedraft/__init__.py` + `GuildDraw.iss`
  fallback/comment.
- ✅ **Installer built** via `scripts/build_release.ps1` (test gate → one-folder +
  one-file PyInstaller → win64 zip → Inno Setup `GuildDraw-1.0.0-rc2-setup.exe`).
- ⏳ **Tag `v1.0.0-rc2` + commit** — held for user review (rc2 work is
  uncommitted by request).

### Updates & distribution (2026-06-21 decision)

**No separate "update build" is needed.** The Inno Setup installer has a fixed
`AppId` GUID, so running a newer `GuildDraw-<ver>-setup.exe` **upgrades the
existing install in place** (overwrites `{localappdata}\Programs\GuildDraw`,
bumps the Add/Remove-Programs version; Inno 6 closes/relaunches a running app via
the Restart Manager by default). **User data is preserved** — the installer never
touches `~/.guilddraw/` (prefs, autosave, hinge/drill libraries, recent files),
only program files + HKCU associations. Portable builds "update" by replacing the
zip/exe; their data also lives in `~/.guilddraw/`.

**No in-app auto-update.** GuildDraw is deliberately network-free (no
QtNetwork/telemetry — a selling point for IT-wary makers; see Security
hardening). An in-app updater would reintroduce network access and AV/EDR
attention. Update channel stays: download the new installer (or portable) from
Releases/website and run it. If an update *notice* is ever wanted, the lightest
network-preserving option is a manual "Check for updates" menu item that opens
the Releases URL in the browser — deferred, not required.

---

# Road to RC3a (M15–M21)

> **2026-07-03.** RC3 itself = the full-codebase audit batch (committed
> `82adb44`, + Ctrl+S/Ctrl+Shift+S save shortcuts `80eca14`; 184 tests). **RC3
> is NOT pre-released on GitHub** — the community drop waits for **RC3a**,
> whose theme is *"overall improving on what we have"*: a snap palette and
> real appearance customization. Plan agreed with the user 2026-07-03.

## M15 — RC3 audit fixes — ✅ DONE (2026-07-03, commits `82adb44` + `80eca14`)

- Split-at-node aliasing (deepcopy memoized the seam node), OMA export now
  traces the **finished (beveled) lens** (`boxing.finished_geometry` +
  `oma.points_to_trace`; HBOX/VBOX/DBL/FED agree with the boxing panel),
  batched split undo, redo-preserving node insert, Mirror-Close preserves
  hand-tuned handles, Fit reaches off-scene geometry, File▸New resets
  calibration/boxing locks, texts in box-select/Ctrl+A, mirror state restores
  on load, hidden layers aren't cutting edges, bookmark dims/texts round-trip,
  arc None-safety, fill-rebuild coalescing, single-buffer boxing guide,
  dead-code removal (MeasureBar line mode, etc.). Ctrl+S/Ctrl+Shift+S shortcuts.
- **Open question (deliberate):** OMA *import* still places the trace directly
  on LENS with no bevel shrink, so export→import grows by 2·depth. Decide
  whether import should shrink by the current bevel preset (or ask the maker).
  *→ RESOLVED 2026-07-15 (V1 pre-release round): import now asks the maker.*

## M16 — Central theme module (enabler for M17/M18) — ✅ DONE (2026-07-03, `17ef12e`)

Colors currently live hardcoded in ~8 places (QSS strings in `app.py`,
`_DARK` palettes in `canvas/items.py`, guides, mirror axis, dim, scene cross,
snap indicator colors). Build **`framedraft/theme.py`** — the single source of
truth every painter queries at refresh time:

- Named tokens with (light, dark) defaults: `chrome.*` (bg/panel/ink/border/
  hover/checked), `canvas.*` (bg/cross/mirror_axis/selection_halo),
  `geometry.*` (ink/node_fill/node_hover/node_selected/handle/handle_fill),
  `layer.<NAME>` (SCULPT/ENGRAVING keep their colors; others fall back to
  `geometry.ink`), `guide.*` (construction/boxing/stock/pad/dim/dim_selected),
  `snap.*` (indicator colors per snap type).
- `set_dark()`, `color(token)`, `layer_color(layer)`, `set_overrides(prefs)`;
  QSS becomes ONE template rendered from chrome tokens (`build_qss()`).
- User overrides persist as `prefs["theme"] = {"light": {...}, "dark": {...}}`.
  ⚠ `prefs.load()` deep-merges only listed nested keys — every new nested
  pref (`theme`, `viewport`, `snap_types`) must be added to that list.
- Node/handle dot radius becomes a theme value (default 4 px) read at dot
  construction time (4K/accessibility; exposed in M17).
- Behavior-identical by default: same rendered colors, all tests green.

## M17 — Appearance preferences (viewport themes + vignette + dot size) — ✅ DONE (2026-07-03, `5bd3f75`)

New **Appearance** tab in Preferences (dark-mode checkbox moves here):

- **Viewport presets**: Follow UI theme (default) / Parchment / Blueprint /
  Matte Dark / Plain White (+ custom canvas color picker). A preset is just a
  set of theme-token overrides (canvas.bg, geometry.ink, canvas.cross), so
  e.g. Blueprint = deep blue canvas + light ink under either UI mode.
- **Vignette** with an intensity slider (0–100): `CanvasView.drawForeground`
  paints a radial gradient (transparent center → tinted edges); gradient
  cached per resize so it's one blit per paint. Intensity = edge alpha.
- **Node/handle dot size** slider (3–8 px) → theme dot radius (applies on next
  selection rebuild).
- Persist as `prefs["viewport"]` (preset/custom color/vignette) + dot radius.

## M18 — Layers & Colors preferences — ✅ DONE (2026-07-03, `66cdde0`)

- Per-layer color swatches (light + dark columns) driving `layer.<NAME>`
  overrides; Reset-to-default per row and for the whole tab.
- Layer tree, canvas pens, and ghost pens all read the same tokens (they do
  after M16), so one change recolors everything consistently.
- Later (backlog): per-layer default line weight + dash pattern.

## M19 — Snap palette v1 — ✅ DONE (2026-07-03, `efbe54d`; single-snap override hotkey deferred to backlog)

**UI refinement (2026-07-04):** condensed the pop-out to a 2-col grid of
icon toggles (names in tooltips, not on buttons), a magnet + "r" radius
field with no spin arrows (2-digit, capped 4–40 px) — ~68 px wide. Icon
renderer extracted to `framedraft/icons.py` (shared, no circular import),
one SVG per snap type. Added **Compact toolbar (small icons)** to
Preferences ▸ Appearance: `theme.set_compact()` tightens QToolButton
padding (5→1 px) + icon size (20→18) via the QSS template; pref
`compact_toolbar`.

**UI:** keep the Snap toolbar button as the master toggle (Ctrl still
suspends). Add a `snap_palette` action beside it that opens a **pinnable
palette** of per-type icon toggles (same non-auto-hiding panel pattern as
`pinnable_toolbar._OverflowPanel`). Per-type states persist in
`prefs["snap_types"]`; master toggle stays per-workspace session state.

**Engine (`canvas/snapping.py`):**
- Split the current monolithic "node" tag into real types: **Endpoint**
  (open-curve ends + arc ends), **Node** (interior/closed nodes), **Center**,
  **Quadrant**, plus existing Handle / Midpoint / On-curve / Mirror / Origin.
  Each `candidate()` gated by an `enabled_types` set; indicator colors/glyphs
  per type.
- **NEW: Intersection snap** — shapely intersections of curve pairs whose
  padded bboxes contain the cursor; cache per (curve-pair, scene revision)
  with a revision counter bumped on add/remove/refresh. "×" indicator glyph.
- **Snap radius (px)** preference.
- **Single-snap override** (AutoCAD-style): a hotkey forces one snap type for
  the next click regardless of palette state — slots into the Hotkeys tab.

## M20 — Context snaps: Tangent + Perpendicular — ✅ DONE (2026-07-04)

Drawing-context snaps: the snap point depends on the segment being drawn
(anchor = last placed node, already passed into `snap()` via
`drawing_nodes`). For circles/arcs near the cursor, compute tangent (or
perpendicular-foot) points from the anchor; snap within radius; distinct
indicator glyphs. Only active mid-draw; palette toggles gray out otherwise.
If it slips, RC3a ships without it and it heads RC4.

## M21 — Grid overlay + grid snap — ✅ DONE (2026-07-04)

mm grid with major/minor divisions (spacing + color in Appearance), plus a
Grid snap type in the palette. Natural companion for drill-pattern layout.

## M22 — Full bug + optimization audit — ✅ DONE (2026-07-04)

A dedicated pass BEFORE the RC3a community drop: read every module for
correctness bugs, dead code, and performance (mirrors the RC3 audit `82adb44`
that produced M15's fixes). RC3a added a lot of surface area (theme module,
snap engine rework, prefs growth, palette/vignette/grid rendering) — audit it
as a whole. Deliverables: findings report, fixes each as its own tested
commit, regression tests. Fold in the customization-backlog quick wins if they
surface naturally. Run this LAST, so the release ships audited.

**Outcome (2026-07-04):** RC3a code was clean — no correctness bugs. Removed dead code (`theme.overrides`, `SnapEngine.type_enabled`/`set_type_enabled`/`radius_px`, an unused `dark` local in `_refresh_mirror_icons`). Robustness: `theme._rgb` now tolerates a malformed color so a hand-corrupted `custom_bg` can't crash startup. Refactored the tangent/perp loop-variable closures to module helpers (`_angle_on_arc`/`_perp_dot`) — ruff clean package-wide. 215 tests green.

### Customization backlog (agreed candidates beyond M16–M21)

- Autosave interval (currently hardcoded 3 min `_AUTOSAVE_MS`).
- Ghost (mirror) line color/opacity.
- UI accent retint (cheap once QSS is tokenized — M16).
- Measurement display precision (0.1 vs 0.01 mm) for panel + dims.
- **Theme import/export as `.gtheme`** — members share themes like hinge
  libraries (very Guild). Cheap once themes are token dicts.
- Colorblind-safe preset (red/green gizmo arrows + readiness dot).
- Per-layer default line weight + dash pattern (M18 follow-on).
- Decided AGAINST: inch display (eyewear is mm-native end-to-end), paper
  texture backdrops (fights reference photos).

### RC3a release checklist

- [x] M16–M22 landed (features + audit) — 220 tests green
- [x] Test-install feedback fixed (2026-07-06, `86dd885`): themed ellipsis
      overflow glyph (was white-on-pale in light mode), open-padlock unlock
      icon, Preferences label wrapping, Point Move snap-indicator leak.
- [x] Shipped defaults mirror the maintainer's install (prefs.DEFAULTS) +
      starter hinge library (9 Zoye designs, seeded into an EMPTY user
      library on first run only).
- [x] README "New in rc3a" + USER-GUIDE (snap palette/grid/appearance,
      Ctrl+S); version `1.0.0-rc3a`.
- [x] Installer REBUILT with all of the above (setup.exe + win64.zip +
      portable.exe in `dist\`; built off-drive to dodge the G: cloud lock;
      frozen exe smoke-tested, hinge resources verified bundled).
- [ ] Final user test-install → tag `v1.0.0-rc3a` + GitHub pre-release
      (first community drop since rc2)

---

# Road to RC4 (M23–M28)

> **2026-07-10.** RC3a is in the community's hands and the first field reports
> are in: GitHub issues #1 (Outline/Offset broken), #2 (shipped hinge library
> doesn't reach existing installs), #3 (zoom resets the viewport inside tool
> modes), plus the maintainer's own report that the Move / Point Move pop-ups
> are unreadable in light mode. All four are root-caused below (verified by
> code reading + headless repros, not guesses). Theme: *"fix what the field
> found, then make light mode a first-class citizen."* Note: issue #2's reply
> publicly promised the fix "by RC3b" — RC4 is that drop, whatever we stamp it.

## M23 — Field-reported bug fixes (GitHub #1/#2/#3)

Each fix lands with its own regression test; issues get closed with commit
references when the release ships.

### M23.1 — Zoom resets viewport while a tool is active (issue #3)

- **Root cause (confirmed):** `CanvasView.mouseMoveEvent`
  ([app.py:539](framedraft/app.py#L539)) consumes moves in the calib/dim/draw
  tool branches without calling `super().mouseMoveEvent()`. QGraphicsView's
  `AnchorUnderMouse` anchors `scale()` to its *internally tracked* last mouse
  position, which only updates inside the base handler — so with any tool
  active the anchor goes stale at wherever the cursor was before activation,
  and every wheel tick yanks the viewport back toward that point. Select mode
  falls through to `super()` (line 599), which is why cursor-mode zoom is
  perfect.
- **Fix:** anchor manually in `wheelEvent` ([app.py:412](framedraft/app.py#L412))
  instead of trusting Qt's stale state: capture
  `mapToScene(event.position())` before `zoom_by()`, then after scaling
  (+ `_ensure_scroll_room()`) shift the scrollbars so that scene point maps
  back to the same viewport pixel. Deterministic in every mode, including
  mid-drag; `setTransformationAnchor` no longer load-bearing for the wheel.
- **Test:** offscreen-Qt regression — activate a draw tool, send wheel events,
  assert the scene point under the cursor is invariant across zoom steps.

### M23.2 — Shipped hinge library never reaches existing installs (issue #2)

- **Root cause (confirmed):** `HingeLibrary._seed_shipped`
  ([library.py:42](framedraft/library.py#L42)) returns early if *any* `.svg`
  exists in `~/.guilddraw/library/hinges/` — the "never resurrect a deleted
  shipped hinge" rule implemented as "only seed an empty library". Anyone who
  saved a hinge before RC3a (or adds one before a future starter-set update)
  never receives shipped entries.
- **Fix:** per-entry seed manifest at `~/.guilddraw/library/seeded.json`
  listing shipped filenames ever offered. On init: copy each shipped hinge
  that is neither in the manifest nor currently present (name collision with
  a user file ⇒ skip, still record), then update the manifest. Deleted
  entries stay deleted because the manifest remembers them; future starter-set
  additions auto-flow to every install.
- **Upgrade migration (one launch):** no manifest + library already contains
  shipped-named files ⇒ assume RC3a's empty-library seed ran — prefill the
  manifest with the full shipped set (prevents resurrection). No manifest +
  no shipped names ⇒ seed everything missing. Only pathological case: a user
  who deleted *all nine* Zoye hinges gets them once more — accepted.
- **Tests:** merge-into-nonempty, no-resurrection-after-delete, collision
  skip, RC3a-upgrade prefill.

### M23.3 — Outline via Offset goes the wrong way (issue #1)

- **Root cause (confirmed by headless probe):** `offset_curve`
  ([geometry.py:710](framedraft/geometry.py#L710)) offsets along the
  left-hand normal, so the direction of "+d" depends on node winding: on a
  closed curve wound clockwise-on-screen, +2.8 mm lands *inside* — exactly
  the issue screenshot (amber preview inset from the lens). Winding is an
  accident of how the shape was drawn/imported/mirror-closed, so the tool
  feels broken at random.
- **Fix:** normalize semantics for **closed** curves — positive d always
  grows the shape (outward), negative shrinks. Implementation: compute the
  offset, compare enclosed area (shoelace over sampled points) with the
  source; if +d shrank it, negate d and recompute. Open curves keep
  left-normal semantics; circles/arcs already winding-independent
  (radius ± d). Update the docstring, toolbar tooltip
  ([app.py:2083](framedraft/app.py#L2083)), and status hint ("− for inward").
- **Tests:** both windings × line/spline closed shapes assert outward for
  +d; open-curve behavior unchanged; confirm against the issue repro before
  closing.

## M24 — Light-mode pop-up / overlay parity (maintainer report + audit)

- **Root cause (reproduced with an offscreen render):** the app-level QSS
  rule `QWidget { background-color: chrome.bg; … }` ([theme.py:276](framedraft/theme.py#L276))
  paints an *opaque* background under every HUD child `QLabel`. The HUD
  stylesheets (`_MoveHud` [move_gizmo.py:140](framedraft/canvas/move_gizmo.py#L140),
  `_PointMoveHud` [point_move.py:26](framedraft/tools/point_move.py#L26),
  `MeasureBar` [measure_bar.py:73](framedraft/canvas/measure_bar.py#L73))
  set only `color: #e0e0e0` on labels — never a background — so in light
  mode each label sits in an amber `#ffd580` box with near-white text:
  unreadable ("To:", "X", "Y" effectively invisible). Dark mode only *looks*
  right because `chrome.bg` (#1a1a1a) coincidentally matches the intended
  dark chip. QLabel-based HUDs that style their own background
  (draw/circle/offset) are unaffected.
- **Fix:** add `hud.*` theme tokens (bg / ink / muted / border / field_bg /
  field_ink / accent) with a shared QSS builder in `theme.py`, and move the
  three container HUDs onto it; every child rule must set an explicit
  (transparent) background so nothing inherits chrome. Rebuild HUD styles on
  theme change like `snap_palette.apply_theme` does.
- **Audit fallout to fix in the same pass:**
  - `_MoveHud.show_for` / `_PointMoveHud.show_for` miss the `max(0, x)`
    clamp the QLabel HUDs have — a HUD near the right edge walks off-screen
    left ([move_gizmo.py:192](framedraft/canvas/move_gizmo.py#L192),
    [point_move.py:80](framedraft/tools/point_move.py#L80)).
  - Hotkey-conflict highlight `background: #ffcccc`
    ([app.py:1445](framedraft/app.py#L1445)) keeps the theme ink — light
    text on pink in dark mode. Set an explicit dark ink with it.
  - Sweep remaining hardcoded chips (`#888` hint labels, dialog notes) for
    contrast in *both* modes; snap palette + toolbar overflow are already
    token-driven — use them as the pattern.
- **Verify:** manual light+dark screenshot pass over every overlay: Move HUD,
  Point Move HUD, MeasureBar, draw/circle/offset HUDs, snap palette, toolbar
  overflow, readiness dot tooltip.
- **New shipped viewport preset: "Dimmed"** (user request 2026-07-10) — a
  light-mode canvas dimmer than Parchment (#faf6ee) but light enough that the
  standard light-mode line palette (layer inks, guide + snap colors) keeps
  working. One `VIEWPORT_PRESETS` entry ([theme.py:178](framedraft/theme.py#L178),
  warm gray ≈ `#d8d1c3`, ink `#1f1f1f`, cross via `_mix`) + one row in the
  Preferences combo ([app.py:1135](framedraft/app.py#L1135)). Tune the exact
  value with a contrast check against every light-mode token (target ≥ 3:1
  for geometry/guide/snap inks); USER-GUIDE appearance section gets the row.

## M25 — Boxing-square "□" input helper (size notation A□DBL-TempleLength)

Makers stamp frame sizes the industry way — `49□27-145` (A □ DBL − temple
length) — in bookmark names, save filenames, and temple engravings. The □
(U+25A1) has no key, so today it's a charmap/emoji-panel round-trip every
time.

- **Insert-□ hotkey** (default **Ctrl+Shift+B**, beside bookmark Ctrl+B;
  user-assignable in Preferences ▸ Hotkeys like every other binding): an
  `ApplicationShortcut` that types "□" into the focused Qt text widget
  (`QLineEdit`/`QTextEdit`/`QPlainTextEdit` via `QApplication.focusWidget()`).
  ⚠ This is the **deliberate exception** to the `_hotkey_dispatch` text-field
  guard ([app.py:4082](framedraft/app.py#L4082)) — that guard keeps
  single-letter tool hotkeys inert while typing; this hotkey *only* means
  something while typing. Route it through its own dispatch (insert when a
  text widget has focus, no-op otherwise), not through `_hotkey_dispatch`.
- **Coverage:** bookmark naming, hinge/drill library save + rename, and the
  engraving TextDialog are all Qt `QInputDialog`/dialog widgets — the one
  shortcut covers them. The **native Windows Save As dialog cannot receive
  Qt shortcuts** — instead, pre-fill the suggested filename with the size
  string (e.g. `49□27-145.gdraw`) built from the boxing panel's live A/DBL
  values (+ temple length when a temple workspace has one), so the □ is
  already there. Keep the native dialog (no `DontUseNativeDialog` UX tax).
- **Optional (cheap, same wiring): "insert size string"** — a second binding
  or a small `□` button beside the bookmark/engraving fields that inserts the
  *whole* `A□DBL-TempleLength` string from current boxing dims, not just the
  glyph. Decide during build whether both bindings earn hotkey-tab rows.
- **Verify the glyph end-to-end** (tests): `□` survives
  `library._safe_filename` (not in the illegal set — confirm + pin),
  bookmark round-trip through `.gdraw` SVG metadata (UTF-8), engraving
  `textpath` outline generation yields non-empty geometry for `49□27-145`
  in the shipped fonts, and DXF export of that engraving stays valid
  (outlines only, so encoding never reaches the DXF).

## M26 — Dimension tool round: end arrows, label clearance, first-snap fix

User-reported 2026-07-10, all three confirmed in code:

- **M26.1 — first snap not highlighted (bug):** `DimTool.handle_move`
  ([tools/dim.py:85](framedraft/tools/dim.py#L85)) early-returns while
  `_pt_a is None`, so the snap engine is never queried while hovering for the
  *first* point — no indicator until point A is clicked (the press itself
  still snaps, silently). Fix: in the pick-A stage, still call
  `snap.snap(pos, [], view, use_snap)` on move (indicator only, no rubber).
  Regression test.
- **M26.2 — arrows at the dimension line ends:** the current "ticks"
  ([canvas/dim.py:209](framedraft/canvas/dim.py#L209)) are drawn *along the
  measurement axis* — collinear with the dim line, i.e. invisible as end
  markers. Replace with filled arrowheads at A and B pointing outward along
  the line, constant screen size (px-spec like `_TICK_PX`), color from
  `guide.dim`/`guide.dim_selected`. When the span is too short for two
  arrowheads + label, fall back to arrows outside the extension lines
  (classic CAD behavior) — or dots, decide on-screen during build.
- **M26.3 — label placement:** today the text is nudged 4 px off the line
  with a baseline fudge (`- text_h/4`,
  [canvas/dim.py:249](framedraft/canvas/dim.py#L249)) and collides with the
  dim line at most angles. New layout: label rotated parallel to the dim
  line (flipped to stay upright), centered on the midpoint, offset
  perpendicular by `text_h/2 + gap` on a consistently chosen side (screen-up
  relative to the line) so it clears the line at any angle/zoom.
- **Latent fix while in there:** the screen-sized label is *not* included in
  `boundingRect()` ([canvas/dim.py:106](framedraft/canvas/dim.py#L106)) — at
  low zoom the text extends past the pad and can leave repaint artifacts.
  Include the label extent (worst-case px→mm at current scale is not
  available in boundingRect, so use a generous documented pad or
  `prepareGeometryChange` on zoom via a cached scale hint).

## M27 — Pre-drop bug audit (house pattern, scaled to the delta)

M15/M22-style pass over the RC4 delta plus anything the field fixes touch
(view/zoom code, library seeding, offset geometry, HUD styling). Seed list
from this planning investigation:

- `fitInView` callers don't clamp to `_MIN_ZOOM`/`_MAX_ZOOM` — a tiny scene
  rect can zoom past the wheel limits ([app.py:3226](framedraft/app.py#L3226)).
- `MeasureBar` has two competing reposition paths
  (`CanvasView._reposition_measure_bar` and `MeasureBar._reposition`) — merge.
- `wheelEvent` neither accepts the event explicitly nor guards zero-delta
  (horizontal-wheel mice send `angleDelta().y() == 0` ⇒ currently zooms out).
- Confirm `_PointMoveHud`'s advertised "Tab switch" works via the focus chain
  (no handler exists; suspected fine, verify on-screen).

## M28 — RC4 release checklist

- [x] M23–M27 implemented + user-verified on-screen 2026-07-10 (258 tests,
      ruff clean). Follow-up round from verification: □ hotkey moved to a
      QApplication event filter (app-context QShortcuts are suppressed under
      modal dialogs), Radius/Diameter chip floats at the circle/arc center,
      grid minor/major colors + major width in Preferences, hotkey-capture
      field fixed (int(modifiers()) TypeError on current PySide6).
      Commits still HELD for the user.
- [x] Version stamp `1.0.0-rc4` (framedraft/__init__.py + .iss fallback)
- [ ] README "New in rc4" + USER-GUIDE deltas (offset direction semantics,
      hinge-library merge behavior, □ hotkey + size-string notation, Dimmed
      preset, dimension arrows, grid appearance) — after the hardware
      test-install
- [x] Installer built 2026-07-10, then **rebuilt 2026-07-11** to fold in the
      GuildCAM→GuildModel rename (readiness-dot tooltip + every other
      mention, repo-wide). Off-drive at C:\Temp\gdbuild-rc4; 258-test gate
      passed in the build tree both times: setup.exe (50 MB) + win64.zip
      (68 MB) + portable .exe (68 MB) in `dist\`. Frozen exe smoke-tested
      (title bar confirms 1.0.0-rc4); all 9 Zoye hinge SVGs verified bundled.
- [ ] User test-install → tag `v1.0.0-rc4` + GitHub pre-release; close
      issues #1/#2/#3 with commit refs (note #2 promised "RC3b" — say so in
      the close comment)

---

# Road to V1 — curve quality (M29–M32)

> **2026-07-12.** RC4 is out and the second field round is in: GitHub issues
> #4 (Settings save corrupts the temple stock guide), #5 (offset of a two-node
> closed spline collapses to a line), #6 (offset not smooth — same root as #5),
> #7 (PNG export is a low-res snapshot). #5/#6 make Offset — a key frame-design
> tool — unusable, so offset quality + PNG export are the V1 gate. Theme:
> *"the offset must be trustworthy, and everything that leaves the app must
> look professional."*

## M29 — Field-reported bug fixes (GitHub #4/#5/#6/#7) — ✅ DONE 2026-07-12 (held)

- **#5/#6 — offset rewrite** (root cause confirmed): the old `offset_curve`
  displaced *node positions* along node-polygon chord normals and rebuilt every
  handle with Catmull-Rom — it never followed the drawn curve between nodes,
  and a two-node closed spline (zero-area node polygon) degenerated to a line.
  Replaced with an adaptive per-segment **Tiller–Hanson** offset
  (`geometry._offset_spline`): each bezier segment's control polygon is
  translated leg-by-leg, checked against the exact offset (point + normal·d)
  at five parameters, and subdivided until within `_OFFSET_TOL_MM` (0.02 mm,
  max depth 8). Winding from the *sampled* curve's signed area (+d always
  grows closed shapes — preserves the M23.3 semantics), bevel joins at
  broken-handle corners, G1 at every merged node. Line/circle/arc paths
  unchanged. Trade-off accepted for the fix round: node count grows with
  curvature (a 2-node closed lens at d=2 mm → ~28 nodes) — **M30/M31 exist to
  claw that back.**
- **#7 — PNG export**: was `sceneRect` at 96 units/inch (≈1.5 px/mm, whole
  frame ≈ a thousand pixels). Now true print scale (px = mm·dpi/25.4), cropped
  to a content rect (SVG `_content_bbox` + mirror-ghost reflection + visible
  face photos), theme canvas background, 8192 px side cap, resolution picker
  (150/300/600/1200 dpi) persisted as `png_export_dpi` (default 600).
- **#4 — Settings leak**: `_open_settings` drove the live toolbar widgets
  after save, pushing front-frame stock/pad prefs into whichever workspace was
  active. Post-dialog body extracted to `_apply_settings(p)` (testable);
  guide/toggle defaults now apply to the **front workspace only** — via the
  widgets when front is active, else written straight to front session state.
- Tests 258 → 273 (offset parallelism ≤0.05 mm sample-based, two-node-closed
  regression, G1 check, real-MainWindow settings tests with prefs redirected
  to tmp); ruff clean; user-verified on-screen. **Commits HELD.**

## M30 — Shared cubic-fitting engine (research → build) — ✅ DONE 2026-07-12 (held)

**Built:** `framedraft/fitting.py` (Qt-free) — Schneider least-squares core
(chord-length parameterization, prescribed-end-tangent control-point solve,
Newton–Raphson reparameterization, recursive split at max-error) behind
`fit_curve(points, *, tol_mm | n_nodes, closed, corner_angle_deg=30, layer,
line_weight) -> FitResult(curve, max_deviation_mm)`. Tolerance mode does corner
detection (tangent-angle jump) → sharp nodes, G1 everywhere else incl. the
closed seam (central-difference seam tangent). Budget mode places exactly N
nodes by a blended arc-length/curvature measure, single-cubic LS fit per span,
G1 internal knots; up-samples sparse input so the exact-N contract always
holds; reports the achieved deviation. Endpoints interpolated exactly.
`tests/test_fitting.py` (24 tests): API guards, endpoint interpolation,
tolerance-never-exceeded across tol steps, closed-seam G1, custom-handle
tracking, circle→≤8 nodes, corner preservation, budget exact-N (open+closed,
N=2..15) + more-nodes-never-worse + sparse up-sample. **Acceptance MET:** the
M29 two-node-lens offset (28 nodes) refits at 0.02 mm to **8 nodes** (71 % cut,
≥60 % gate; ≤10 target) at 0.018 mm deviation. 297 tests green, ruff clean.
Not yet wired into Offset or a tool — that is M31. **Commits HELD.** Design
notes 1 (Schneider) + 2 (curvature-aware splits) from the research below were
enough; 3 (Levien/kurbo moment-matching) not needed.

### Original plan (for reference)

**Problem.** The M29 offset is accurate but node-heavy (~28 nodes for a
2-node lens outline at 0.02 mm tolerance). Node count matters: makers refine
offsets by hand, and every downstream consumer (DXF, OMA, GuildModel) carries
the segments. Separately, DXFs imported from other CAD apps arrive as dense
polylines/segment soup that users must rebuild by hand today.

**Research summary (2026-07-12).** Three graded approaches, best-understood
first:

1. **Schneider curve fitting (Graphics Gems 1990) — the reliable workhorse.**
   Least-squares fit of cubic beziers to sampled points with chord-length
   parameterization + Newton–Raphson reparameterization; recursive split at
   the max-error point when tolerance fails. Battle-tested (Inkscape,
   paper.js `simplify()`, many ports — reference C at
   [FitCurves.c](https://www.realtimerendering.com/resources/GraphicsGems/gems/FitCurves.c)).
   Gives near-minimal segments for a tolerance, prescribed end tangents give
   G1 joins, corner detection = tangent-angle threshold. This is the engine
   both consumers below need.
2. **Better split-point selection — cheap upgrade to either path.** Split at
   inflections + curvature extrema instead of blind midpoint bisection
   ([Gasiulis, fast cubic offsetting](https://gasiulis.name/cubic-curve-offsetting/));
   nodes land at shape features (nice editing semantics) and counts drop
   without new math.
3. **Levien/kurbo parallel curves + path simplify — the cutting edge.**
   Per-segment fit constrained by endpoints/tangents + matching **area and
   x-moment** (Green's theorem), quartic solve for the remaining freedoms;
   cusp detection via interval arithmetic; Fréchet-style error by normal-ray
   projection. O(n⁶) convergence vs Tiller–Hanson's O(n²) → near-minimal
   segments ([parallel beziers](https://raphlinus.github.io/curves/2022/09/09/parallel-beziers.html),
   [bezpath simplify](https://raphlinus.github.io/curves/2023/04/18/bezpath-simplify.html)).
   Substantially harder to implement reliably (quartic solver, moment
   integrals, cusp intervals) — **stretch goal only if 1+2 disappoint.**

**Decision (proposed):** build one Qt-free `framedraft/fitting.py` engine —
Schneider least-squares core with curvature-aware initial split points,
prescribed end tangents, corner preservation — with two modes:

- **Tolerance mode:** min nodes such that max deviation ≤ tol (mm).
- **Budget mode:** exactly N nodes (curvature/arc-length-weighted placement,
  least-squares spans, iterate); *reports* the achieved max deviation — the
  UI shows it, the maker decides.

**Tasks**
- `fit_spline(samples, *, tol_mm | n_nodes, closed, corners) -> Curve` +
  max-deviation report; corner detection (tangent-angle threshold, default
  ~30°) splits fit regions so corners survive.
- Property tests: fit(sample(curve)) ≤ tol for the M29 offset fixtures,
  eyewires with hand-tuned handles, circles/arcs, corner shapes; budget mode
  returns exactly N and honest error numbers; closed-curve seam G1.
- Acceptance: on the M29 fixtures, tolerance-mode refit of the offset output
  at 0.02 mm cuts node count ≥ 60 % (target: 2-node lens offset lands ≤ 10
  nodes) with sample-based parallelism tests still green.

## M31 — Fitting-engine consumers — ✅ DONE 2026-07-12 (held)

**M31.1 built** (`geometry.py`): `offset_curve` now computes the Tiller–Hanson
offset as before, then `_reduce_offset_nodes` refits it — sampling the EXACT
offset (source point + normal·d via `_exact_offset_points`, never the TH output,
so error budgets don't stack) at `_OFFSET_TOL_MM` through `fit_curve`. Smooth
closed sources fit as one closed loop; open/cornered sources fit per smooth run
(`_smooth_runs` splits at tangent breaks) and re-assemble through the shared
`_assemble_offset_cubics` (bevels at corners, kept sharp). Validated two-sided
against the TH result (`_offset_matches`); on no-saving or drift (self-
intersecting inward offset past the curvature limit) it returns TH unchanged.
Refactored out `_offset_winding_d` + `_assemble_offset_cubics` (shared by TH and
reduction). End-to-end: the two-node lens offset is now **8 nodes, not ~28**,
still parallel ≤0.05 mm. All M29 offset tests green (structure test updated:
node count now *reduced*, asserted parallel + ≤12-node ceiling).

**M31.2 built** (`tools/rebuild.py` + `app.py` wiring): `RebuildSplineTool` in
the Offset mold — select a spline/polyline, **R** or the toolbar **Rebuild**
button, type a target **node count** (default) or **Tab** → tolerance in mm,
amber live preview + HUD showing achieved **Δ deviation in mm**, Enter applies.
Full wiring: per-workspace instance, `focusNextPrevChild`-friendly Tab, hotkey
`R` (was free), Settings Toolbar+Hotkeys rows (DEFS-driven), `_deactivate_
cursor_tools`. **Decision — REPLACE, not keep-original** (the plan said "original
untouched", but for the headline use — swap a dense imported DXF for a clean
curve — replacing in place is the expected behavior; it's undoable, so Ctrl+Z
restores). 10 tool tests + engine tests; 308 total green, ruff clean.
Verified end-to-end in the real MainWindow (40-node polyline → 6-node spline,
original replaced, undo restores). **Toolbar icon** `resources/icons/
tool-rebuild.svg` (faint rough source curve → clean curve with 3 bold nodes;
echoes the offset icon's two-curve device) added + registered in
`_apply_toolbar_icons`. **Commits HELD.**

### Original plan (for reference)

### M31.1 — Offset node reduction

Pipe the offset through the engine: sample the **exact** offset (source
point + normal·d — not the Tiller–Hanson output, so error budgets don't
stack), then tolerance-mode fit at `_OFFSET_TOL_MM`. Keep the M29 TH pipeline
as the sampling backbone + fallback if the fit fails; bevel corners become
fit-region boundaries so they stay sharp. Watch inward offsets near the
curvature limit (self-intersecting exact offset) — the M29 subdivision
behavior is the backstop there. Regression: all M29 offset tests unchanged,
plus node-count ceilings per fixture.

### M31.2 — Rebuild Spline tool

One-shot tool in the Offset mold (select curve → tool → HUD → live preview →
Enter): type a **target point count** (budget mode; Tab or a second keystroke
switches to tolerance mode), amber preview + live **max-deviation readout in
mm** so the maker sees exactly what a lower point count costs. Applies as a
new curve (undoable, same layer/closed state), original untouched — same
`offset_applied`-style wiring. Works on any spline/polyline: rebuilding an
imported DXF (dense polyline → few-node editable spline) is the headline use
case — it converts existing frame libraries from other applications into
native GuildDraw curves.

- UI details to decide during build: hotkey — **R is free** in the default
  registry (L/S/C/A/F/D/T/X/O/G/I/E/M/J taken); toolbar slot + icon; whether
  the deviation readout also colors (green/amber/red vs tolerance bands).
- Follow-on candidates (backlog, demand-driven): offer Rebuild automatically
  after a dense DXF import ("imported outline has 400 points — rebuild?");
  use the engine to clean OMA trace imports (currently Catmull through raw
  trace points).

## M32 — Spline drag stability (node/handle "fly-away") — ✅ DONE 2026-07-13 (held)

**Root cause CONFIRMED = H1.** Fixed by taking `NodeDot`/`HandleDot`
([canvas/items.py](framedraft/canvas/items.py)) off Qt's built-in
`ItemIsMovable` drag (which re-derives each step through the view's *current*
device transform → mid-drag zoom/pan poisoned the reference and flung the dot
toward the anchor). They now drive movement from explicit
`mousePress/Move/Release` using `event.scenePos()` + a grab offset captured at
press — transform-independent by construction, and with the M23.1
anchored-wheel-zoom a mid-drag zoom keeps the scene point under the cursor
fixed, so the dot never jumps. Same proven pattern as the whole-curve drag and
move gizmo; snap callback, `about_to_modify` undo hook, and smooth-sibling
reflection preserved (setPos still fires `itemChange`). **M32.2:** the
mirror-axis magnet ([tools/edit.py](framedraft/tools/edit.py)
`_make_ep_snap_fn`) is now scoped to open-curve end nodes only
(`is_open_endpoint`), so an interior node of a closed eyewire near the bridge
no longer snaps to dead-center (the milder H2 flavor). **M32.3:** a
`GUILDDRAW_DRAG_LOG=1` flight recorder (ships disabled) logs each drag step and
dumps context (view scale, scrollbars) on any single-event jump >40 px, so a
residual report stays diagnosable. **Verify:** 9 new tests in
`tests/test_drag_stability.py` (transform-independent invariant across a
mid-drag `view.scale`, grab-offset tracking, handle sibling reflection, axis
magnet scoping, no-`ItemIsMovable` structural guard); a QTest end-to-end
through the real CanvasView drove a node drag + mid-drag wheel-zoom and it
tracked the cursor to 0.06 mm (no fly-away). 317 tests green, ruff clean, GUI
launched clean. **Commits HELD.**

### Original plan (for reference)

> **Maintainer report 2026-07-12:** while dragging a spline node or handle it
> sometimes "flies out of view while still being handled by the mouse, and
> snaps somewhere toward the center." Intermittent; affects node dots AND
> handle dots; releasing, re-clicking wherever it landed, and dragging back
> always works. Suspected compounding factors: snaps, mixed
> symmetric/asymmetric handles. This is a trust bug — investigated by code
> reading 2026-07-12; hypotheses below are ranked, with a designed
> confirm-first repro (house rule: confirm before building).

**H1 (primary) — Qt built-in drag on untransformable dots.** `NodeDot` and
`HandleDot` are `ItemIgnoresTransformations` + `ItemIsMovable`
([items.py:204](framedraft/canvas/items.py#L204), [306](framedraft/canvas/items.py#L306))
and ride Qt's *built-in* movable-drag machinery. For untransformable items Qt
computes every drag step by mapping the **button-down screen position through
the view's *current* device transform** — so any viewport change mid-drag
poisons the reference: the residual delta becomes a large bogus vector applied
on every subsequent move (the dot "flies"), and `itemChange →
ItemPositionHasChanged` commits each wild position straight into the model.
Mid-drag viewport changes are easy to hit without noticing: **wheel = zoom**
in GuildDraw (a grazed wheel tick, or touchpad two-finger scroll *inertia*
events still arriving as the drag starts), middle-button pan during a left
drag, window resize. Fits every observed fact: intermittent; nodes + handles
only (whole-curve drag uses the hand-rolled scene-coordinate delta path,
[app.py:639](framedraft/app.py#L639), and never misbehaves); landing point
correlates with the viewport shift ("toward the center"); re-click always
works (fresh button-down reference).

**H2 (secondary, the mild "snaps toward center" flavor)** — the endpoint
drag-snap's mirror-axis magnet ([edit.py:263](framedraft/tools/edit.py#L263))
applies to **every** dragged node, including interior nodes of closed
eyewires: within 12 px of the axis the node yanks to x = 0 (dead center at
the bridge). Stated intent was "re-snapping a moved *endpoint* back to the
axis" — scope it to open-curve end nodes (index 0/last, open curves only),
matching the endpoint-target rule right above it.

**H3 (instrument, not yet implicated)** — mid-drag model writers that could
compound: smooth-sibling reflection (`set_pos_silent` guard looks sound),
`_schedule_boxing_follow` / outline-lock auto-resize mutating curves during a
drag, stale `NodeDot._index` after node insert/delete if dots ever survive a
rebuild.

**Plan**
- **M32.0 confirm:** offscreen repro — press on a NodeDot via QTest, inject a
  `wheelEvent` mid-drag, continue the move, assert the node tracks the cursor
  (expected: FAILS against today's code, confirming H1). Same for HandleDot.
- **M32.1 structural fix:** take node/handle drags off Qt's built-in movable
  path — explicit `mousePress/Move/Release` on the dots using
  `event.scenePos()` (view-computed, transform-independent) minus a grab
  offset captured at press. Same proven pattern as the whole-curve drag and
  the move gizmo. Mid-drag zoom/pan becomes safe *by construction* (and
  zoom-while-editing turns into a feature, not a hazard). Keep the
  `about_to_modify` undo hook, ep-snap callback, and smooth-sibling behavior
  byte-identical.
- **M32.2:** scope the mirror-axis magnet per H2 (+ indicator only for real
  endpoint snaps).
- **M32.3 flight recorder (ships disabled):** `GUILDDRAW_DRAG_LOG=1` logs
  per-event proposed dot positions; any single-event jump > ~40 px dumps
  context (view transform, scrollbar values, recent wheel/pan events) — so
  any *remaining* field report becomes pin-downable instead of "could not
  reproduce."
- **Tests:** the M32.0 repros become regressions; axis-magnet scope tests
  (interior node near axis must NOT snap; open endpoint must); smooth-mode
  sibling reflection invariants under drag.

---

# V1 pre-release polish round — ✅ DONE 2026-07-15 (held)

> Outcome of the 2026-07-15 V1-readiness audit (328 tests → **339**, ruff
> clean). Code found sound; this round closed the deliberate open questions
> and privacy items before the 1.0 stamp.

- **OMA bevel dialogs, both directions (closes the M15 open question).**
  Import now shows a dialog (`_ask_oma_import_bevel`): a tracer describes the
  *finished* lens, so the maker chooses **Apply Reduction** (shrink by an
  editable bevel depth, pre-filled from the front workspace's bevel setting —
  `offset_curve` at −depth, trustworthy since M29/M31), **Import As Traced**,
  or Cancel. Placement compensates: drawn nasal edges land `DBL + 2·depth`
  apart so the *finished* edges sit exactly DBL apart. **Export got the
  symmetric ask** (same session, user request): it used to grow the trace by
  the workspace bevel depth *silently*; `_ask_oma_export_bevel` now offers
  **Apply Increase** (finished size, guide-default depth) / **Export As-Is**
  (drawn lens opening) / Cancel — both dialogs share one builder
  (`_ask_oma_bevel`), HBOX/VBOX/DBL follow the chosen geometry, and the
  status bar names which size was written. Export→import at the same depth
  round-trips exactly. Drill holes are absolute binocular coords —
  unaffected. Tests: `tests/test_oma_bevel_import.py` (7: Qt-free
  finished-trace round trip, real-MainWindow import placement + export
  HBOX/DBL at both answers, full GUI export→import round trip).
- **Face-photo path privacy (security item 2).** `.gdraw` now **embeds** face
  photos as zip members (`images/<tab>_<i>_<basename>`); metadata carries only
  the member name, never the author's absolute `C:\Users\<name>\…` path, and a
  shared file shows the photo on the recipient's machine. On load, members
  extract to `~/.guilddraw/imagecache/<doc-key>/`. A vanished source stores
  basename only. Plain-`.svg` saves store a doc-relative path (or basename);
  relative paths resolve only *inside* the document's folder (traversal
  rejected). Old files with absolute paths load unchanged. Autosave/recovery
  inherits all of it (same `save_gdraw` path). Tests:
  `tests/test_face_privacy.py` (embed/strip, vanished source, legacy
  pass-through, portable/resolve helpers incl. traversal rejection).
- **IT-facing explainer (security item 4)** — `docs/IT-NOTES.md`: what the app
  does/doesn't do (no network — QtNetwork not even bundled, no persistence, no
  subprocess/eval, writes only `~/.guilddraw/` + saved documents), why unsigned
  PyInstaller builds trip AV heuristics, and how to verify (source, netstat,
  VirusTotal).
- **Hidden-imports convention** — `framedraft.fitting`,
  `framedraft.tools.rebuild`, `framedraft.export.catalog_pdf` added to
  `build_common.py` (they were reachable via static imports, so the rc5 build
  worked, but the every-module list must not drift).
- **Still open for the 1.0 stamp:** ~~hardware round-trip release criterion~~
  *(✅ 2026-07-15: confirmed — numerous frames cut on GuildModel)*;
  README/USER-GUIDE to 1.0; version stamp `1.0.0` + installer rebuild; close
  GH #4–#7 with commit refs on release. Maintainer decision 2026-07-15:
  **no further pre-releases — straight to the v1.0.0 release.**
- **macOS build (2026-07-15, for the v1.0.0 release):** PyInstaller can't
  cross-compile, so the repo now carries everything a Mac (or GitHub's free
  macOS runners) needs: `make_icon.py` also emits a PNG-based
  `assets/icon.icns` (validated structurally on Windows); `framedraft.spec`
  grew a darwin-only `BUNDLE` step (GuildDraw.app, bundle id
  `org.spectaclemakers.guilddraw`, `.gdraw` document type, min macOS 11,
  `.ico` now Windows-gated); `scripts/build_release_macos.sh` (test gate →
  .app → ditto-zip + drag-to-Applications DMG → launch smoke test, per-arch
  artifact names); `.github/workflows/macos-build.yml`
  (workflow_dispatch, macos-14 arm64 required + macos-15-intel best-effort).
  Unsigned/un-notarized like Windows (ad-hoc signature only — Apple Silicon
  requires one; PyInstaller applies it): first launch = right-click ▸ Open,
  documented in README + IT-NOTES. **Untested on real macOS** — first
  Actions run or Mac build is the verification; the Windows path is
  untouched (darwin-guarded).

---

# v1.2 round — Lens Fill, Frame Fill from image, boxing-snap memory, self-join

> **2026-08-22.** Three maintainer requests, developed together for a minor
> release.
> **2026-08-26.** Frame Fill from a material swatch added to the round.
> **2026-08-28.** Four maintainer fixes folded in — the swatch row's clear
> button, a type-to-filter font picker, Frame/Lens Fill on the catalog sheet,
> and a PNG export that wrote nothing — plus a conftest guard that stops a
> modal dialog hanging the suite.

## Lens Fill (Guides ▸ Lens Fill, Frame Front)

A display-only overlay beside Frame Fill: each closed LENS aperture takes a
vertical **Top → Bottom** gradient. The gradient is built per lens from that
lens's own bounding box, so a pair reads as two matching tinted lenses rather
than two slices of one gradient stretched across the front — the thing that
makes a rendering look wrong at a glance.

- **Scene** ([canvas/scene.py](framedraft/canvas/scene.py)): mirrors the Frame
  Fill contract exactly — `set_lens_fill_visible` returns `ok`/`leak`/`empty`,
  `lens_fill_auto_disabled` fires when an edit opens every aperture, and both
  overlays share the coalescing rebuild timer (`_rebuild_overlays`). Lens items
  sit at z −495, just above the frame fill (−500) whose lens holes they fill.
- **Link button**: holds both stops equal (a flat tint), the color analog of
  the A/B chain. Editing either stop while linked moves both.
- **Two sliders, deliberately separate.** *Opacity* is coverage (alpha over
  whatever is behind); *Intensity* is dye depth. Conflating them is what makes a
  tint preview look wrong — the maker wants a deeper dye and gets a more opaque
  wash over the face photo instead.
- **Intensity model — Beer–Lambert on transmission** (`scene.deepen_tint`):
  `channel' = channel ** k`, working on the color *as transmission over white*.
  Chosen over the obvious "scale distance from white" (`255 - (255-c)*k`)
  because that one clamps: for a mid tint like BPI Lavender `#b0a0cd`, k=3
  drives green negative, it pins at 0, and the hue visibly skews. The
  exponential form cannot leave 0…1, so no channel clamps, and it converges on
  the dye's own color rather than on black.
  - The slider is **geometric**, not linear: `k = 0.5 · 16^(pos/100)`, so
    position 25 lands exactly on 1.0 (the color as picked), 0 → 0.5×,
    100 → 8×. A pale tint needs a far larger exponent than a deep one for the
    same visible change — `#e4f5fd` is still recognisably pale at k=4 while
    `#aaab9f` is nearly black — and a linear scale spends most of its travel
    failing to reach the pale end. Position 25 as the default reads correctly
    too: most of the travel is "deepen", which is the direction makers need.
  - Intensity is applied **at render time**; the stored stop keeps the picked
    hex, so winding the slider back recovers exactly what was chosen. The
    swatch buttons preview the deepened color (that is what is being judged)
    while the picker opens on the base color; the tooltip names both.
- **Opacity** defaults to 65% and **intensity** to 1.0, both overridable in
  Preferences ▸ General (`lens_fill_opacity_pct`, `lens_fill_intensity`).
  Colors, link state, opacity and intensity persist per workspace under a
  `"lens_fill"` key in SVG/.gdraw metadata (the `"fill"` precedent from M8);
  pre-1.2 files load with the tint off at shipped colors and intensity 1.0.
- **BPI tint reference** ([bpi_tints.py](framedraft/bpi_tints.py)): a searchable
  popup grid of 164 approximate tint colors; a click drops the hex into the
  stop whose button opened it. **Only data ships** —
  `resources/bpi_tints.json` (~27 KB of name/family/hex/note) plus the
  disclaimer; the popup paints its own chips, and no BPI artwork enters the
  repo or the bundle. Regenerate with
  [scripts/scrape_bpi_tints.py](scripts/scrape_bpi_tints.py), which samples the
  middle of each rendered lens-disc swatch. The scraper gates on the swatch
  being a centered, near-square disc: ~20 catalog entries illustrate *packaging*
  (dye bottles, kits), and sampling those yields the color of a bottle label.
  Note the disc is only used to *locate* the swatch — a pale tint's interior
  reads as white, so the gate tests the bounding box, not how solidly it fills.
  BPI publish their swatches as a light tint over white, so sampled colors run
  pale by design; that is what Intensity exists to correct, and why the picked
  hex is stored unmodified rather than deepened at pick time.

## Frame Fill from a material swatch (Guides ▸ Frame Fill ▸ Style)

Frame Fill has painted the profile in one flat color since M8. A flat color
is fine for a solid acetate and useless for everything else a maker actually
buys — a laminate, a tortoise, anything with grain — because what the customer
is choosing between *is* the pattern. Suppliers publish their ranges as sample
sheet JPEGs (Jimei, Mazzucchelli, Takiron); this puts one of those sheets
behind the frame profile.

- **Style combo** on the Frame Fill box: *Color* (what M8 did, unchanged) or
  *Image*. The color and the swatch are both kept per workspace, so switching
  between them is lossless — the picked hex survives choosing a swatch, and the
  swatch survives switching back to color, which is what makes the combo worth
  having over a checkbox that forgets. Picking *Image* with nothing chosen yet
  opens the file dialog rather than parking on a style that shows the color;
  canceling out of *that* dialog returns the combo to Color.
- **Placement is the stock blank, not the drawing.**
  `scene.set_fill_blank_width` takes the Stock Blank width and the swatch is
  scaled to span it, centered on the origin — the blank guide's own anchor. So
  the material lands on the design exactly as the sheet sits under it, and the
  frame shows the piece of sheet it would be cut from. Correcting the stock
  width rescales the material with it (`_on_stock_width_changed` now drives
  both the guide and the fill); whether the guide is *shown* has no bearing.
  Aspect ratio is preserved — a sheet is never stretched to fit.
  - Deliberately **not** persisted per document: the blank size is a shop
    constant that lives in Preferences, so a reload renders identically, and a
    maker who moves to narrower stock sees every design update. The temple tabs
    scale to their own (160 mm) blank for the same reason.
  - Geometry past the blank **tiles** rather than falling to nothing. Qt's
    texture brush does this for free, and it is the honest reading: the maker
    still sees the frame in the material, and the Stock guide is the thing that
    says it no longer fits the sheet.
- **Opacity moves to the item for a swatch** (`_apply_fill_path`). A texture
  brush carries no alpha of its own, so the color path keeps its alpha in the
  brush at item opacity 1.0 and the image path does the reverse — never both,
  or the two would compound and the face photo would read through at the square
  of what the slider says.
- **Swatches are capped at 4096 px** on the long side at load
  (`FILL_IMAGE_MAX_PX`). A 170 mm blank at 300 dpi is ~2000 px, so this still
  oversamples the largest PNG export while keeping a 6000-px catalog photo
  from pinning ~100 MB in the scene for the session.
- **Persistence follows the face-photo contract exactly.** `"style"` and
  `"image"` join the existing `"fill"` block in SVG/.gdraw metadata; .gdraw
  **embeds** the swatch (`images/<tab>_fill_<basename>`) so a shared project
  shows the material on the recipient's machine and never carries the author's
  absolute path; a plain .svg stores a document-relative path or the bare
  basename (`portable_fill` / `resolve_fill_image`, now sharing
  `_portable_path` with the face photos). Pre-1.2 files have neither key and
  load as a flat color; an unknown future style degrades to color rather than
  blanking the fill; a swatch that no longer resolves says so in the status bar
  and shows the color instead of failing the open.
  - One departure from the face photos: the swatch extracts to
    `<cache>/<tab>_fill/<original name>` rather than under its prefixed member
    name. The filename is what names the *material* in the sidebar
    ("UB-0614.jpeg"), so mangling it to "front_fill_UB-0614.jpeg" on every
    reload would lose the one piece of information the button carries.
- **Display-only, like every other fill**: it never reaches exported DXF/SVG
  geometry, and it does appear in a PNG render, which is the point.
- **Crop the supplier's watermark first.** Sample sheets carry the brand and
  part number in a corner; on a large frame that corner lands inside the
  profile. Noted in the user guide — it is a data question, not a code one.

## Boxing-guide visibility memory

Snapping force-shows the boxing guide because the bevel outline rides on it.
Un-snapping used to leave it up at its free-box default size and position — the
maker turned something off and got a stray rectangle over the drawing.
`WorkspaceState.boxing_visible_pre_snap` remembers the pre-snap state and
restores it; a deliberate toggle *while snapped* replaces the memory, so the
maker's latest word wins. A re-entrancy guard keeps the snap handler's own
programmatic flip of the Boxing action from being read as that deliberate
toggle.

## Join closes a single curve onto itself

`_close_single_curve` in [app.py](framedraft/app.py): with exactly one curve
selected, Join fuses its own two ends (within the existing 2 mm `_JOIN_TOL`)
into a closed loop, folding the tail node into the head so the wrap segment
inherits the tail's incoming handle — the same merge the multi-curve chain
already does when it comes back round.

**Why it was needed.** A DXF lens contour whose SPLINE carries no closed flag
imports as `closed=False` even when its ends are geometrically coincident, and
Rebuild faithfully preserves that flag. The maker is left with one spline that
reads as closed but is an open path, so it never counts as a finished LENS —
and chaining cannot help, because there is no second curve. Reproduced against
a generated DXF: imported `closed=False` with a 0.0000 mm end gap, still
`closed=False` after a 10-node rebuild. (OMA import is *not* affected — it
builds `closed=True` — despite the original report naming both.)

## Pre-drop audit (house pattern — cf. M22, M27)

Six defects, each with a regression test verified to fail without its fix.
The first four are pre-existing and predate this round; they surfaced because
Lens Fill exercises the same paths.

1. **Load did not refresh the sidebar.** Opening a file while already on its
   saved workspace tab fired no tab change, so `_on_workspace_changed` never
   ran and the sidebar kept the previous document's guide/fill values.
   `_open_svg`/`_open_gdraw` now restore it explicitly.
2. **Load overwrote what it had just loaded.** Worse half of the same story: if
   the file's saved active tab is *not* the one on screen, `setCurrentIndex`
   fires `_on_workspace_changed` mid-load, whose save-on-leave writes the
   *outgoing* document's widget values over the departing workspace's freshly
   loaded state. A `_loading` flag now suppresses only that save; the restore
   for the arriving tab still runs.
3. **Frame Fill never marked the document dirty**, though visibility, color
   and opacity are all saved — so those settings could be lost silently on
   close. Now at parity with Lens Fill.
4. **Damaged metadata crashed the open.** `_load_ws_data` runs *outside*
   `_open_gdraw`'s try/except, so a non-numeric `"opacity"` in a hand-edited or
   truncated file raised straight out of the loader. Added `_hex_or` / `_num_or`
   and routed both fill blocks through them: unparseable values degrade to
   defaults, out-of-range numbers clamp, and the drawing still loads.
5. **Intensity drifted on every tab switch.** `_save_ws_sidebar_state` re-derived
   it from the slider, but the position→value map is geometric and therefore
   lossy: a document saved at 3.0 came back 3.03, and again each switch. The
   handler is now the sole writer, the same rule already applied to the stop
   colors and the free-box A/B/DBL targets.
6. **The tint picker leaked.** The popup is built per open and parented to the
   main window, so every visit to the BPI reference stranded 164 buttons and
   their pixmaps for the rest of the session. `WA_DeleteOnClose` frees it;
   `_pick` emits before closing, so the pick still lands.

## Startup version gate (issue #11)

PEP 604 unions (`float | None`) are used throughout, so an interpreter older
than the app needs dies with a bare `TypeError` from somewhere deep in the
import chain — a message that says nothing about the actual problem. The
dependencies install happily on those Pythons, which is what makes the failure
land at startup instead of at `pip install`, and macOS ships a `python3` old
enough to hit it.

[main.py](main.py) now checks `sys.version_info` *before* importing
`framedraft.app` and exits with the version it found, the interpreter path, and
the three commands to build a venv on a newer one. The import below it carries
a `noqa: E402` because it must stay after the gate. `pyproject.toml` gained a
`[project]` block recording `requires-python = ">=3.12"` and moved ruff's
`target-version` from `py311` to `py312` to match; the README's install section
leads with checking `python3 --version` and points at the `.dmg` for anyone who
would rather not.

*(Written from the diff — check the framing against the issue before the drop:
this round's other sections were written alongside their code, this one after.)*

## Maintainer fixes on the round

> **2026-08-28.** Four items raised against the round in progress.

### The swatch row's clear button was 76px wide

`✕` carried `setFixedWidth(24)` and rendered at 76, crowding the file name
beside it. The app stylesheet's `QPushButton { min-width: 54px }` is the
cause: a stylesheet width is re-applied over the widget's own minimum, so it
overrules `setFixedWidth` outright. A local rule now pins the button square
(min *and* max, width *and* height, sizing the content box, so the theme's
1px border comes off the target). Dropping the rule to `min-width: 0` instead
is not enough — that leaves the button squeezable to a sliver on a narrow
panel. With 48px given back, the button also takes an `Ignored` horizontal
size policy and middle-elides the name on resize, so a long swatch file name
stays readable instead of dragging the sidebar wider.

### Font selection filters instead of guessing

[fontpicker.py](framedraft/fontpicker.py) — `FontFilterCombo`, replacing
`QFontComboBox` in the Text dialog and in Settings ▸ PDF. QFontComboBox draws
every installed family *in its own typeface* when the list opens; on a design
workstation that is a stall from a standing start, and the list it finally
shows is the wrong shape for picking one weight out of two dozen siblings.

Nothing is queried until the first keystroke. From there a `QCompleter`
(`MatchContains`, case-insensitive, popup) drops the matching families down,
while the best *prefix* match is completed inline — so the old
type-three-letters-and-go speed survives alongside the list. The inline pass
is deferred by `QTimer.singleShot(0)`: QLineEdit drives the completer during
the keystroke, and completing the text synchronously would set the completion
prefix to the full name and collapse the drop-down to one row. Backspace and
Delete suppress the pass (via an event filter on the line edit) so the tail
just deleted is not immediately put back. The arrow re-filters on whatever is
in the box rather than dropping the library, which is how you get from
"Helvetica Neue" to its weights.

`current_family()` always resolves to an installed family — exact match, else
best prefix, else back to the last good one. A name handed to `QFont` that no
font answers to silently becomes Qt's default, i.e. an engraving in a face the
maker never chose. A family set programmatically that this machine lacks is
kept verbatim, so the shipped `"Courier New"` caption default survives on a
Linux box without it (QFontComboBox used to rewrite it on the first OK).

### Frame Fill / Lens Fill on the catalog sheet

New `catalog_pdf.include_fill` pref (off) and a checkbox in Settings ▸ PDF.
`FrameScene.fill_paint_spec()` / `lens_fill_paint_spec()` hand out what the
overlays would paint — path, brush, opacity, in scene mm — for a painter that
isn't the scene; `_gather_catalog_fills` collects them per workspace off each
workspace's own live scene, so the sheet shows the tint that workspace shows
(the loader and the tab-switch restore both push fill state into every
workspace's scene, so an unvisited tab is included correctly). `paint_catalog`
takes an optional `fills` and lays them under the line work inside the same
component transform, clipped to the component's bbox — the fill comes off
OUTLINE/LENS whether or not the sheet prints those layers, and the clip stops
an odd layer choice washing a tint across the page.

### PNG export wrote nothing

`QImage.save()` infers its format from the file suffix. A path without one —
what a file dialog hands back when the maker just types a name — made it
return `False`, which nobody checked, so the export reported success and left
no file. `render_png` now names the format explicitly and raises when the
write fails; `_export_png` appends `.png` rather than trusting the dialog.

### A modal dialog can no longer hang the suite

`test_frame_fill_image.py` had the same bug the fixtures already carry comments
about: `_do_save_gdraw` is the writer, not File ▸ Save, so it leaves `_dirty`
up and the `_new()` after it sat on the unsaved-changes prompt until the run
was killed. Third time for this failure mode — after the OMA import's file
dialog and a window closing dirty in teardown — and each one costs a full run
before anyone learns which test it was, because a modal prints nothing.

The fix is in [conftest.py](tests/conftest.py) rather than in the one test: an
autouse fixture replaces every blocking entry point (`QMessageBox`'s five
statics, the `QFileDialog` / `QInputDialog` / `QColorDialog` / `QFontDialog`
getters, and `exec` on `QDialog` and `QMenu`, which covers the dialogs and the
context menu the app runs itself) with a stub that raises `UnexpectedDialog`
naming the call. The unsaved-changes hang now fails in 0.4 s with a traceback
through `_confirm_discard`, and the test's own `_dirty = False` went in too.

Tests that *mean* to reach a dialog are unaffected: the autouse fixture patches
first, so their own `monkeypatch.setattr` lands on top and both unwind at
teardown. `test_dialog_guard.py` pins that, and one test there re-derives the
list of dialog statics the app actually calls and fails if any is unguarded —
the list is hand-maintained, and drift would silently restore the hang.

CI's `pytest-timeout` stays as it is. It catches the *symptom* after 120 s and
is worth keeping for whatever this list doesn't foresee, but it is no longer
the first line of defense, and it stays a CI-only install.

### The frozen build's module list had fallen behind

`framedraft.fontpicker` went into the source tree without going into
`build_common._HIDDEN_FRAMEDRAFT`. It would probably have survived — the Text
dialog imports it at module level, which PyInstaller's static analysis follows
— but the list exists precisely so that "probably" is not the standard, and
every other module is on it. Added, along with `test_packaging_inputs.py`,
which diffs the list against `framedraft/**/*.py` (parsing `build_common.py`
with `ast` rather than importing it, so PyInstaller stays out of the test
dependencies) and pins that `framedraft/resources` is still declared as data.

That last one matters more than it looks: `load_tints` degrades to an empty
list and hides the BPI button when the table is unreadable, so a packaging miss
would be *silent* in the frozen app. Worth an explicit look at the
test-install, the way the RC4 checklist verified the nine Zoye hinge SVGs.

## Tests

`test_lens_fill.py` (21, scene + intensity model), `test_lens_fill_app.py` (43,
wiring + prefs + round-trip + the audit regressions),
`test_frame_fill_image.py` (28, swatch placement + opacity split + embed/
resolve + app wiring + the square clear button), `test_self_join.py` (13),
`test_boxing_snap_visibility.py` (7), `test_fontpicker.py` (15, laziness +
filtering + inline completion + resolving), `test_catalog_pdf.py` (22, +12 for
the fill specs and the sheet that prints them), `test_settings_png.py` (+3 for
the suffix-less write), `test_dialog_guard.py` (8, the hang guard itself),
`test_packaging_inputs.py` (3, the bundle's module list),
`test_hot_paths.py` (2, no imports on Qt hot paths).
Suite: 354 → 511.

## Windows builds move to GitHub Actions

> **2026-08-29.** The maintainer moved to Linux after v1.1, so the Windows
> artifacts had no machine to be built on: `scripts/build_release.ps1` has
> always run locally (the RC4 entry above records it off-drive at
> `C:\Temp\gdbuild-rc4`), and macOS was the only platform with a runner
> workflow. PyInstaller does not cross-compile, so a Linux box cannot stand in.

[`.github/workflows/windows-build.yml`](.github/workflows/windows-build.yml)
puts Windows on the same footing as macOS: `workflow_dispatch`,
`windows-latest`, build the venv where the release script expects it
(`.venv\Scripts\python.exe`), test gate as its own step with the thread-based
per-test timeout, then `build_release.ps1` with `GUILDDRAW_SKIP_TESTS=1` — the
escape hatch the macOS script already had and the PowerShell one now matches.

Two additions the macOS workflow does not need:

- **Inno Setup is installed explicitly** (`choco install innosetup`) and its
  path asserted before the build runs. The release script only *warns* when
  `ISCC.exe` is absent and carries on, which on a runner would mean a release
  that quietly lacks its installer. Chocolatey puts it exactly where the
  script's search list already looks.
- **The three artifacts are verified by name** after the build, for the same
  reason — the script's failure mode is a warning, not an exit code.

Untested until the first Actions run: the suite has not run on Windows since
RC4 at 258 tests, and it is 509 now.

## The app-wide event filter imported on every event

> **2026-08-29.** Found by the first CI run of the v1.2.0 tag: the macOS Intel
> leg hung `test_settings_apply_in_temple_leaves_temple_guides_alone` until the
> 120 s per-test timeout fired. arm64 passed; Intel is the slow leg.

The timeout's stack landed in `shibokensupport/signature/loader.py`
`feature_imported`, reached from
`MainWindow.eventFilter` -> `from PySide6.QtCore import QEvent`, underneath
`_refresh_theme_dependents` -> `setStyleSheet(build_qss())`.

`eventFilter` is installed on the **QApplication**, so it runs for every event
the app delivers, and a stylesheet change re-polishes every widget at once.
Measured locally: one `_apply_settings` pushes **12,378** events through that
filter. Each was running a Python import, and each import runs shiboken's
`__feature__` hook. On Linux that cost throughput; on a slow Intel runner with
a real window system generating far more events it became a stall.

The import shipped in v1.1.0 — this round did not introduce it, only added a
second branch to the same function. `QEvent` is now a module-level import and
the filter is one `event.type()` with an early fall-through. `_apply_settings`
went 166 ms -> 125 ms locally on the same 12,378 events, and the whole suite
155 s -> 98 s. `_elide_fill_image_btn`, which the new Resize branch calls, no
longer hands Qt a layout request for a label that has not changed.

`test_hot_paths.py` walks the source for the shape — an import inside
`eventFilter`, a painter, `boundingRect`, or an event handler — with one
allowlisted exception (`KeyCaptureEdit.keyPressEvent`, which fires once per
keystroke while recording a hotkey). Verified to fail when the import is put
back.

**Not reproducible on Linux**: offscreen finishes the same call in 125 ms. What
is proven is that the mechanism the traceback named is gone; the Intel leg
re-run is the verification.

## Remaining before the 1.2.0 drop

- [x] Stamp `framedraft/__init__.py`, the README status line, and the
      `.iss` version fallback to 1.2.0.
- [x] Lift the *(in development)* marker from this section's heading.
- [ ] Commit and tag (working agreement: one milestone per version bump).
- [x] Windows build moved to GitHub Actions (no Windows machine here any
      more); Linux frozen bundle verified locally — starts clean, and
      `bpi_tints.json` lands at the path its loader computes.
- [ ] Run *Actions ▸ Windows build* and *Actions ▸ macOS build*, then
      test-install per the M28 checklist. Add the BPI button to the
      verification list — `load_tints` hides it silently when
      `framedraft/resources/bpi_tints.json` is not in the bundle.

---

# v1.3 round — cutting templates, text as a first-class object, bug hunt

> **2026-09-27.** Three maintainer requests (engraving text through Mirror
> Copy and the clipboard; a *Print Front + Temples* 1:1 template print for
> the hand-cut workflow, requested by maker mbarowsky; Delete from the Layers
> panel), then a source-wide bug hunt for the release. Built and held for
> review — uncommitted.

## Print Front + Temples (export/template_print.py)

Device-agnostic like the catalog sheet: `layout_pages` is a pure function
(stack the pieces at 1:1, centered, spill to a new page when one won't fit;
an oversized piece gets its own page and is clipped at the margin),
`paint_template_page` takes any QPainter, and the printer/PDF drivers read
the FINAL page back from the QPrinter so the print dialog can override the
paper. Paper, orientation (auto = fewest pages), line weight and labels live
in `prefs["template_print"]`. Each workspace contributes what it shows —
visible layers, the mirror ghost, engraving text — via
`MainWindow._gather_template_components`. Component bounds are the exact
path extents, not the control polygon; the catalog's `_content_bbox` was
switched to the same rule.

## Text objects

`textpath.mirror_text` is the readable mirror: same footprint, rotation
transformed so the side of the lettering facing the brow edge follows the
reflection (horizontal: 180 − r; vertical: −r). A true reflection is
mirror writing. Text now travels through `_selection_payload` (copy/paste/
duplicate), `_transform_selected` (uniform size scale, rotation), the view's
drag path (`TextItem` lost `ItemIsMovable`; a mixed selection moves as one
through `_pre_move_selected`), the gizmo, Point Move and the Layers panel.

## Bug hunt

Five read-only review passes (MainWindow core; I/O and dialogs; canvas;
tools and geometry; export, data, build and tests) produced ~90 findings;
the confirmed ones are fixed with one regression test each in
`tests/test_v130_bug_hunt.py` and listed in the README's *Bug-hunt fixes in
1.3*. The structural ones:

- `document.MIRRORED_LAYERS` is the single mirrored-layer set (scene ghosts,
  draw preview, DXF export had three copies; DRILL was missing from the
  canvas one).
- `WorkspaceState` removes curves/dims/texts by identity (dataclass `==` is
  field equality; two identical curves desynced document and scene).
- `_update_info_label` no longer recomputes readiness; bulk selection goes
  through `FrameScene.select_items` (one `selectionChanged` pass).
- `geometry.t_nearest` / `intersect_curve_params` refine the parameter with
  a ternary search between the bracketing samples.
- `CanvasView._top_pick` / `_items_near`: screen-pixel picking, so a curve
  is clickable at any zoom; texts take the same drag path as curves.
- Draw/Circle/Dim tools emit `canceled`; the app restores Select mode.
- `WorkspaceState.reset_session_state()` on every load and New.
- `_open_gdraw` returns a status; recovery only restores the source path on
  a clean load.
- `prefs.load` deep-copies; `dxf_import` samples unclamped splines inside
  the valid knot domain (`ct.point`) — ezdxf's `flattening` runs the whole
  knot range and shoots off outside it.
- `conftest.scratch_prefs`: every test uses a scratch prefs file.

Deferred (reported, not done): a Linux CI job on push/PR; the snap indicator
is cached per glyph but the fill rebuild still runs every drag tick; the
Dim item's 3 mm hit tolerance is still zoom-independent; text-tool anchor
snapping is in, the offset tool's status hint is not; MachinedBridge and
`mirror.x` remain written-but-unused fields kept for file compatibility.

## Parity with GuildModel, and an interface review (2026-09-29)

> Asked while GuildModel's v1.8.0 builds ran: bring GuildModel's tooltip work
> and pop-up sizing across, give the Preferences text and layout a pass, and
> review the UI/UX for bugs. Uncommitted, on top of the round above.

**Tooltips.** `framedraft/tooltips.py` is GuildModel's `gui/tooltips.py`
(keep the two in step): `TooltipFilter` on the QApplication re-breaks plain
tips into balanced ~56-character lines of the tooltip font and is the global
off switch, exempting the ? button. The ? cannot sit past a spacer at the end
of GuildDraw's bar as it does in GuildModel's — the bar already overflows at
900 px, and the ⋯ would take it — so `PinnableToolBar.set_trailing_action`
places it as a plain child below the ⋯, with its room reserved in the bar's
contents margins (QLayout lays out inside `contentsRect`). Pref `tooltips`;
icon `toggle-tooltips.svg` copied from GuildModel; QToolTip styled from the
chrome tokens, as GuildModel's stylesheet does. Tool tooltips carry their
current hotkey (`_tip_with_key`, rewritten by `_apply_hotkeys`).

**Preferences.** As GuildModel's PrefsDialog: every tab scrolls
(`_scrolled`), `_initial_size` sizes to content within 80 % of the screen,
`prefs_dialog_size` is remembered (kept on Cancel), minimum height bounded by
the screen, keyboard tracking off. Guidance is a `QLabel#hintLabel` (theme
token `chrome.muted`, ~5:1 on the chrome; the old `#888` was 2.5:1). Toolbar
grouped by `_TOOLBAR_SECTIONS` (the source of `_TOOLBAR_ACTION_DEFS`; Text was
missing); `_FIXED_SHORTCUTS` feeds both the Hotkeys tab's list and
`SettingsDialog._RESERVED_KEYS`; `_TYPING_KEYS` are refused as hotkeys too.
`_WheelGuard` keeps the wheel on the scroll area unless a field has focus,
here and in the Properties dock.

**Review.** Three read-only reviews (chrome and flows; the Properties dock;
the canvas tools), ~45 findings, the confirmed ones fixed with regressions in
`tests/test_ui_review.py` (window side) and `tests/test_ui_review_canvas.py`
(tool modules); the README's *Interface review in 1.3* lists them. The
structural ones:

- Recovery slots are per process (`recovery-<pid>`), owned through a
  `QLockFile`; `_offer_recovery` offers orphans only, runs once, and `main()`
  calls it before a command-line open.
- `_do_save` returns success and owns `_current_path`; a `.svg` with
  non-front work asks through `_ask_svg_scope`.
- `_apply_settings` pushes only changed startup keys and never the open
  document's `mirror_enabled`.
- `closeEvent` removes the window's two app-wide event filters. A test
  session's closed windows kept them all, and each new window's stylesheet
  pass ran every one per event: the suite slowed quadratically.
- `FrameScene._restyle_fill` / `_restyle_lens_fill` repaint in place; only
  geometry re-stitches. `set_fill_image` skips an already-loaded path unless
  `reload=True`.
- `tools/trim.curve_item_at` is the one nearest-curve pick for the five
  cursor tools; `SnapEngine.snap` reads the transform once and rejects curves
  by cached extent.
- conftest's modal guard covers `QMessageBox.exec` (a hand-built box).

Then, at the maintainer's word the same day: checkboxes drawn by the
stylesheet in both apps (`QCheckBox::indicator` / `QAbstractItemView::indicator`,
tick files `check-light.svg` / `check-dark.svg`; GuildModel's rules sit in
`style/theme._INDICATOR_QSS`); the Measurements Refresh button removed after
driving every change path against a forced refresh, which found
`_move_curve_items_to_layer` repainting the item only (now through
`scene.refresh_curve`); American spelling throughout the repository, code and
identifiers included (447 replacements; the LICENSE, URLs and persisted keys
untouched).

**Second sweep, before the build (2026-09-29).** Three more read-only
reviews: today's own code, the tool/snap/export fixes, and a behavioral run
of the real window through every workflow (no exception caught). Fixed:
`_WheelGuard` skips `QScrollBar` (a scroll area hands a bar the wheel by
sendEvent, so guarding one stopped all scrolling); recovery asks Restore /
Later / Discard (`_ask_recovery`; Later releases the orphan's lock and keeps
its files), damaged and leftover lock files are swept; `_run_modal` releases
every one-use dialog; bookmark restore ends curve-holding tools; fills turned
on behind a hidden layer wait for it; a scale typed before the first photo
applies to it; hotkey tooltips rebuild from `_tip_bases`; Edit Text compares
exactly; a middle double-click still pans; `_render_1to1` checks
`painter.begin`; prints mirror `_GHOST_LAYERS` only; drill offsets live in
the OD lens's frame (`_drill_datum`; drill patterns are now version 2, and
version 1 is placed as drawn); a photo drag marks the design unsaved; a lens
fill default that moves a design stars it; Endpiece width measures the
sampled outline; the overflow pop-out fits the toolbar and never covers the
menus; the Properties and Library tabs scroll (the window's floor was
619 px); `EditTool.clear` reports the node deselected; pressing a red node to
drag it keeps it red. Closed-curve seam: `_nearest_refined_t` refines on
both sides of the seam, `split_curve_at_t` opens at the seam node and cuts a
circle's 0° point opposite, `t_nearest_coarse` ranks hover candidates.
Undoing Mirror (bake) brings Ghost back: that step's snapshot carries a
`"mirror"` key, `WorkspaceState._step_across` writes the state being left
into its counterpart on the other stack, and `on_mirror_restored` sets the
toggle (2026-09-30).

**The suite went from 23 minutes to 19 seconds (2026-09-30).** pytest runs
no event loop, so `deleteLater()` never ran: every window and dialog a test
made stayed alive (about 9 MB a window, 8,000 widgets by the last files), and
each new window's stylesheet pass re-polished all of them. The CI gate allows
20 minutes. `tests/conftest.py` now flushes deferred deletes after every test
(`windows_really_go`, which also deletes leftover dialogs) and clears every
top-level widget at the end of each module (`nothing_outlives_its_module`).
The flush found one real fault: `QTimer.singleShot` without a context object
fires into a deleted view; every single-shot in `app.py` now names its
owner.

---

# Road to 1.4 — what GuildModel 1.8.2 asks of GuildDraw (2026-10-15)

> GuildModel's 2026-10-14 round, committed as `05b84bc` and shipping as v1.8.2
> beside a video update, moved three things that touch the handoff: a part is
> placed by the drawing's origin; the Worktable was redone, with Reload Drawing,
> a watcher on the drawing, drop-to-open and build-on-open; and the Windows
> installer offers GuildModel under *Open with* for `.gdraw`. The `.gdraw` has
> been read natively since 1.8.1 (§2 addendum). This round makes what GuildModel
> now assumes visible in GuildDraw and rolls in the maintainer's batch catalog
> script. Target **v1.4.0**, released beside GuildModel 1.8.2.

## What GuildModel now assumes, and what follows

| GuildModel | GuildDraw |
|---|---|
| The blank is centered on the design origin; a temple's y = 0 is the core line; a front is placed as drawn. | Show it and check it (item 1). A temple's x does not matter: GuildModel snaps the hinge end to the blank end. |
| Reads the `.gdraw` itself. | The file's keys are the contract (§2 addendum); a writer test pins them (item 4). |
| Watches the drawing and reloads on request; opens a drawing dropped on its window. | Saves are atomic already. The maker opens the saved `.gdraw` in GuildModel; no cross-launch from this side (item 2, dropped). |
| A closed ENGRAVING curve is a filled shape (1.8.1). | Say so where the maker draws it (item 4). |
| Its stock list carries length, width and thickness; the drawing's guides never travel. | Guide sizes in the `.gdraw` are a candidate, not a contract change, until GuildModel reads them (item 5). |
| M22 "sculpts" are STL meshes dropped in GuildModel; M24 (2.0) machines the anterior. | SCULPT stays the castle's section cuts. BRIDGE (Proposal B) waits for M24. |
| M20 landed collapsible groups, icon buttons with their words in the tooltips, quiet numeric fields. | Parity where the dock wants it (item 6), after the release. |

## What lands

1. **The origin, visible and checked.** A core line across the temple stock
   guide at y = 0, where the wire runs (GuildModel's core guide draws the same
   line on its blank), and an origin cross in every workspace, shown and hidden
   with the guides. Two validator warnings, never errors, so the dot stays
   green "with warnings": a temple whose OUTLINE does not straddle y = 0
   ("drawn off the core line; GuildModel keeps the drawing's zero on the
   blank's center line"), and an OUTLINE that leaves the stock guide, front or
   temple, with the overrun in mm. The guide's size comes from the workspace,
   so a shop with longer blanks sets its guide once. Tests in
   `tests/test_validate.py`; the USER-GUIDE's handoff section states the
   origin rule.
   ✅ **Landed 2026-10-15.** `RectGuide` draws a dash-dot core line across the
   rectangle when asked (`core_line`), on both temple tabs; the origin cross
   already existed in every workspace (the scene's dotted axes, always shown)
   and stays as it was. The validator takes `stock_mm` and warns about a
   temple OUTLINE that does not straddle y = 0 (with the gap) and an OUTLINE
   past the stock guide (the front as drawn against the centered guide; a
   temple by its length along the blank and its extent across, since
   GuildModel snaps the hinge end). The readiness dot, the export note and
   the batch report pass the stock guide's size, and the dot follows the
   stock spinboxes. The temple blank became a preference beside the front's
   (*Preferences ▸ General ▸ Guide Sizes ▸ Temple blank*), shared by both
   temple tabs and defaulting to GuildModel's own 170 × 30 mm; it had been a
   fixed 160 × 30. The batch export checks every tab, so the checks read a
   tab's stock size from its session: the review before the commit found
   them reading the guide, which an inactive tab's catches up with only on
   activation. Eighteen tests: eleven of the validator, five of the window,
   one each of the readiness dot and the batch report.
2. **File ▸ Open in GuildModel.** ❌ **Dropped 2026-10-15, the maker's
   decision; built and removed the same day.** The three apps never find or
   start each other, and never dial out: no app pokes around the user's
   computer for another, there is no `connect()` anywhere, and each app fits
   a different workflow with the user's autonomy and the security claim
   (docs/IT-NOTES.md: no network, no process launch) first. The maker loads
   the `.gdraw` into GuildModel and the `.gmodel` into GuildSend by hand.
   GuildModel's retired *Open in GuildSend* remnants (the disconnected
   action, launcher and finder) go the same way, in its tree. A GuildSuite
   that unites the apps, with GuildSend and perhaps GuildBook, is a v3 or v4
   idea, nowhere near. The handoff from this side is the saved file:
   GuildModel opens the `.gdraw`, watches it and reloads on request.
3. **Batch catalog export in the app.** `scripts/batch_catalog.py` (every
   `.gdraw` at the top of a library folder through a hidden window: Frame Fill
   on at a color and opacity, saved back when that changed anything, PDF for
   Catalog from the saved preferences, originals backed up first) becomes
   **File ▸ Export ▸ Catalog PDFs for a folder…**: a folder picker, the fill
   color and opacity, a progress dialog with a per-file verdict, the same
   backup rule. The engine moves to `export/batch_catalog.py`, the Qt-free
   parts (file selection, the backup copy, the report) under test; the script
   stays as the command-line entry, tracked. `scripts/build_archive.py` is the
   maintainer's own and is never tracked or folded in.
   ✅ **Landed 2026-10-15.** `export/batch_catalog.py` holds the engine:
   `library_files`, `backup_dir_for`, `backup_original`, `fill_record` and
   the `BatchCatalogReport` are Qt-free and under test; `run_batch_catalog`
   drives a `MainWindow` the caller builds and reports a `FileVerdict` per
   file through a callback, with a stop check between files. The menu item
   opens a folder picker first (the maker's note), then
   `batch_catalog_ui.BatchCatalogOptionsDialog` (fill color and opacity, the
   PDF folder, save-the-fill with the backup, Ghost off, report only), then
   `BatchCatalogProgressDialog` with the bar, one line per file and Cancel.
   The run happens in a second `MainWindow` that is never shown and is
   deleted after, so the open design is untouched; `prepare_window` stops
   its autosave, suppresses the recovery offer and neuters its prefs write,
   and `_open_gdraw(quiet=True)` reports instead of asking. The script is
   now a thin command line over the engine, tracked with this round;
   `prefs["batch_catalog"]` remembers the last run's choices. The review
   before the commit found the hidden window writing the preferences as it
   closed (the run's forced *Include fill*, and the geometry of a window
   never shown); `prepare_window` silences that write too. The progress
   window's close button and Esc cancel a run instead of hiding it. Twelve
   tests, five of them a real run on files the app authored.
4. **The contract pinned and explained.** A test that a written `.gdraw`
   carries every key GuildModel reads (the §2 list), so a rename fails here
   before it fails there; the Layers panel's ENGRAVING tooltip and the
   USER-GUIDE say what a closed curve, an inner curve, an open curve and text
   each become.
   ✅ **Landed 2026-10-15.** `tests/test_gdraw_contract.py` reads a file the
   app wrote the way GuildModel's reader does (the ZIP members, the manifest's
   `active_tab`, the JSON in each SVG's `<metadata>`, never GuildDraw's own
   loader) and pins the workspace keys, every curve kind's keys, the spline
   node handles, and the text fields GuildModel engraves from. The Layers
   panel's layer rows carry a tooltip each (`_LAYER_TIPS`): what the layer
   becomes in GuildModel, ENGRAVING spelled out as filled shape, island,
   stroke and text; the USER-GUIDE's Layers panel section says the same.
5. **Candidate, decided at the round's end:** the guide sizes saved in the
   `.gdraw` under an optional key, so GuildModel can seed a new project's
   stock from the drawing. GuildModel's reader comes first, and its stock has
   a thickness GuildDraw does not know.
6. **Interface parity from GuildModel M20**, in the session after the
   release: collapsible group headers for the Properties dock, icon buttons
   where a row of text buttons overflows, the wheel guard kept (the dock has
   it).

## Release

*Superseded 2026-10-15: there is no v1.4.0. This round ships inside 2.0.0,
see *Road to 2.0* below; the paragraph stays as the pattern the 2.0 notes
follow.*

v1.4.0 beside GuildModel 1.8.2. `docs/RELEASE-v1.4.0.md` after 1.3.1's
pattern, with one paragraph on the origin rule (what a maker who drew a temple
off the zero line sees in GuildModel, and the box that restores the old
placement); the two apps' notes link each other; the README's status
paragraph; the version in `framedraft/__init__.py` and `pyproject.toml`;
Windows and macOS builds from GitHub Actions; the installer unchanged.

---

# Road to 2.0 — the leap with GuildModel 2.0 (2026-10-15)

> **The decision.** 1.3.1 and GuildModel 1.8.1 stay the published releases;
> everyone is content with them. The 1.4 round and GuildModel's held 1.8.2
> work are not cut as releases: they ship inside **2.0.0 on both sides**, the
> big affair, when GuildModel's leap lands (its BUILDPLAN: inlays in §8a,
> then M21 to M26). GuildDraw's job in the meantime is every change
> commensurate with that leap, so a 2.0 drawing is what 2.0 machining
> expects. A few days is fine.

## What GuildModel 2.0 plans, and what each asks of GuildDraw

| GuildModel 2.0 | GuildDraw |
|---|---|
| **Inlays** (§8a there, before M24): a closed INLAY curve is a seat for a plaque, a laminate or a plate. Depth, face (the visible face by default), step-or-island and the floor are kept per inlay in GuildModel; nested curves are steps; one inside a HINGE curve is a step in the hinge pocket's floor. | The INLAY layer on the front and the temples, geometry only, with the rules that keep it cuttable (item 1). |
| **M24, two-sided machining**: setups, the flip, the anterior relief run through the generators that exist; anterior features are "modeled, not posted" first. | Nothing the drawing must carry: the face is a per-feature choice in GuildModel. What it unlocks here: ENGRAVING on the front (item 2) and the BRIDGE path (item 4). |
| **M21 stock engine, M23 press dies, M25 pre-curved blank, M26 fourth axis**: stock, forming and the bed. | The forming metadata already travels (apical radius, frontal angle). The guide sizes as the stock seed (item 3) is the one addition. |
| **M22 sculpts**: STL meshes dropped and snapped in GuildModel. | SCULPT stays the castle's section cuts; the layer tooltip says so. Nothing new. |
| M20's interface: collapsible groups, icon buttons, quiet fields. | Parity where the dock wants it (item 5). |

## What lands

1. **The INLAY layer.** ✅ **Landed 2026-10-15.** `Layer.INLAY`, machined,
   never mirrored, on the front and both temples; gold in both modes; a
   layer-row tooltip; DXF under its own name; the contract test pins it. The
   validator refuses, as errors, a seat outside the OUTLINE profile, one
   crossing a LENS, DRILL or HINGE curve (inside a HINGE curve is a step in
   the pocket's floor) or a decorative opening (a closed OUTLINE curve
   inside the profile, cut through), and two seats that overlap without
   nesting; the Ghost copies of LENS, DRILL and HINGE count, since they are
   cut. The review before the commit added the decorative opening, which
   had let a seat sit in air. The drawing carries geometry only: depth,
   face, step-or-island and the floor are GuildModel's, per inlay, and
   GuildModel 2.0 reads, models and cuts the layer (its §8a). A 2.0 drawing
   with INLAY curves does not open in 1.3.x: that tab loads with an error,
   which the startup version gate explains. Eleven tests.
2. **ENGRAVING on the front**, once GuildModel reads a front's engraving
   with a face (M24): the front's layer list gains ENGRAVING, the Text tool
   allows the front, the engraving rules apply there, and the catalog PDF's
   layer choice lists it. Not before GuildModel's reader, so a front
   engraving is never silently ignored.
3. **Guide sizes in the `.gdraw`** (item 5 of 1.4, carried): an optional
   `guides` key per workspace with the stock guide's width and height, and
   the pad block's on the front, so GuildModel seeds a new project's blank
   from the drawing. The writer and its contract test may land first: an
   optional key GuildModel ignores until a GuildModel session reads it.
   ✅ **Writer landed 2026-10-15.** Each workspace's SVG state carries
   `guides: {"stock": {"width_mm", "height_mm"}}`, the front's a `"pad"`
   beside it, in scene mm (width along x), from the session's sizes. GuildDraw
   reads the key back on open, held to the sidebar's ranges: a writer
   without a reader let the next open-and-save swap a design's blank for the
   session's, and the folder catalog run saves files back. A file without
   the key keeps the session's sizes. The contract test pins the names; four
   round-trip tests. **GuildModel's side, for a GuildModel session:** read
   `guides.stock` per workspace (the front's for the front blank, a temple's
   for the temple blank) as the seed for a new project's stock length and
   width, ignoring it when absent.
4. **The BRIDGE path** (Proposal B, which waited for M24): a drawn centerline
   with taper parameters in a `bridge` sidecar, pink, front only; on the DXF
   BRIDGE layer and in the `.gdraw`; the validator's open-centerline rule.
   Needs GuildModel's choice of centerline-plus-parameters against the
   pre-offset envelope, and its anterior bridge cut.
5. **Interface parity from GuildModel M20** (item 6 of 1.4, carried):
   collapsible group headers for the Properties dock, icon buttons where a
   row of text buttons overflows, the wheel guard kept.
   ✅ **Landed 2026-10-15.** `framedraft/collapsible.py` is GuildModel's
   `CollapsibleBox`, its header styled as there (`collapsibleHeader`, the
   hover from a new `chrome.fold_hover` token with GuildModel's values).
   All fourteen sections of the dock fold, keyed by title; the two
   Measurements sections share a title and keep keys of their own.
   `prefs["dock_folds"]` holds only the sections turned from how they open,
   written as the window closes and read as the dock is built, as GuildModel
   keeps its own. No row of text buttons overflows at the dock's minimum
   width (348 px, set by the tab bar), so none turned to icons. The wheel
   guard covers the controls inside the folds. Without the group frames, the
   Canvas tab's fixed-height image list stopped claiming the tab's spare
   height. Six tests.
6. **The drafting round, proposed for 2.0:** the symmetry checker, the
   curvature comb, the lens-shape library and *New from measurements* (Tier B
   1, 3, 4 and 6). A 2.0 that is only a contract change on the drawing side
   is thin; the maker decides whether these ride along.
   ❌ **Passed for 2.0, 2026-10-15, the maker's decision.** None of the four
   is necessary to the leap, and each risks making the app more confusing
   and less to the point. Lens shapes in particular are what the Guild
   Archives offer makers as a paid starter pack, so GuildDraw ships no
   library of them.
7. **Inlay Fill**, the maker's item (2026-10-15): an Inlay Fill box under
   Frame Fill in the Guides panel. Color and opacity, or an image scaled to
   cover each closed INLAY body (a turquoise stone photo, say), one copy per
   body; with several bodies, *Tumble bodies* turns each copy differently so
   one photo reads as several stones, the same way each time the file
   opens. It paints above the frame fill, since an inlay is taken to sit on
   the anterior; a nested seat (a step) paints over its parent. Display only:
   saved per workspace in the `.gdraw` with its swatch, the way the Frame
   Fill's is, printed with the fills on the catalog page, never machined.
   ✅ **Landed 2026-10-15.** `FrameScene` paints one item per body at z −497,
   between the frame fill and the lens fill, from the INLAY curves stitched
   the way the other fills stitch theirs. A step comes back as two bodies
   that never overlap, the outer one with the step punched out, so neither
   paints over the other. An image is cropped to cover each body
   (`inlay_image_transform`); with *Tumble bodies* each copy turns by the
   golden angle times the body's rank, every other copy is mirrored, and the
   crop slides within the slack a 1.25 overscale leaves around the body's
   turned bounds. The rank comes from where each body sits, so a reopened
   file tumbles as it was saved. The Inlay Fill box sits under Frame Fill on
   the front and both temples, and the two share one image row
   (`_swatch_row`). The `.gdraw` carries an `inlay_fill` block per workspace
   and embeds the image as `images/<tab>_inlay_fill_<name>`, the Frame
   Fill's pattern; a plain `.svg` keeps it portable. *Preferences ▸ General ▸
   Inlay Fill* holds the starting color and opacity (turquoise at 85 %), and
   a new default moves the fills still on the old one, as the Lens Fill's
   does. The catalog page prints the inlay over the frame fill, and its
   option reads *Print frame, inlay and lens fills*; the folder catalog run
   still sets the Frame Fill only. Forty-six tests.
   **Follow-up, 2026-10-15, the maker's go-ahead:** the folder catalog run
   sets the Inlay Fill too when asked, from a box with its own color and
   opacity in the options dialog, or `--inlay-color` and `--inlay-opacity`
   on the script; every tab with a closed seat takes it, and the rest stay as
   each design has them. Three tests.
8. **View Obverse**, the maker's item (2026-10-15): a view toggle per
   workspace that shows the other face. A front is drawn facing the
   anterior, as its reference photo is; a temple faces the posterior, the
   skin side, so engraved text reads naturally. The obverse view mirrors the
   whole scene left to right (x → −x) on every tab, the orientation
   GuildModel's reader gives each part; the maker chose that over turning a
   temple about its length. A badge in the canvas corner says *Obverse* and,
   under it, the face toward the viewer: a front's posterior, a temple's
   anterior. A view transform only: the document, snapping and every export
   are unchanged.
   ✅ **Landed 2026-10-15.** `CanvasView.set_obverse` composes a scale of −1
   in x onto the view's transform and re-centers on the scene point that was
   in the middle of the viewport, so the drawing turns in place. Each tab's
   view keeps its own turn, and the *View Obverse* toggle (toolbar, hotkey
   `V`, its own View menu entry; front and temples only) follows the tab on
   a switch. `ObverseBadge` is a HUD chip, a child of the view rather than
   its scrolling viewport and transparent to the mouse, with the face from
   `_OBVERSE_FACE`. The view's zoom readers took the sign out
   (`CanvasView.zoom`): a mirrored `m11` read as a negative zoom, which the
   next wheel step clamped to 1 %. Snapping, the band, picks, pans and drags
   already went through the view's own mapping. Dimension values stay
   readable, being drawn in screen space; engraving text reads mirrored. The
   turn is not saved, as no other view state is, so New and Open start every
   tab on its default face. Eleven tests, among them a band drag and a line
   drawn in the turned view, and the `.gdraw` members and the DXF entities
   compared with the view turned and not.
   **Follow-ups, 2026-10-15:** PNG export follows the view, mirrored as View
   Obverse shows the canvas (`render_png(mirrored=…)`). In the default view
   a quiet label in the badge's corner names the face the drawing is seen
   from, a 10 px word in the muted chrome color; the maker keeps it on trial,
   to drop if it is not quiet enough. Three tests.
9. **Separated rims (combination frames)**, the maker's item (2026-10-15):
   acetate rims on a metal bridge and temples, drawn in GuildDraw and built
   in GuildModel. Evaluated on a bespoke drawing, kept outside both
   repositories in `Programs/_bespoke/` and never committed or named. In
   GuildDraw, its rim, a spline and a straight temple edge meeting end to
   end, read as two unclosed contours; the right rim was the Ghost's only,
   since OUTLINE is never mirrored at export; a second real rim read as a
   stray; and Frame Fill filled one rim. GuildModel's intake, run read-only
   on the file, showed three gaps. Its `.gdraw` reader ignores the Ghost
   altogether, so a front drawn as a half reaches it with one lens and
   builds as a base-curve template while GuildDraw's readiness dot says
   ready; every library design is baked, which is why it never showed. It
   closes each open piece on its own with a straight chord. And a front is
   one body, the largest contour, so a second rim is a stray and its lens
   falls outside the part. The bridge's mount points drawn as HINGE pockets
   are sound: GuildModel pockets each HINGE shape whole and subtracts its
   prism from the body already trimmed to the outline, so a pocket that runs
   past a rim's edge is a step open there. Its floor follows the front's
   rule, the endpiece thickness less the pocket depth, wherever the pocket
   sits; the maker's example will say whether a nasal mount wants another
   reference. The maker's decisions: rims are handed off baked, both real
   curves; GuildModel builds one front with a body per rim, cut from the
   same blank; GuildModel's side is a GuildModel session's, handed off in
   `Programs/HANDOFF-GuildModel-2026-10-15.md`.
   ✅ **GuildDraw's side landed 2026-10-15.** The validator sorts the OUTLINE
   into bodies, openings and strays (`_outline_bodies`): of the contours
   inside no other, the largest is a body, and so is any that holds a lens.
   A contour drawn in pieces that meet end to end (`_closed_chains`, its
   ends read from the drawn curve, an arc's from its angles) is one error,
   reported first, with the fix: Join them. With the Ghost on and every body
   to one side of the axis, the other rim is the Ghost's only, an error that
   says to bake; and a lens lies inside a body. INLAY seats may sit on any
   body. Frame Fill fills the profile and every face that holds a lens, and
   the Ghost previews a closed contour wholly to one side of a front's axis.
   The OUTLINE tooltip and the guide's new *Combination frames* section say
   how. The Frame Library's 54 designs raise no error under the new rules.
   Eleven tests, among them the join-then-bake flow in the app.
   **The maker's example, 2026-10-16.** The bespoke drawing, updated: both
   rims joined and baked, each with its lens and five SCULPT lines, and the
   bridge's mount as one HINGE shape across the gap, reaching about 4 mm into
   each rim's nasal end, for a bridge that mounts from behind. A bridge that
   mounts from the front takes the same shape on INLAY, which GuildModel
   cuts on the visible face. GuildDraw reads the drawing clean. GuildModel,
   as it stands, builds one rim and a stray, so the pocket would be cut on one
   rim only (15 of its 87 mm² overlap the built body), and it reports the
   castle ready with the second lens outside the body. To let the INLAY seat
   do what the HINGE pocket does, the validator's seat rule changed: a seat
   meets the part, and where it runs off a body's edge it is a step open
   there, as GuildModel already cuts it (its inlay toolpath and model take the
   seat as drawn); a seat that meets no body is still an error. Three tests.
   The maker's screenshot of the file in GuildModel shows its partition
   calling the zones a non-standard layout, which lifts the sculpt; the
   hand-off asks that each rim partition as a standard half, along with
   building both rims.
10. **Release 2.0.0, both apps together.** The versions in
    `framedraft/__init__.py` and `pyproject.toml` (✅ 2.0.0 since 2026-10-17,
    with the installer's defaults and the guide's title); `docs/RELEASE-v2.0.0.md`
    with the 1.4 round's notes folded in (the origin rule, the folder catalog,
    the layer tooltips) and the INLAY layer; the README's status paragraph and
    contract list; the USER-GUIDE's version; builds from GitHub Actions; the
    installer unchanged. The notes say that a 2.0 drawing with inlays does not
    open in 1.3.x, and what else meets an older app (the polish round's diff
    review): GuildModel 1.8.1 skips COMPONENT curves without a word, so a 2.0
    drawing or DXF loses its pockets there; GuildDraw 1.3.x fails every tab
    holding a COMPONENT curve, which is nearly every 2.0 design; 1.3.1 reads
    only `hinge.svg`, so a 2.0 file saved from 1.3.1 drops the Component tab's
    drawing. Preferences carry two new keys (`last_dir`, `last_image_dir`);
    1.3.1 ignores them.
    ✅ **GuildDraw's side drafted 2026-10-18.** `docs/RELEASE-v2.0.0.md`
    (what meets an older app first, then the round by theme; no em-dashes),
    the README's status paragraph and *New in 2.0*. PySide6 is pinned below
    6.12, which would raise the macOS floor from 13 to 14.4; the floor
    moves only by choice, and GuildModel wants the same pin before its
    build. The first Actions runs found four tests that held on Linux only
    (a hostile member name, file mode bits and a dropped path on Windows; a
    fixed timing bound on the Intel Mac) and one fault: Windows' zipfile
    reads a backslash in a member name as a slash, so a photo named with
    one on a Mac or Linux did not show there (`_as_member`). All four legs
    green at `57587a2`; the draft release v2.0.0 carries their seven files.
    Publishing creates the tag, beside GuildModel 2.0.
    ✅ **The Mac floor held at 13, 2026-10-19.** Those Mac files needed
    macOS 14: pip on the runners took numpy's Accelerate wheel
    (`macosx_14_0`), which shapely and ezdxf bring in. The macOS workflow
    now installs numpy's older wheel first and fails the build if any
    installed wheel needs macOS 14 or later; `framedraft.spec` declares
    `LSMinimumSystemVersion` 13.0, Qt 6.11's floor, in place of 11.0.
    GuildModel made the same change in its `cb5631f`. All seven files are
    rebuilt from the commit that made this change, and the draft targets it.

11. **The 2.0 bug hunt's GuildDraw findings** (`Programs/HANDOFF-GuildDraw-2026-10-16.md`,
    from a GuildModel session's review of both apps). ✅ **Landed 2026-10-17,
    committed 2026-10-18.** The validator checks exactly the curves saved: GuildModel
    never applies the Ghost, so the Ghost is never counted. With the Ghost on,
    a twin no drawn curve stands for is an error with the fix (bake it, or
    turn the Ghost off): the other lens, the other rim, a COMPONENT or SCULPT
    curve on one side; a curve on or across the axis is its own twin, and a
    twin off every OUTLINE contour (a monocle's lens) is let be. The lens
    rules are GuildModel's intake: two lenses or one, a third refused, one
    lens in an outline drawn for two refused (`half_drawn_front`, ported), a
    lens held whole by its body; lens polygons need 1 mm². New errors: a
    closed curve that crosses itself or encloses no area, a one-node curve, a
    circle or arc with no radius or angles, two curves of a layer lying one on
    the other; an open arc's closure is measured from its ends. The DXF now
    writes the curves drawn, as the `.gdraw` does (the maker's decision is
    GuildModel's: the Ghost is a drawing aid); the OMA trace still pairs
    lenses and holes. Mirror (bake) skips a twin that would lie on a curve
    already drawn or on itself, and a closed curve across the axis. The
    Component tab's dot is never green. On the file side: `load_svg`
    type-checks what it reads (geometry that is not what it claims fails the
    tab; display state falls back to its default); a file that fails while
    filling the workspaces leaves an empty document with no path; the photo
    calibration, the Ghost and the guide sizes no longer carry from one
    document to the next (a file without sizes takes Preferences'); embedded
    photos keep their own names (a prefix a save added is stripped, old
    files heal), are stored uncompressed, and the image cache is pruned; a
    member name that could leave the cache on Windows is refused; a manifest
    with a byte-order mark opens. Split refuses a circle's center and an end
    node; guide-size edits mark the design dirty; the snap engine keeps the
    live curve list; Join leaves closed curves and circles alone (it opened
    the one and deleted the other); a typed gizmo move follows its arrow in
    View Obverse; an untouched font box keeps its family; Undo mid-drag drops
    the drag; a group across a hidden or locked layer is held whole; photos
    keep their places when one fails to decode; a save keeps the file at its
    path and fsyncs. The validator waits for a drag's release, a drag tick
    rebuilds only the fills its layer feeds, a straight polyline is traced at
    its vertices, and the weight box, Explode and a zero Point Move no longer
    flood the undo history. The Frame Library's 47 designs stay green as
    saved; one, with the Ghost forced on, names sculpt lines drawn more than
    2 mm off their mirror. Not done: starting temple tabs with the Ghost off
    (the review's "consider"), as the export no longer doubles it.
    `tests/test_v200_bug_hunt.py` and the validator's own tests.
12. **View Obverse, a quieter indicator** (the maker, 2026-10-17: the badge
    was a bit distracting). ✅ **Landed 2026-10-17, committed 2026-10-18.** The chip
    shows only the face toward the viewer, in the HUD's box and border,
    without the glyph or the word *Obverse*. Its word and the quiet label's
    share their place and their size (10 px, the app's family), so the
    toggle swaps the word and adds or removes the box, and nothing moves.
    Three tests.
13. **HINGE becomes COMPONENT** (the maker, 2026-10-17; GuildModel's side
    done first). ✅ **Landed 2026-10-17, committed 2026-10-18.** `Layer.COMPONENT`, and
    `LAYER_ALIASES = {"HINGE": "COMPONENT"}` through `Layer._missing_`, so
    every reader (the `.gdraw`, the library, DXF and SVG import, layer
    flags) takes HINGE; only COMPONENT is written. The Component tab is
    workspace `component`, written as `component.svg` with `active_tab`
    `component`; `hinge.svg` and `hinge` are read forever. Saved prefs move a
    HINGE layer color and catalog layer choice to COMPONENT. The library is
    `ComponentLibrary`: folders the maker creates, renames, orders (drag, kept
    in `components/folders.json`) and deletes (asking when not empty), each
    entry in one folder; Hinges (the shipped set, moved to
    `resources/library/components/Hinges/`) and Bridges (empty) are seeded
    once. A one-time migration moves `~/.guilddraw/library/hinges/*.svg` into
    Hinges and makes `seeded.json` folder-relative, so a deleted shipped hinge
    stays deleted. The Library tab is a tree; Save asks for a name and a
    folder. **The kind:** a component placed from the library carries its
    folder's name on each COMPONENT curve, written as `"component_kind"`
    (not `"kind"`, which is the curve's type and which GuildModel's reader
    takes as line, spline, circle or arc); copy, mirror, undo and the
    library keep it, and a curve leaving the layer drops it. GuildModel 2.0
    ignores it; a later GuildModel reads `component_kind`, and the hand-off's
    rule stands (a kind with "hinge" in it is a hinge, any other a mount, none
    by place). Read back by GuildModel 2.0's own reader, read-only: a 1.3.1
    drawing's four HINGE pockets and a 2.0 drawing's two library hinges and
    a bridge arrive as COMPONENT pockets on the front. Tests isolate the
    library in a scratch folder. `tests/test_component_layer.py`,
    `tests/test_shipped_defaults.py`.

14. **The 2.0 polish round** (the maker, 2026-10-17: "one last, long … bug
    hunt", the interface first). ✅ **Landed 2026-10-17/18, committed 2026-10-18.**
    Seven read-only reviews: the main window, the dialogs and flows, the
    tools, the files, the canvas and its speed, the round's own diff, and
    GuildModel's multi-lens question (item 15). About 190 findings; all are
    done but the four under *Not done*.
    - **The window.** Spin and combo arrows, list rows, separators and
      disabled icons drawn by the theme; menus with mnemonics, Help ▸ About,
      Edit ▸ Delete, Move Gizmo and Modify (every operation, a hidden button's
      too), View toggles for every switch with their keys; Title Case
      dialogs; plain open, save and export errors naming the `.bak`; the
      unsaved prompt names the design and the action; deletes default to No.
      An empty tab says what to draw first; the zoom reads in px/mm (as
      GuildModel's); the readiness tooltip lists every gap and shows with
      tooltips off; sliders show their values; the Layers tree takes the
      spare height; the Holes sub-tab is the front's; a wider minimum window.
    - **The canvas.** Pan with the right button or Space; Fit frames the
      drawing and the stock guide; each tab refits after an Open; the readout
      and Point Move are y-up, as the DXF; the Line tool's angle is
      counter-clockwise, takes a minus and, in View Obverse, is the screen's,
      as are Transform's and an arc's direction; a comma is a decimal point;
      a double-click that ends a tool inserts no node; Ctrl+click takes a
      group whole; a dimension's hit zone is in pixels; node and handle
      drags wait for 4 px; a smooth handle's sibling keeps its length; grid
      snap only while the grid shows; E reaches an arc's real end, within
      the snap reach, on shown layers; Mirror Close refuses far ends and a
      curve across the axis; Join wants one layer and says what it moved;
      Trim, Split, Fillet and Rebuild leave a group alone; group and kind
      survive Join, Close and Offset; a tool on a hidden or locked layer asks
      first; a library part's foreign layers land on REF; a text stays on
      ENGRAVING or REF; repeated pastes step; bookmarks keep the Ghost; the
      fills pause instead of switching off; the frame fill keeps lens
      openings with LENS hidden; the photo drags through guides and fills; ED
      is the effective diameter; frame width reads true for an asymmetric
      outline and a monocle; each reference photo keeps its own calibration.
    - **The construction guide.** The arms hang from the crest; crest height
      is positive above the datum line, the optical convention (it was
      positive down; nothing saved it before, so no file changes meaning).
      Crest height, crest width, angle height and the free boxing A/B/DBL are
      saved with the design under `guides` (`construction`, `boxing`; GuildModel's
      reader takes `stock` and `pad` and passes the rest), mark it unsaved,
      and reset on New. Snapped with no lens, the boxing read-outs say "—".
    - **Files.** A curve, dimension, text or bookmark that does not read is
      left out and named, and the rest of the tab opens (Save asks for a new
      name); non-finite numbers are refused by every importer and by the
      writer; a partly read recovery file is kept whole; a recovery older
      than its file's last save opens without the path. Saves go through
      links, keep the file's mode, refuse a read-only file, ask when the file
      changed on disk, write the `.bak` through a temporary file, use a short
      temporary name, and carry an image the save cannot read (or whose cache
      copy is gone) over from the file replaced, naming what it could not.
      A path in a file is never followed outside its folder. A member that is
      not an image never reaches the cache; 16 photos a tab, 120 Mpx a photo,
      one decode per file; a photo over 64 MB is refused when chosen and
      carried, never dropped. Fixed member dates: an unchanged design saves
      to the same bytes. Preferences: written whole, a wrong-typed value
      falls back to its default, a damaged file is kept aside and said once.
      Preferences ask before changing a drawn design's guide sizes and
      switches ("for New Designs"). DXF import: exact splines of degree 1 to
      3, others fitted within 0.01 mm with no node cap, a NURBS circle as a
      circle, one curve per bulged polyline, upright mirrored blocks, each
      block entity on its own layer, units when plausible, off and frozen
      layers left out, block depth and size capped. SVG import: nested
      viewBoxes, CSS-hidden classes, Illustrator at 72 an inch, percent sizes
      noted. OMA: traces within 0.02 mm, DRILLE measured from the lenses'
      center line, export from any tab, an import into a front with lenses
      asks. Exports start beside the design with a name, refuse an empty
      tab, check a suffixed name, write through temporary files; Export
      Every Tab asks before replacing; PNGs record their dpi and leave the
      selection out; the SVG export outlines text with hairlines; the 1:1
      print measures what it shows for cropping and carries the templates'
      ruler; a dropped file opens, imports or becomes a photo; a stand-in
      font is named; the folder catalog run says where its PDFs went.
    - **Speed.** The validator traces curves to 0.02 mm (not 16 samples a
      segment), checks a twin at a few hundred points instead of an exact
      Hausdorff distance, and caches its traces per call; the fills flatten
      to 0.01 mm and snap free ends only. A 1500-node spline outline's fill
      went from 1.9 s to 7 ms, a half outline with the Ghost from 5.3 s to
      24 ms; the Frame Library's 46 designs validate in 0.2 s, all green as
      saved. Tab arrival rebuilds the Ghost only when it changed; the node
      dots lost their paint override.
    - **Not done.** The inlay fill rebuilds every body each tick (24 ms at 200
      bodies: wants a per-body cache); the image cache never prunes content
      folders by itself (item 16 gives the maker Clear Image Cache…); the
      library's Replace writes in place; a photo name that looks
      like a member prefix (`front_2_x.jpg`) is accepted as is.
    Tests: `tests/test_v200_polish.py`, `test_v200_canvas.py`,
    `test_v200_files.py`, `test_v200_prefs.py`, `test_dxf_import_v200.py`,
    and additions across the suite (1072 tests, offscreen).
15. **More than two lenses** (the maker, 2026-10-17: a third lens or more
    should not be refused, and if the fix needs sweeping GuildModel changes,
    it waits for v2.5). The polish round's GuildModel review found the
    common case is not sweeping: with the eyes the outermost pair and any
    other lens a secondary aperture in a one-piece front (a bridge lens, a
    shield's center piece, four lenses in a row), GuildModel's geometry,
    kernels, CAM, verdict and two-sided machining already loop over every
    aperture, and the lift is about one GuildModel session and half a
    GuildDraw one (the validator's rule, the OMA export of the eyes, docs).
    One silent defect comes first: GuildModel `relief/edges.py:81`
    (`ring_for`) takes `lens_os` as the second ring from the right, so with
    a third lens the anterior bezel and every OS edge feature cut round the
    wrong ring; OS must be the leftmost ring. Split eyes, a rim holding
    several lenses, three rims and per-lens settings need eyes as groups and
    a lens role on LENS curves: the v2.5 design (the review's section 4).
    **Waiting on the maker:** the narrow lift for 2.0, or all of it at 2.5.
    Until then GuildDraw refuses a third lens, as GuildModel's intake does.
16. **Reference images on the Canvas tab** (the maker, 2026-10-18: rows like
    layers, and the maker decides whether a patient's photo travels in the
    file). ✅ **Landed and committed 2026-10-18.**
    - **Three dead controls first.** A click-through of every button and
      action found Add Image… dead (`clicked` passed `checked=False` to
      `_add_face`'s new `path`), View ▸ Properties Panel raising on every
      click (`triggered` bound to the dock's C++ `setVisible` took the
      no-argument overload) and Reset All Layer Colors raising at BRIDGE,
      which has no row. All three came from item 14; the suite called the
      handlers, never the controls. `tests/test_every_control_answers.py` now
      presses every enabled button and action in an empty window and in a
      design with a photo and a selection.
    - **The rows.** A tree like the Layers panel: name, eye, padlock and
      paperclip; Add Image…, Locate… and Remove above it; opacity and
      rotation below. The padlock now holds the place, turn and scale (the
      Scale field, the rotation and the 2-point tool, refused at its first
      click); a new image starts unlocked, to be placed, turned and
      calibrated, then locked (the maker, 2026-10-18). The eye hides an image
      from PNG export, printing and the calibration tool. Both are saved.
    - **Stored or not.** An image is not stored unless the paperclip stores
      it, after a question with Don't ask again (Preferences ▸ General ▸
      Prompts brings it back, as GuildModel's prompts). Not stored, the file
      carries its place and a random id; `framedraft/image_links.py` keeps
      `~/.guilddraw/image_links.json`, id to file, written only by Add,
      Locate… and the copy saved when an image stops being stored. A file
      names an id, never a path, so neither the V1 privacy rule nor the
      crafted-file rule bends. An image this computer does not have is
      listed as *Reference N — not on this computer* for Locate…, which puts
      it back at its place and scale. Unstoring the only copy (an image from
      another maker's file) asks for a copy on disk first. Files before 2.0
      read as stored. The autosave and the .svg save follow the same rule.
    - **Selected rows.** Icons on a selected row of a list or tree were
      tinted by the highlight until they nearly vanished (the Layers panel
      too); `make_icon` takes a selected color.
    - **The image cache.** Preferences ▸ General ▸ Image Cache shows its size
      and **Clear Image Cache…** deletes it, all but the files the open
      design shows (a Save As takes a stored image from its copy). Removing a
      copy once no saved design uses it was passed over: knowing that means
      searching the maker's disks for designs (the maker, 2026-10-18).
    - **The Canvas tab at the dock's least width.** Unwrapped, the
      calibration status for no image ("Add a reference image first…") made
      the tab 430 px wide against the dock's 348, and it scrolled sideways;
      it wraps. A test holds every dock tab inside the dock's least width.
    Tests: `tests/test_reference_images.py` (15) and
    `tests/test_every_control_answers.py` (5).

## Order

Items 11, 12, 13, 14 and 16 landed 2026-10-17/18 and were committed together
after the maker's review, 2026-10-18; item 15 waits on the maker's decision. Items 1, 5, 7 and 8 are done, item 3's writer ahead of GuildModel's reader,
and GuildDraw's side of item 9; item 6 was passed. GuildModel's side of item 9
opens its next session, the Ghost in its reader first, since that misbuilds
any front drawn as a half. Item 2 waits on GuildModel reading a front's
engraving with a face, and item 4 on its bridge decision and anterior bridge
cut. The release, item 10, is last, with GuildModel's, whose own gates (a
shipped-bed redesign and a video) come first.

# 2.0.1 — the bug hunt after 2.0.0 (2026-10-28)

> **Why.** Using 2.0.0 on stream, the maker found the Text dialog's font box
> taking one character and no more. That fault came from the polish round's
> own diff, a control the suite called but never typed into, so the round
> after it is a bug hunt of the whole app, shipped as a small bump: 2.0.1,
> fixes only, no file format change GuildModel would see.

**The font box (fixed first, the same day).** The not-installed note under
the font box refreshed on `currentTextChanged` by asking for the committed
family, and committing turned the first letter typed into the first family
it began. `FontFilterCombo.family_changed` now fires only when a family
settles (a pick, leaving the box, `set_family`), and the note listens to it.

**The hunt.** Five read-only reviews, each confirming its findings with an
offscreen script: the main window in two halves, the files, the canvas and
tools, the geometry and the validator. 47 findings, 44 once three found by
two reviews are counted once; 40 are fixed, each pinned by a test in
`tests/test_v201_bug_hunt.py` (50 tests, all failing on 2.0.0 but five that
guard ordinary designs staying green). The four left are under *Done after
the hunt*.

- **Typing and the controls.** Boxing A, B and DBL typed before *Snap to
  lens shape* were lost on un-snap and saved stale (the handlers moved the
  guide and never stored the value). A click through the Scale field
  replaced a 2-point calibration with its four-decimal rounding. Stock and
  pad sizes changed in Preferences starred an empty design. Unlinking a lens
  tint gave back another design's bottom color (`lens_fill_bottom_kept` is
  per document now). Ctrl+G, Ctrl+Shift+G, Ctrl+Y and Ctrl+Shift+Z acted on
  the drawing while a field had focus (through `_hotkey_dispatch` now; the
  offscreen platform takes Windows' keys, where a field owns Ctrl+Y, so the
  test fires the shortcut itself). The Line weight box kept the previous
  tab's selection.
- **The canvas.** A file dropped on the drawing was refused: the view took
  the drag and nothing in the scene accepted it (drop-to-open, B29, worked
  only on the toolbar and status bar). Zoomed out, every second click beside
  a selected curve deselected it. A curve on a locked layer drawn later took
  the click from the curve beside it (`_near_pick` prefers a selectable one).
  The origin snap overrode a nearer open end, leaving a gap; it is an
  ordinary point target now. A tool picked by hotkey mid-drag left node dots
  on a deselected curve (`_teardown_tools` ends the drag first).
- **The tools.** A double-click trimmed twice with Trim, and placed an arc's
  center on its chord. Fillet opened a closed polyline and dropped a side
  (open lines only). Rebuild picked in the tool, and Explode, broke a placed
  component's group (refused, as Trim, Split and Fillet are); Mirror Close
  keeps the group. A refused grouped Trim, Split or Fillet still reported
  success (`tools.trim.GROUPED_REFUSAL`, checked by the tools before they
  emit). The Line tool committed zero-length segments, from a typed length
  of 0 and from a re-click snapped onto the last node. Deleting a node of a
  closed triangle left a closed two-node line.
- **The files.** A photo never calibrated took another photo's calibration on
  reopen (the design-wide value now reaches every photo only in a file from
  before 2.0, whose records carry none of their own). Save As took
  stand-in images from the file it overwrote, not from the design's own
  (a same-named photo from another design; a photo the open left in the file
  dropped). An SVG exported from a temple or the component tab opened into
  the Frame Front, and Ctrl+S wrote it back as a front: an exported SVG's
  metadata names its tab (`workspace`, never in a `.gdraw` member), and it
  opens there without a path. Photos and swatches beside a design at a drive
  or share root were never found (`doc_dir + os.sep` doubled the separator).
  Catalog PDFs for a Folder started with *Save the fill into the files*
  ticked. An Inkscape file with a layer named "curves" read as a design and
  failed to open. A batch run with a fractional opacity rewrote every file
  every run. A forming apical radius of 0 (a file with no forming block,
  which GuildModel reads as its own default) was saved as the field's 2.0 on
  the active tab. A UTF-16 SVG declaring entities passed the DOCTYPE guard.
  Upgraders from 1.3 kept Mirror Close's toolbar button hidden, though 1.3.1
  wrote that False as its default (a toolbar without the 2.0 "obverse" key
  is from before 2.0, and shows it once).
- **The window, the rest.** PNG export of a tab holding only a photo said
  "nothing to export" and exported. Ungroup left members on a hidden layer
  grouped. An import onto a hidden layer added unseen curves with no word
  (the paste's note, `_layer_note`, says so now). "&" in a recent file's name
  read as a mnemonic. A rename by case alone was refused on a disk that
  ignores case (macOS; fixed by reading, `samefile`, no test on Linux).
- **The readiness check.** Two false greens with the Ghost off: a rim with no
  lens beside one that has its lens, and two lenses on one eye of a one-piece
  front. GuildModel builds neither as drawn (corrected below). A rim drawn
  open with its ends within 0.1 mm skipped the Ghost check that a closed one
  gets. And the validator asked to bake an opening's twin the canvas never
  showed, when a handle reached past the axis (it uses the scene's own hull
  test now). The Frame Library's 46 designs stay green as saved and with
  the Ghost toggled, but for one design's known sculpt lines.
- **Geometry.** Split at a node left a second node 4e-9 mm from the new end.
  A polyline offset left the corner beside a repeated node where it was, so
  that corner kept no clearance. The boxing measurement sampled polygon
  lenses evenly in t and cut their corners: A and B read up to 0.19 mm short
  and Resize scaled by the wrong factor (`lens_polygon` flattens to 0.01 mm).

**Done after the hunt (2026-10-29).** The maker asked for the items left
over in 2.0.1 rather than a round of their own.
- **The offset that crossed itself at corners.** `geometry._untangle_offset`
  runs after the offset is built (Tiller–Hanson or its refit): it flattens
  the cubics, finds every crossing of two segments that are not neighbors
  (shapely's STRtree), refines it by Newton on the two cubics, and cuts the
  loop out, the two pieces trimmed into one sharp node. Which side of a
  crossing goes: a loop with no other crossing on it that turns against the
  offset side first (corner and bend loops all do; on a closed curve only an
  inward offset can tell them by turn, since an outward offset's main loop
  turns the same way), then the smaller side. An open curve cuts corner and
  bend loops only. A hairpin counts as a crossing: within 0.02 mm (the
  offset's accuracy) and ten times as far round the curve, it is a loop the
  approximation lost (two library outlines at ±1 mm). The offset is left as
  it was when it does not cross, when the source does, or when what is left
  is not one loop turning as the source turns (an inward offset past the
  shape's width). Measured on the Frame Library and the shipped hinges at
  ±0.05, ±0.3, ±1 and −2 mm: every crossing offset is clean, but for shapes
  with nothing left at −2 mm and one REF curve, open with its ends touching,
  whose end pieces cross as an open curve's should. About 10 ms an offset.
  Pinned by a cornered square, the near-collapse square from each start
  node, an L-hexagon with the seam at each node, an open L, a curve that
  crosses itself (left alone), every shipped hinge pocket, a hairpin, and a
  corpus test (every outline at ±1 mm, local only).
- **The offset was slow.** `_offset_matches` compared the refit with the
  Tiller–Hanson result point by point in Python: nine tenths of the time,
  3–8 s for a front outline in the tool's live preview. Vectorized with
  shapely (identical on all 1075 checks the library makes); about ten times
  faster.
- **The offset that froze the window (the maker, 2026-10-29).** −10 mm on
  an open half outline left GuildDraw "Not Responding". Far past its bends an
  offset loops at every one: the loop search weighed each crossing against
  all the others in Python, the square of thousands each pass, for up to 500
  passes, and then handed back the tangled offset anyway; the refit measured
  its fit point by point (`fitting._max_deviation`) and matched it against
  an unprepared line (`_offset_matches`). Now the search counts the other
  crossings on a loop by bisection over their sorted ends, the deviation is
  shapely's and the match uses prepared lines: the same cuts and the same
  curves on all 13 391 offsets of the library (±0.05 to ±5 mm, splines and
  polylines), the corpus and the hinges. And `geometry.OffsetOutOfRange`
  where nothing could come of it, each of which came back crossing itself or
  turned inside out: a closed spline or polyline shrunk past its width
  (shapely's buffer of the drawn shape, before any offset is built), a
  search past its budget (`_LOOP_MAX_WORK`, 400 000 flattened points summed
  over its passes; the library peaks at 145 000 at ±3 mm and 355 000 at
  +5 mm), or out of passes. The Offset tool shows *out of range* in a red
  HUD with the reason in the status bar, and Enter adds nothing; it previews
  after a 150 ms pause in the typing, and Enter adds the offset the preview
  showed (a copy) without working it out again. The worst case measured
  is 2.8 s to a refusal, against 30 s and more. Pinned by a rectangle
  shrunk past its width (spline and polyline), a lens, a zigzag 5 mm off,
  both budgets, a bow left unjudged, and the tool's refusal and its wait.
- **A fill image that did not travel was saved as Color.** The combo still
  shows what the canvas shows; `WorkspaceState.fill_image_unfound` (and the
  inlay's) keeps the Image style for the save (`fill_style_saved`), the batch
  catalog's before/after compare reads it, and the image button and its
  clear stay live with a tooltip to choose the file again or clear it.
- **Reference images changed their stacking after such a save.** Each photo
  keeps its place in the file (`FaceImage.order`, never written; the scene's
  `face_order`), and `app._restack_faces` puts each unshown one back below
  the first shown one that followed it; a photo shown since stays on top.
  Locate… still puts a found photo on top, as before.
- **1:1 Print and PDF with View Obverse (the maker's call: follow the
  view).** `_render_1to1(mirrored=)` turns the drawing about the framed
  view, the ruler unturned, and the status bar names the face as PNG's does
  (`_obverse_note`). Template prints and catalog PDFs keep the drawn face.
- **The macOS case-only rename** has a test, a disk that folds case standing
  in for a Mac; it fails on 2.0.0 with the reported refusal. A run on a Mac
  is still the proof.
- **The empty rim, found running GuildModel's intake.** GuildModel did not
  cut such a rim solid: by which rim was the larger it built a monocle, the
  empty rim a stray, or failed to partition. And the 2.0.1 rule counted
  bodies only, so two rims alike with the lens in the first read green (the
  empty one a stray). Both apps now count any contour as large as half a
  rim with a lens that holds none, body or stray; the message says GuildModel
  builds the front without it, or not at all.
- **GuildModel agrees (hand-off item 4, uncommitted in GuildModel).**
  `regions.half_drawn_front` takes the other lenses, `regions.empty_rims`
  counts as above, and `derive_workspace` sets `one_eye` and `empty_rims`,
  which stop the castle with a log line and a reason; tests in
  `test_bug_hunt_v200.py` and `test_separated_rims.py`, a CHANGELOG entry
  under Unreleased. The Frame Library's 46 fronts trip neither rule in
  either app.

**Still open.** A run on a Mac for the case-only rename. Locate… puts a
found photo on top of the others. An open offset whose far parts cross is
handed back crossing, as the untangle intends; far past the bends (±5 mm
and more on an open outline) a corner loop or a hook can be left too.
Whether such an open offset should read out of range is the maker's call:
the one library REF curve open with its ends touching crosses at +0.3 mm.

**Release.** `framedraft/__init__.py`, the installer's defaults, the user
guide's title and the About test say 2.0.1; `docs/RELEASE-v2.0.1.md` after
1.3.1's pattern; the README's status paragraph and *Fixes in 2.0.1*. Held
uncommitted for the maker's review. 2.0.0 was published on 2026-10-19;
builds from GitHub Actions and the tag come when the maker publishes 2.0.1.

---

# The offset's cousins: an investigation pass (2026-10-29, planning only)

> **Why.** The Offset tool froze the window at −10 mm on an open outline (fixed
> in 2.0.1, above): a computation that grew without bound, run on every
> keystroke, that handed back junk when it finished. The maker asked for a pass
> over the rest of GuildDraw for the same class of fault. Four read-only
> reviews measured the interactive tools and typed fields, the work done after
> every edit, the geometry kernel and fitting, and the files in and out, on a
> scratch copy of the library plus synthetic imports. Most of it then went
> into 2.0.1 the same day, at the maker's ask (*Done in 2.0.1*, below).

**The library is light; imports are not.** The largest front has 24 curves and
261 nodes, at most 64 to a curve. On it every stage stays fast: a document
change 10 ms, a drag tick 7 ms, an undo 19 ms, an open 35 ms. All typed
fields in the panel are range-bounded, and the fills, the validator and the
measurements stay flat as node density grows (adaptive flattening). No loop
anywhere lacks a cap. Every cliff below comes from an uncapped count, a
pairwise product, or a curve re-sampled inside a loop over curves, and each
is reached by one dense curve of the kind a DXF or SVG trace, an Explode, or a
large Rebuild count produces. Times are from this Linux machine; a slower
computer multiplies them.

**Freezes (the offset's pattern).**
0. **The offset itself, on a dense lens: 2.0.1's budget has a hole.** The
   refit (`_reduce_offset_nodes` → `fit_curve`, with the quadratic deviation
   of item 4) runs before the untangle and outside `_LOOP_MAX_WORK`. A
   1000-point lens trace with 0.01 mm of tracer noise takes 3.7 s to refuse
   −0.5 mm (2000 points 15 s, 5000 points 71 s), in the Offset tool's
   preview and in the OMA import's bevel shrink. The noise also makes an
   ordinary shrink refuse: its wiggles fold at any distance over about
   0.06 mm. The OMA import then brings both lenses in at traced size, 2000
   nodes each, after one warning. Direction: the refit under the same
   budget; the indexed deviation; traces fitted with a smoothing tolerance
   tied to the R records' 0.01 mm quantum and a node cap; the bevel shrink
   done as a polygon buffer, then fitted. First in the next round.
1. **The readiness check after an Explode or a large import.** `validate._closed_chains`
   re-walks every open chain from every start, rescanning all ends at each
   step, and runs seven times per check. Explode an outline and delete one
   piece (or import a LINE-entity DXF with a gap), and every later edit,
   undo, Ghost toggle, tab switch and stock-size keystroke reruns it on the
   GUI thread: 0.2 s at 89 pieces, 1 s at 179, 4 s at 269, 297 s at 899;
   12 s per edit on the largest front's outline exploded. `_copy_checks` and
   `_ghost_checks` compare every pair on a layer (1000 SCULPT lines: 1.3 s
   per edit), `_outline_bodies.inside_another` every pair of OUTLINE contours
   (2000 small closed curves imported onto OUTLINE, the front's default
   layer: a 23 s freeze after the import, 22 s on reopen, 22 s for each
   later edit), and the stock width and height boxes run the whole check on
   each keystroke (keyboard tracking on). Direction: join ends by a snapped
   grid or an STRtree and walk each chain once (union-find); work out the
   chains once per check; index the pairs; tracking off on the stock boxes;
   debounce the check, or run it on a worker (it is a pure function of the
   curves).
2. **Trim and Split on a dense curve.** One click intersects the target with
   every other curve, re-sampling the target twice per curve and with no
   bounding-box reject, then projects each crossing by a Python scan: 2.3 s
   in the window for the largest front plus a 2000-node trace, 7.4 s among
   100 curves, 63 s for 8000 nodes among 200. Split pays it on every click.
   Direction: sample the target once, reject by envelope, cache each curve's
   line per revision, project vectorized.
3. **Rebuild's node count.** No cap, a full refit on every digit, and a
   deviation check that grows with the square of the input: one keystroke
   took 27.7 s on a 20 000-vertex polyline, and "1000000" 112 s. A 64-node
   spline "rebuilt" to 17 000 nodes is accepted on Enter, and the count
   differs from the one asked for (the 0.01 mm hairline merge). Direction:
   cap the count against the source, debounce as the Offset tool now does,
   say when the merge changed the count.
4. **`fitting._max_deviation` (2.0.1's shapely version).** GEOS measures a
   point against a line by brute force, so a fit of 16 000 points spends
   16.6 s here and a 16 000-vertex zigzag 48 s. It feeds Rebuild, the DXF
   import's fit and the offset refit. An STRtree of the polyline's segments
   (`query_nearest`) gave bit-identical results 70 to 110 times faster on
   four cases; check it on the library's offsets before it lands.
5. **Undo on a dense design.** Each snapshot is a deep copy of the tab, 100
   to a tab: at 20 times the largest front, +220 MB and full garbage
   collections of 1 s that land on random edits (2.8 s at 50 times). A
   pickled snapshot was 8 times faster to take, one untracked object, and 5
   times smaller.

**Wrong answers accepted without a word.**
6. **Intersections miss a curve that ends on another from outside.** Curves
   are intersected as 16-chords-a-segment polylines, which lie inside the
   curve by their sagitta: a line ending exactly on a circle is seen 36 times
   in 36 from inside and never from outside. Trim then finds no crossing (or
   cuts between the wrong pair), the Intersection snap offers nothing, and
   Split does not snap to the junction. On the library: 74 such junctions
   and 140 slight overshoots unseen, which the Frame Fill (0.1 mm stitch)
   does join. Shallow crossings land the cut off by about sagitta / sin of
   the angle (60 of 1382 library crossings more than 0.1 mm, the worst 2
   mm); overlapping curves give a pseudo-crossing every 1 to 2.5 mm, so Trim
   removes a sliver of a duplicated lens. Direction: adaptive flattening
   well below the closure tolerance, each hit refined on the exact curves,
   an end within a hair of a curve counted as a touch, an overlap reported
   by its two ends. This and item 2 are one change.
7. **Trim's keep test is in t, not millimeters** (`trim.py:228`, `:230`): on
   a dense polyline it deletes a 20 mm head with the clicked piece.
8. **Bookmarks can make a design unopenable.** Each stores the whole design,
   uncapped and indented; a dense front with 20 bookmarks saved a 78.5 MB
   `front.svg` without complaint, and the next open refused it (the 64 MB
   cap) and showed an empty front, as did the autosave's recovery file.
   Direction: check the size at save and say so; compact JSON; bookmarks as
   differences.
9. **A locked lens committed at A or B = 0** (or a partial "5" for "52")
   shrinks the lenses to the 0.5 mm floor while the outline follows the
   unclamped target (164.5 to 40.5 mm wide), and the readiness dot stays
   green. **Fillet with a radius equal to a leg** keeps zero-length lines
   under "Fillet applied". **`boxing.lens_polygon`'s `buffer(0)`** drops a
   lobe of a lens with a loop at one node: A reads 39.57 for 50.00 and
   Resize to 50 makes it 63.18. **The arc-sweep thresholds disagree**
   (1e-9° in geometry, 0.001° on the canvas): a fillet of nearly straight
   legs draws as a full circle. **The 0.5 mm crossing merge and 0.25 mm end
   tolerance are absolute:** with bars 0.4 mm apart Trim deletes 15 mm.
   **Typed magnitudes have no ceiling:** a move of 1e300 is accepted, and Fit
   then silently does nothing.

**Lag at scale.**
10. A selected dense spline makes five scene items a node and updates every
    handle line on each drag tick: at 5000 nodes, a 0.5 s select and 100 ms
    ticks; inserting a node is a 200-points-a-segment scan (0.5 s). The
    Perpendicular snap (on by default) re-samples nearby splines on every
    mouse move while drawing: 50 ms a move at 2000 nodes, 121 ms at 5000.
    The Intersection snap recomputes every nearby pair on the first move
    after any edit (to 0.56 s). The temple endpiece measurement samples the
    whole outline on every drag tick (129 ms at 3000 nodes). Reference photos
    are kept at full resolution (47 MB a 12 MP photo; 20 add 936 MB). The
    Frame Fill's end stitch is quadratic (369 ms at 1800 pieces), and the
    Layers panel re-wraps its tooltips on every change (two thirds of a
    10 ms pass). Rebuild's readout measures the fit on 24 samples a segment
    and can report twice the true deviation.

**Files in and out.** On the library every file operation is fast (open 8
ms, save 2 ms, a batch catalog of all 46 in 0.7 s), and the `.gdraw`, DXF
and SVG round trips are exact over ten cycles. The faults are in foreign
input:
11. **Import selects each new curve one at a time** (`app.py:12337`, `:12389`,
    and the drill holes at `:10005`), each selection change rescanning the
    selection: 2000 DXF lines 1.1 s, 5000 7 s, the 20 000-curve cap 163 s.
    `scene.select_items` already does it in one pass. SVG import has no curve
    cap at all.
12. **DXF fit tolerances are in the file's units, not millimeters**
    (`dxf_import.py:51-54`, `:148`; the scale comes after, `:488`): a lens
    spline drawn in inches imports 0.05 to 0.12 mm off, in meters 0.4 to 0.6
    mm off with 2 nodes, and a near-circle ellipse becomes a circle; the note
    says only "scaled to millimeters". The plausibility window (1 to 2000 mm)
    is too wide and skipped for files stamped mm: a lens drawn in mm but
    stamped inches comes in 1.27 m across.
13. **Block expansion is bounded by curves made, not work:** a 21 KB DXF of
    nested blocks with TEXT leaves runs 9 s, deeper never ends; MINSERT
    arrays are dropped (a 2 × 5 drill grid imports as one hole) without a
    note.
14. **SVG:** fill-rule is ignored, while GuildModel fills ENGRAVING even-odd,
    so overlapping logo shapes lose ink (7.7% of two overlapping discs) with
    no warning; the 0.01 mm hairline rule, applied per segment before the
    import's scale, drops a densely sampled outline whole and blames the file
    ("No supported geometry"); a width/height aspect unlike the viewBox's
    imports at the wrong scale.
15. **OMA:** each round trip with a bevel grows the lens (A +0.12, B +0.13 mm
    over ten cycles at 0.5 mm; the export grows with a round-join buffer, the
    import shrinks with the spline offset); a UTF-16 file and an absurd radius
    give unhelpful messages. The bookmark size cap is item 8 (a 48 000-node
    curve with three bookmarks already passes it).

**Proposed order, as a round of its own.** (0) The offset's refit under the
budget, and traces fitted for noise. (1) The readiness check: the chain
walk, the pairs, the stock keystrokes, a debounce. (2) Trim, Split and the
intersection snap: one sampling, an envelope reject, exact refinement, mm
keep test, overlaps. (3) Rebuild: a cap, a debounce, the indexed deviation.
(4) The bookmark size check, and import selecting in one pass. (5) The junk
guards of item 9 and the DXF units. (6) Undo snapshots pickled; dense
selection drawn lighter; snap samples cached; the rest of 13 to 15. The
rule to keep from the offset: every live preview debounced, every count
capped against its source, every pairwise loop indexed, and *out of range*
said plainly instead of junk returned.

**Done in 2.0.1 (2026-10-29, the maker: "roll up as many fixes as we can
into 2.0.1").** Fixes only, no file-format change. Five agents worked at once
on files no other touched (the validator; Trim, Split and the intersections;
the DXF import; the SVG import; the canvas), each writing its tests first,
seeing them fail, and checking its results against the library; the main
session took the offset, fitting, OMA, Rebuild, Fillet, boxing, typed
lengths and the window. 1305 tests pass.
- *Item 0.* `fitting._max_deviation` asks an STRtree of the polyline's
  segments (bit-identical on the 5780 deviations the library's offsets
  measure). The untangle also counts the segment pairs it weighs
  (`_LOOP_MAX_PAIRS`, 300 000; the library peaks at 245 000), beside the
  confirmed `_LOOP_MAX_WORK`; all 13 956 library offsets match the code
  before the round, but for the same 515 refusals. A noisy 1000-, 2000- and
  5000-point trace now refuses −0.5 mm in 2.3, 4 and 6 s (3.7, 19 and 70).
  An OMA trace noisier than its rounding (third differences: every library
  lens reads 0.0033 mm; the gate is 0.005) is smoothed by a quadratic
  Savitzky–Golay filter and fitted to at most 256 nodes: 32 to 72 nodes, A
  and B within 0.01 mm, the shrink in 0.03 to 0.1 s; each lens shrinks on its
  own, and the status bar names a smoothed trace. The Offset tool suggests
  Rebuild for a curve over 200 nodes. Tried and taken out: cutting every bare
  loop in one pass (the same nodes, within 0.005 mm), because the faster
  search turned refusals of far open offsets into self-crossing results.
- *Item 1* (`validate.py`): chains joined through a grid and walked once,
  bridges found by Tarjan and never walked, chains worked out once a check,
  STRtree prefilters for copies, the Ghost, contours and inlay seats, imports
  at module level. Identical findings on 1640 library calls and 203 stress
  designs; 899 exploded pieces 297 s → 0.017 s, 2000 closed curves on
  OUTLINE 20.8 → 0.15 s. The stock boxes commit on Enter.
- *Items 2, 6, 7* (`geometry.py` intersections, Trim, Split): an adaptive
  0.002 mm flattening, crossings settled by Newton on both curves, a free end
  within 0.1 mm of a curve counted as a meeting (the validator's closure
  tolerance), overlaps reported by their two ends, one flattening per click
  with an envelope reject, the keep test in millimeters, a refusal on an
  exact copy. On the library: 1190 crossings both ways (the 99th percentile
  moved 0.24 mm), 765 found only now (557 T-junctions), 100 only before (86
  overlap pseudo-crossings, 14 where the chords crossed and the curves do
  not). A 2000-node trace among 100 curves: 8.6 s → 13 ms. Left for the
  maker: merging crossings of different curves only within 0.1 mm, which
  fixes bars 0.4 mm apart but changes six targets in one library design.
- *Items 3, 4:* Rebuild's count capped (four times the curve's nodes, at
  least 64, never past its samples), a 150 ms pause, "the most for this
  curve" in the HUD; the indexed deviation.
- *Item 8:* a `.gdraw`'s own tabs open to 256 MB (`gdraw._MAX_TAB_BYTES`; a
  loose SVG keeps 64 MB), and a save that passes it says so. Bookmarks as
  differences would change the format: later.
- *Item 9:* a locked lens refuses A or B outside 10 to 120 mm (B reads to
  120); Fillet drops a consumed leg and refuses legs within 1e-6° of
  straight; `lens_polygon` repairs with `make_valid`, keeping every lobe;
  every arc-sweep test uses geometry's 1e-9°; typed lengths past 10 m are
  refused (`typed._MAX_TYPED_MM`); the merge and end tolerances are capped at
  a quarter of a small curve.
- *Item 10* (the canvas): a drag tick redraws only the lines at the moved
  node; insertion scans only the segments that can be nearest; snap samples
  and intersection pairs cached per curve; the Frame Fill stitch counted;
  the temple endpiece samples only the hinge end. Identical on 981 990 snap
  results.
- *Items 11 to 15:* imports select in one pass; DXF tolerances in
  millimeters whatever the units, the 3 to 300 mm window for every file,
  MINSERT arrays, a 200 000-entity cap; SVG hairlines merged cumulatively
  after the scale, preserveAspectRatio, a 20 000-curve cap, an iterative walk.
- *Left for later:* undo snapshots pickled (item 5); photos kept at full
  resolution and the Layers panel's tooltips (item 10); the SVG fill rule
  against GuildModel's even-odd (a contract question); the OMA round trip's
  growth; a walk that meets an open spur at a fork (still quadratic, 0.6 s at
  2000 pieces); the fitting engine itself, pure Python (a dense noisy curve
  still takes seconds to refuse).
- Tests: `test_v201_investigation.py` (main session),
  `test_v201_validator_scale.py`, `test_v201_intersections.py`,
  `test_v201_dxf_import.py`, `test_v201_svg_import.py`,
  `test_v201_canvas_scale.py`.

**Record.** The four reports, with every number's script, are in
`/home/chad/Documents/Programs/_attic/2026-10-29-guilddraw-investigation/`
(not in the repo; no drawing is copied there).

---

# OMA traces from a practice (2026-10-29)

> **Why.** A friend's practice lent 412 OMA files from its tracer to test
> against. They are private: not in the repo, never named; the probe scripts
> (no data) are in `_attic/2026-10-29-oma-repository/`. The maker's ruling on
> the bevel question: traces come from drill-mount shapes, demo lenses and
> eyewire bevels, and whether to allow for padding is the user's call, by
> origin and application.

**What the files are.** One 3D tracer, ASCII with CRLF, both eyes at 500
points. 381 frame traces (F). 31 pattern traces (P), all FTYP=3 (rimless),
without DBL, FCRV or ZTILT, and L an exact mirror of R. No DRILLE anywhere.
Records: ZFMT, CIRC, FCRV, FTYP (1 to 4), ZTILT, DBL, MPD (DBL plus the mean
HBOX, to 0.01 mm), VBOX, HBOX.

**What held.** All 412 parse and round-trip through `parse_oma` and
`build_oma` byte for byte. Each trace sits on its boxing center (within
0.009 mm), point 0 at 3 o'clock, counterclockwise, for both eyes; HBOX and
VBOX match the radii within 0.014 mm. Tracer noise reads 0.0033 mm on all
824 traces, so the smoothing gate (0.005) never fires. Through the app,
offscreen, import then export, as traced and at 1 mm: DBL exact, HBOX and
VBOX within 0.03 mm, no dialog or error.

**Done (2.0.1, uncommitted).**
- *The import's fit.* `trace_to_curve` fits a trace of more than 32 points
  with `fit_curve`: first at 0.015 mm (`_TRACE_FIT_TOL_MM`; the fitter's own
  measure runs up to 0.008 mm under `_worst_miss`), tightened by 0.7 up to
  three times until no point misses 0.02 mm and the curve traces back. The
  Catmull-Rom decimation is the fallback; a sparser trace keeps each point.
  Nodes a lens: 72 to 256 (median 108) before, 20 to 54 (median 35) after,
  every traced point within 0.02 mm and none refused; the 1 mm shrink, median
  0.14 s (at most 0.37) before, 0.05 s (at most 0.13) after.
- *The fitter.* `_generate_bezier` could return a span that runs backward
  along its chord (handles of 14 mm on a 0.7 mm chord): a fold the
  deviation cannot see, since it measures from the points to the curve
  only. 11 of the 824 fitted traces then failed the export's star-shape
  check. Now, in the tolerance fit only, such a span falls back to chord/3
  handles and splits if it must. The test is exact: the velocity along the
  chord, a quadratic q0, q1, q2 in Bernstein form, dips below zero where
  q1 < -sqrt(q0·q2). Tried first and narrowed: Paper.js's q1 < 0 (handles
  that cross), which changed 248 cases on a scratch copy of the library
  (1163 curves; offsets at ±0.5 and ±1 mm, Rebuild by count and by
  tolerance): 16 offsets came out up to 0.013 mm less parallel, and in
  Rebuild by count, which cannot split a span, all four results within
  0.5 mm came out 0.5 to 1.2 mm worse. Budget mode (`_fit_single_cubic`)
  keeps its crossed handles. With the exact test, 10 offsets change, by
  0.025 mm at most, and no Rebuild; no result gains or loses a crossing.
- *The export's resampling.* `points_to_trace` interpolated the radius
  linearly in angle, which bows a straight segment outward by r·Δθ²/8. The
  2.0.1 `lens_polygon` (flattened to 0.01 mm) leaves chords up to 4 mm long
  on a gentle stretch, so the bevel export stood up to 0.09 mm outside the
  finished outline. Each ray now meets its segment exactly, and the export
  flattens its outline to 0.001 mm (`oma._EXPORT_OUTLINE_TOL_MM`;
  `finished_geometry` takes a tolerance): at 0.01 the chords put it up to
  0.01 mm inside.
- *The import dialog.* No longer says every trace follows a groove; it names
  what the file declares (`oma.trace_origin`: TRCFMT's F, P or D; FTYP 1
  plastic, 2 metal, 3 rimless, any other by number, 0 as not stated) and
  offers **Shrink by the Bevel Depth** or **Import As Traced**. No default
  from FTYP, by the maker's ruling. Only FTYP 3 = rimless and the F/P/D
  meanings were confirmed from a source; 1 and 2 are the usual reading.
- Tests: `test_v201_oma_traces.py` (14), on synthetic shapes only. The three
  that pin the faults fail on the code before.

**Item 15, the round trip's growth, on eleven of the lenses.** Ten export
and import cycles, A / B change in mm (mean):

| Import fit; export | Bevel 0.5 mm | Bevel 1.0 mm |
|---|---|---|
| Catmull-Rom; before (linear in angle, 0.01 mm outline) | +0.03 / +0.12 | +0.05 / +0.09 |
| Catmull-Rom; the new export | +0.02 / 0.00 | +0.04 / −0.01 |
| The fit at 0.010 mm (about 56 nodes); the new export | +0.04 / −0.01 | +0.04 / −0.01 |
| The fit at 0.015 mm (as built); the new export | +0.07 / +0.02 | +0.10 / +0.02 |

B's growth was the export's outward bow; it is gone. The A that remains
scales with the import's tolerance: a fit wanders up to ±0.015 mm, and a
bounding box takes the outermost wander, so each cycle adds a little at the
nasal and temporal extremes (about 0.008 mm a round trip, under the R
records' 0.01 mm step). **Kept at 0.015, by the maker's rule** (2026-10-29):
fewer nodes matter more than tighter tolerance, up to the point of
diminishing returns. 0.010 would halve the drift at about 56 nodes; fitting
at 0.02 first would save about eight nodes more and break the import's
0.02 mm promise, on which the lab re-export rests.

**For the forming work.** The corpus's FCRV, ZTILT and CIRC (CIRC is a 3D
length; "0.00" is not measured; FCRV differs between the eyes) are in
`RESEARCH-forming-preview-and-draft-view.md` §3.6, beside Q10 and Q11.

---

# Road to 2.3 — the forming preview and the tip bend (2026-11-03)

> **The decision.** 2.0.1's hunt and GuildModel's prepared 2.1.0 are not cut
> as releases of their own. Both apps jump to **2.3.0** together, built on
> `RESEARCH-forming-preview-and-draft-view.md` (2026-10-29): GuildDraw shows
> the front head-on as it will look after the press and the temple with its
> tip bend; GuildModel builds the draft view and the dimensioned drawing.
> GuildDraw's side goes first, with a bug hunt and an interface review of
> the whole app, as GuildModel had in its 2.1.0 round.

**The maker's questions, answered here for the build** (research §8; each
is a choice the maker can reverse, and the code says where).

| Q | Choice |
|---|---|
| Q1 | The preview headlines **head-on A**, as asked; the ISO lens-plane A sits beside it, and the OMA export and the drawing take the lens-plane value. |
| Q2 | The coupon is the maker's; until then the length-keeping surface sits at the front face (`neutral_fraction` 0, GuildModel's assumption), a field on the Forming group. |
| Q3 | Forming is **stored in the `.gdraw`**, on the front tab under a new `thermoform` block whose keys are named after GuildModel's `FormingMetadata`; GuildModel reads it as the default for its own forming (its reader is the 2.3 hand-off). |
| Q4c | GuildDraw carries **its own copy of the SBT rows** (`forming.PRESS_ROWS`); it never reads `~/.guildmodel`. |
| Q5 | "Construction (Forming)" is renamed **Nose Fit**; the new group is **Forming**. |
| Q6 | The adjustable length is the **length to bend**; the downward angle and the bend radius are fields beside it; the drop and the overall length are readouts. The datum is the hinge end of the outline (ISO's dowel point is the screw's axis, which the drawing has not got). |
| Q7 | **Every layer** moves with the bend, texts included: the view is what the bench produces. The three values are stored per temple tab (`tip_bend`), so the draft view can read them. |
| Q10 | **Unform** ships: a command on the front's lenses, undoable. |
| Q11 | The OMA export writes FCRV, ZTILT and CIRC, and the radii in the lens plane, when the front has forming. A flat front exports as before. |

## What lands

1. **`framedraft/forming.py`**, Qt-free: GuildModel's `ThermoformMap`
   (`BridgeGeometry`, the die profile, the map) ported verbatim with the
   constant 530 in place of the schema import; `ThermoformParams` (the
   stored block), the press rows, `FrontForming` (the map built from the
   drawn lenses, the cruder bridge estimate: half the gap between the
   lenses), the readouts (`lens_readout`, `front_readout`), `unform_curve`,
   and the temple's `TipBend`. Parity with GuildModel is pinned by a test
   that runs GuildModel's own module in its venv when the tree is on disk.
2. **View Formed** (toolbar, View menu, hotkey): on the front the formed
   outlines head-on over the faded flat drawing, on a temple the bent
   temple; a corner chip says *formed*. A view only: every tool, the file
   and every export but the OMA trace keep the flat drawing.
3. **The Forming group** (Guides tab, front): press row, base curve,
   radius rule, face form (included; per side in the readout), bridge
   projection, sheet thickness, the length-keeping surface. **Formed
   measurements** (Properties tab, front): A in the lens plane and head-on,
   B, DBL, boxed-center distance, overall width, circumference (lens plane
   and 3D), edge sag, per-eye tilt, FCRV, endpiece set, the front's depth;
   the ISO flag and the bridge-band flag.
4. **The Tip Bend group** (Guides tab, temples): length to bend, downward
   angle, bend radius; drop, overall length and reach as readouts; *out of
   range* when the bend does not fit, as the Offset tool says it.
5. **Unform Lenses**: the drawn lenses become the flat shapes that form to
   them in the lens plane.
6. The OMA export's forming records (Q11).
7. The files: `thermoform` on the front, `tip_bend` on the temples, pinned
   in the contract test; absent in every earlier file, so nothing opens
   differently.
8. The bug hunt and the interface review of the whole app, GuildModel's
   2.1.0 pattern.
9. The version 2.3.0, the user guide, the README, the release notes.

**Landed 2026-11-03, uncommitted** (items 1–7 and 9): `framedraft/forming.py`
(the research's worked table reproduced to the hundredth; parity with
GuildModel's module to 1e-6 mm through its venv), `canvas/formed.py`,
`FormedBadge`, the three groups, Unform, the OMA records, the two blocks
pinned in `tests/test_gdraw_contract.py`; tests in `test_forming.py`,
`test_forming_parity.py`, `test_view_formed.py`. The readouts measure the
finished lens at the groove line (`GROOVE_APEX_MM`, GuildModel's 1.5 mm)
with the neutral surface at the front face, so base 4 on a 50 mm lens reads
about 0.8 mm off the flat A and trips the ISO flag: the model's honest
answer until the coupon (Q2) says otherwise. The Formed Measurements group
is a four-column table (head-on, lens plane, 3D, flat) with the single
values under it, since the one-line readouts clipped at the dock's width.
`docs/RELEASE-v2.0.1.md` became `docs/RELEASE-v2.3.0.md` with the 2.0.1
notes under *Fixes since 2.0.0*. GuildModel's side is handed off in
`Programs/HANDOFF-GuildModel-2026-11-03.md`. Item 8, the hunt and the
interface review, follows.

## The hunt and the interface review (2026-11-03)

Five read-only reviews, each confirming its findings offscreen: the new
forming code, the interface of the whole app, the main window, the files and
exports, the canvas and tools. The record is in the scratchpad of the
session; the fixes are pinned in `tests/test_v230_bug_hunt.py` and
`tests/test_view_formed.py`.

**The forming work.** View Formed set a swatch fill's item to 1.0 on the way
out, over its slider (the fade is a factor over each item's own opacity now,
`FrameScene._set_base_opacity`), and faded the selection halo with the curve
(a curve and a text fade their pen instead, `CurveItem.set_faded`); a lens
fill rebuilt under the view came back unfaded. The PNG export is the canvas
as seen, View Formed included, as it is with View Obverse: the content
rectangle takes the overlay in (a bent temple's tail), and the status bar
says *formed*; the tooltip and the user guide say so. `TipBend.out_of_range`
returned None for a straight temple with more length to bend than temple
(the drop read negative). `ThermoformParams.from_dict` admitted values past
the fields' bounds, which the next edit of any field stored clamped; the
bounds are the fields'. The formed table's headers restyle with the theme. A
temple with no outline is not faded under an empty overlay. The OMA export's
FCRV is the radius in use as diopters (530 / 144 is 3.68 D on the SBT base-4
row, not the tag's 4.00), and its DRILLE holes move with the lenses into the
lens plane. The interface review's items: the one-line readouts clipped at
the dock's width (the table); the table hides on a flat front; a
`chrome.warning` token (4.5:1 on the chrome) for the red notes in place of
the canvas's node red; "Length to bend" twice in Tip Bend (the readout is
*Ear point*); the Radius rule row hides, not grays, on a press row; the
special values read Flat, Auto and Straight as GuildModel's do; "Press:",
"Per side: 8.02° (ISO)"; the Forming note clears while the view is on; the
Unform message names OD and OS; tooltips on the Nose Fit fields (keyboard
tracking off there too), the boxing fields, the bevel, the fill color
buttons, the hole diameter, the library's and the bookmarks' buttons; the
icon's baseline darker; W on the Component tab says why nothing happens.

**The rest of the app.** A `.gdraw` whose manifest names a tab the archive
does not hold opened "ok" and kept its path, so the next Save wrote an empty
tab over it: it is an error now, and a file with no manifest opens as it did.
The OMA export wrote in place, the one export not through `_atomic_write`,
and a failed write left a stub over a good trace. `parse_oma` took `1_000`
and non-ASCII digits as radii. A relative command-line path stayed relative.
Group (Ctrl+G) regrouped only the selected curves, so a placed hinge's REF
guide on a hidden layer kept the old id alone (whole groups now, as every
other group operation), and a selection that is already one group pushed an
undo step. Space and Shift+Tab passed the hotkey conflict check (Space beat
the pan). The apical radius typed at the field's minimum over a file's 0.0
read as no change and the 0.0 was saved (stored from the field's handler).
Transform at ±360° pushed an undo step for no turn. Preferences could not
open over a prefs file whose theme mode was not a mapping. A click picked
the topmost curve in the pick box, so beside two close lines the later-drawn
one took every click, and a curve's 2 mm hit stroke let a click 27 px beside
it select it at 30 px/mm: the nearest in screen pixels within 7 px now. A
double-click on the last node popped a node its own press had not added
(refused as a zero-length segment in 2.0.1): a real node gone, or a two-node
curve canceled. The Offset tool took any typed distance (1e11 mm); it goes
through `parse_typed` now. Rebuild of a hairline committed a one-node closed
spline; a fit with fewer nodes than a curve needs is refused.

**Left as found.** A lens straddling the axis reads 0 in the snapped boxing
and a locked resize changes nothing, silently. Single-letter hotkeys fire
while a non-editable combo has focus. A cursor tool left live on a tab is
torn down silently on return. The snap palette's tips and four status
messages over 230 characters keep their wording. Properties ▸ Drawing shows a
disabled Line weight field with nothing selected. The Component tab's Guides
page is one fold.

## The Forming group's cleanup (2026-11-04, the maker's review)

The maker's rules, on trying the group; they replace what *What lands* items 3
and 4 say of it.

- **Tooling index, 1.53 by default, in Preferences only** (General ▸ Forming).
  The historical standard, so the group no longer offers a choice; the *Radius
  rule* combo is gone. The radius is (index − 1) × 1000 / D, free between 1.4
  and 2.0, not two fixed rules; a press row's die still wins. FCRV stays 530 /
  R, as the lab data standard presumes 1.53.
- **Sheet thickness and neutral surface, in Preferences too,** with plainer
  tooltips. The user guide keeps the coupon's reasoning.
- **Face form in low degrees, per side:** each lens plane's angle to the front
  from the center of the bridge, as it is usually stated. The field is 0–15°;
  the *Per side* readout is gone; Formed Measurements reads "8.02° per side ·
  163.97° included". `face_form_wrap_deg` in the file does not change. The field
  rounds to 0.01°, so `_thermoform_from_widgets` keeps the stored angle while
  the field still shows it: an SBT row's 8.015° would read back as 8.02° and
  fall off the row at any other edit.
- **"Press:" is "Preset:".**
- **Show forming preview,** a checkbox at the top of the group: `_act_formed`
  by another name, so the toolbar button lights with it. The note under the
  group is gone.
- **Unform Lenses is Flatten Lens Shape,** behind a box in the maker's words
  (their "previously viewer" read as "viewed"). The box follows the app's
  convention: *Don't ask again*, and Preferences ▸ General ▸ Prompts brings it
  back. It is not asked when the command cannot run. The math keeps the name
  `unform_*`.

**The temple's section, to match.** *Tip Bend* is titled **Forming** too, so the
section reads the same from tab to tab, and its first row is **Show temple tip
bend**, the same switch again. Its fold key stays "Tip Bend", so the two tabs'
folds stay apart. The text under it is gone but for *Out of range*, which shows
only when it applies: such a bend leaves the temple straight, and nothing else
would say why. "Draw the temple's OUTLINE" moved to the status bar, when the
switch goes on, as the front's "the front is flat" does.

**Decided here, the maker can reverse: Preferences win over a file's copy.**
The three values describe the shop's press and sheet, and no design has a field
for them any more; if a design kept its own, a coupon that settled the neutral
surface could never reach the designs saved before it. `FormingSetup` holds
them; `ThermoformParams.with_setup` applies them when a file is read, when a
preference changes and when a design is saved. The keys stay in the `thermoform`
block (the contract test still pins them) as the copy GuildModel reads, as of
the last save. Opening a file with other values does not star it: an open is not
an edit. A preference changed over an open front with forming set does star it,
as the Lens Fill defaults do. A radius stored under the same index stands, so a
read changes nothing else.

**What Flatten keeps.** The formed lens matches the drawn shape in the lens
plane, to 1e-8 mm against a fixed map; head-on it stays narrower by the tilt
(50.00 → 49.50 mm at SBT base 4). The box's "as it was previously viewed" is the
lens plane's. The readouts move a little more, as flattening moves the lenses'
gap and the map is built from it (49.99 flat → 49.95 in the plane, on the finished
lens at the groove).

Tests: `tests/test_view_formed.py` (the group, the switch, the rounding on all
four rows, Preferences, a file's copy, the box), `tests/test_forming.py`
(`FormingSetup`, `with_setup`).

## The sweep before the release (2026-11-05)

**GuildModel's hand-off first** (`HANDOFF-GuildDraw-2026-11-04.md`). The left
temple's tip bent the wrong way: both tabs took "down" as +y, and the left tab
is the right's mirror about the core line (every corpus pair is; Temple Copy
makes it so). `TipBend` carries `down`, −1 on Temple L, as GuildModel's
`temple_axes` reads it; 400 random cases agree with GuildModel's `TipBend` to
0.0. "Let-back" is "splay" in the research document, the only place it stood.

**Four read-only reviews**, each finding confirmed by running it: the forming
math and the file contract with GuildModel 03a68cc (eleven `.gdraw` files read
through its own reader in its venv), the window and the Forming interface, the
files and exports (61 damaged archives, 2.0 ↔ 2.3 both ways, the lab standard's
text), the canvas and the tools (every confirmed finding there is also in
2.0.0). The contract held: every `thermoform` and `tip_bend` value reads back
identical. What was fixed, each pinned in `tests/test_forming.py`,
`test_view_formed.py`, `test_v230_bug_hunt.py`, `test_oma.py`,
`test_frame_corpus.py` or `test_batch_catalog.py`:

*Forming.* **Flatten Lens Shape was wrong between the nodes**: the handles went
through the map as if they lay on the lens (0.03 to 0.26 mm off on the corpus
lenses at SBT base 4, the two-node lens 0.4 mm wide; over a millimeter at base
8), which is the size of the correction it exists to make. `unform_curve` now
unforms each span's samples and fits the handles by least squares at the
samples' own parameters; the drawn nodes stay, a node the drawn curve runs
smoothly through keeps one line for its two handles (left free, the fits met
up to 1.1° off line, a corner to the Offset tool), and a span that misses
`UNFORM_TOL_MM` (0.015, the fitter's own) gets a node at its middle: 4 to 7
nodes on the corpus lenses at SBT base 4, worst miss 0.014 mm. A polygon lens
becomes a spline. The search for the flat shape is checked (`UnformDiverged`:
past base 10 or so its last guess, tens of millimeters off, was taken).
**Straight sides were formed from their ends**: `flatten_for_view` and
`lens_readout` cut chords to `MAX_CHORD_MM` (a temple drawn with the Line tool
showed bent as a skewed quadrilateral, 22 mm off; a polygon lens read a
millimeter narrow at base 6 and its trace was 0.5 mm off). The bridge-band flag
fired on every front with a bevel (the band is measured from the drawn lenses,
the readout from the finished ones): it takes the bevel as an outset and half a
millimeter of reach (`BAND_REACH_TOL_MM`). A third curve on LENS moved the
rims' apex; a stray line on LENS counted as a lens (`is_lens_shape`). The OMA
export divided by a radius of zero when a front had face form and no base
curve. A hand-edited radius with no base curve reads flat, as GuildModel reads
it.

*The window.* **A value typed and not entered was lost**: the number fields
take a value on Enter or on leaving, and Ctrl+S, a click on a workspace tab or
a toolbar button, and closing take no focus. The file was written without the
value and with no star, a tab switch dropped it, closing lost it unasked; 2.0.0
had this on the boxing and line weight fields, and 2.3 had spread it to Nose
Fit, Stock and the Forming fields. `_commit_pending_field` enters the focused
field before a shortcut runs and on a press anywhere outside it (two branches
in the app-wide event filter), before a save and before the unsaved-changes
question. Flatten left the node dots where the nodes had been (the next drag
wrecked the lens), ignored a locked or hidden LENS layer, and left Edit ▸ Undo
gray. A maker who already used W lost both bindings and found Preferences' OK
disabled: a hotkey a version adds stays unassigned beside a key in use
(`prefs._new_hotkeys_yield`). View Formed's overlay went stale after Edit Text,
a text moved alone and a line weight. The *Don't ask again* boxes' checkbox had
no parent (a crash at the next restyle whenever a box outlived its call).

*Files.* **OMA drill holes used the wrong origin, both ways, since 1.x.** DCS
3.14 §5.5.2 places a `DRILLE` hole from the box center of its own lens's trace
and reads `B` as the right lens's hole, mirrored for the left; GuildDraw wrote
and read the midpoint between the lenses, every hole `B`. An edger would have
drilled each lens a lens-width off, and a mount's own file came in with its
holes heaped at the lens centers. The export writes one record a hole, `R` or
`L`, from that lens's box center (of a formed front, from the trace's own box
in the lens plane, which also settles the forming review's hole against HBOX);
`oma.place_drills` places `R`, `L` and `B`, counts edge- and box-referenced
holes and slots instead of misplacing them, and reads a GuildDraw export from
before 2.3 the old way, told apart by a hole that lands a lens-width off its
lens. A file's `DBL=0` (a rimless pattern's "not stated") is the boxing
guide's. The parser takes a byte-order mark, end padding, `TRCFMT=0`, the
standard's four-field record and an absent diameter. `ghost_twins` tried every
twin against every drawn curve (21 s to reopen 20 000 pieces with the Ghost and
the fill on; an index by bounds, 0.25 s). A fill image named in a `.gdraw` and
not found keeps its name. The catalog batch leaves a read-only design alone and
keeps a file's mode. Three absurd preference values no longer stop the start.

*The canvas, all in 2.0.0 too.* A closed polyline's offset chose its side by
which result had the larger area, and past half the shape's size the
inside-out one has; it is the winding's now, and a result that crosses itself
is rebuilt from the shape (`_SPLITS_SHAPE` when it would come apart). A
double-click ending a line folded its last node away within 12 px of the one
before (5 now, a click's own reach). Split took a double-click as a second
press, and snapped to a crossing 1.5 mm away at any zoom (12 px on screen now).
The cursor tools picked a curve up to 60 px beside the click at high zoom
(`curve_item_at`, the nearest within the tolerance on screen). Join folded a V
of two lines into one. A typed length took any Unicode digit.

**Decided here, the maker can reverse.** Temple Copy takes the tip bend with
the temple (two reviews found the pair saved with two bends). Flatten refuses a
hidden LENS layer as it does a locked one. Flatten keeps the drawn nodes and
adds what the tolerance asks, in place of refitting the lens whole. The OMA
export's drill records changed meaning in one release, since the old one was
wrong at the lab; the notes say to export again. A double-click's fold radius
is 5 px.

**Left as found.** GuildModel bends a temple with no hinge pocket from its tip
(handed off, `Programs/HANDOFF-GuildModel-2026-11-05.md`). Rebuild by node
count on a cornered outline can return handles meters long while the readout
says a few millimeters (`fitting._generate_bezier` has no bound; the preview
shows it; tolerance mode is sound). Split and Trim can still leave a duplicate
node at a node (`geometry._seg_local` judges "at the node" in parameter, not
millimeters), and node editing a zero-length segment (an insert past an end
dot, the endpoint magnet onto the curve's own end). Join brings a chain's ends
together across up to 2 mm, so three sides of a narrow slot close as a
triangle. Fillet takes the midpoint of the two picked ends for the corner.
Handles are snap targets on unselected curves, and On-curve snaps to the
nearest of 24 samples a segment. The map's table ends at ±150 mm, and a bend
radius under a temple's half height folds its inner edge (both as in
GuildModel). Edge- and box-referenced drill holes and slots are counted, not
read. A stored photo named like a member prefix is renamed on reopen. The HUD
fonts name Segoe UI, and the font picker may offer macOS's private system
family. One window-teardown crash in ten runs of one probe, not reproduced in
135 further teardowns.

## 2.3.1 — the wheel, and one look on every platform (2026-11-30)

The maker's report, from Windows and Mac users: number fields hidden by their
arrow buttons, in GuildModel and possibly here. Not here: since 2.0 this
stylesheet draws a spin box's arrows itself (`theme.py`), so Qt places them
the same on every desktop; GuildModel left them to the platform style, and
Windows 11 sets them side by side (GuildModel 2.3.2 takes this sheet's arrow
rules and chevrons). One thing found on this side: the `padding-right` on
the spin box (18 px) and the combo box (20 px) was room Qt already takes for
the buttons, so each field carried that much blank beside its arrows. It is
gone, the two sheets' arrow rules are the same, and no surface of the window
or of Preferences moved by a pixel.

**The wheel**, the maker's second request, for both apps: scrolling a panel
must not change a value. The 2.0 guard (`_WheelGuard`, a filter on each field
of the dock and of Preferences) gave the wheel to a field with focus, which
left a value typed and entered open to the next roll of the wheel.
`framedraft/wheel_guard.py` replaces it: one application-wide filter, owned
by the main window, the same module as GuildModel's. The wheel scrolls the
panel; a click on a number field or a slider holds it; a key, a click
elsewhere, the pointer leaving, focus moving, or the wheel turned away lets
go; a drop-down never turns; a field no longer takes focus from the wheel. A
delay can stand between the click and the wheel: the `wheel_delay_s`
preference (*Preferences ▸ General ▸ Mouse Wheel ▸ Field select delay*, 0 to
3 s). The maker tried 0.75 s (laggy on the text fields), then 0.5 with a cue,
then made it a setting and shipped it off (2026-12-01: jarring as a default;
community support can point to it). A held field shows a cue the module
paints itself: an outline round a number field, a line under a slider, and
with a delay a line growing along the field's foot while it runs. Held by `tests/test_wheel_guard.py`, part
of it through Qt's own delivery of a wheel event (`QTest.wheelEvent`), since
an event a program sends does not propagate.

**One look**, the maker's third: the same on Windows and a Mac as on Linux.
An audit on Linux, rendering every surface of the window over another base
style and a garish palette, found what the stylesheet leaves to the platform:
scroll bars, disabled icons, a menu's check marks, the selection in a text
field; and, unseen in a picture, everything a style decides besides (a
field's size, a form's layout, a layout's spacing, which stylesheet code path
Qt takes). `framedraft/look.py`, the same module as GuildModel's, makes
Fusion the base style on every platform and builds the palette from the
theme's tokens (`theme.look_colors`, `theme.apply_look`, which replaces every
bare `setStyleSheet(build_qss())`). After it the audit's pictures are
identical, pixel for pixel, over the hostile platform; `tests/test_look.py`
keeps a small version of it. The largest difference then left was the
typeface: the sheet asked for Inter, Segoe UI, Helvetica Neue, Arial; the
maker's Linux has none of them and draws Noto Sans, Windows drew Segoe UI and
a Mac Helvetica Neue.

**The typeface**, the maker's choice on 2026-12-01 after that paragraph was
written: ship one, tonight, with a switch back. Candidates were measured for
what this interface needs: digits of one width (a value must not shift as the
wheel turns it), the symbols the labels use, width against the layouts as
fitted, hinting for a low-resolution Windows screen. Inter and Atkinson
Hyperlegible have digits of unequal width unless an OpenType feature is
turned on, which a Qt stylesheet cannot do; Inter's variable build is
unhinted and its lines are a seventh shorter, which would tighten every row.
IBM Plex Sans passes and is 3.5 % narrower; DejaVu Sans has every symbol and
is 7 % wider. Noto Sans passes on all counts and is the face the layouts were
fitted to, so the maker's own window does not change. It has none of ▸ ⚠ □ ✓
→ and eight more; on the maker's Linux those are DejaVu Sans's, so both ship
(`framedraft/resources/fonts`, unmodified, with their licenses) and both are
named first in the sheet (`framedraft/ui_font.py`, the same module as
GuildModel's). *Preferences ▸ Appearance ▸ Typeface* (`ui_font`: `bundled`
or `system`) gives the interface back to the computer's own faces. Only the
stylesheet's `font-family` changes: the application font, and with it the
canvas's lettering, the prints and the PDFs, is left as it was.

**A newer version, told without connecting.** The maker wanted users told of
a new release and sent to guild.vision/software, with the least possible
concern to a practice's IT. `docs/IT-NOTES.md` promises no network access of
any kind, and the networking modules are left out of the bundle so the
promise can be checked; a real check would end it. So the program asks no
server (`framedraft/update_notice.py`, the same module as GuildModel's).
*Help ▸ Check for a Newer Version…* hands the fixed address to the operating
system for the user's browser, with `#app=guilddraw&version=2.3.1` after it:
a fragment is not sent to the server, and the page's own script can read it
to say which version is current (the website's part, the maker's to add). A
copy 45 days old shows one line at the foot of the window, *Open
guild.vision/software*, *Later* (30 days), *Don't remind me*
(`prompt_newer_version` in Preferences ▸ General ▸ Prompts). It goes by
`__release_date__` in `framedraft/__init__.py`, **which is set with the
version at every release**; only `main()` starts the reminder, so a window a
test builds never shows it. `tests/test_update_notice.py` also fails if any
module imports something that could connect.

**The Qt the builds take.** GuildModel's first builds of the night stopped at
its test gate on Windows and on Apple Silicon, on the new number-field layout
tests, and the tests were right: the runners had installed PySide6 6.11.3,
this machine has 6.11.1. Qt 6.11.3 rewrote where the stylesheet layer puts a
spin box's text field (`QStyleSheetStyle::subControlRect`, `SC_SpinBoxEditField`):
`cutLeft = 0`, so the border and the padding on the left are dropped, and
`cutRight = upRect.x()`, the buttons' first column. Reproduced here with
6.11.3 installed beside the environment. The build logs give the history:
6.11.2 for every GuildDraw build from August through 2.0.0, 6.11.3 for 2.3.0.
So the report that began this round, number fields crowded by their arrows on
Windows and macOS and not on Linux, was first of all this: the releases had
been built with a newer Qt than the program is written on. `requirements.txt`
pins `PySide6==6.11.2`, the version with months in the field;
`tests/test_spin_arrows.py` holds the field's insets and fails on 6.11.3, so
the pin is raised by choice, after a look. 2.3.1's first build, made with
6.11.3 before this was known, was thrown away. **Bring the working
environment to the pin** (`pip install -r requirements.txt`), so what is seen
here is what ships.

Version 2.3.1, `docs/RELEASE-v2.3.1.md`, the README, the user guide and the
IT notes. **2.3.1 was drafted and never published:** the maker tested it on
Windows, found it good, and asked for the round below before any build went
out. Its notes became `docs/RELEASE-v2.3.2.md`, which covers both rounds.

## 2.3.2 — the catalog, a page that is not bare lines, the temples' link (2026-12-04)

Three asks from the maker, after the Windows test of 2.3.1. GuildModel stays
at 2.3.2 and is rebuilt beside this; GuildDraw skips 2.3.1 to match it.

**The temples' blank link.** "Link the temple guides (by default) so that if
we change the stock size in one, it will change in the other", done as
GuildModel's temples link is, "very cleanly and simply in the GuildDraw
sidebar". One chain switch in the Stock Blank section, on the temple tabs
only, in a row of its own (*Both temples: Linked* / *Unlinked*): the A/B chain
in the Boxing section spans its two fields, and a chain spanning Width and
Height here would have read as an aspect lock. `MainWindow.
_temple_blanks_linked`; the two size handlers call `_follow_temple_blank`,
which sizes the other temple's guide and its swatch scale. Linking again
gives the other temple this tab's size and says so in the status bar; nothing
is asked (GuildModel asks, because its link copies a whole tab of settings;
here it is two numbers, shown in the message). The link is the design's: the
`.gdraw` manifest carries `temple_blanks_linked`, and a reader that finds no
word decides by whether the blanks match (GuildModel's rule for
`temples_linked`). `_resolve_temple_blank_link` runs at New and at every
open: linked when the two blanks are the same size unless the file says they
were set apart, and never linked while they differ, so opening a file
changes nothing in it. Preferences ▸ Temple blank still sets both temples,
linked or not. Guide sizes are not on any undo stack, so there was nothing
to add there. GuildModel's reader ignores the new manifest key.
`tests/test_temple_blank_link.py`.

**The catalog.** "Some form of a catalog management system": a folder of PDFs
the maker points to, a `cover.pdf` and a `back.pdf` left there or generated,
and the export of "a current catalog" with the cover first and the back last.

- `export/catalog_book.py`, without Qt: `scan` (the folder's PDFs in natural
  order; the covers matched without regard to case and never pages; an
  exported catalog recognized by `/GuildCatalog` in its document information
  and skipped, so a catalog saved into its folder does not nest), `arrange`
  (the remembered order; while it is still the natural one a new file slots
  in by name, and once dragged new files join at the end) and `combine`
  (the cover, the pages, the back; a page of another size fitted onto the
  catalog's paper, centered and whole, the page's own `/Rotate` drawn into
  the placement; a file that cannot be read named and left out; written
  beside its place and moved there whole).
- **pypdf** does the combining (`pypdf>=7,<8`): pure Python, BSD 3-Clause, no
  dependencies of its own. Qt cannot merge PDFs, QtPdf is excluded from the
  bundle and would only rasterize, and a hand-written merger would have to
  read every PDF dialect a maker's cover might be saved in. Nothing in pypdf
  imports a module that connects; `tests/test_catalog_book.py` scans its
  source and its import for that, the way `test_update_notice.py` scans
  ours. **It can start a process, in one place:** a JBIG2-compressed stream
  goes to a `jbig2dec` program when the computer has one (`pypdf/filters.py`).
  The IT notes promise that GuildDraw starts none, so every use of pypdf
  runs inside `catalog_book._pdf_library`, which sets
  `jbig2dec_binary=None` for the call; such a stream is then an error and its
  file is reported and left out. The tests hold that nothing is started even
  with the program configured, and that `filters.py` stays the only module of
  pypdf that could start one. A file that fails partway is built in a writer
  of its own first, so none of its pages reach the catalog. Its license text
  ships in `resources/licenses/`. `build_common.py` names its submodules (it
  is imported inside functions).
- `export/catalog_cover.py`: the cover (the seal, a title, a short rule, a
  subtitle, as one centered block; the seal alone and larger without a
  title) and the back (the seal small, one line), with a fine frame rule,
  on the catalog page's paper. Colors: the dark scheme's gray
  (`chrome.panel`, `#2a2a2a`) and the light scheme's yellow (`chrome.bg`,
  `#ffd580`), one way round or the other, at their shipped values. The
  lettering is the shipped Noto Sans, sized in device pixels.
- **The seal is painted from its own paths, not by `QSvgRenderer`.** Found by
  rasterizing the first cover PDF: the lettering was bold and the ruler had
  lost its graduations, though a preview image was right. In the page's
  content stream each of the seal's twenty filled shapes was followed by its
  own outline, stroked one unit wide and written as a fill in the same
  color, although the artwork says `stroke:none` (and the same with that
  property removed). The likely cause, not traced into Qt's source: QtSvg
  gives a shape with no stroke a pen whose brush is empty rather than no
  pen, and the PDF engine strokes it all the same. An image is not affected,
  which is why the splash screen never showed it.
  `catalog_cover.seal_shapes` reads the SVG's 183 paths (move,
  line, horizontal, vertical, cubic, close; translate and matrix) and
  `draw_seal` fills and strokes them directly. The cover went from 205 KB to
  63 KB. **Anything else that paints an SVG into a PDF through
  `QSvgRenderer` has the same fault** (GuildBook's invoice seal, if it is
  drawn that way; not checked here).
- `catalog_ui.py`, *File ▸ Catalog…*: the folder (*Choose…*, *Open Folder*),
  the pages (a tick to keep one in, a drag to move one; the move is done by
  hand in `dropEvent`, since a row Qt moves comes back as a new item that
  takes drops), *Add Current Design*, *Sort by Name*, *Refresh*, the cover
  and back with their wording and colors and *Generate*, the fit option and
  *Export Catalog…*. Nothing is kept in the maker's folder but PDFs: the
  order, the pages left out and the wording are `prefs["catalog"]`. No
  thumbnails: QtPdf stays out of the bundle. *File ▸ Add This Design to the
  Catalog* is the one-step form; *PDF for Catalog…* starts in the folder;
  *Catalog PDFs for a Folder* writes there.

**The catalog page.** "We do not want a default of just a line; users may be
turned off": `catalog_pdf.frame_style`, *Filled* (the default), *Hatched* or
*Line only*, in place of `include_fill` (off by default).

- *Filled* prints each workspace's own Frame Fill where it shows and
  `catalog_pdf.fill_color` (`#1a1a1a`, the page's ink) where it does not, so
  every page is filled. It is the default because it respects what the
  design shows on the canvas (a maker who gave a design an acetate swatch
  sees it) and because it is what the maker's own catalog already is.
  *Hatched*: lines rising to the right at 45°, 0.9 mm apart and 0.16 mm
  heavy on paper whatever the page's scale, on one lattice for the front and
  the temples, clipped to the frame's shape. The shape is the scene's fill
  path whether or not the Frame Fill is shown (`FrameScene.
  frame_shape_path`). The Inlay and Lens Fills print as the canvas shows
  them, except under *Line only*.
- **A preferences file from before** carries `include_fill` and no style. Off
  was the shipped value and is written into every file at the first OK, so
  it cannot be read as a wish for bare lines: either way the style is the
  default, and the old key is dropped (`prefs._retire_include_fill`).
- The caption's default face is **Noto Sans** (it was Courier New, which a
  Linux computer lacks, so the page differed by platform). The families
  named are the face on show and then the two shipped ones, so a glyph the
  face lacks (the boxing square) comes from a face that is there. A chosen
  face this computer lacks is stood in for by a typewriter face, as it
  always was: the maker's own stored Courier New has printed in a monospace
  on Linux all along, and still does. The caption is
  sized in device pixels: a point size goes by the device's stated
  resolution, and on a preview image the caption was half its printed size.
  12 pt, from 11. The line weight (0.6 mm, shared with the 1:1 PDF and
  print), the margins and the gaps were looked at on the corpus's pages and
  left.
- *Catalog PDFs for a Folder* forced `include_fill` on and set a Frame Fill
  in every design. It now draws in the saved style (the window says which)
  and sets a fill only when asked: `BatchCatalogOptions.color` may be None,
  `frame_style` names a run's own style, and the dialog has a *Set* box for
  the Frame Fill, off by default. `scripts/batch_catalog.py` keeps its
  behavior (it sets the fill and draws *Filled*; `--style` names another).

Tests: `test_temple_blank_link.py`, `test_catalog_book.py`,
`test_catalog_cover.py`, `test_catalog_ui.py`, and the frame-style, hatch,
caption and migration tests in `test_catalog_pdf.py` and
`test_batch_catalog.py`. Version 2.3.2, `__release_date__` 2026-12-04,
`docs/RELEASE-v2.3.2.md`, the README, the user guide and the IT notes.

**Open.** No thumbnails or preview of a page in the Catalog window. The
catalog's order is one list for one folder: a second folder starts by name.
The cover has one layout. Whether *Hatched* should be the default is the
maker's eye to settle; it is one line in `prefs.DEFAULTS`.

## 2.3.2 — the sweep's catalog findings, and four cheap ones (2026-12-05)

From `Programs/HANDOFF-efficiency-and-open-findings-2026-12-05.md`: the
sweep's Catalog 1 to 4 and Styles 1, which were to hold the release, and the
report's D1, D3, D4 and D10. Each was written as a failing test first. The
times are from the Linux machine, each pair run back to back with another
job running beside it (the report's own figures were taken on AC power with
the machine idle, and are lower all round); the scripts are the attic's
`gd-perf/`, with `m_fit.py` and `m_batch.py` added for the two that had none.

**Catalog 1: a fitted page is placed as a form.** `catalog_book._fit_onto`
merged the page into the sheet's own drawing (`merge_transformed_page`). A
PDF pattern is anchored to the page or the form that owns it, not to the
scale in force where it is used, so a Lens Fill gradient shifted or went
flat and a swatch's tiles kept their old size. The page is now a Form
XObject (its drawing whole, its resources cloned, `/BBox` its crop box, its
`/Group` carried) drawn once by the sheet: `q a b c d e f cm /Fit0 Do Q`.
The placement matrix is the one it was. The drawing is copied, not parsed,
which is the report's D7 as well:

| 48 corpus pages onto letter | Before | After |
|---|---|---|
| Fitted | 1.38 to 1.53 s (29 to 32 ms a page) | 0.12 to 0.14 s (2.5 to 2.8 ms a page) |
| The file | 2013 KB | 921 KB |
| Unfitted, for scale | 0.07 s (1.6 ms a page) | the same |

Annotations, decided: pypdf's merge carried every annotation, moved. By
hand, a fitted page keeps its **web links** (a link whose action is an
address), moved and scaled with it, so the address on a cover made elsewhere
still answers a click. Comments, form fields and links into the page's own
file are left behind on a fitted page: they are not part of a printed sheet,
a jump would point at a page of another file, and moving an appearance
stream needs pypdf's private code. An unfitted page keeps everything.
Tests: the form's structure; a page drawn by Qt with a gradient and a tiled
texture, fitted and read back as a picture through QtPdf (skipped where
QtPdf is absent); the link's rectangle, for a link that is an object of its
own and for one written in line in the page's list (pypdf gives a copy of
the second no reference at all, and so with resources written in line: the
whole suite caught that, `_copied_into`). Checked by hand the same way for
the four turns with and without an inset crop box.

**Catalog 2: the export cannot replace what it is made of.** The guard
compared path strings against the ticked pages. `CatalogDialog._clash`
refuses a name that is the same file (`catalog_book.same_file`:
`os.path.samefile`, so a link, another case or another Unicode form is the
same file) as any page, ticked or not, or a cover; in the catalog folder it
refuses the names `cover.pdf` and `back.pdf` in any case, and a PDF there
that is not an exported catalog (a page that arrived since the last read).
`combine` itself raises `ValueError` when its output is one of its inputs.

**Catalog 3: Generate asks about a cover that has just arrived.** `_generate`
reads the folder again before it looks for a cover. The window also reads it
again when it comes back to the front (`QEvent.WindowActivate`), but only
when `catalog_book.folder_stamp` (each PDF's name, size and time; no PDF is
opened) differs from the last read, so coming back from a message box costs
nothing; the selection and the status line are kept. The cover, the back and
a design's page (*Add Current Design*, *Add This Design to the Catalog*,
*PDF for Catalog…*) are written through `_atomic_write`: beside their place,
then one `os.replace`.

**Catalog 4.** `test_open_folder_asks_the_system_for_the_folder` compares
`Path` objects (Qt spells a Windows folder with forward slashes). Read, not
run on Windows.

**Styles 1: *Print the scale* prints.** The note's box was 20 device pixels
high: 3.4 mm on a 150 dpi preview, 0.42 mm at a PDF's 1200 dpi, where the
lettering was clipped away (at HEAD too). `_SCALE_NOTE_MM = 4.0`. Tests: the
paint at 150 and 1200 dpi, and a real PDF read back as a picture.

**D1: Preferences ▸ OK.** `look.apply` set the palette and the stylesheet at
every OK, and Qt polished about 590 widgets again. Each is now set only when
it differs from the application's own (the sheet names only shipped files,
so the same text is the same look). Preferences opened and accepted with
nothing changed: 993 to 1013 ms before, 191 to 251 ms after, of which the
dialog's own construction is about 90 ms and the OK about 107 ms. A real
change of mode is as it was (about half a second). `tests/test_look.py`: the
same look applied again sends no style or palette event and leaves the same
picture; another mode is still applied; a platform palette put back under
the same sheet is replaced. **`look.py` is the module GuildModel carries
too; its copy needs the same four lines to stay in step** (GuildModel
already restyles only on a change, at the call).

**D3: the Layers panel's tips.** `tooltips.WrappedTips` remembers a wrapped
tip by its text, the line length and the font (the metrics' own equality:
the same font and no other, so what comes back is what `format_tooltip`
gives). The window keeps one for the panel. Rebuild 12.9 → 2.3 ms; a tab
switch 29.9 → 19.9 ms; undo or redo 27.3 → 16.6 ms. `format_tooltip` is
unchanged; `WrappedTips` is an addition GuildModel's copy of the module does
not have yet.

**D4: the fills held during a load.** `FrameScene.fills_held()`; inside it a
rebuild asked of a fill is noted, and each fill noted is rebuilt once when
the hold ends. `_load_ws_data` runs its steps (`_load_ws_data_steps`) inside
one. A fill switched on during the hold is still resolved on the spot, since
the loader needs the answer, and then owes nothing. One open of the heaviest
corpus design over itself: the Frame Fill computed 25 times (9.9 ms) before,
3 times (7.1 ms, once a tab) after; the open 50 → 41 ms, and 52 → 37 ms with
D3. *Catalog PDFs for a Folder* over 48 corpus designs: 1344 computations
and 1.57 s before, 432 and 1.34 s after, the pages' drawing identical byte
for byte (a digest of every content stream). That is 15 %, not the 45 % the
report expected: the 19 computations saved a tab were of an empty scene and
cheap, and the 6 a design that remain are the batch's own (`frame_shape_path`
to ask whether the frame closes, `fill_paint_spec` to paint it), which a hold
on the load does not reach.

`tests/test_fill_hold.py` opens each of eight kinds of design over each of
three, held and step by step, and compares what is on, shown and painted:
identical. Two things differ, both knowingly. (1) Step by step, a fill left
on by the design before was paused as "no OUTLINE to fill" while the scene
was empty, and the status bar said so for a moment at every open; held, it
is paused only if the design as loaded does not close, and the reason given
is the true one. (2) The scene's note of which fills are paused (read by
nothing but the rule that the maker is told once) could keep the lens fill
from that empty moment when the file then hid the LENS layer; held, it does
not.

**D10: a wait cursor.** `framedraft/busy.py`, `busy_cursor(when=True)`: the
wait cursor for a block, put back by a `finally`; never around a question.
Used where a real change of look is applied at Preferences ▸ OK (not while
"Apply to the Open Design?" is asked), round `combine` in Export Catalog,
and round the Offset's fit when the curve has more than 100 nodes (about
1.2 ms a node). Tests hold the cursor up during each and down after, a
failure included. **Not seen on a screen:** the suite runs off screen, where
a cursor has no picture. `setOverrideCursor` takes effect at once on
Windows, macOS and X11; on Wayland the request may wait for the event loop,
in which case the cursor would change late or not at all for a short block.
Worth one look by the maker.

The whole suite, off screen on Linux: 1660 passed, none skipped.

**Left.** Catalog 5 to 14 and Styles 2 to 9 of the sweep. Of those,
Catalog 12 (a refresh reads every PDF whole) matters a little more now that
the window can read the folder again on its own, which is why it does so
only when the folder's stamp has changed. All taken up in the next round.

## 2.3.2 — the rest of the sweep, and the report's speed items (2026-12-06)

From `Programs/HANDOFF-2.3.2-sweep-2026-12-04.md` (Catalog 5 to 14 and its
minor bullet; Styles 2 to 8) and `Programs/REPORT-open-findings-and-efficiency-2026-12-05.md`
(D2, D5, D6, D8, D9; A3). Each was written as a failing test first, except
where a test held behavior already right, as said. Times are from the Linux
machine with other jobs beside it; each before-and-after pair was run back
to back in one process (the old code copied into the script and swapped in),
from scratch copies of the attic's `gd-perf/` scripts.

**Catalog 5: the window fits 1366 × 768.** The body is a `QScrollArea`
(minimum 260 px, no frame), the buttons outside it; the window opens at the
content's height up to 760 px; the list's minimum is 160 px.
`test_the_window_fits_a_small_screen`.

**Catalog 6: a long report.** `CombineReport.summary(limit)` names five files
of each kind (`_REPORT_NAMES`) and "and N more"; `_warn_report` puts the
whole list in `setDetailedText`. A folder gone at export is said once, the
window reads the folder again, and nothing is combined.
`test_a_long_report_does_not_grow_the_window`,
`test_an_export_from_a_folder_that_is_gone_says_so_once`.

**Catalog 7: each folder its own.** The maker's decision: the order, the
pages left out and the export path are kept per folder, in
`prefs["catalog"]["folders"]`, keyed by `catalog_book.folder_key`
(absolute, normalized, case-folded where the system folds case).
`prefs._catalog_by_folder` moves the single set kept before to its folder;
`catalog_ui.folder_state` reads one. Five assertions of `test_catalog_ui.py`
that read `prefs["catalog"]["order"]` and the like now read
`folder_state(...)`: the same values, kept elsewhere.
`test_each_folder_keeps_its_own_order_pages_left_out_and_export_path`,
`test_the_one_order_kept_before_goes_to_its_folder`. The whole suite found
`catalog_prefs` merging shallowly: preferences without the table, or sharing
the defaults' own, gave the window the shipped table itself, and one folder's
order went into every later window's defaults. It hands out a deep copy;
`test_the_window_never_writes_into_the_shipped_defaults`.

**Catalog 8: a page left out stays out.** `_left_out_kept` keeps a
remembered name while its file is absent or unreadable; `_order_kept` puts
an absent name back after the name it followed.
`test_a_page_left_out_stays_out_while_it_is_unreadable_or_away`.

**Catalog 9: a damaged `/Info`.** The catalog mark is read in its own `try`
(`_marked`), so a PDF whose document information is not a dictionary is a
page, not a page that "cannot be read" and is bound anyway.
`test_a_page_whose_document_information_is_damaged_is_a_page`.

**Catalog 10: protected PDFs.** `_unlock` decrypts with the empty password,
says "it is locked with a password" when that fails, and reads the first
page's drawing to find out whether pypdf can decrypt it at all; a
`DependencyError` (AES without the `cryptography` package, which is not
shipped) becomes "it is protected by encryption that GuildDraw cannot open;
save a copy without protection". `_reason` passes a reason that begins "it "
through as it is.
`test_a_protected_pdf_is_named_as_protected_not_with_a_developers_message`.

**Catalog 11 and Styles 5/6: Catalog PDFs for a Folder.** A design named
`cover` or `back` (any case) raises in `run_batch_catalog` and is reported:
its PDF would be taken for a catalog's cover or back. My decision: refused
in any output folder, since any folder can become a catalog. `batch_catalog_ui`
forgets a remembered output folder that was the catalog folder
(`_out_remembered`, by `folder_key`), so it follows a new catalog folder; a
folder picked by hand stays. The summary says "for its page only; not
saved" when Save is off (`BatchCatalogReport.saved`).
`test_a_design_named_cover_or_back_never_replaces_the_catalogs_covers`,
`test_the_pdf_folder_follows_the_catalog_folder_unless_another_was_named`,
`test_a_run_that_saves_nothing_does_not_say_it_updated_a_design`.

**Catalog 12 = D8: reading the folder.** `PdfReader(path)` reads the whole
file into memory; `_reading` opens a file handle instead, and raises pypdf's
`maximum_declared_stream_length` (75 MB) to the file's size for that file,
so a page the folder lists as fine is bound (a 150 MB image was listed, then
refused). My decision: the limit is the file's size, since no stream can
declare more than its file holds honestly. Ten 26 MB PDFs, back to back:

| | Before | After |
|---|---|---|
| Scan (list the folder) | 45 ms; the program 53 → 567 MB | 6 ms; 53 → 77 MB |
| Combine the ten | 151 to 156 ms, peak 618 MB | 130 to 133 ms, peak 333 MB |

`test_reading_the_folder_does_not_read_each_pdf_whole` (tracemalloc peak
under 2 MB for an 8 MB file), `test_a_file_the_folder_lists_as_fine_is_bound`.

**Catalog 13.** `natural_key` takes `isdecimal`, not `isdigit` ("²" and "①"
are digits to `isdigit` and not to `int`).
`test_a_name_with_a_superscript_or_a_circled_digit_sorts`.

**Catalog 14.** `catalog_ui.file_name_from(title)`: `\ / : * ? " < > |` and
control characters become a space, runs of space close up, ends lose spaces
and dots. `test_the_suggested_name_is_a_file_name_whatever_the_title`.

**The minor bullet.** (a) `cover.pdf` beside `Cover.PDF`: `scan` sorts the
candidates (natural key, then the lower-case name first), so `cover.pdf` is
bound on every system, and the other is in `CatalogFolder.unused`, named
under the list. `test_a_second_cover_under_another_case_is_named_not_silently_unused`,
`test_a_second_cover_is_named_in_the_window`. (b) IT-NOTES on temporary
files: already right since the D-round's wording (`.tmp` beside the file);
unchanged. (c) IT-NOTES on JBIG2 was broader than the behavior: image data
is copied, never decoded, so a JBIG2 scan is bound as it is, fitted or not;
only a page's drawing is decoded, which JBIG2 never compresses. The notes
and `catalog_book`'s docstring say that now;
`test_a_jbig2_image_is_bound_untouched_and_nothing_is_started`. (d) A
catalog re-saved by another program loses its mark: not fixable reliably
(the mark is ours, and another program may drop it). A known issue.

**Styles 2: the caption face.** The maker's decision: a preferences file
whose caption font is Courier New takes Noto Sans, in the migration that
retired `include_fill` (`_retire_include_fill(prefs, raw)`: only when the
file has no `frame_style`, that is, from before 2.3.2). The assertion in
`test_a_preferences_file_from_before_takes_the_filled_style` changed from
"Courier New" to "Noto Sans" by that decision.
`test_the_old_caption_face_is_the_old_default` (four cases). The notes say a
caption font of Courier New is taken as the old default.

**Styles 3: the page's own layers.** `_gather_catalog_fills` gives a
component a frame shape only when OUTLINE is among that component's page
layers; `FrameScene.frame_shape_path` includes an OUTLINE hidden on the
canvas (`_compute_fill(outline_hidden_too=True)`), and `fill_paint_spec(path)`
paints a given shape in the design's own fill. My decision: only the frame
follows the page layers; the inlay and lens tints print as before, so a
temple's inlays do not vanish from a page that prints no LENS.
`test_filled_and_hatched_follow_the_pages_own_layers`,
`test_an_outline_hidden_on_the_canvas_is_filled_as_it_is_printed`.

**Styles 4: line work in a filled frame.** The maker's decision: under
Filled, every curve is drawn in ink, then the curves inside the frame other
than OUTLINE and LENS are drawn again, clipped to each fill region (the
frame less its inlays, each inlay), in `contrast_stroke(fill_tone(...))`:
paper or ink, whichever has the larger WCAG contrast ratio with the fill's
tone (a swatch by its mean, a gradient by its stops' mean, the color with
its opacity over the paper or the frame under it). Hatched and Line only
are unchanged. `test_line_work_inside_a_dark_fill_is_drawn_in_the_paper_color`,
`test_line_work_inside_a_light_fill_stays_ink`,
`test_hatched_and_line_only_keep_their_ink`,
`test_the_stroke_is_the_one_that_reads_on_the_fill`. The eight corpus
fronts rendered as a black frame: the line work reads white.

**Styles 7: the link and an empty temple.** A temple opened from an SVG
beside an empty one starts Linked only if the two blanks agree:
`_resolve_temple_blank_link` already did so; held by
`test_a_temple_opened_from_an_svg_is_linked_only_if_the_blanks_agree`.
Linking from the empty temple's tab (no curves; my reading of "empty") now
gives the empty one the drawn one's size, and the tab's fields show it.
`test_linking_from_the_empty_temple_gives_it_the_drawn_ones_size`.

**Styles 8.** IT-NOTES says "Since 2.3.2".

**D2: View Formed bends only what moved.** `_formed_entries` keeps, in
`ws.formed_cache`, the map (rebuilt when its key changes: the front's
`ThermoformParams` and its lenses' geometry keys, or the temple's resolved
`TipBend`) and each curve's bent polyline under its `_geometry_key`; a Ghost
twin by its geometry, a text by its fields. `FormedOverlay.set_entries`
keeps an item whose polyline list is the very one it was made from, in the
same pen, makes the rest and stacks each new one under the items after it
(`stackBefore`), so the paint order is the drawing's; a change in the order
of the kept ones makes all anew. `FrameScene._fade_item` read `FLAT_FADE`
through a local import, 380 times a refresh. Drag of a node of an engraved
temple (383 curves, 8058 nodes), back to back over two rounds:

| | Before | After | Ratio |
|---|---|---|---|
| A middle node (the bend unchanged) | 65.6 ms a step | 21.8 ms | 3.0 |
| The tip node (the bend changes) | 66.2 ms | 67.9 ms | 0.97 |

The prototype reached 18 ms by marking curves dirty from `refresh_curve`;
comparing geometry keys costs about 3 ms more at 8000 nodes and does not
depend on every edit passing through one call. A drag that moves the bend
bends every curve, as it must. `test_view_formed.py`: five tests (a moved
curve alone is flattened, the others' items kept and the new one stacked in
place; a changed bend bends all; a new pen or a removed curve; a text
outlined again only when it changes; the front's lenses kept while another
curve moves, all formed again when a lens moves). Note: `scene.items(order)`
in a scene with no index lists items in no order; the test asks by area.

**D5 and D6** (a fork's work, reviewed). D6: `fitting.py`'s inner loops
(`_chord_param`, the least-squares sums, `_reparameterize`, `_max_error`)
work on an (n,2) array, and `_fit_span` hands each half of a split on as a
view; the corner search, the budget's measure and `_prep`'s duplicate check
are vectorized too. Each sample is worked with the same operations in the
same order as the loops, and every sum is added in order (`np.cumsum`); only
`np.hypot` and `np.arctan2` may differ from `math`'s in the last bit. A span
under `_ARRAY_MIN_POINTS = 24` samples stays a list (numpy's cost a call made
a cornered outline's Rebuild three times slower). Against the old engine on
1,466 real fits (the corpus's offsets at ±0.5, ±1 and ±2 mm, Rebuild by
tolerance and by count, 138 OMA traces): 1,196 bit-identical, none with
another node count, the worst control point 6e-14 mm away; on 208 synthetic
fits one 60-sided polygon put a split one sample over, where two samples
tied for the worst to the last bit: the same count and deviation. No fit
test was loosened. Back to back (old/new): a fit of 2,000 points 159/36 ms,
8,000 points 619/57 ms; an offset of a 400-node trace 758/123 ms (6.2),
1,600 nodes 3,088/448 ms (6.9); 250 points and the budget mode on short
spans unchanged. `tests/test_fit_numpy.py`. D5: `dxf_import.dense_polylines`
picks a straight polyline of `DENSE_VERTICES = 200` vertices or more;
`fit_dense_polyline` fits it with the fewest nodes that keep
`POLYLINE_FIT_MM = 0.01` both ways (every vertex from the curve, every point
of the curve, 64 to a segment, from the polyline), tried at the guarantee
first and tightened by 0.7 at most twice; a run over 0.5 mm is sampled along
its length so a straight side cannot bow unseen; a polyline no try improves
is kept as drawn. `import_dxf` is unchanged; the window asks once a file
(`_ask_dxf_fit`) and fits under the wait cursor. The 2,000- and 8,000-vertex
lens and outline come in at 66 and 90 nodes: a node drag 27.1 → 5.6 ms and
90.2 → 5.8 ms; with fills and View Formed 86.6 → 18.4 ms and 402 → 17.6 ms;
the import 0.16 to 0.21 s longer for the fit; save 115 → 18 KB and
425 → 18 KB. `tests/test_dxf_fit_offer.py`.

**The Offset's wait cursor follows D6.** `_BUSY_NODES` 100 → 300: an offset
now costs about 0.3 ms a node (39 ms at 100 nodes, 76 at 240, 117 at 400),
so the cursor flickered at every keystroke below 300.
`test_the_offset_of_a_dense_curve_waits_and_a_plain_one_does_not` now
offsets a 320-node curve for the wait and adds a 240-node one that does not
wait: its inputs changed, not what it asserts.

**D9: the history is pickled.** A step was `copy.deepcopy` of the tab's
curves, dims and texts. `WorkspaceState._packed` pickles them (or the live
lists, with no copy first) under `"packed"`, beside the snapshot's other
keys (the Ghost's `"mirror"`, which callers still set on the top step);
`_unpacked` gives new objects back for `restore_snapshot`. `take_snapshot`
(bookmarks, take-then-push) is a pickle round trip, still a deep copy.
Nothing pickled leaves memory; IT-NOTES says so beside "no pickle of user
files". The engraved temple, back to back over three rounds:

| | Before | After | Ratio |
|---|---|---|---|
| A step | 41.6 ms | 5.1 ms | 8.2 |
| Held a step | 1.57 MB (157 MB at 100) | 0.33 MB (33 MB) | 4.7 |
| An undo | 79.6 ms | 46.2 ms | 1.7 |

`tests/test_undo_compact.py`: a step holds under half a deep copy (failed
before); undo and redo give equal new objects; a later edit does not reach a
step; take-then-push; the Ghost with a step; the limit.

**A3** (a fork's work, reviewed). *The chain walk at a spur:* at a fork the
walk takes the lowest-numbered piece and stops if that is a spur, so with
the fork late in a ring every piece before it walked round to it: 1.22 s at
2,000 pieces, 20.5 s at 8,000 (`_closed_chains`; `validate()` 1.27 s and
20.7 s). `validate._DoomedWalks` works out, without walking, which walks
must fail, and skips only those; the tables are built once failed walks
have cost a look at every end, so they never cost more than they save.
0.022 s and 0.098 s (`validate()` 0.049 s and 0.20 s). The rings are the
same, in the same order: 3,000 random graphs against HEAD, 136 corpus
checks, and a naive walk as the oracle in `test_v201_validator_scale.py`.
*The SVG fill rule:* GuildModel fills ENGRAVING even-odd over every closed
ring (`engrave_centerline.even_odd_regions`). The import carries each
shape's fill and fill rule (attribute, class rule, style; inherited) and,
for the filled closed shapes that land on ENGRAVING, weighs the file's own
fill against even-odd (`svg_import._even_odd_loss`); past 0.1 % of the ink
lost it says how much (two discs of 10 mm radius 12 mm apart: 16.6 %). The
curves are not changed. `tests/test_svg_fill_rule.py`. *The OMA round trip
with a bevel* wanders rather than grows: ten cycles at 0.5 mm moved the
corpus lenses −0.02 to +0.25 mm in A and −0.09 to +0.09 mm in B, and
−0.07 to +0.12 and −0.06 to +0.04 mm with no bevel; each import fits within
0.02 mm, and the bevel shrink fits the parallel curve within 0.02 mm. A
polygon shrink fitted once halved the worst drift but needed twice the
nodes; not landed (the maker's call against the 0.015 kept). A known issue.
*The 0.1 mm crossing merge:* left, the maker's call.

**The canvas harness, kept.** `scripts/probe_interactive.py` is the hunt's
canvas harness (`_attic/2026-12-05-efficiency-hunt/gd-perf/`), kept beside
GuildModel's: a real window off screen under a scratch HOME, a copy of the
drawing (by default the corpus front with the most nodes), real mouse
events into the canvas and the canvas's paint timed apart; `--only
drag,dense,commands`. Its times are higher than the report's D0 table (a
node drag about 9 to 11 ms against 5.4 to 6.4), because it counts each
event's paint; so it was run on 2.3.1 (`git archive HEAD`) and on this
round back to back, on a quiet machine:

| | 2.3.1 | This round |
|---|---|---|
| A node or handle drag, as saved | 8.9 to 10.7 ms | 9.2 to 10.7 ms |
| An OUTLINE drag with the fills and View Formed | 19.9 to 20.4 ms | 15.9 to 16.5 ms |
| A 400-node lens's node, fills and View Formed | 34.5 to 36.4 ms | 36.9 ms |
| A tab switch; undo then redo | 30.0; 29.5 ms | 20.5; 18.0 ms |
| Open the drawing again | 60.9 ms | 48.5 ms |
| Dark Mode toggled | 559 ms | 585 ms |

No step is slower beyond the noise. A drag of a lens with View Formed moves
the map, so every curve is bent again, as it must be. A suite running beside
the harness doubles its times: measure on a quiet machine.

The whole suite, off screen on Linux: 1731 passed, none skipped (4 min 25 s).

**Left, for the maker.**
- The OMA round trip (above): recommendation, leave the tolerance and keep
  the known issue; a lens should be imported from its drawing.
- A closed ENGRAVING curve that an SVG draws as a line (`fill:none`) is
  carved solid by GuildModel, and the import does not weigh it.
  Recommendation: one more sentence in the same note, after a look at a
  real logo.
- The round corpus lens of two nodes comes back from its own OMA trace at
  107 nodes (the others take 16 to 30), with the old engine as well:
  probably split tangents made noisy by the 0.01 mm quantization.
  Recommendation: look at it in the fitting engine, not in the import.
- `cryptography` is not shipped, so an AES-encrypted PDF cannot be bound
  (named as protected). Recommendation: leave it; it is a large native
  library for a rare file, and a copy without protection works.
- A catalog re-saved by another program loses its mark (known issue).
- Styles 4 on the screen: the contrast stroke is the page's only, as
  decided; the canvas's Frame Fill keeps its pens.
- D10's cursor on Wayland, still unseen on a screen.

# Security hardening

> **2026-06-17.** Prompted by makers relaying that their IT/AV tools flag "funny
> background stuff" from GuildDraw. A full source audit (every module under
> `framedraft/`, both specs, the installer, and the build scripts) found **the
> application code is clean**: no network/sockets/HTTP, no telemetry or
> phone-home, no subprocess/shell execution, no dynamic code execution
> (`eval`/`exec`/`pickle`/`marshal`), no registry writes, and no persistence
> (no Run keys, services, or scheduled tasks). The bundle even *excludes*
> `QtNetwork`/`QtWebEngine*`/`QtWebSockets` ([build_common.py](build_common.py)).
> The app writes only to `~/.guilddraw/` (prefs, autosave, hinge library) and
> short-lived temp files. The Inno Setup installer is per-user, HKCU-only, and
> touches the registry solely for the optional `.gdraw` association.
>
> The AV reports are therefore **packaging behavior, not malware**. Logged here
> so the finding (and the accepted risks) survive into 1.x.
>
> **2026-08-22 amendment — the one network caller, and why it isn't shipped.**
> [scripts/scrape_bpi_tints.py](scripts/scrape_bpi_tints.py) (Lens Fill, below)
> fetches BPI's public catalog over HTTPS to regenerate
> `framedraft/resources/bpi_tints.json`. It is a **maintainer script run by
> hand**: it lives outside `framedraft/`, is not in `_HIDDEN_FRAMEDRAFT`, and is
> never imported by the app — so "no network/sockets/HTTP in the application
> code" still holds, `QtNetwork` stays excluded, and the shipped artifact
> contains only the resulting name/hex table. If a future change makes the app
> itself fetch anything, this claim must be revisited, not quietly amended.
>
> **2026-10-15 — the claim stands, and the ethos is written down.** A *File ▸
> Open in GuildModel* that launched GuildModel on the saved drawing was built
> and removed the same day (*Road to 1.4* item 2, the maker's decision): the
> three apps never find or start each other, and never dial out. "No
> subprocess/shell execution" above is unchanged; `docs/IT-NOTES.md` now says
> the companions are opened by the user, never by GuildDraw.
>
> **2026-12-06 — `pickle`, in memory only.** The undo history keeps each step
> as the tab pickled (2.3.2, D9), and reads back only what it pickled itself;
> nothing pickled is written to disk or read from a file, so "no
> deserialization of user files" holds. `docs/IT-NOTES.md` says so.

### Root cause of the AV/EDR reports (ranked)

1. **One-file portable `.exe` self-extracts to `%TEMP%` on every launch**
   (PyInstaller onefile, [framedraft-onefile.spec](framedraft-onefile.spec)) —
   drops DLLs into temp, loads code from temp, self-deletes. Textbook-suspicious
   to behavioral engines. **Accepted as noisy** (see below).
2. **UPX compression** trips signature + heuristic AV on sight and flags the
   runtime self-decompression. — ✅ **fixed** (below).
3. **Unsigned binaries** → SmartScreen "unknown publisher" + low-reputation AV
   verdicts, compounding #1/#2. **Accepted** (no code-signing budget).

### Decisions & status

1. ✅ **`upx=False` in both specs** *(2026-06-17)* — removed the UPX packing
   layer ([framedraft.spec](framedraft.spec) EXE + COLLECT,
   [framedraft-onefile.spec](framedraft-onefile.spec)). Costs some on-disk size;
   the installer/zip download barely changes because Inno's `lzma2/max`
   recompresses anyway. Also removes a class of UPX-on-Qt-DLL corruption bugs.
   With UPX gone, the **one-folder installer build** (which does *not* extract to
   temp) should be substantially quieter even while unsigned. *Verify on the next
   clean rebuild that nothing depended on a `upx_exclude` workaround.*
2. **Accepted risk — portable one-file `.exe` stays noisy.** We keep shipping it
   for the no-install workflow; its temp self-extraction will keep drawing
   EDR attention and that is fine. Lead users toward the installer.
3. **Accepted risk — no code signing.** Users trust the app once at first launch
   (SmartScreen → "More info" → "Run anyway"). Revisit only if a cert budget
   appears (an OV/EV Authenticode signing step would slot into
   [build_release.ps1](scripts/build_release.ps1)).

### Remaining code-level hardening (not yet done)

These are independent of packaging and matter because GuildDraw **opens
untrusted files** (`.gdraw`/`.svg` are shared between makers). Low risk to
implement; each wants a regression test.

1. ✅ **Harden XML parsing against entity-expansion DoS** *(2026-06-17).*
   `load_svg` ([export/svg.py](framedraft/export/svg.py)) no longer hands the
   file straight to stdlib `xml.etree.ElementTree` (vulnerable to "billion
   laughs"/quadratic-blowup). A dependency-free guard (`_read_checked_svg`)
   now caps the on-disk size (64 MB) and rejects any `DOCTYPE`/`ENTITY`
   declaration before parsing — GuildDraw-native SVGs never declare one and
   `load_svg` only accepts native files (it requires the metadata block), so
   nothing valid is refused. No `defusedxml` dependency added (the bundle stays
   minimal). Regression tests in `tests/test_svg_roundtrip.py` (billion-laughs,
   plain DOCTYPE, oversized file). *(No XXE path — ElementTree doesn't resolve
   external entities — so this was DoS-only.)*
2. ✅ **Sanitize `face_images[].path`** *(2026-07-15, V1 pre-release round —
   went further than sanitizing: photos are embedded in the .gdraw, relative
   paths honored only inside the document's folder; see that section).*
   *Original finding:* A loaded `.gdraw` carries absolute
   image paths ([svg.py:165](framedraft/export/svg.py#L165)) that the app
   `QPixmap()`-loads if the file exists ([app.py:5358](framedraft/app.py#L5358)).
   Impact is local-only (no network = no exfil): a malicious file can surface an
   unexpected local image or a huge one (memory). Also a **privacy leak** —
   shared files embed the author's `C:\Users\<name>\…` paths. Store project-
   relative paths and/or only honor paths under the project directory.
3. **`.gdraw` tempfile round-trip → in-memory buffer** *(low priority).*
   [export/gdraw.py:59](framedraft/export/gdraw.py#L59) writes each SVG to a
   `mkstemp` file then re-reads it; an in-memory buffer removes the temp churn
   and a small TOCTOU window. (ZIP reads are already safe — members are read by
   name into temp, never `extractall`, so no zip-slip.)
4. ✅ **Ship an IT-facing explainer** *(2026-07-15 — `docs/IT-NOTES.md`)* — a
   one-page "what GuildDraw does and does not do" (writes only to
   `~/.guilddraw/`, no network, no persistence) plus a VirusTotal link, so
   makers can answer their IT departments directly.

---

# Feature candidates (input for post-M-series planning)

Prioritized suggestions from the 2026-06-09 review. **Tier A** items are folded
into the milestones above; **Tier B** are strong 1.x candidates; **Parking lot**
items need a maker-demand signal first.

## Tier A — folded into the roadmap

| Feature | Why | Where |
|---|---|---|
| Autosave + crash recovery | Single worst current risk is silent work loss | M2 |
| Recent Files | Friction every single session | M2 |
| Snap along curve | Blocks the scallop/extrusion workflow today | M6 |
| Layer visibility/lock, select-all, select-by-layer | Standard CAD hygiene; cheap | M6 |
| OMA lens-trace import/export | Opticians derive frames from traced lenses; lab/edger interchange | **M7** (promoted 2026-06-09) |
| Print/PDF at **1:1 scale** | Makers test-fit on paper before cutting stock — needs only `QPrinter` + the existing scene render at true mm scale | M8 |
| Batch DXF export (all workspaces) | One frame = 4 files; doing it one tab at a time invites mistakes | M9 |

## Tier B — strong candidates for 1.x

1. **Curvature comb display** — toggle that draws normal-direction quills scaled
   by curvature along a selected spline. Eyewear outlines live or die on fair
   curves; this is the single best "make my splines beautiful" tool, and the
   sampling machinery in `geometry.py` already exists.
2. **Fillet / chamfer at node** — select a node, type a radius, get a tangent
   arc blended into the corner. Endpiece and lug corners are drawn by hand today.
3. **Lens-shape preset library** — same pattern as the hinge library
   (`~/.guilddraw/library/lenses/`): save/import LENS contours (panto, P3,
   aviator, rectangle…). Near-zero new code — generalize `HingeLibrary` to a
   typed library with a target layer.
4. **Boxing-driven starter outline** — "New from measurements": enter A/B/DBL +
   style preset, generate an editable starting LENS pair + bridge guide. Turns a
   blank canvas into a 10-minute head start.
5. **PD / optical-center markers** — after calibration, place pupil crosses on
   the photo (from PD or by clicking pupils); live readout of lens decentration
   vs. boxing center. Connects the calibration feature to an actual optical
   decision.
6. **Symmetry checker** — report max deviation between left/right halves of a
   baked-mirror outline (sampled Hausdorff distance); warns before export when a
   "symmetric" frame isn't.
7. **DXF import** — trace or reuse existing frames: import DXF outlines onto
   REF or LENS. *(OMA lens-trace import/export was promoted to milestone M7.)*
8. **Angle + radius dimension annotations** — current dims are linear only.
9. **Stroke (Hershey) fonts for engraving** — single-pass CNC engraving
   *(already specced as deferred in archive §26)*.
10. **Shared guild library sync** — read-only guild-hosted hinge/lens libraries
    over HTTP *(archive §19 future extension)*.

## Parking lot (needs demand signal)

- ~~BRIDGE layer tooling~~ — promoted to a proposal (see *Post-rc1c proposals*).
- Grid + grid snap (mm grid; makers may prefer guides-only)
- Multi-document / multiple `.gdraw` projects open at once
- macOS signing + notarization (archive §11)
- Localization

---

# Post-rc1c feature proposals (research)

> **2026-06-15.** Two candidates investigated for the *next* release candidate
> (rc1d or 1.x). **Research/spec only — no code yet.** Both extend the
> GuildDraw → GuildModel handoff: SVG import widens what a maker can bring *in*;
> the BRIDGE layer adds geometry GuildModel machines.

## Proposal A — Import external SVG (trace/reuse existing frames)

**Why.** Makers and opticians often start from an existing vector (a logo, a
scanned frame traced in Illustrator/Inkscape, a customer file). Today the only
SVG path is GuildDraw's *native* round-trip (`export/svg.py`), which assumes
GuildDraw's own attributes; it is **not** a general importer. This closes the
Tier-B "DXF/vector import" gap for the common SVG case.

**Approach.**
- New Qt-free module `framedraft/export/svg_import.py` (sibling to `oma.py`),
  `import_svg(text|path, scale) -> list[Curve]`. Parse with a dependency we can
  vendor cleanly — `svgpathtools` (MIT) or `svgelements` — to get each `<path>`
  as a sequence of `Line`/`CubicBezier`/`QuadraticBezier`/`Arc` segments
  already flattened through the element's transform stack. Quadratics elevate
  to cubics; SVG elliptical-arc segments convert via the existing
  `arc_to_spline`-style sampling (or `circle_to_spline` for full circles).
- **Curve mapping.** Contiguous Béziers → one `spline` Curve (reuse
  `compute_catmull_handles` only where we *generate* handles; imported handles
  are kept verbatim as `cp_in`/`cp_out`). Straight runs → `line` Curves.
  `closePath`/`Z` → `closed=True`.
- **Units & scale.** SVG user units are not mm. Read `width`/`height` +
  `viewBox` to derive a unit→mm factor when the document declares physical
  units; otherwise show a small **Import SVG** dialog (target layer + "1 user
  unit = N mm" or "scale longest side to N mm"). Default target layer = **REF**
  (non-machined, safe), with a dropdown to pick LENS/OUTLINE.
- **Y-axis.** SVG is Y-down like the scene — no flip needed (unlike DXF).
- **UI.** File → Import → SVG…; lands selected + grouped + undo-safe (mirror the
  OMA import wiring in `app.py`).

**Known gaps (call out, defer).** `<text>` (needs the M8 textpath outliner or
skip), nested `<use>`/symbols, gradients/strokes/clip-paths (ignored — geometry
only), percentage/`em` units. Ship path/rect/circle/ellipse/polyline/polygon
first.

**Test plan.** Golden-file parse (a known multi-subpath SVG), unit-scale cases,
closed-vs-open, transform flattening, and a curve-fidelity round-trip
(import → native export → re-import) within tolerance.

## Proposal B — BRIDGE layer (tapered-chamfer bridge path → GuildModel)

**Why.** `Layer.BRIDGE` is already reserved in the export contract (§2) and the
enum (`document.py`). GuildModel machines a bridge cutaway; GuildDraw should let
the maker *draw the path of a tapered chamfer along the bridge line* and hand it
off, rather than describing the bridge only by the forming-spin metadata
(`FormingMetadata.bridge_angle_deg`). This is the "castle towers/bridge"
geometry in the shared design ethos.

**Semantics.** A BRIDGE object is a **centerline** (open spline/line across the
bridge between the two eyewires) plus **taper parameters**: chamfer width at
each end and depth/angle. It is drawn in a distinct **pink** stroke
(`#ff69b4` / "hotpink") so it never reads as OUTLINE/LENS, and it is a Frame
Front layer only.

**Data model.** Reuse `Curve(layer=Layer.BRIDGE, kind="spline"|"line")` for the
centerline; carry taper params either on a small `MachinedBridge`-style sidecar
(the dataclass already exists in `document.py`) keyed to the curve, or as new
optional `Curve` fields persisted under a `"bridge"` key in SVG/.gdraw (follow
the `"texts"`/`"fill"` precedent from M8). Add BRIDGE to `WORKSPACE_LAYERS`
["front"] and to the Layers-panel layer set; pink swatch in the panel.

**UI.** A "Bridge" tool (or a layer-aware draw mode) to place the centerline,
with width/depth spinboxes in the Properties panel. Display the chamfer envelope
as a translucent pink ribbon (offset the centerline by ±width via the existing
`offset_curve`) so the maker sees the cut footprint.

**Export.** Emit the centerline (and, if GuildModel wants the envelope, the offset
edges) on the DXF **BRIDGE** layer — already a machined layer in the contract
(§2), so no contract change. Confirm with GuildModel whether it wants the
centerline + params or the pre-offset envelope during the round-trip.

**Validator.** BRIDGE is optional; when present, require an open centerline with
≥2 nodes and positive taper width (extend `export/validate.py`). The readiness
dot already reflects validator output, so BRIDGE gaps would surface there for
free.

---

# Reference

## Module layout (current)

```
framedraft/
├── app.py                # MainWindow, WorkspaceState, CanvasView, SettingsDialog (4,400 lines — see M4)
├── document.py           # Layer, Curve, SplineNode, DimLine, WORKSPACE_LAYERS (+ unused Document/WorkspaceDocument — M4)
├── geometry.py           # sampling, de Casteljau, Shapely intersection, segment extraction, offset_curve
├── calibration.py        # CalibTool (2-point px-per-mm)
├── construction.py       # ConstructionGuides, BoxingGuide, RectGuide
├── library.py            # HingeLibrary (~/.guilddraw/library/hinges/)
├── prefs.py              # ~/.guilddraw/prefs.json (toolbar, hotkeys, startup toggles)
├── canvas/               # scene.py, items.py, dim.py, snapping.py, mirror.py, move_gizmo.py, measure_bar.py
├── tools/                # draw, edit, circle, dim, trim, split, offset, point_move
├── resources/icons/      # currentColor SVGs, rendered per-theme
└── export/               # svg.py (native format), gdraw.py (ZIP), dxf.py (ezdxf R2000), png.py, validate.py
```

## Working agreements

- One milestone per version bump; commit (and tag milestones) in git.
- Update the **Status snapshot** and check off milestone tables in this file as
  work lands; move completed milestone detail to the archive if it grows stale.
- Bug fixes land with a regression test when the code is testable without Qt.
- The GuildModel export contract (§2) is frozen; changes require a round-trip test.
- Known-issue findings live in this file; session-to-session context lives in
  Claude's project memory.
