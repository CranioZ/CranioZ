# vtkImageReslice Investigation — Historical Problems

**Document type:** Investigation record (input to architectural decision)
**Status:** Complete (investigation only; no production change)
**Scope:** Phase 4A.1 — MPR orientation validation
**Last updated:** 2026-11-28
**Related decision input:** `mpr_contract_decision_input.md`

---

## 1. Purpose

`mpr_contract_decision_input.md` §3 records that the developer approved
adopting `vtkImageReslice` as the central MPR mechanism, **with an
explicit caveat**: the team previously experienced problems with this
library. The decision is taken with that caveat recorded, not ignored.

This document is the required **investigation of those historical
problems**. It answers the four questions in
`mpr_contract_decision_input.md` §3:

- (a) What were the previous problems (symptoms, failing cases)?
- (b) In which context (VTK version, platform, volume type, direction
  matrix, interaction with Qt/VTK render contexts)?
- (c) Is there a record in issues, commits, or prior sprint notes?
- (d) Should migration be incremental (one plane at a time) or
  complete?

It is **input to a decision**, not the decision itself. No production
code in `src/` is modified by this document.

---

## 2. Evidence base

The investigation relies on four sources, all read-only:

| Source | Role |
|---|---|
| `docs/known_issues/dicom_visualization_bug.md` (recovered from backup; deleted in `4e3cb5a` on 2026-11-27) | Primary symptom record (2026-11-02) |
| Commit `de71ed4` (2026-11-07, "Closes: dicom-visualization-bug") | The actual fix |
| Commit `2ca96f0` (2026-11-13, "modernize MPR image handling") | Confirms the MPR was already NumPy by then |
| `scripts/debug/dicom/2D/vtk/debug_render_reslice.py` and `debug_mpr_synthetic.py` (moved to `2D/` in `de71ed4`) | Direct experimental evidence of what was tested and what worked |

The `dicom_visualization_bug.md` file no longer exists in the working
tree. It was deleted in commit `4e3cb5a` ("Update docs", 2026-11-27)
**without a replacement resolution record**. It is recovered here from
backup and from `git show 4e3cb5a`.

---

## 3. Historical problems — symptoms and failing cases (question a)

The `dicom_visualization_bug.md` §3–§4 record two distinct problem
classes that were frequently conflated.

### 3.1 Double rotation: `SetDirectionMatrix` + identity reslice axes

**Symptom (bug §3.1, §4 row 8):** MPR displayed uniform gray rectangles
(axial/coronal/sagittal) instead of anatomical slices. 3D displayed
either the outline only or a streaked volume.

**Cause:** `VtkImageAdapter` applied the volume's RAS direction matrix
to the `vtkImageData` via `SetDirectionMatrix`, but the MPR
`vtkImageReslice` used **identity** reslice axes. The reslice looked
for the slice in the pre-rotation coordinate space, producing either an
empty intersection (gray) or an oblique intersection (tilted
polygons).

**Resolution (confirmed by `debug_render_reslice.py`):** the reslice
axes **must** be derived from the same direction matrix that was applied
to the `vtkImageData`. The script's own docstring states:

> The `VtkImageAdapter` already applied the volume's direction matrix
> to `vtkImageData` via `SetDirectionMatrix`; using the SAME direction
> matrix here aligns the reslice plane with the (already-rotated)
> `vtkImageData`. Using identity here would cause a DOUBLE rotation and
> produce horizontal banding instead of a clean axial slice.

**This is not a `vtkImageReslice` limitation.** It is a contract
between the adapter and the reslicer that was violated.

### 3.1.1 Coronal reslice contract (proven 2026-11-29)

**Symptom class:** none observed. This section records the coronal
contract derived from the same adapter↔reslicer rule as §3.1, and
proves it empirically against the phantom before migrating the
coronal plane.

**Context:** the coronal plane was migrated incrementally, after the
axial plane, as required by §6. The reslice axes are derived from
`VolumeGeometry.direction` (same rule as §3.1: use the same direction
matrix that `VtkImageAdapter` applied to the `vtkImageData`).

**Configuration used:**

- `x_axis = direction[:, 0]` (index i → physical +Y, in-plane horizontal)
- `y_axis = direction[:, 2]` (index k → physical +Z, in-plane vertical)
- `normal = direction[:, 1]` (index j → physical -X, slice normal)
- slice origin: `origin + j * spacing[1] * normal`

