# Transform Editor — Architectural Specification

**Status:** Draft Specification  
**Scope:** Scene Object Transformations and Spatial Manipulation

## 1. Purpose

The **Transform Editor** provides a numerical interface for inspecting and modifying the spatial transforms of objects in the active Scene.

It is hosted in the Right Area and operates on the current selection.

Its responsibilities are to:

- Display object position and orientation.
- Edit spatial transforms numerically.
- Support individual and multiple-object transformations.
- Present Local and Scene coordinate values.
- Reflect committed changes and active previews.
- Dispatch transformation Commands through the Application layer.

The Transform Editor does not own transforms, implement geometric operations, or modify the Scene directly.

## 2. Architectural Position

| Component | Responsibility |
|---|---|
| Scene | Owns Scene-specific object transforms and spatial hierarchy |
| SelectionContext | Provides the current application selection and primary object |
| Transform Editor | Presents and edits transform values |
| Tool System | Provides interactive spatial manipulation |
| CommandDispatcher | Dispatches transformation Commands |
| CommandHandler | Validates and executes transformations |
| Application Core | Coordinates transactions, Undo/Redo, and events |
| Rendering Adapter | Reflects temporary previews and committed spatial state |

The Editor receives its dependencies through the appropriate Editor and Application contexts.

It must not access CommandHandlers, CommandBus, transaction infrastructure, or rendering actors directly.

All persistent transformations must follow the Command architecture.

## 3. Transform Model

The Scene maintains the spatial transform of each member relative to its parent or, for root members, relative to the Scene coordinate system.

The transform is contextual: the same Domain Object may have different transforms in different Scenes.

The initial Transform Editor supports **rigid transformations**:

- Translation.
- Rotation.

A rigid transformation preserves distances, angles, and topology.

The Scene remains the authority for the validated domain-level transform representation. The Editor uses presentation values and must not impose a particular internal geometry implementation.

### 3.1 Translation

Translation represents the spatial displacement of an object in the selected reference frame.

The Editor displays three components:

- X
- Y
- Z

Values are presented in millimetres (mm).

### 3.2 Rotation

Rotation represents the object's orientation relative to the selected reference frame.

The Editor displays three angular components:

- X
- Y
- Z

Values are presented in degrees.

The UI representation is independent of the internal rotation representation. The domain may use quaternions or another validated representation.

The Euler convention, including axis order, intrinsic or extrinsic interpretation, and composition convention, must be defined by the Geometry architecture. The Editor must use that convention consistently and must not define an independent rotation model.

For display:

- Angular values are normalized to [-180°, 180°).
- Input values outside this interval are accepted and normalized upon confirmation.
- Equivalent Euler representations must preserve the same orientation.
- The UI must not imply that Euler components provide a globally continuous or singularity-free representation.

Gimbal lock and equivalent angular representations are limitations of Euler presentation, not of the underlying orientation.

## 4. Selection Context

The Transform Editor operates on the current SelectionContext.

Selection is Application/UI state and is not stored in the Scene Core.

The Editor distinguishes:

| Condition | Behavior |
|---|---|
| No selection | Display an empty state |
| Selection without transformable objects | Display an unavailable state |
| One transformable object | Display individual transform controls |
| Multiple transformable objects | Display group transformation controls |

The Editor must distinguish an empty selection from a selection containing objects that do not expose editable transforms.

### 4.1 Primary Object

The SelectionContext identifies a **primary object** within a multiple selection.

The primary object is the explicitly active object in the selection model, not an object inferred from display order or hierarchy.

It provides a stable reference for object-specific inspection and future pivot options.

The primary object does not receive special transformation treatment in the initial group operation model.

### 4.2 Multiple Selection

Multiple selection uses a group transformation model.

The Editor distinguishes between:

- **Transform summary:** read-only information about the selected objects' current transforms.
- **Group operation controls:** inputs defining the transformation to apply to the selection.

The summary displays identical values when the selected objects share the same corresponding value. Otherwise, it displays `Mixed`.

Mixed values must never be represented as zero or another misleading numeric value.

Group operation controls represent transformation deltas, not absolute object transforms.

For example:

- Translation X = `10 mm` means move the group by +10 mm along Scene X.
- Rotation Z = `10°` means rotate the group by +10° around Scene Z.

The group controls use zero as the neutral delta. They do not display an absolute group position or orientation.

This distinction avoids ambiguity when selected objects have different transforms.

