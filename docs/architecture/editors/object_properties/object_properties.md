# Object Properties Editor — Architectural Specification

**Document Type:** Architectural Specification  
**Status:** Revised Specification  
**Scope:** Contextual Object Properties, Property Composition, Editing, Persistence, and Scene Integration.

## 1. Purpose

The Object Properties Editor provides a contextual interface for inspecting and modifying the properties of objects in the active Scene.

Its content adapts dynamically according to the selected object's type, capabilities, and applicable restrictions.

The Editor is responsible for configuring object presentation and other supported object properties. It does not perform clinical processing, modify source data, or implement workflows belonging to specialized Editors.

**Core principle:**

Properties are determined by the object's type, extended by compatible capabilities, and constrained by applicable restrictions.

## 2. Architectural Responsibilities

| Component | Responsibility |
|---|---|
| Object Properties Editor | Presents and edits contextual object properties |
| Object Manager | Provides object selection and navigation |
| Scene | Maintains authoritative object state and metadata |
| Object Type Registry | Defines base properties for each object type |
| Capability Registry | Defines additional properties supported by capabilities |
| Property Definitions | Describe property metadata, constraints, and presentation |
| Application Commands | Represent property modifications |
| Application Services | Validate and coordinate property updates |
| Viewport | Provides the visual context for viewport-specific properties |

The Editor must not maintain an independent object model or duplicate authoritative Scene state.

Property changes must follow the existing application architecture:

**Editor → Command → Application Service → Scene**

## 3. Contextual Property Model

The available properties are determined through three complementary mechanisms.

### 3.1. Object Type

The Object Type establishes the object's fundamental properties and supported representation.

Examples:

- `ScalarVolume`
- `Image2D`
- `Mesh`

Each type defines its base property set and applicable property groups.

### 3.2. Capabilities

Capabilities extend the base property set when an object supports additional functionality.

Examples include:

- Color mapping.
- Opacity control.
- Surface display.
- Vertex color support.

A capability may introduce properties only when they are compatible with the object's fundamental type and representation.

### 3.3. Restrictions

Restrictions remove, disable, or constrain properties that are incompatible with the current object state or context.

Restrictions take precedence over capability extensions.

The resulting property set follows this conceptual rule:

**Object Type → Capability Extensions → Restrictions → Available Properties**

The Editor must not display generic property panels containing controls that are merely hidden or disabled without an applicable property definition.

## 4. Property Organization

Properties should be organized into reusable groups. Each Object Type declares which groups and properties are applicable.

Common groups may include:

- Visibility
- Opacity
- Color
- Color Mapping
- Display

Not every group applies to every object type.

### 4.1. Scalar Volume

The `ScalarVolume` context may expose:

| Group | Properties |
|---|---|
| Display | Visibility, Opacity |
| Window/Level | Window, Level |
| Threshold | Minimum and Maximum intensity |
| Color Mapping | Lookup Table (LUT) |

**Window/Level** controls the mapping of scalar intensity values to displayed brightness and contrast.

**Threshold** defines the visible intensity range. It is a display operation and must not be interpreted as segmentation or modification of voxel data.

**Lookup Table (LUT)** defines the color mapping applied to the volume.

These properties configure visualization only. They must not modify the original voxel data.

### 4.2. Image

Depending on its representation and capabilities, an `Image2D` object may expose:

- Visibility.
- Opacity.
- Window/Level, when applicable.
- Color Mapping, when supported.

### 4.3. Mesh

The `Mesh` context may expose:

| Group | Properties |
|---|---|
| Visibility | Visibility |
| Appearance | Color, Opacity |
| Display Mode | Surface, Wireframe, Points |
| Shading | Shading configuration |
| Surface Options | Edge Visibility, Backface Culling |

Color configuration must account for the available representation:

- **Uniform Color:** Applies one color to the entire object.
- **Vertex Colors:** Uses per-vertex color data when supported.

The final property catalog remains extensible and must reflect actual object capabilities.

## 5. Object Manager Integration

The Object Manager provides the selected object context to the Object Properties Editor.

This context includes, through established Scene read contracts:

- Object identity.
- Object Type.
- Clinical Classification.
- Available Capabilities.
- Applicable Restrictions.
- Relevant metadata.
- Current property values.

