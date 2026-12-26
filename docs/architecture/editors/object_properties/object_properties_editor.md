# Object Properties Editor — Architectural Specification

## 1. Purpose and Scope

The Object Properties Editor provides contextual inspection and editing of properties associated with objects and their active Scene instances in the current workspace context.

It adapts its content to the current selection, exposing relevant information and controls according to:

- Object Type.
- Resolved Capabilities.
- Available Property Definitions.
- Current object and Scene instance state.
- Applicable Restrictions.
- Active Scene and Viewport context.

The editor does not own objects, geometry, materials, Scene state, or presentation state. It provides a unified interface for accessing and editing properties through their respective application contracts.

Its responsibilities include:

- Displaying object information and metadata.
- Editing supported object properties.
- Editing supported Scene instance properties.
- Managing object-level Material Assignments.
- Exposing relevant visibility and presentation controls.
- Supporting multi-selection and mixed property states.
- Providing contextual access to advanced display features.
- Indicating when a property is unavailable, restricted, or not editable in the current context.

The editor does not replace the Object Manager, Material Editor, Transform Editor, or specialized module editors.

## 2. Architectural Responsibilities

The Object Properties Editor is a generic Editor implemented through declarative Property Definitions and contextual composition.

Its architecture separates:

- **Object Type:** establishes the object's fundamental data structure and baseline characteristics.
- **Properties:** represent typed characteristics and configurable states associated with an object, Scene instance, or presentation context.
- **Capabilities:** describe operations and interactions supported by an object in a given context.
- **Restrictions:** constrain the availability or execution of operations and property updates.
- **Property Definitions:** describe how properties are presented, validated, edited, and associated with their persistence scope.
- **Property Editor Components:** provide reusable controls for supported data types.
- **Application Contracts:** mediate access to the authoritative subsystem responsible for each property.

Property composition follows:

`Object Type + Properties + Resolved Capabilities + Restrictions + Application Context → Available Property Definitions`

The composition process must distinguish between:

1. A property that does not apply to the selected object.
2. A property that applies but is unavailable because a required capability or context is missing.
3. A property that applies but is currently restricted.
4. A property that is available for inspection but not editable.
5. A property that is editable in the current context.

Restrictions take precedence over editability and operation availability. However, a restriction does not necessarily remove the underlying capability.

For example, an object may support transformation while its Scene instance has `TransformLock` enabled. The transformation capability remains valid, but the operation is not authorized in that instance's current state.

The editor must not contain object-specific business logic or directly manipulate infrastructure, repositories, renderers, or storage.

## 3. Property Model and Scope

Properties represent typed characteristics or configurable states. They are not interchangeable with Tags or Capabilities.

The editor must resolve property ownership according to semantic scope rather than assuming that every displayed property belongs to the Domain Object.

### 3.1 Property Categories

Properties may describe:

- **Intrinsic Characteristics:** characteristics inherent to the object or its underlying data.
- **Object Configuration:** configurable characteristics belonging to the Domain Object.
- **Scene Instance State:** configuration associated with an object's participation in a particular Scene.
- **Presentation State:** configuration associated with the representation of an object in a Viewport.
- **Session State:** temporary state used during an active interaction or workflow.

These categories describe semantic ownership and lifecycle. They do not require separate property systems or registries.

### 3.2 Property Scope and Authority

| Scope | Authority | Examples |
|---|---|---|
| Object | Domain Object / DomainObjectStore | Intrinsic metadata, clinical classification, Material Assignment, object-level configuration |
| Scene Instance | Scene and its instance-state contracts | Transform Lock, Solid Behavior, scene-specific visibility, presentation overrides, Pivot Configuration |
| Viewport | Viewport Presentation State | View-specific visibility, slice display, viewport rendering configuration |
| Session | Runtime interaction state | Temporary previews, transient editing state |

A property definition must identify its actual ownership and persistence scope.

The same Domain Object may participate in multiple Scenes. Consequently, its Object properties remain associated with the Domain Object, while Scene Instance properties may differ between its Scene instances.