### 4.3 Group Transformation Semantics

The initial group transformation model is:

- Translation applies a common displacement to the group.
- Rotation is applied around a shared group pivot.
- Individual object transforms remain distinct.
- Relative spatial arrangement is preserved.
- One group operation produces one logical Command.

Group transformations are expressed in Scene coordinates, independently of the individual objects' local reference frames.

### 4.4 Selection Hierarchy

When multiple selected objects belong to the same hierarchy, the Editor must avoid applying the same group delta more than once through parent-child composition.

Only **selected hierarchy roots** are directly transformed.

A selected object is a transformation root when none of its ancestors is also selected.

For example:

```text
Scene
└── Mandible [selected]
    ├── Left Segment [selected]
    └── Right Segment
```

Only Mandible receives the direct group transformation. Left Segment follows through hierarchy composition.

For disjoint selected branches, each selected hierarchy root receives the same group operation.

This rule prevents selected descendants from receiving the same transformation both directly and through an ancestor.

The Application layer must resolve the effective transformation targets before execution.

## 5. Reference Frames

The Transform Editor supports two reference frames for individual object editing:

- **Local:** the object's transform relative to its spatial parent.
- **Scene:** the object's transform relative to the Scene coordinate system.

Local is the default reference frame for individual object editing.

Scene coordinates are available as an explicit alternative.

Switching reference frames changes the presentation and interpretation of values, not the underlying Scene state.

### 5.1 Transform Composition

The Scene defines the hierarchy composition:

\[
T_{\text{scene,child}} =
T_{\text{scene,parent}} \cdot T_{\text{parent,child}}
\]

For deeper hierarchies, the global transform is obtained by composing the transforms along the parent chain.

When the user edits an object in Scene coordinates, the Application layer or corresponding Scene domain operation must convert the requested global transform into the appropriate local transform.

The stored transform remains relative to the object's spatial parent.

The Editor must not perform this conversion independently or persist global transforms as substitutes for local Scene state.

### 5.2 Group Reference Frame

Group operations always use the Scene coordinate system.

This rule is independent of the Local default for individual object editing.

It provides consistent group behavior even when selected objects have different parents and local coordinate orientations.

### 5.3 Parent-Child Behavior

When a parent is transformed:

- Its local transform changes.
- Descendants retain their own local transforms.
- Descendants follow the parent in Scene coordinates through transform composition.
- The Editor does not independently modify descendant transforms.

Changing an object's parent is a separate hierarchy operation and must preserve transform consistency according to the Scene specification.

## 6. Group Pivot

The initial group pivot is the center of the combined selection bounding box, calculated in Scene coordinates.

The pivot is an operation-level reference, not a persistent modification of each object's origin or transform.

The pivot must be computed from the effective transformation targets, avoiding duplicate contribution from selected descendants whose selected ancestors are already included.

The pivot calculation and its handling of missing or degenerate bounds must be validated by the Application layer.

A future extension may provide alternative pivot modes, including:

- Primary object origin.
- Individual object origins.
- User-defined reference point.

These modes must not alter the persistent object transforms merely by changing the pivot.

## 7. Transform Controls

The initial Editor provides:

| Group | Properties | Unit |
|---|---|---|
| Position | X, Y, Z | mm |
| Rotation | X, Y, Z | degrees |
| Reference Frame | Local / Scene | — |

The Editor may provide numeric fields, increment/decrement controls, and draggable numeric fields (scrub controls).

### 7.1 Individual and Group Controls

Individual editing presents the object's transform values in the selected reference frame. Inputs represent absolute target values.

Group editing presents operation deltas. Inputs represent the displacement or incremental rotation to apply to the group.

The UI must make this distinction explicit through labels and control grouping.

The group summary remains separate from the delta inputs. A summary value of `Mixed` must not be used as an operation input.

### 7.2 Display Precision

Initial presentation precision:

| Property | Display Precision |
|---|---:|
| Position | 0.1 mm |
| Rotation | 0.1° |

Display precision does not define internal precision.

The Editor must not round or reduce the precision of persisted transforms merely because the UI displays fewer decimal places.

### 7.3 Value Comparison

When deciding whether multiple values are identical for presentation, the Editor uses numerical tolerances rather than exact floating-point equality.

Initial presentation tolerances:

- Position: 0.01 mm.
- Rotation: 0.01°.

These tolerances are for determining whether values may be displayed as identical. They must not modify or quantize the underlying transforms.