**Result against the phantom** (14, 12, 10; direction = -90° about RAS Z):

| Slice | Shape | Exact NumPy match |
|---|---|---|
| j=2 | (14, 10) | `np.flipud(data[:, j, :].T)` |
| j=5 | (14, 10) | symmetric in the phantom; not discriminating |
| j=8 | (14, 10) | `np.flipud(data[:, j, :].T)` |

**Contract:** for every coronal slice `j`, the reslice output is

    arr == np.flipud(volume.data[:, j, :].T) # shape (nx, nz)   


This is the RAS-aligned coronal view: the image top is +Z
(superior) and the screen-right is the physical direction of
`x_axis` projected onto the plane, consistent with the axial
convention proved in §3.1. The `flipud` is real (proven at j=2 and
j=8); j=5 is a phantom symmetry, not evidence that the flip is
optional. Tests must therefore use j=2 and/or j=8, not j=5 alone.

**Sagittal (informational only, not migrated in this step):** the
same derivation with `x_axis=direction[:, 1]`,
`y_axis=direction[:, 2]`, `normal=direction[:, 0]` yields
`arr == np.flipud(volume.data[:, :, i].T)` (shape (ny, nz)), proven
at i=2 and i=11. This is recorded to accelerate §6 step 3; it does
not change the sagittal production path in this delivery.

**Evidence:** `scripts/debug/dicom/2D/vtk/investigate_coronal_reslice.py`,
run 2026-11-29 against the Phase 4A reference phantom. Full output
reproduced in the delivery record for the coronal migration.

**Not a `vtkImageReslice` limitation.** As in §3.1 and §3.2, the
contract violation class is adapter↔reslicer mismatch, not library
failure. Deriving both axes and the normal from `direction` is what
prevents the double rotation.


### 3.1.2 Sagittal reslice contract (proven 2026-11-29)

**Symptom class:** none observed. This section records the sagittal
contract derived from the same adapter↔reslicer rule as §3.1 and
§3.1.1, and proves it empirically against the phantom before migrating
the sagittal plane.

**Context:** incremental migration, after axial (§3.1) and coronal
(§3.1.1), as required by §6. The reslice axes are derived from
`VolumeGeometry.direction` (same rule as §3.1: use the same direction
matrix that `VtkImageAdapter` applied to the `vtkImageData`).

**Configuration used:**

- `x_axis = direction[:, 1]` (index j, in-plane horizontal)
- `y_axis = direction[:, 2]` (index k, in-plane vertical)
- `normal = direction[:, 0]` (index i, slice normal)
- slice origin: `origin + i * spacing[0] * normal`

**Result against the phantom** (14, 12, 10; direction = -90° about RAS Z):

| Slice | Shape | Exact NumPy match |
|---|---|---|
| i=2 | (12, 10) | `np.flipud(data[:, :, i].T)` |
| i=7 | (12, 10) | symmetric in the phantom along the in-plane horizontal (j) axis; not discriminating |
| i=11 | (12, 10) | `np.flipud(data[:, :, i].T)` |

**Contract:** for every sagittal slice `i`, the reslice output is

    arr == np.flipud(volume.data[:, :, i].T)   # shape (ny, nz)

This is the RAS-aligned sagittal view: the image top is +Z (superior)
and the screen-right is the physical direction of `x_axis` projected
onto the plane. For the phantom, `x_axis = direction[:, 1] = [-1, 0, 0]`,
so the screen-right is -X (patient-right). The `flipud` is real (proven
at i=2 and i=11); i=7 is a phantom symmetry and is not evidence that the
flip is optional. Tests must therefore use i=2 and/or i=11, not i=7
alone.

**Evidence:** `scripts/debug/dicom/2D/vtk/investigate_coronal_reslice.py`,
section "SAGITTAL", run 2026-11-29 against the Phase 4A reference phantom.
Full output reproduced in the delivery record for the sagittal migration.

**Not a `vtkImageReslice` limitation.** As in §3.1 (adapter↔reslicer
mismatch), §3.1.1 (coronal adapter↔reslicer mismatch), and §3.2
(`vtkImageActor`/mapper wiring), the failure class documented historically
was never a `vtkImageReslice` library defect. Deriving both in-plane axes
and the normal from `direction` is what prevents the double rotation.

### 3.2 `vtkImageActor` default mapper not configured

**Symptom (inferred from `debug_render_reslice.py`):** even with correct
axes, the slice did not display reliably on Windows.

