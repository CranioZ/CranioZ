# MPR Contract Decision Input

**Document type:** Architectural decision input (non-ADR)
**Status:** Pending developer approval
**Scope:** Phase 4A.1 — MPR orientation validation
**Last updated:** 2026-11-28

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

The current MPR production path uses NumPy slice extraction, not
`vtkImageReslice`. This is the "documented difference" referenced in
`next_steps.md` §6.1.

### 2.3 Documented bug no longer available

The DICOM visualization bug is declared resolved in `next_steps.md` §3
and must not be reopened as an active task. The original record
(`docs/known_issues/dicom_visualization_bug.md`) no longer exists.

**This document does not reopen the bug and does not assume its root
cause.** If the decision below reveals that the bug was related to axis
interpretation, the orientation tests in
`tests/integration/imaging/test_reference_phantom_orientation.py` must be
reassessed before being promoted from `xfail` to strict verification.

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

### 3.1 Execution record — axial plane (2026-11-29)

**Open items recorded for future conversations:**

1. The sagittal plane remains NumPy-based and follows the index-frame
   convention. It must be migrated to `vtkImageReslice` with the same
   RAS contract, validated against the phantom. (The coronal plane was
   migrated on 2026-11-29; see below.)
2. The `QImage.flipped(Vertical)` step in `_render_slice` must be
   revisited for the axial and coronal RAS images. A RAS-aligned axial
   image already has its top at +Y (anterior), and a RAS-aligned
   coronal image has its top at +Z (superior); the shared vertical
   flip may be inverting one or both on screen. Validate with the
   phantom or a real volume and a UI test. The sagittal plane still
   uses the index-aligned convention and shares the same flip.
3. An oblique-direction phantom is needed to validate the general
   normal calculation (`origin + k * spacing[2] * normal`). The
   current phantom has `normal = [0,0,1]`, which makes the general
   and special-case forms coincide.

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

Validation baseline after this delivery: 1960 passed, 2 skipped,
0 xfailed; `ruff` and `mypy` clean.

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
  `test_reference_phantom_3d_bounds.py`) are strict. The axial
  orientation test was promoted from `xfail` to a strict assertion
  on 2026-11-29, after the axial plane was migrated to
  `vtkImageReslice`. See §3.1.
- 3D bounds are independent of the MPR mechanism and remain verified
  strictly.
- The axial plane is migrated. Coronal and sagittal remain pending;
  see §3.1.
- Phase 4A.1 is **not complete** until coronal and sagittal are
  migrated and validated against the phantom, and the MPR acceptance
  results are recorded.

## 6. Open Questions for the Next Conversation

1. What were the previous `vtkImageReslice` problems? (symptoms, datasets,
   VTK version, platform)
2. Is there a record (issue, commit, sprint note) that can be linked?
3. Should migration be incremental per plane, or complete?
4. Does the resolved DICOM visualization bug interact with the axis
   interpretation assumed by the orientation tests? If yes, the `xfail`
   tests must be re-scoped before promotion.

## 7. References

- `docs/architecture/imaging/medical-imaging-infrastructure.md` §11.1, §11.2
- `docs/development/planning/implementation_plan.md` Phase 4A.3
- `docs/development/planning/next_steps.md` §3, §6.1, §10
- `docs/adr/ADR-0011_Threading_and_Task_Execution.md`
- `tests/fixtures/imaging/reference_phantom.py`