The Geometry architecture remains responsible for domain-level numerical tolerances used in geometric validation.

## 8. Transformation Tools

Interactive spatial manipulation is provided by the Tool System.

Relevant Core Tools include:

- `core.move`
- `core.rotate`
- `core.align`

The Transform Editor and interactive Tools are complementary interfaces to the same transformation capabilities.

| Component | Responsibility |
|---|---|
| Transform Editor | Numerical inspection and editing |
| `core.move` | Interactive translation |
| `core.rotate` | Interactive rotation |
| `core.align` | Alignment against a defined reference |

Tools gather interaction input and dispatch Commands through the Command infrastructure.

The Transform Editor must not implement a separate transformation mechanism.

Tool-specific interaction settings, such as snapping or manipulation constraints, belong to the Tool Properties Editor rather than the Transform Editor.

## 9. Command Integration

Every persistent transformation must be executed through an Application Command.

The Editor receives a CommandDispatcher through its context and uses it to dispatch immutable Commands.

The expected lifecycle is:

1. The user edits a transform or completes an interaction.
2. The Editor or Tool prepares the requested operation.
3. The Command is dispatched.
4. The CommandHandler authorizes and validates the operation.
5. The Application Core executes the transaction.
6. The Scene is updated.
7. The transaction commits.
8. Semantic events are published.
9. Editors and rendering representations reflect the committed state.

The Transform Editor must not mutate the Scene directly.

### 9.1 Command Granularity

One confirmed transformation operation corresponds to one Command and one logical transaction.

This applies to:

- Numerical position editing.
- Numerical rotation editing.
- Scrub interactions.
- Single-object transformations.
- Multiple-object transformations.
- Compound transformation operations.

A multi-object transformation must not generate independent Commands for each selected object when the user performed one logical group operation.

Transformations are normally reversible and should participate in Command History according to the Command specification.

### 9.2 Expected Base State

A transformation Command must identify the expected base state of its targets.

It must carry sufficient version or revision information to detect whether the relevant transforms changed after the operation was prepared.

If the current state no longer matches the expected base state, the Command must be rejected as a conflict rather than silently overwriting the external change.

Conflict handling belongs to the Application layer.

## 10. Numerical Editing and Commit Behavior

Numerical fields support temporary editing before committing a persistent transformation.

The commit rules are:

| Interaction | Behavior | Command |
|---|---|---|
| Typing | Update temporary input | None |
| Enter | Confirm the edited value | One, if changed |
| Focus loss | Confirm a valid edited value | One, if changed |
| Scrub/drag | Preview continuously | One at completion, if changed |
| Cancel | Discard the temporary edit | None |
| Confirm unchanged value | Preserve current transform | None |

The Editor must not dispatch a Command for every keystroke or intermediate scrub update.

A scrub interaction is treated as one logical operation, regardless of the number of intermediate updates.

### 10.1 No-op Confirmation

Confirming a field without changing its effective value must not generate a Command.

The Editor must preserve the original underlying transform precision.

For example, opening a field displaying `5.0 mm` and confirming it without editing must not replace an internally stored value such as `5.0000001 mm` with `5.0 mm`.

The no-op decision must be based on the effective requested transformation, not merely on formatted display text.

### 10.2 Selection Change During Pending Editing

A pending numerical edit is bound to an immutable snapshot of its original targets and reference frame.

Before the SelectionContext changes, the Application interaction contract must resolve the pending edit:

1. Confirm the valid edit against its original targets, or reject/cancel it.
2. Resolve any validation or conflict result.
3. Only then apply the new selection.
4. Refresh the Editor for the new selection.

The pending edit must never be redirected to a newly selected object.

If confirmation fails, the selection transition must follow an explicit interaction policy; it must not silently apply the value to another target.

### 10.3 Validation Failure

If validation fails:

- The last accepted value is restored.
- The rejected value is not persisted.
- The user receives an appropriate explanation.
- No successful domain event is published.

The Application layer remains authoritative for validation.

## 11. Rotation Editing in Groups

Group rotation inputs represent incremental rotations around the Scene coordinate axes.

Each numeric rotation edit applies a rotation around one Scene axis at a time.

The operation is defined as a rotation about the group pivot, using the corresponding Scene axis.

The incremental rotation is composed in the Scene frame, independently of each object's local orientation.

Each confirmed axis edit is a separate logical operation and therefore a separate Command.

Rotations around different axes are not assumed to commute. Their order is significant and must be preserved.