For example:

- A Material Assignment belongs to the Domain Object.
- A Transform Lock may differ between two Scene instances of the same object.
- Visibility may differ between Scenes or Viewports, depending on its scope.
- A temporary transformation preview belongs to the active interaction session.

### 3.3 Property Scope Resolution

When a property is displayed, the editor must resolve the appropriate target.

For Object properties, the target is the selected Domain Object.

For Scene Instance properties, the target is the selected object's instance in the active Scene context.

For Viewport properties, the target is the relevant object presentation in the active Viewport context.

For Session properties, the target is the active interaction or workflow.

If the required context is unavailable, the editor must not silently substitute another scope.

The application layer coordinates access and updates through the appropriate contracts.

## 4. Contextual Property Organization

Properties are organized into contextual groups. The groups available for an object depend on its type, properties, resolved capabilities, restrictions, and supported presentation contexts.

The following organization defines conceptual groups, not a requirement that every object display every group.

### 4.1 Information

Provides read-only information about the object's data and geometry.

Common information may include:

- Data Type
- Source File
- Data Size
- Creation or Import Metadata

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

These values describe the object and its data. They are not editable presentation settings.

### 4.2 Visibility

Controls whether and how an object is presented in the relevant context.

Possible properties include:

- Visibility
- Presentation Opacity
- View Assignment, when supported by the relevant Scene or Viewport contract.

Visibility and opacity are independent properties. An invisible object remains part of the Scene and retains its data, hierarchy, relationships, and assignments.

Presentation opacity is not a replacement for Material Opacity.

When both apply:

`Effective Opacity = Material Opacity × Presentation Opacity`

The effective value is resolved by the presentation and rendering pipeline.

Visibility and presentation opacity must be associated with their actual scope. A Scene-level visibility setting must not be confused with a Viewport-specific visibility override.

### 4.3 Material

Provides access to the object's Material Assignment.

The group may expose:

- Assigned Material
- Material Preview
- Change Material
- Edit Material
- Remove Assignment

The Material Editor owns Material Definitions and their library operations. The Object Properties Editor manages assignments to the selected Domain Object.

Material Assignment belongs to the Domain Object, not the Scene Instance. Consequently, the same object retains its Material Assignment when participating in multiple Scenes.

Initially, one Material Definition is assigned to an object as a whole. Regional and element-level material assignments are outside the initial scope.

An object without an assignment is valid and uses the application's default appearance. A missing material reference is a distinct recoverable condition and must not be silently replaced.

Material suggestions derived from Semantic or Clinical Classification may be presented as advisory options. Tags must not determine material assignment.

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

Material properties such as Base Color, Opacity, Roughness, and Metallic remain in the Material System. The Appearance group may expose the assigned material preview and assignment controls, but must not duplicate Material Definitions or their properties.

Appearance settings must be assigned to the appropriate scope:

- Material characteristics belong to the Material Definition.
- Object-level configuration belongs to the Domain Object when it represents an intrinsic or object-wide setting.
- Scene-specific display overrides belong to the Scene Instance.
- Viewport-specific rendering settings belong to the Viewport Presentation State.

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

Their persistence scope depends on whether the setting applies to the Scene Instance or to an individual Viewport.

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

Clipping may depend on external references, clipping objects, planes, or Viewport-specific configurations.

The editor may expose contextual controls, but the clipping subsystem owns clipping behavior, relationships, and processing. The editor must not implement clipping logic itself.

Clipping configuration must be associated with its actual owner and persistence scope. The editor must not assume that every clipping configuration is an intrinsic property of the Domain Object.

### 4.8 Advanced

Contains less frequently used or specialized properties that should not complicate the primary editing workflow.

Examples include:

- Advanced Lighting Parameters
- Backface Rendering Options
- Specialized Display Parameters
- Additional Renderer-Specific Controls

Advanced properties remain subject to the same ownership, scope, validation, and capability rules as other properties.

The Advanced group must not become a general-purpose container for unrelated settings.

## 5. Object Manager and Scene Integration

