# Editor Inventory

Document type: Target architecture inventory
Status: Active
Last updated: 2026-12-03

This document lists the intended Editor organization. It is not the runtime
source of available Editors. `EditorRegistry` determines which Editor classes
are registered, and `EditorCatalog` filters those registered Editors for the
user-facing selection context.

MPR is not an Editor. `TomographyEditor` owns the Axial, Coronal, Sagittal, and
3D Views. A separate MPR Editor or 3D Editor must not be introduced merely to
host those Views.

## Area Central

- `PatientEditor`
- `TomographyEditor`
  - `view.axial`
  - `view.coronal`
  - `view.sagittal`
  - `view.3d`
- `CPRViewerEditor`
- `AirwaysEditor`
- `TMJEditor`
- `Editor_2DEditor`
- `RhinoplastyEditor`
- `DicomizerEditor`
- `OrthodonticsEditor`
- `OcclusionEditor`
- `PhotogrammetryEditor`
- `Mandibular_reconstructionEditor`
- `SegmentationEditor`
- `ObjectAlignmentEditor`
- `OsteotomyEditor`
- `GuideBuilderEditor`

## Area Right

- `SegmentationPanelEditor`
- `RegistrationPanelEditor`
- `ObjectAlignmentPanelEditor`
- `ObjectPropertiesPanelEditor`
- `ObjectMaterialPanelEditor`
- `ObjectPositionPanelEditor`
- `SceneInfoPanelEditor`
- `OsteotomyPanelEditor`

## Area Left

- `ObjectListEditor`
- `MaskListEditor`
- `LandmarkListEditor`
- `VolumesListEditor`
- `MeasurementsListEditor`
- `PresetListEditor`

## Area Bottom

- `ConsoleEditor`
- `HistoryEditor`
- `AIAssistantEditor`
- `AnimationEditor`
- `NodeEditor`
- `TaskMonitorEditor`

## Internal Editors Outside the User Catalog

The following registrations are implementation support and must never appear in
`AddEditorDialog`:

- `PlaceholderEditor` (`editor.placeholder.no_flow`) for the current default
  Workspace composition.
- `MeshDebugEditor` (`editor.mesh_debug`) for STL validation when
  `CRANIOZ_DEBUG_MESH=1`.