The Object Manager is responsible for object organization and selection. It is not the authoritative source of object state.

The Scene remains authoritative for object membership, classification, metadata, and persisted properties.

The Object Properties Editor must not:

- Parse original import files.
- Reconstruct object classification.
- Independently resolve object capabilities.
- Maintain a conflicting object record.
- Bypass Scene contracts when modifying properties.

## 6. Multi-Selection

The Editor must support simultaneous selection of multiple compatible objects.

When multiple objects are selected:

- Only properties supported by all selected objects are available for batch editing.
- Properties with different current values must indicate a mixed state.
- Properties unsupported by any selected object must be omitted or disabled.
- A batch operation must validate all targets before applying changes.

Batch modifications must be atomic from the application's perspective: either all selected objects are updated or none are.

A successful batch modification must generate a single logical undo operation.

## 7. Property Editing and State Updates

Property modifications must use the existing command and application service architecture.

The Editor may provide immediate visual feedback, but it must not independently commit authoritative state.

### 7.1. Continuous Controls

Continuous controls, such as sliders, must support real-time visual preview.

During interaction:

1. The Editor updates the visual preview.
2. Intermediate changes do not create individual undo entries.
3. The final value is submitted when the interaction ends.
4. One undo operation restores the value preceding the interaction.

Preview operations must use an appropriate transient update mechanism and must not bypass application-level coordination.

### 7.2. External State Changes

The Editor must remain synchronized with Scene state.

It must react to relevant application notifications, including:

- Selection changes.
- Object property modifications from other Editors.
- Object import or removal.
- Undo and redo operations.
- Changes to object capabilities or metadata.

The Scene remains authoritative. The Editor must refresh its presentation rather than maintain an independent persistent copy of object state.

## 8. Property Persistence

Property persistence must distinguish three scopes.

### 8.1. Object-Level Properties

Properties associated with the object itself.

Examples:

- Uniform color.
- Default presentation configuration.

These properties are associated with the object and persisted with its project representation.

### 8.2. Viewport-Level Properties

Properties associated with the presentation of an object in a specific viewport.

Examples:

- Window/Level.
- LUT.
- Threshold.
- Visibility.
- Opacity, when configured independently per viewport.

The same volume may have different display configurations in different viewports.

Viewport-specific properties must be persisted with the corresponding project view configuration.

### 8.3. Session-Level Properties

Temporary interaction preferences that do not belong to the object or persistent viewport configuration.

These may remain session-only unless explicitly designated for persistence.

The Editor must identify the applicable scope when presenting and modifying a property.

Display configuration must never alter the original imaging or geometric source data.

## 9. Property Definitions and Metadata

Properties must be defined declaratively rather than implemented as isolated controls specific to individual Editors.

A property definition should support:

| Metadata | Purpose |
|---|---|
| `id` | Stable property identifier |
| `label` | Display name |
| `description` | Explanation of the property |
| `data_type` | Property value type |
| `default` | Default value |
| `minimum` / `maximum` | Allowed numeric range |
| `unit` | Measurement unit, when applicable |
| `precision` | Numeric precision |
| `display_format` | Value presentation format |
| `dependencies` | Required properties or capabilities |
| `visibility_conditions` | Conditions for displaying the property |
| `validation_rules` | Constraints applied to modifications |
| `object_types` | Applicable Object Types |
| `required_capabilities` | Required capabilities |
| `persistence_scope` | Object, viewport, or session |
| `editable` | Whether the property can be modified |

This model allows the property catalog to evolve without accumulating object-specific conditions inside the Editor implementation.

## 10. Validation and Error Handling

Validation must occur at two levels.

**Interface validation**

Provides immediate feedback and prevents obviously invalid input.

**Application-level validation**

The Application Service and relevant domain contracts perform authoritative validation before committing changes.

For example:

- Threshold minimum must not exceed its maximum.
- Numeric values must respect declared limits.
- A property must be supported by every target in a batch operation.
- The requested value must be compatible with the object's representation and capabilities.

If an operation is rejected:

- The previous valid Scene state must remain unchanged.
- The Editor must restore the last accepted value.
- The user must receive appropriate feedback.
- The failure must be available to the application's diagnostic infrastructure.

