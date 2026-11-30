# MPR Contract Decision Input

**Document type:** Architectural decision input (non-ADR)
**Status:** Developer decision recorded; execution in progress
**Scope:** Phase 4A.1 — MPR orientation validation
**Last updated:** 2026-11-29

---

## 1. Purpose

This document records the divergence between the documented MPR architecture
and the current production implementation, and requests an explicit
developer decision before any production code change.

It is **input** to an architectural decision, not the decision itself.
No production code in `src/` is modified by this document or by the
companion tests.

## 2. Current Situation

### 2.1 Documented architecture

`docs/architecture/imaging/medical-imaging-infrastructure.md` §11.1 states:

> The MPR implementation should use a controlled VTK reslicing pipeline based
> on `vtkImageReslice`, rather than making `vtkResliceImageViewer` the
> architectural dependency.

This is the accepted architectural direction. It is consistent with:
- ADR-0011 (VTK render-window operations on the GUI thread; data filters
  such as `vtkImageReslice` are not render-window operations).
- Phase 4A.3 in `implementation_plan.md`, which lists `vtkImageReslice`
  as the MPR validation target.

### 2.2 Current production implementation

The MPR production path uses `vtkImageReslice` for all three planes
(axial, coronal, sagittal) as of 2026-11-29. The previous NumPy slice
extraction has been removed from the MPR production path. See §3.1
for the per-plane execution records.

### 2.3 Documented bug no longer an active task

The DICOM visualization bug is declared resolved in `next_steps.md` §3
and must not be reopened as an active task. Its original record
(`docs/known_issues/dicom_visualization_bug.md`) was deleted in commit
`4e3cb5a` (2026-11-27); a recovered copy is preserved and referenced by
`vtk_image_reslice_investigation.md` §2.

**This document does not reopen the bug and does not assume its root
cause.** If the decision below reveals that the bug was related to axis
interpretation, the orientation tests in
`tests/integration/imaging/test_reference_phantom_orientation.py` must be
reassessed before being promoted from `xfail` to strict verification.
All three orientation tests (axial, coronal, sagittal) are now strict
assertions; see §3.1.

### 2.4 Phantom direction matrix — corrected interpretation

The phantom's direction matrix is a **−90° rotation about RAS Z**, not a
+90° rotation as initially assumed during orientation test drafting:

    D @ e_i = [ 0,  1,  0]   index i grows toward +Y physical
    D @ e_j = [-1,  0,  0]   index j grows toward -X physical
    D @ e_k = [ 0,  0,  1]   index k grows toward +Z physical

This was confirmed empirically by running the orientation tests against
the existing, already-validated `VolumeGeometry.index_to_world` and
`VtkImageAdapter`. The phantom itself, its geometry, and the adapter are
correct; only the test expectations needed correction.

Any future MPR orientation work must use this reading. Do not re-derive
it from intuition about "positive_x" or "positive_y" marker names — those
refer to voxel-index axes, not physical axes.

## 3. Developer Decision (recorded 2026-11-28)

The developer approved adopting `vtkImageReslice` as the central MPR
mechanism, **with an explicit caveat**: the team previously experienced
problems with this library. The decision is taken with that caveat
recorded, not ignored.

Consequences of this caveat:

1. The migration to `vtkImageReslice` must begin with a **documented
   investigation** of the previous problems, not with a direct rewrite of
   the MPR pipeline.
2. The investigation must answer, at minimum:
   - (a) What were the previous problems (symptoms, failing cases)?
   - (b) In which context (VTK version, platform, volume type, direction
     matrix, interaction with Qt/VTK render contexts)?
   - (c) Is there a record in issues, commits, or prior sprint notes?
   - (d) Should migration be incremental (one plane at a time) or complete?
3. Only after that investigation should production changes be proposed.

### 3.1 Execution record — all three planes (2026-11-29)

**Items recorded for future conversations:**