The Object Manager provides object discovery, hierarchy navigation, selection, and contextual information.

It is not the authority for object identity, intrinsic data, or property persistence.

The Object Properties Editor receives the current selection through application-level contracts and resolves the corresponding property definitions.

Scene membership, Scene Instance state, and Scene-specific presentation state are obtained from the Scene subsystem.

Intrinsic object properties are obtained from the Domain Object subsystem.

The editor must remain independent of its Workspace location and must not assume that the selected object belongs exclusively to one Scene.

When the same Domain Object participates in multiple Scenes, the editor must use the active Scene context to resolve Scene Instance properties. It must not modify another Scene instance unintentionally.

If the current selection cannot be associated with a unique Scene Instance context, Scene-scoped properties must be presented as unavailable or read-only until the appropriate context is established.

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

### 6.1 Property Definition and Property Value

A Property Definition describes the property itself, including its data type, constraints, presentation hints, and ownership scope.

A Property Value represents the actual value associated with a specific target.

The definition must not be confused with the value stored by the authoritative subsystem.

For example:

- `TransformLock` defines a Boolean Scene Instance property.
- Its value indicates whether transformation is currently locked for a particular Scene Instance.
- The definition does not itself authorize or execute transformations.

### 6.2 Composition Rules

Property composition must consider:

- Object Type compatibility.
- Property ownership and scope.
- Required Capabilities.
- Dependencies.
- Restrictions.
- Current application context.
- Current target state.
- Editability and validation requirements.

The editor must not infer support solely from the object's data type when a capability or explicit Property Definition is required.

A property may be displayed even when the corresponding operation is restricted, provided that displaying its state is useful and permitted.

For example, a locked object may expose `TransformLock` and its current value, while transformation controls remain unavailable.

### 6.3 Property Definitions and Registries

Property Definitions may be provided by core application components, object types, or specialized modules.

A dedicated Property Registry is not an architectural requirement for the initial implementation.

Definitions and validation may be handled through existing composition mechanisms until dynamic registration, discovery, or extension requirements justify a dedicated registry.

The editor must not introduce a separate registry solely to store property values.

## 7. Property Editing and State Updates

Property editing follows an application-mediated update flow:

1. The editor resolves the selected target and property scope.
2. The editor reads the current property state through the appropriate application contract.
3. The user changes a property through its corresponding control.
4. The editor submits the requested update through an application contract.
5. The application validates the request and applies the change through the appropriate authority.
6. The accepted state is reflected in the editor and affected presentation components.

The editor must not assume that a requested update has been accepted.

The update target must be explicit. An Object property update must not accidentally modify a Scene Instance property, and vice versa.

### 7.1 Continuous Controls

Sliders and other continuous controls may use transient preview updates during interaction.

The final accepted value should be committed when the interaction ends, producing one logical undo operation.

If the update is rejected, the editor must restore the last accepted state.

Transient previews must not be confused with persistent domain changes.

The responsible subsystem determines whether preview updates modify temporary presentation state or apply reversible changes to an authoritative state.

### 7.2 Undo and Redo

Property updates must integrate with the application's undo/redo mechanism.

A logical user operation should produce a coherent undo entry, regardless of how many intermediate preview updates occurred.

The responsible subsystem determines the operation's actual mutation and persistence semantics.

Undo operations must target the same property scope and instance that were modified by the original operation.

## 8. Multi-Selection

When multiple objects are selected, the editor exposes properties compatible with the selected objects and the active editing context.

The editor must support:

- Common property presentation.
- Mixed-value indication.
- Batch editing when supported.
- Validation across all affected targets.
- Atomic application of batch updates when guaranteed by the application contract.

The editor must not assume that properties with identical identifiers necessarily have identical ownership scopes or editing semantics.

A property may be common to multiple selected objects but still be unavailable for batch editing because:

- The selected objects belong to different Scene contexts.
- Their property scopes differ.
- Their capabilities or restrictions differ.
- Their values require incompatible validation.
- The relevant application contract does not support batch updates.