The group rotation controls do not represent the absolute Euler orientation of the group. They represent incremental angular operations.

This avoids treating Euler components as if they were independent absolute orientation coordinates for a group of objects with potentially different orientations.

## 12. Temporary Transform Preview

Interactive manipulation and numerical editing may require continuous visual feedback before a transformation is committed.

Preview state is temporary and must remain distinct from persistent Scene state.

The Scene must not be modified by intermediate preview updates.

The preview belongs to the relevant application operation or interaction session, following the Scene specification for transient state.

During an active interaction:

- The rendering representation may display the provisional transform.
- The Transform Editor may reflect provisional values.
- The provisional values must be identifiable as uncommitted state.
- Canceling the operation discards the preview.
- Completing the operation produces the corresponding Command.

Preview updates are not semantic Scene events.

Only successful committed mutations publish events such as `ObjectTransformed`.

## 13. Object Transformability and Constraints

Not every Scene member necessarily exposes an editable transform.

Transformability is determined by the relevant Domain Object capabilities and Application-level constraints.

Examples include:

- Editable objects.
- Locked objects.
- Read-only objects.
- Objects with derived or externally constrained transforms.
- Abstract or organizational objects without spatial transforms.

The Application layer resolves whether an object can be transformed and provides the relevant restrictions.

The Editor presents the resulting state.

When transformation is unavailable, the Editor must disable the affected controls and communicate the reason when available.

For multiple selection, the Editor must not silently transform only the eligible subset. The operation must be validated as a whole and rejected when its effective target set violates the applicable constraints.

## 14. Reset Transform and Apply Transform

These operations have different semantics and must not be conflated.

### 14.1 Reset Transform

Reset Transform restores an object's transform to the identity transform in its local reference frame.

It is a Scene transformation operation and must be executed through an Application Command.

It does not modify the object's intrinsic geometry.

For objects with a parent, resetting the local transform does not imply resetting the object's global Scene position to the Scene origin.

### 14.2 Apply Transform

Apply Transform incorporates a spatial transformation into the object's intrinsic geometry and resets the corresponding Scene transform when appropriate.

This operation changes Domain Object data, not merely Scene spatial state.

It therefore requires:

- A dedicated Application Command.
- Geometry validation.
- Appropriate handling of dependent data and derived representations.
- Transactional consistency.
- Explicit user confirmation.

Apply Transform is outside the initial Transform Editor scope. It should be provided by an appropriate geometry operation or specialized tool.

## 15. Synchronization and External Changes

The Transform Editor must reflect committed transform changes regardless of their origin.

Possible sources include:

- Transform Editor numerical editing.
- Interactive Tools.
- Other Editors.
- Clinical Modules.
- Flows.
- Scripts.
- AI/MCP-driven Commands.

The Editor observes the relevant Application state and committed events.

It must not maintain an independent authoritative copy of Scene transforms.

### 15.1 External Changes During Editing

An external committed change may occur while a numerical edit or interactive preview is pending.

The initial conflict policy is:

- Preserve the pending input only until its operation is resolved.
- Do not silently overwrite the external committed state.
- Do not automatically rebase a pending transformation onto a changed base state.
- Validate the expected base revision when dispatching the Command.
- Reject conflicting Commands and notify the user.
- Refresh the Editor from the latest committed state after the conflict is resolved.

The user may then review and reapply the intended operation against the updated state.

This policy prioritizes spatial consistency and prevents stale numerical input from overwriting newer clinical planning changes.

## 16. Alignment

`core.align` is an interactive Tool, not a numerical Transform Editor operation.

Alignment requires an explicitly defined reference and target relationship.

Possible references include:

- Another object.
- A Scene axis.
- A reference plane.
- A persistent reference frame.

The Tool determines the requested alignment and dispatches the corresponding Command.

The Transform Editor reflects the resulting committed transform.

Alignment must not be implemented as an independent mechanism inside the Editor.

## 17. Scale and Future Transform Extensions

The current Scene specification defines validated rigid transformations as first-class spatial operations.

It does not currently establish scale as a component of the Scene transform model.

Consequently, the initial Transform Editor does not expose:

- Uniform scale.
- Non-uniform scale.
- Negative scale or mirroring.
- Shear.

Adding scale requires an explicit extension to the Geometry and Scene architectures.

That extension must define:

- The domain-level transform representation.
- Composition under parent-child hierarchies.
- Validation and invertibility constraints.
- Interaction with rotations and reference frames.
- Behavior when composition would introduce shear.
- Effects on derived geometry and spatial services.

The Editor must not introduce these capabilities independently of the Scene model.

## 18. Relationship with Other Editors

| Editor | Responsibility |
|---|---|
| Object Manager | Object organization and selection |
| Transform Editor | Spatial position and orientation |
| Object Properties Editor | Object and presentation properties |
| Tool Properties Editor | Configuration of the active eligible Tool |
| Material Editor | Material definitions and assignments |

The Transform Editor does not manage:

- Object identity or lifecycle.
- Scene membership or hierarchy.
- Material definitions or assignments.
- Visibility, opacity, color, or rendering representation.
- Tool configuration.
- Clinical classification or tags.
- Geometry deformation.

These responsibilities remain with their respective domain and application components.

## 19. Constraints and Architectural Invariants

The following rules define the Transform Editor boundaries:

1. The Scene owns Scene-specific object transforms.
2. Selection is Application/UI state, not Scene Core state.
3. The Editor does not own or directly mutate transforms.
4. Persistent transformations are executed through Application Commands.
5. The CommandHandler and Domain layer remain authoritative for validation.
6. One confirmed logical transformation corresponds to one Command and transaction.
7. Intermediate numerical and interactive updates remain temporary.
8. Preview state must not be confused with committed Scene state.
9. Local transforms are the default presentation for individual objects.
10. Scene transforms are available as an explicit reference frame.
11. Scene-frame edits are converted to local transforms before persistence.
12. Parent transformations propagate through hierarchy composition.
13. Descendant local transforms are not independently modified when a parent moves.
14. Group operations use Scene coordinates and transformation deltas.
15. Multiple-selection hierarchy operations transform only selected hierarchy roots.
16. Group rotation is applied incrementally around Scene axes.
17. Mixed values are presented explicitly and never treated as numeric operation inputs.
18. Pending edits remain bound to their original targets.
19. No-op confirmations do not generate Commands or reduce transform precision.
20. Commands validate the expected base state to detect conflicts.
21. Ineligible objects must not be silently excluded from group operations.
22. The Editor reflects changes from all Command sources.
23. Transform representation and coordinate conventions follow the Geometry architecture.
24. The initial transform model supports rigid transformations only.
25. Apply Transform is a geometry operation, not a simple Scene transform edit.
26. The Editor remains independent of rendering implementations.

## 20. Open Design Decisions

The following decisions require further specification before implementation:

- Final Euler convention and rotation conversion contract in the Geometry architecture.
- Exact group pivot behavior for missing, degenerate, or incomplete bounds.
- Whether alternative pivot modes should be included in the initial UI.
- The precise Application interaction contract for pending edits during selection changes.
- Whether Reset Transform is exposed in the initial UI.
- Whether additional reference frames beyond Local and Scene are needed.
- Future extension of the Scene transform model to support scale.

The selected-hierarchy-root rule, Scene-frame group operations, and expected-base-state validation are mandatory constraints, not optional UI behaviors.

## 21. Related Architecture Documents

This specification should be read together with:

- `scene.md` — Scene membership, hierarchy, transforms, and spatial relationships.
- Geometry documentation — Transform representations, coordinate conventions, and reference frames.
- `commands.md` — Command dispatch, handlers, transactions, and Undo/Redo.
- Tool System documentation — Interactive Tools and Tool lifecycle.
- Tool Catalog — Core transformation Tools.
- Tool Properties Editor documentation — Tool configuration.
- Object Properties Editor documentation — Object and presentation properties.
- Object Manager documentation — Object organization and selection.
- Workspace documentation — Areas, Editors, and runtime organization.
- Application documentation — Services, events, and state coordination.

## Architectural Summary

The Transform Editor is the numerical interface for Scene object transformations.

It presents and edits rigid transforms while preserving the separation between spatial domain state, temporary interaction state, and visual presentation.

Individual editing uses absolute transform values in Local or Scene coordinates. Group editing uses transformation deltas in Scene coordinates, applied to selected hierarchy roots around a shared pivot.

The Scene owns spatial transforms. The SelectionContext identifies the editing targets. The Transform Editor provides numerical interaction. The Tool System provides interactive manipulation. The Application Core validates and commits changes through Commands and transactions.

**The Transform Editor presents and requests transformations. The Scene owns spatial state. The Application Core coordinates every persistent change.**