1. **[Corrected 2026-11-30] Final `QImage` layout.** The initial
   phantom-only transform was not invariant for the standard DICOM
   direction `diag(-1, -1, 1)` and rotated coronal/sagittal output by
   90°. The production reslicer now requests the final screen basis
   through `SetOutputDirection` and applies no plane-specific NumPy
   transpose or flip afterward. Phantom-direction and standard-DICOM
   display tests both retain marker rows and columns.
2. **[Deferred to Phase 7] Arbitrary oblique reformatting.** The current
   implementation remains limited to planes aligned with the volume's
   acquisition axes. A future oblique phantom must validate any
   non-acquisition-aligned display plane independently.
3. **[Completed 2026-11-30] Performance benchmark.**
   `vtkImageReslice` was benchmarked on the 400×400×248 synthetic
   clinical-scale volume; results are recorded in
   `implementation_plan.md` §9.6.1.

**Execution record — axial plane (2026-11-29):**

The axial plane was migrated to `vtkImageReslice` on 2026-11-29.
The contract is proven in `vtk_image_reslice_investigation.md` §3.1:

- `arr == np.flipud(volume.data[k].T)` exactly, shape `(nx, ny)`.
- `x_axis = direction[:, 0]` (in-plane horizontal, index i).
- `y_axis = direction[:, 1]` (in-plane vertical, index j).
- `normal = direction[:, 2]` (slice normal, index k).
- Slice origin advanced along `direction[:, 2]` by `k * spacing[2]`.
- Proven at `k=2` and `k=5`.

The contract is enforced by
`tests/integration/imaging/test_reference_phantom_orientation.py::test_axial_slice_preserves_in_plane_orientation`,
a strict assertion (no xfail). Production helper:
`MPRView._axial_slice_via_reslice`.

**Execution record — coronal plane (2026-11-29):**

The coronal plane was migrated to `vtkImageReslice` on 2026-11-29,
following the same adapter↔reslicer rule as the axial plane. The
contract is proven in `vtk_image_reslice_investigation.md` §3.1.1:

- `arr == np.flipud(volume.data[:, j, :].T)` exactly, shape `(nx, nz)`.
- `x_axis = direction[:, 0]` (in-plane horizontal, index i).
- `y_axis = direction[:, 2]` (in-plane vertical, index k).
- `normal = direction[:, 1]` (slice normal, index j).
- Slice origin advanced along `direction[:, 1]` by `j * spacing[1]`.
- Proven at `j=2` and `j=8`; `j=5` is a phantom symmetry and is not
  discriminating.

The contract is enforced by
`tests/integration/imaging/test_reference_phantom_orientation.py::test_coronal_slice_preserves_in_plane_orientation`,
a strict assertion (no xfail). Production helper:
`MPRView._coronal_slice_via_reslice`.

**Execution record — sagittal plane (2026-11-29):**

The sagittal plane was migrated to `vtkImageReslice` on 2026-11-29,
following the same adapter↔reslicer rule as the axial and coronal
planes. The contract is proven in
`vtk_image_reslice_investigation.md` §3.1.2:

- `arr == np.flipud(volume.data[:, :, i].T)` exactly, shape `(ny, nz)`.
- `x_axis = direction[:, 1]` (in-plane horizontal, index j).
- `y_axis = direction[:, 2]` (in-plane vertical, index k).
- `normal = direction[:, 0]` (slice normal, index i).
- Slice origin advanced along `direction[:, 0]` by `i * spacing[0]`.
- Proven at `i=2` and `i=11`; `i=7` is a phantom symmetry along the
  in-plane horizontal axis and is not discriminating.

The contract is enforced by
`tests/integration/imaging/test_reference_phantom_orientation.py::test_sagittal_slice_preserves_in_plane_orientation`,
a strict assertion (no xfail). Production helper:
`MPRView._sagittal_slice_via_reslice`.

**Current production contract (updated 2026-11-30):** all three helpers
return final display-oriented arrays:

- Axial, reference phantom: `np.flipud(volume.data[k].T)`.
- Coronal, reference phantom: `np.flipud(volume.data[:, j, :])`,
  shape `(nz, nx)`.
- Sagittal, reference phantom: `np.flipud(volume.data[:, :, i])`,
  shape `(nz, ny)`.