Properties that are incompatible or unsupported for part of the selection must not be presented as universally editable.

### 8.1 Mixed Values

When selected targets have different values for a common property, the editor must represent the state explicitly as `Mixed`.

The editor must distinguish between:

- A common property with different values.
- A property unavailable for some selected objects.
- A property restricted for some selected objects.
- A property with unresolved or missing values.

The editor must not silently replace mixed values with a default or arbitrary selected-object value.

### 8.2 Material Assignment

Material Assignment may be exposed for multi-selection when all selected Domain Objects support the operation.

Mixed assignments must be represented explicitly.

Applying a Material Definition to multiple objects must use the Material Assignment application contract and follow its validation and undo semantics.

### 8.3 Batch Updates

A batch update must be treated as one logical operation where supported by the application layer.

The application contract determines whether the operation is atomic.

If an atomic update cannot be guaranteed, the editor must not present the operation as atomic. The application must provide a clear result identifying successful and rejected targets.

## 9. Validation and Error Handling

Property Definitions may provide constraints for presentation and preliminary validation. However, application-level validation remains authoritative.

The editor must handle:

- Unsupported properties.
- Invalid values.
- Missing dependencies.
- Capability changes.
- Restrictions introduced by object or Scene Instance state.
- Rejected updates.
- Unavailable presentation contexts.
- Missing or unresolved references.
- Ambiguous property ownership or target context.
- Incompatible multi-selection targets.

When an update fails, the editor must preserve the last accepted state and provide an understandable indication of the failure.

The editor must not silently discard unsupported or unresolved data.

A property that is temporarily unavailable must not be interpreted as absent from the underlying object or its authoritative state.

## 10. Property Persistence

Persistence follows property ownership and scope.

- Object properties persist through the Domain Object and Project persistence boundaries.
- Scene Instance properties persist as part of the corresponding Scene state.
- Viewport properties persist according to the Viewport Presentation State contract.
- Session properties remain transient unless explicitly promoted to a persistent scope.

The Object Properties Editor does not own persistence and must not access Project Storage directly.

Project lifecycle and persistence coordination remain responsibilities of the Project Management subsystem. The Project Repository remains the authoritative persistence abstraction.

The persistence implementation must preserve the distinction between a shared Domain Object and its potentially different Scene Instances.

A Scene Instance property must not be serialized as an intrinsic Domain Object property merely because the Object Properties Editor exposes it alongside Object properties.

## 11. Relationship with Other Editors and Subsystems

### Object Manager

Provides selection, navigation, and object context. It does not own object properties or their persistence.

### Material Editor

Manages Material Definitions and the Material Library. The Object Properties Editor manages Material Assignments.

### Transform Editor

Manages object transformations through its own editing workflow. Transform controls are not part of the Object Properties Editor.

Properties such as `TransformLock` may be exposed by the Object Properties Editor when their ownership and scope are appropriate. The Transform Editor and other transformation entry points must respect the same authoritative restriction.

### Tomography Editor

Provides imaging workflows such as reconstruction, processing, panoramic reconstruction, and export.

Volume presentation controls such as Window/Level, Threshold, Lookup Table, and visibility may be exposed in the Object Properties Editor when appropriate.

These controls must not modify source voxel data unless an explicit processing operation is invoked.

### Scene System

Owns Scene organization, membership, hierarchy, Scene Instance state, and Scene-specific configuration.

The Object Properties Editor accesses Scene-scoped properties through application contracts.

### Viewport System

Owns Viewport-specific presentation state and view-dependent configuration.

The editor may expose relevant Viewport properties when the active context supports them, but must not become the authority for Viewport state.

### Rendering System

Consumes visual and presentation properties. It does not own Domain Objects, Material Definitions, or the editor's property model.

### Specialized Modules

Modules may contribute contextual Property Definitions or Capabilities when appropriate.

They remain responsible for their own clinical and operational workflows. The Object Properties Editor may expose supported properties but must not replace specialized module workflows.

## 12. Empty and Unsupported States

The editor must provide clear states when:

- No object is selected.
- Multiple objects have no common editable properties.
- The selected object does not support a property group.
- A required capability is unavailable.
- A property is restricted in the current state.
- A required Scene or Viewport context is not active.
- A Scene Instance cannot be resolved unambiguously.
- A referenced resource is missing.

Unsupported groups should be hidden or explicitly indicated according to the interaction context.

The editor must not display inactive controls without explaining their unavailability.

A restricted property should remain distinguishable from a property that does not apply to the object.

## 13. Architectural Invariants

1. The Object Properties Editor is an interface, not an authority over object data, Scene state, presentation state, or persistence.
2. Property ownership is determined by semantic scope.
3. Domain Objects own intrinsic data, intrinsic metadata, object-level configuration, and Material Assignments.
4. Scene owns Scene membership, hierarchy, Scene Instance state, and Scene-specific configuration.
5. Viewport Presentation State owns Viewport-specific presentation settings.
6. Session state is transient unless explicitly persisted through an appropriate contract.
7. Property availability is contextual and derived from Object Type, Property Definitions, Capabilities, Restrictions, and application context.
8. Restrictions constrain availability or execution but do not necessarily remove the underlying Capability.
9. Capability does not imply authorization to execute an operation.
10. Material Definitions belong to the Material System; assignments belong to Domain Objects.
11. Tags are organizational labels and do not determine behavior, Material Assignment, clinical classification, or Capabilities.
12. Property Definitions describe properties; Property Values belong to their respective authoritative targets.
13. The same Domain Object may have different Scene Instance properties in different Scenes.
14. The editor must not duplicate specialized workflows or renderer responsibilities.
15. Application-level validation and accepted state are authoritative.
16. Persistence is coordinated through the appropriate Project persistence boundary, not by the editor.
17. Multi-selection updates must preserve compatibility, scope, and consistency.
18. The editor must never modify a property target implicitly when its ownership or context is ambiguous.

## 14. Extensibility

The architecture must allow new object types, capabilities, Property Definitions, and presentation contexts without requiring structural changes to the editor.

Future extensions may include:

- Additional geometry and imaging properties.
- Advanced scalar visualization.
- Specialized rendering controls.
- Clipping workflows and related presentation features.
- Additional object-level and Scene Instance properties.
- Contextual properties contributed by specialized modules.
- Additional Viewport-specific presentation controls.

Regional properties, deformation constraints, and element-level Material Assignments are separate architectural concerns. Their future introduction must not be assumed by the initial Object Properties Editor implementation.

New property groups must follow the same principles of explicit ownership, declarative composition, application-mediated updates, validation, and scope-aware persistence.

## 15. Relationship with the Object Model

The Object Properties Editor must follow the conceptual distinctions established by the Object Model.

### 15.1 Properties

Properties represent typed characteristics and configurable states. They may belong to the Domain Object or to another explicitly defined scope, such as a Scene Instance or Viewport.

The editor exposes these properties according to their ownership and context.

### 15.2 Capabilities

Capabilities describe operations supported by an object in a given context.

The editor may use resolved Capabilities to determine which property groups and controls are relevant. However, it must not treat Capabilities as authorization to execute an operation.

### 15.3 Restrictions

Restrictions constrain operations or property updates according to the current state and context.

A restriction may make a property read-only, disable an operation, or prevent an update. It does not necessarily remove the corresponding Capability.

### 15.4 Tags

Tags are organizational labels used for classification, filtering, and discovery.

They must not be used as substitutes for typed Properties, Capabilities, or Restrictions.

Tags must not directly determine property ownership, editing behavior, or persistence.

### 15.5 Architectural Boundary

The Object Properties Editor consumes the Object Model and the relevant Scene and presentation contracts. It does not redefine the Object Model or introduce a competing property ownership system.

Its property composition mechanism must remain compatible with the distinction between:

`Domain Object → Intrinsic Data, Semantic, Components, Properties, Capabilities, Tags`

and:

`Scene Instance → Scene-specific State and Configuration`

Viewport and Session presentation state remain separate contextual concerns.