**Cause:** `vtkImageActor`'s default mapper is `vtkImageSliceMapper`,
but in some VTK versions on Windows it must be **instantiated and
connected explicitly**. The script's docstring:

> The explicit `vtkImageSliceMapper` is the key: `vtkImageActor`'s
> default mapper (`vtkImageSliceMapper`) needs to be configured
> explicitly in some VTK versions.

**This is also not a `vtkImageReslice` limitation.** It is a
`vtkImageActor`/`vtkImageSliceMapper` wiring issue.

### 3.3 Window/Level computed from the full volume

**Symptom (bug §3.3, §4 rows 1–2):** MPR displayed a uniform gray block
with no contrast. Percentile-based W/L did not fix it *while the volume
was being sampled incorrectly*.

**Cause:** W/L was computed from the full scalar range
(`volume.scalar_range`), which is dominated by air and metal outliers in
CBCT. Even percentiles (1% / 99%) failed because §3.1 was still active.

**Resolution:** W/L must be computed **per slice** (or per display
window), not per volume. The current NumPy `MPRView` already does
per-slice percentile W/L (`_render_slice`).

### 3.4 Qt/VTK initialization order

**Symptom (bug §2, `cbdc90a`, `de71ed4`):** `QVTKRenderWindowInteractor`
rendered a white widget, `wglMakeCurrent failed`, and
`Internal C++ object already deleted` in integration tests.

**Cause:** `QSurfaceFormat` and `AA_ShareOpenGLContexts` must be set
**before** the first `QApplication` is created. The interactor must be
initialized **after** `window.show()`. A `QTimer.singleShot` without a
persistent timer caused the interactor to be destroyed before its
callback ran.

**Resolution (in `de71ed4`):** persistent `QTimer` owned by the view;
`dispose()` stops it before destroying the interactor; explicit
`interactor.Initialize()` after `show()`.

**Again, not a `vtkImageReslice` issue.** This is Qt/VTK context
management, orthogonal to the reslicer.

### 3.5 Voxel ordering

**Symptom (bug §5.5):** stripe artifacts in 3D rendering.

**Cause:** the adapter combined `transpose(2,1,0)` with
`ravel(order="C")`, which corrupts the memory layout.

**Resolution (in `de71ed4`):** `data.ravel(order="C")` on the native
`(Z, Y, X)` layout with `SetDimensions(nx, ny, nz)`. This is the
current, documented contract in `VtkImageAdapter`.

**Again, not a `vtkImageReslice` issue.**

### 3.6 What was *not* the problem

The investigation finds **no evidence** that `vtkImageReslice` itself
failed. Every documented failure is explained by one of:

- a violated adapter↔reslicer contract (§3.1),
- a `vtkImageActor`/mapper wiring issue (§3.2),
- presentation parameters computed at the wrong scope (§3.3),
- Qt/VTK context management (§3.4),
- voxel ordering (§3.5).

`debug_render_reslice.py` demonstrates a working
`vtkImageReslice` + `vtkImageSliceMapper` pipeline on the same VTK
version and platform.

---

### 3.7 Standard-DICOM correction (2026-11-30)

The contracts in §3.1–§3.1.2 are specific to the reference phantom's
−90° direction. They are not invariant for other direction matrices.
With the standard axial DICOM orientation converted from LPS to RAS
(`diag(-1, -1, 1)`), the raw reslice buffer changes axis order: the
coronal and sagittal QImages were emitted with transposed dimensions,
and the axial image was inverted.

The production MPR path now specifies the final screen basis through
`SetOutputDirection`, together with an explicit output extent, spacing,
origin, and a single-slice extent. It does not apply a plane-specific
NumPy transpose or flip after reslicing. `SetOutputDimensionality(2)`
is intentionally not used because it forces the output Z coordinate to
zero when a non-zero slice origin must be preserved.

Regression coverage:

- `test_reference_phantom_orientation.py` checks the original −90°
  phantom.
- `test_reference_phantom_display_orientation.py` checks the final
  QImage marker rows and columns for that phantom.
- `test_reference_phantom_standard_dicom_orientation.py` checks the
  standard DICOM direction independently for all three planes.

---

## 4. Context (question b)

