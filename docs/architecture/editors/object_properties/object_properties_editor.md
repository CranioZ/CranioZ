# Object Properties Editor

## 1. Purpose and Scope

The Object Properties Editor provides contextual inspection and editing of properties associated with objects in the active workspace.

It adapts its content to the selected object, exposing relevant information and controls according to its Object Type, Capabilities, Restrictions, and available property definitions.

The editor does not own objects, geometry, materials, or presentation state. It provides a unified interface for accessing and editing properties through their respective application contracts.

Its responsibilities include:

- Displaying object information and metadata.
- Editing supported object properties.
- Managing object-level Material Assignments.
- Exposing relevant visibility and presentation controls.
- Supporting multi-selection and mixed property states.
- Providing contextual access to advanced display features.

The editor does not replace the Object Manager, Material Editor, Transform Editor, or specialized module editors.

## 2. Architectural Responsibilities

The Object Properties Editor is a generic Editor implemented through declarative property definitions and contextual composition.

Its architecture separates:

- **Object Type:** establishes the object's fundamental data structure and baseline properties.
- **Capabilities:** add supported operations and property groups.
- **Restrictions:** remove, disable, or constrain properties according to object state, context, or compatibility.
- **Property Definitions:** describe how properties are presented, validated, edited, and persisted.
- **Property Editor Components:** provide reusable controls for supported data types.

The editor must not contain object-specific business logic or directly manipulate infrastructure, repositories, renderers, or storage.

Property composition follows:

`Object Type + Capabilities + Restrictions → Available Property Definitions`

Restrictions take precedence over capabilities and default property availability.

## 3. Property Scope and Ownership

Property ownership depends on its semantic scope. The editor must not assume that all displayed properties belong to the Domain Object or Scene.

| Scope | Authority | Examples |
|---|---|---|
| Object | Domain Object / DomainObjectStore | Intrinsic metadata, clinical classification, material assignment |
| Scene | Scene and its presentation contracts | Scene membership, scene-specific visibility and display state |
| Viewport | Viewport Presentation State | View-specific visibility, slice display and rendering configuration |
| Session | Runtime interaction state | Temporary previews and transient editing state |

The application layer coordinates access and updates through the appropriate contracts.

The Object Properties Editor must not access Project Storage or persistence infrastructure directly.

## 4. Contextual Property Organization

Properties are organized into contextual groups. The groups available for an object depend on its type, capabilities, restrictions, and supported presentation contexts.

The following organization defines the conceptual groups, not a requirement that every object display every group.

### 4.1 Information

Provides read-only information about the object's data and geometry.

Common information may include:

- Data Type
- Source File
- Data Size
- Creation or import metadata

Geometry-dependent information may include:

- Surface Area
- Volume
- Number of Points
- Number of Cells
- Number of Point Scalars
- Number of Cell Scalars

Volume-dependent information may include:

- Dimensions
- Voxel Count
- Spacing
- Image Orientation
- Intensity Range

Information definitions must be specific to the underlying data type. Unsupported measurements must not be displayed as applicable properties.

These values describe the object and its data; they are not editable presentation settings.

### 4.2 Visibility

Controls whether and how an object is presented in the relevant context.

Possible properties include:

- Visibility
- Presentation Opacity
- View Assignment

Visibility and opacity are independent properties. An invisible object remains part of the scene and retains its data and assignments.

Presentation opacity is not a replacement for Material Opacity. When both apply:

`Effective Opacity = Material Opacity × Presentation Opacity`

The effective value is resolved by the presentation and rendering pipeline.

Visibility and presentation opacity must be persisted according to their actual scope.

### 4.3 Material

Provides access to the object's Material Assignment.

The group may expose:

- Assigned Material
- Material Preview
- Change Material
- Edit Material
- Remove Assignment

The Material Editor owns Material Definitions and their library operations. The Object Properties Editor manages assignments to the selected object.

Material Assignment belongs to the Domain Object, not the Scene. Consequently, the same object retains its material assignment when participating in multiple scenes.

Initially, one Material Definition is assigned to an object as a whole. Regional and element-level material assignments are outside the initial scope.

An object without an assignment is valid and uses the application's default appearance. A missing material reference is a distinct recoverable condition and must not be silently replaced.

Material suggestions derived from Semantic or Clinical Classification may be presented as advisory options. Tags must not influence material assignment.

### 4.4 Appearance

Provides display and rendering controls appropriate to the object's data type and rendering capabilities.

For Mesh and Surface objects, possible properties include:

- Representation: Surface, Wireframe, Points
- Visible Sides: Front, Back, All
- Edge Visibility
- Edge Color
- Point Size
- Line Width
- Lighting
- Interpolation
- Backface Offset