The reslicer receives the physical right, down, and normal axes and an
explicit single-slice extent through `SetOutputDirection`. The earlier
per-plane axis bullets above remain historical evidence for the phantom;
§3.7 of `vtk_image_reslice_investigation.md` records why they are not a
general raw-output contract.

Validation baseline after this delivery: 1961 passed, 2 skipped,
0 xfailed; `ruff` and `mypy` clean (658 files formatted, 329 source
files checked).

## 4. Options Considered

### Option A — Adopt `vtkImageReslice` (selected, with caveat)

**Implications:**
- Aligns production with the documented architecture (§11.1) and Phase 4A.3.
- Single MPR mechanism; removes the parallel NumPy slicing path.
- Direction matrix support via `SetOutputDirection()`; physical coordinates
  preserved through `TransformIndexToPhysicalPoint`.
- Oblique MPR becomes available later without replacing the slicing layer.
- **Risk:** historical problems with the library (see §3). Must be
  investigated first.
- **Risk:** oblique slicing is slower than axis-aligned; orthogonal MPR in
  Phase 4A is axis-aligned, so impact is bounded for this phase.

### Option B — Keep NumPy slices, record as technical debt

**Implications:**
- No production change now.
- Documented architecture (§11.1) and code remain divergent.
- Direction-matrix handling must be reimplemented manually and verified.
- Phase 6A segmentation/ROI work would likely force a later migration.

Not selected. Recorded for completeness.

### Option C — Defer decision until the historical problems are investigated

**Implications:**
- Phase 4A.1 orientation validation proceeds against the phantom only
  (tests marked `xfail`).
- Migration is not started until §3 items (a)–(d) are answered.

This is compatible with the selected Option A: the decision is made, but
execution is gated on the investigation.

## 5. Impact on Phase 4A.1

- The phantom and its geometry/intensity tests remain unchanged and valid.
- The orientation and 3D-bounds tests
  (`test_reference_phantom_orientation.py`,
  `test_reference_phantom_3d_bounds.py`) are strict. All three
  orientation tests — axial, coronal, sagittal — are strict assertions.
  The axial test was promoted from `xfail` on 2026-11-29; the coronal
  and sagittal tests were added strict on 2026-11-29. See §3.1.
- 3D bounds are independent of the MPR mechanism and remain verified
  strictly.
- All three planes are migrated to `vtkImageReslice` and validated
  against the phantom. See §3.1.
- Phase 4A.1 remains **not complete** until the MPR acceptance results
  are recorded (`implementation_plan.md` §4A.4) and the open items in
  §3.1 (oblique phantom and performance benchmark) are either resolved
  or explicitly deferred per the Definition of Done.

## 6. Open Questions for the Next Conversation

1. **Oblique-direction phantom.** Defer to Phase 7 per
   `next_steps.md` §10 item 3; the current phantom covers the
   axis-aligned case, which is the Phase 4A scope.
2. **Performance benchmark.** Run `vtkImageReslice` on the reference
   clinical dataset (400×400×248) and record the result as part of
   the Phase 4A acceptance suite (`implementation_plan.md` §7.2).

The historical investigation questions (a)–(d) from §3 are answered
in `vtk_image_reslice_investigation.md` and are no longer open.

## 7. References

- `docs/architecture/imaging/medical-imaging-infrastructure.md` §11.1, §11.2
- `docs/development/planning/implementation_plan.md` Phase 4A.3, §4A.4, §7.2
- `docs/development/planning/next_steps.md` §2.2, §2.4, §3, §10
- `docs/development/planning/vtk_image_reslice_investigation.md` §3.1,
  §3.1.1, §3.1.2, §6, §7
- `docs/adr/ADR-0011_Threading_and_Task_Execution.md`
- `tests/fixtures/imaging/reference_phantom.py`
- `tests/integration/imaging/test_reference_phantom_orientation.py`
- `tests/integration/imaging/test_reference_phantom_3d_bounds.py`
- `src/cranioz/editors/views/mpr_viewer/view.py`