The Editor must not assume that a requested change has been accepted before confirmation from the application layer.

## 11. Clinical and Imaging Context

The property model must distinguish different sources of object information.

| Concept | Responsibility |
|---|---|
| Object Type | Defines the fundamental object representation and base properties |
| Capabilities | Define additional supported functionality |
| Clinical Classification | Provides semantic and clinical context |
| Imaging Metadata | Describes technical acquisition and modality information |
| Restrictions | Constrain the properties available in a given context |

Clinical Classification must not be conflated with Imaging Metadata.

For example, CT and CBCT acquisition characteristics may influence available presets or visualization recommendations. However, modality information does not replace the object's type or clinical classification.

Presets may consider acquisition modality, calibration, and volume characteristics when those data are available.

## 12. Relationship with Other Editors

The Object Properties Editor and specialized Editors have distinct responsibilities.

### 12.1. Object Properties Editor

Provides contextual configuration of object properties.

For `ScalarVolume`, this includes:

- Window/Level.
- Opacity.
- Threshold.
- LUT.
- Visibility.

These controls define how the object is presented.

### 12.2. Tomography Editor

Provides functional workflows related to tomographic imaging.

Its responsibilities include:

- Current volume selection.
- 3D reconstruction.
- Panoramic reconstruction.
- Imaging processing tools.
- Export workflows.

It must not duplicate the display properties already provided by the Object Properties Editor.

The ScalarVolume property context is not a separate Editor. It is the contextual property configuration presented by the generic Object Properties Editor.

### 12.3. Other Specialized Editors

Specialized Editors may provide operations related to their respective domains, but must use the established application contracts when modifying shared object state.

## 13. Empty and Unsupported States

The Editor must handle the following conditions:

| Condition | Expected Behavior |
|---|---|
| No object selected | Display an empty selection state |
| Multiple objects selected | Display common properties and mixed values |
| Unsupported Object Type | Display an appropriate unsupported state |
| No editable properties | Indicate that no editable properties are available |
| Missing capability | Exclude properties requiring that capability |
| Restricted property | Hide or disable the property according to its restriction |
| Object removed | Clear the selection context and refresh the interface |

The Editor must not expose controls that cannot be executed through the application's supported contracts.

## 14. Architectural Invariants

The following rules are mandatory:

**Property composition**
- Object Type defines the base property set.
- Capabilities extend the property set only when compatible.
- Restrictions take precedence over capability extensions.
- Property availability must be derived from declarative definitions and current object context.

**State ownership**
- Scene is authoritative for object state and persisted properties.
- Object Manager provides selection and navigation, not independent object ownership.
- The Editor must not maintain conflicting object state.
- All committed modifications must follow application contracts.

**Editing**
- Property changes must use the command and application service architecture.
- Continuous interactions must support transient preview and consolidated undo.
- Multi-selection updates must be atomic.
- Validation must occur at the application level.

**Persistence**
- Object, viewport, and session scopes must remain distinct.
- Viewport-specific presentation must not be stored as an intrinsic object property.
- Display operations must not modify original source data.

**Separation of responsibilities**
- Object Properties Editor controls contextual properties.
- Tomography Editor implements functional imaging workflows.
- Geometry and Imaging remain independent of clinical classification.
- Specialized Editors must not duplicate generic object presentation controls.

## 15. Extensibility

The architecture must support new Object Types, Capabilities, Restrictions, property groups, and individual properties without requiring structural changes to the Object Properties Editor.

New property definitions should reuse existing groups and interaction patterns whenever applicable.

A new property implementation is required only when its behavior or validation cannot be represented through existing property contracts.

The property catalog must remain extensible as CranioZ introduces additional geometric, imaging, and clinical object types.

## 16. Architectural Summary

The Object Properties Editor is a generic, contextual Editor that presents and modifies properties according to the selected object's type, capabilities, and restrictions.

The Object Manager provides selection context, while the Scene remains authoritative for object state and metadata. Property changes are coordinated through application commands and services, with support for validation, multi-selection, undo/redo, and scope-aware persistence.

Its central responsibility is to configure how objects are presented and which supported properties are available, without taking ownership of clinical workflows or source-data processing.

**Object Properties Editor defines how an object is configured and presented. Specialized Editors define what operations can be performed with that object.**