Advanced lighting parameters may include:

- Ambient
- Diffuse
- Specular
- Specular Power

These controls describe rendering behavior, not Material Definitions.

Material properties such as Base Color, Opacity, Roughness, and Metallic must remain in the Material System. The Appearance group may expose the assigned material preview and assignment controls, but must not duplicate material definitions or their properties.

Advanced renderer-specific parameters should remain optional and contextual rather than being exposed as mandatory controls for every mesh.

For other data types, Appearance must expose only compatible properties.

### 4.5 Slice Display

Controls how an object is represented in slice or sectional views when the object supports such presentation.

Possible properties include:

- Slice Visibility
- Slice Opacity
- Intersection Mode
- Intersection Line Width
- Intersection Color

These properties concern the representation of an object in a slice context. They do not modify the underlying geometry or image data.

Their persistence scope depends on whether the setting applies to the Scene or to an individual Viewport.

### 4.6 Scalars

Provides visualization controls for scalar attributes associated with supported data.

Possible properties include:

- Scalar Visibility
- Active Scalar
- Color Table
- Scalar Range Mode
- Displayed Range
- Threshold

Scalar attributes may be associated with points, cells, or other supported data structures.

Potential applications include:

- Surface distance maps.
- Geometric displacement.
- Deformation fields.
- Bone thickness maps.
- Simulation results.

The scalar data belongs to the underlying object. Selection of the active scalar, color mapping, displayed range, and visualization settings belongs to the relevant presentation state.

Threshold controls in this group must not be confused with image intensity thresholding or operations that modify source data. Any data-processing operation belongs to its corresponding application or module workflow.

### 4.7 Clipping

Provides access to clipping configurations when supported by the object's presentation capabilities.

Possible controls include:

- Clipping Enablement
- Clip Reference
- Cap Visibility
- Cap Opacity
- Outline Visibility
- Keep Only Whole Cells
- Clipping Operation, such as Union or Intersection

Clipping may depend on external references, clipping objects, planes, or viewport-specific configurations.

The editor may expose contextual controls, but the clipping subsystem owns clipping behavior, relationships, and processing. The editor must not implement clipping logic itself.

### 4.8 Advanced

Contains less frequently used or specialized properties that should not complicate the primary editing workflow.

Examples include:

- Advanced Lighting Parameters
- Backface Rendering Options
- Specialized Display Parameters
- Additional renderer-specific controls

Advanced properties remain subject to the same scope, ownership, validation, and capability rules as other properties.

The Advanced group must not become a general-purpose container for unrelated settings.

## 5. Object Manager and Scene Integration

The Object Manager provides object discovery, hierarchy navigation, selection, and contextual information.

It is not the authority for object identity, intrinsic data, or property persistence.

The Object Properties Editor receives the current selection through application-level contracts and resolves the corresponding property definitions.

Scene membership and scene-specific presentation state are obtained from the Scene subsystem. Intrinsic object properties are obtained from the Domain Object subsystem.

The editor must remain independent of its Workspace location and must not assume that the selected object belongs exclusively to one Scene.

## 6. Property Definitions and Composition

Property definitions describe the properties available to the editor independently of their visual controls.

A definition may contain:

- `id`
- `label`
- `description`
- `data_type`
- `default`
- `minimum`
- `maximum`
- `step`
- `unit`
- `precision`
- `display_format`
- `dependencies`
- `visibility_conditions`
- `validation_rules`
- `object_types`
- `required_capabilities`
- `restrictions`
- `persistence_scope`
- `editable`
- `editor_hint`

Not every field is required for every property.

Definitions must remain declarative and reusable. Editor components interpret the definitions and provide the appropriate interaction.

Property composition must consider compatibility, dependencies, restrictions, and current application context.

The editor must not infer support solely from the object's data type when a capability or explicit property definition is required.

## 7. Property Editing and State Updates

Property editing follows an application-mediated update flow:

1. The editor reads the current property state.
2. The user changes a property through its corresponding control.
3. The editor submits the requested update through an application contract.
4. The application validates and applies the change through the appropriate authority.
5. The accepted state is reflected in the editor and affected presentation components.

The editor must not assume that a requested update has been accepted.

### Continuous Controls

Sliders and other continuous controls may use transient preview updates during interaction.

The final accepted value should be committed when the interaction ends, producing one logical undo operation.

If the update is rejected, the editor must restore the last accepted state.

Transient previews must not be confused with persistent domain changes.

### Undo and Redo

Property updates must integrate with the application's undo/redo mechanism.

A logical user operation should produce a coherent undo entry, regardless of how many intermediate preview updates occurred.