| Dimension | Value |
|---|---|
| VTK version | **9.7.2** (`uv.lock`, verified 2026-11-28) |
| Platform | Windows (PowerShell 5.1, WGL) |
| Qt | PySide6 ≥ 6.9 (runtime baseline; `QImage.flipped` is no longer used) |
| Render context | `QSurfaceFormat` Compatibility Profile, depth 24, stencil 8, `AA_ShareOpenGLContexts` |
| Clinical dataset | CT/CBCT, dims (400, 400, 248), spacing (0.2, 0.2, 0.2), `intensity_scale=UNCALIBRATED`, range (−6114, 16383) |
| Synthetic dataset | 64³ gradient, identity direction (`debug_mpr_synthetic.py`) |
| Reference phantom | dims (14, 12, 10), spacing (0.6, 0.7, 1.5), direction = −90° about RAS Z |

The phantom's non-identity direction matrix is significant: it is
precisely the case in which a violated adapter↔reslicer contract
(§3.1) would produce a visibly wrong image. Any future MPR migration
must be validated against it, not only against identity-direction
volumes.

---

## 5. Record (question c)

| Record | Location | Status |
|---|---|---|
| `dicom_visualization_bug.md` | `docs/known_issues/` (deleted 2026-11-27 in `4e3cb5a`) | Recovered from backup and `git show` |
| Commit `de71ed4` | 2026-11-07, "Closes: dicom-visualization-bug" | Present in history |
| Commit `2ca96f0` | 2026-11-13, "modernize MPR image handling" | Present in history |
| `debug_render_reslice.py` | `scripts/debug/dicom/2D/vtk/` (moved in `de71ed4`) | Present in history at `de71ed4:` |
| `debug_mpr_synthetic.py` | `scripts/debug/dicom/2D/vtk/` (moved in `de71ed4`) | Present in history at `de71ed4:` |

### Gap 1 — VTK→NumPy migration commit is undocumented

`2ca96f0` shows `MPRView` **already NumPy-based**. The actual
migration happened between `de71ed4` (2026-11-07, still VTK-based) and
`2ca96f0` (2026-11-13, already NumPy). No commit message documents the
decision. The `MPRView` docstring records it as an architectural
decision, but the commit-level rationale is missing.

**Mitigation:** this document records the decision and its rationale.
No code change is required to close the gap.

### Gap 2 — `known_issues` removed without a resolution record

`4e3cb5a` deleted `dicom_visualization_bug.md` without adding a
resolution entry. `next_steps.md` §3 (2026-11-28) records the bug as
resolved, and `de71ed4` closed it, but no consolidated resolution
document survives in the working tree.

**Mitigation:** this document is the consolidated resolution record.

---

## 6. Recommendation (question d) — incremental migration

**Recommendation: incremental migration, one plane at a time.**

Rationale:

1. **Caveat honored.** The developer's caveat explicitly asks for a
   documented investigation *before* production change. This document
   satisfies that prerequisite; migration can now proceed, but in
   small, verifiable steps.

2. **Coronal plane.** Same contract, derived axes; validate against
   the phantom. **Completed 2026-11-29** — contract proven in §3.1.1,
   migration in `MPRView._coronal_slice_via_reslice`, strict test
   `test_coronal_slice_preserves_in_plane_orientation`.

3. **`debug_render_reslice.py` already validates axial only.** The
   experimental evidence covers the axial plane. Coronal and sagittal
   reslice axes have not been exercised with the same rigor.

4. **The phantom's −90° rotation is the hardest case.** Validating one
   plane against it before touching the next plane isolates regressions.

### Prerequisites for migration

1. Promote `test_axial_slice_preserves_in_plane_orientation` from
   `xfail(strict=True)` to a strict assertion, implemented against the
   new `vtkImageReslice` path.
2. Keep `test_reference_phantom_3d_bounds.py` strict; it is independent
   of the MPR mechanism.
3. Retain the phantom and its tests for Phase 7.

### Recommended sequence

1. **Axial plane.** Replace `MPRView` axial slice extraction with
   `vtkImageReslice`, using reslice axes derived from
   `VolumeGeometry.direction`. Validate against the phantom.
2. **Coronal plane.** Same contract, derived axes; validate.
3. **Sagittal plane.** Same contract, derived axes; validate.
4. **Slice navigation.** Re-validate crosshair and slice selection
   against the phantom.
5. **3D integration.** Confirm `Viewport3DView` continues to consume
   `VtkImageAdapter` unchanged.

### Explicit non-recommendations