The responsible subsystem determines the operation's actual mutation and persistence semantics.

## 8. Multi-Selection

When multiple objects are selected, the editor exposes the intersection of properties supported by all selected objects.

The editor must support:

- Common property presentation.
- Mixed-value indication.
- Batch editing when supported.
- Validation across all affected objects.
- Atomic application of batch updates.

Properties that are incompatible or unsupported for part of the selection must not be presented as universally editable.

Material Assignment may be exposed for multi-selection when all selected objects support the operation. Mixed assignments must be represented explicitly.

A batch update must be treated as one logical operation where supported by the application layer.

## 9. Validation and Error Handling

Property definitions may provide constraints for presentation and preliminary validation. However, application-level validation remains authoritative.

The editor must handle:

- Unsupported properties.
- Invalid values.
- Missing dependencies.
- Capability changes.
- Restrictions introduced by object state.
- Rejected updates.
- Unavailable presentation contexts.
- Missing or unresolved references.

When an update fails, the editor must preserve the last accepted state and provide an understandable indication of the failure.

The editor must not silently discard unsupported or unresolved data.

## 10. Property Persistence

Persistence follows property ownership and scope.

- Object properties persist through the Domain Object and Project persistence boundaries.
- Scene properties persist as part of the corresponding Scene state.
- Viewport properties persist according to the Viewport Presentation State contract.
- Session properties remain transient unless explicitly promoted to a persistent scope.

The Object Properties Editor does not own persistence and must not access Project Storage directly.

Project lifecycle and persistence coordination remain responsibilities of the Project Management subsystem. The Project Repository remains the authoritative persistence abstraction.

## 11. Relationship with Other Editors and Subsystems

### Object Manager

Provides selection, navigation, and object context. It does not own object properties.

### Material Editor

Manages Material Definitions and the Material Library. The Object Properties Editor manages Material Assignments.

### Transform Editor

Manages object transformations through its own editing workflow. Transform controls are not part of the Object Properties Editor.

### Tomography Editor

Provides imaging workflows such as reconstruction, processing, panoramic reconstruction, and export.

Volume presentation controls such as Window/Level, Threshold, Lookup Table, and visibility may be exposed in the Object Properties Editor when appropriate. These controls must not modify source voxel data unless an explicit processing operation is invoked.

### Scene and Viewport Systems

Own scene organization and viewport-specific presentation state. The Object Properties Editor accesses their properties through application contracts.

### Rendering System

Consumes visual and presentation properties. It does not own Domain Objects, Material Definitions, or the editor's property model.

### Specialized Modules

Modules may contribute contextual property definitions or capabilities when appropriate. They remain responsible for their own clinical and operational workflows.

## 12. Empty and Unsupported States

The editor must provide clear states when:

- No object is selected.
- Multiple objects have no common editable properties.
- The selected object does not support a property group.
- A required capability is unavailable.
- A presentation context is not active.
- A referenced resource is missing.

Unsupported groups should be hidden or explicitly indicated according to the interaction context. The editor must not display inactive controls without explaining their unavailability.

## 13. Architectural Invariants

1. The Object Properties Editor is an interface, not an authority over object data or persistence.
2. Property ownership is determined by scope.
3. Domain Objects own intrinsic data, intrinsic metadata, and Material Assignments.
4. Scene owns scene membership and scene-specific organization and state.
5. Viewport Presentation State owns viewport-specific presentation settings.
6. Session state is transient unless explicitly persisted through an appropriate contract.
7. Property availability is contextual and derived from Object Type, Capabilities, Restrictions, and application context.
8. Restrictions take precedence over default availability and capabilities.
9. Material Definitions belong to the Material System; assignments belong to Domain Objects.
10. Tags are organizational metadata and do not determine material assignment, clinical classification, or capabilities.
11. The editor must not duplicate specialized workflows or renderer responsibilities.
12. Application-level validation and accepted state are authoritative.
13. Persistence is coordinated through the Project persistence boundary, not by the editor.
14. Multi-selection updates must preserve compatibility and consistency.

## 14. Extensibility

The architecture must allow new object types, capabilities, property definitions, and presentation contexts without requiring structural changes to the editor.

Future extensions may include:

- Additional geometry and imaging properties.
- Advanced scalar visualization.
- Specialized rendering controls.
- Clipping workflows and related presentation features.
- Additional object-level and scene-level properties.
- Contextual properties contributed by specialized modules.

Regional properties, deformation constraints, and element-level material assignments are separate architectural concerns. Their future introduction must not be assumed by the initial Object Properties Editor implementation.

New property groups must follow the same principles of explicit ownership, declarative composition, application-mediated updates, validation, and scope-aware persistence.