- **Do not reintroduce `vtkResliceImageViewer`.** `medical-imaging-
  infrastructure.md` §11.1 rules it out as the architectural
  dependency, and no evidence in this investigation contradicts that
  decision.
- **Do not reintroduce `RenderingAdapter`.** It was deleted in
  `2ca96f0` because it was never implemented nor consumed. Phase 4A.3
  must re-evaluate whether a minimal adapter is needed *after* MPR
  validation, not before.
- **Do not mix the migration with presentation changes.** W/L, LUT, and
  display presets remain presentation-layer concerns and must not be
  folded into the reslice migration.

---

## 7. Open questions

1. **[Resolved 2026-11-30] Final `QImage` layout.** Pixel-level phantom
   tests validate the final physical screen orientation. `MPRView`
   derives the right, down, and normal axes from the volume geometry and
   requests that basis through `SetOutputDirection`; no plane-specific
   transpose or flip is applied after reslicing. Coverage includes the
   original phantom and the standard axial DICOM direction.
2. **Reslice output orientation.** Axial (§3.1), coronal (§3.1.1), and
   sagittal (§3.1.2) phantom evidence remains valid, while §3.7 records
   the standard-DICOM correction and supersedes the assumption that the
   raw output axis order is invariant. No orientation item is open for
   Phase 4A.
3. **Oblique MPR** (`medical-imaging-infrastructure.md` §11.4) is out of
   scope for Phase 4A. The migration must not attempt it. An
   oblique-direction phantom is recorded in `next_steps.md` §10.2 item 2
   as future work for Phase 7.
4. **[Resolved 2026-11-30] Performance of `vtkImageReslice` on the
   reference clinical dataset (400×400×248).** <!-- ATUALIZADO
   2026-11-30 -->
   The benchmark was executed on 2026-11-30 against a synthetic
   clinical-scale volume equivalent to the reference dataset described
   in §4 (dimensions `(400, 400, 248)`, spacing `(0.2, 0.2, 0.2)` mm,
   `int16`, range `(−6114, 16383)`, identity direction). The clinical
   dataset itself is not committed (`testing.md` §13.5); the synthetic
   volume exercises the same reslice code path with the same
   dimensions and scalar type.

   Results, recorded on Windows, Python 3.12.16,
   pytest-benchmark 4.0.0:

   | Plane | Min (ms) | Median (ms) | Mean (ms) | StdDev (ms) | OPS |
   |---|---|---|---|---|---|
   | Sagittal | 78.59 | 81.09 | 81.18 | 1.42 | 12.32 |
   | Axial | 78.62 | 81.53 | 81.04 | 1.53 | 12.34 |
   | Coronal | 79.40 | 80.77 | 81.14 | 1.50 | 12.32 |

   The three planes are equivalent (~81 ms/slice, ~12 slices/s), which
   is consistent with the adapter↔reslicer contract proven in §3.1:
   the reslice cost is dominated by the volume data, not by the plane
   orientation. No threshold is asserted; the numbers are reviewed,
   not claimed as a performance guarantee (`testing.md` §10,
   `implementation_plan.md` §7.2). The benchmark test is
   `tests/performance/test_vtk_image_reslice_benchmark.py`, marker
   `slow`, and is recorded in `next_steps.md` §2.2.1 and
   `implementation_plan.md` §9.6.1.

   The oblique-direction case remains Phase 7 work (item 3 above).

## 8. References

- `docs/development/planning/mpr_contract_decision_input.md` §3, §6
- `docs/architecture/imaging/medical-imaging-infrastructure.md` §11.1,
  §11.2, §11.6, §11.7
- `docs/adr/ADR-0011_Threading_and_Task_Execution.md`
- `docs/known_issues/dicom_visualization_bug.md` (recovered; deleted in
  `4e3cb5a`)
- Commits `de71ed4`, `2ca96f0`, `4e3cb5a`
- `scripts/debug/dicom/2D/vtk/debug_render_reslice.py` (at `de71ed4:`)
- `scripts/debug/dicom/2D/vtk/debug_mpr_synthetic.py` (at `de71ed4:`)
- `tests/fixtures/imaging/reference_phantom.py`
- `tests/integration/imaging/test_reference_phantom_orientation.py`
- `tests/integration/imaging/test_reference_phantom_3d_bounds.py`
- `src/cranioz/infrastructure/visualization/vtk_image_adapter.py`
- `src/cranioz/editors/views/mpr_viewer/view.py`
