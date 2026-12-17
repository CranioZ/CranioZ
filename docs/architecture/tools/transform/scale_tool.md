# Scale Tool — Architectural Specification

**Status:** Draft Specification  
**Scope:** Interactive Scaling of Scene Objects  
**Identifier:** `core.scale`  
**Related documents:**
- `docs/architecture/tools/tools.md`
- `docs/architecture/tools/list_tools.md`
- `docs/architecture/tools/tool_properties_editor.md`
- `docs/architecture/editors/transform/transform_editor.md`
- `docs/architecture/scene/scene.md`
- `docs/architecture/commands/commands.md`
- `docs/architecture/tools/transform/move_tool.md`

## 1. Purpose

The **Scale Tool** (`core.scale`) is an `InteractiveTool` that provides interactive spatial scaling of selected objects in the Scene.

It belongs to the Global Core Tools set. Its category, presentation region, localized labels, and icon are defined by the central Tool catalog (`list_tools.md`). Its identity is independent of its presentation position or user-facing properties.

The Scale Tool does not own transforms, implement geometric domain operations, or mutate the Scene directly. It captures user interaction, prepares a scaling operation, and dispatches a Command through the Application infrastructure.

The Scale Tool and Transform Editor share the same canonical scaling Command (`ScaleObjectsCommand`), ensuring consistent transformation behavior across interactive manipulation and numerical editing.

## 2. Architectural Position

| Component | Responsibility |
|---|---|
| Scene | Owns Scene-specific object transforms and spatial hierarchy |
| SelectionService | Provides the current selection |
| Application layer | Resolves effective targets and validates operation eligibility |
| Scale Tool | Captures interaction and prepares scaling operations |
| ToolManager | Manages Tool activation and ToolSession lifecycle |
| TransformPreviewService | Coordinates temporary transformation previews |
| CommandDispatcher | Dispatches the scaling Command |
| CommandHandler | Authorizes and validates the operation |
| Application Core | Coordinates transactions, Undo/Redo, and events |
| Rendering Adapter | Presents temporary previews and committed spatial state |

The Tool receives its dependencies through `ToolContext`, including the Scene, selection, editor, and applicable permissions.

The Scale Tool must not access CommandHandlers, CommandBus, transaction infrastructure, or rendering actors directly.

Temporary visual manipulation must use the preview infrastructure. Persistent scaling must always follow the Command architecture.

## 3. Tool Identity

| Property | Definition |
|---|---|
| Identifier | `core.scale` |
| Type | `InteractiveTool` |
| Category | Modeling |
| Presentation | Defined by the Tool catalog |
| Localization | Defined through the localization system |
| Operation | Uniform and non-uniform scaling |
| Mirroring | Supported through negative scale factors |
| Confirmation | Automatic on pointer release |

The identifier is stable and independent of the localized label, icon, presentation region, and configurable properties.

The Tool catalog is the authoritative source for presentation metadata. This document defines the Tool's behavior and architectural responsibilities.

## 4. Transformation Model

The Scale Tool supports:

- **Uniform scaling:** the same scale factor is applied along all axes.
- **Non-uniform scaling:** different factors are applied along X, Y, and Z.
- **Mirroring:** negative scale factors produce reflection along the corresponding axis.

Scaling represents a spatial transformation of an object or group of objects relative to a defined pivot and reference frame.

For each axis, the scale factor determines the resulting dimension relative to the initial transform:

\[
S' = S_0 \cdot F
\]

where:

- \(S_0\) is the initial scale.
- \(F\) is the requested scale factor.
- \(S'\) is the resulting scale.

The transformation is contextual: the same Domain Object may have different transforms in different Scenes.

The Scene remains the authority for the validated domain-level transform representation.

The following rules apply:

- Scale factors are dimensionless.
- Scale factors must be finite.
- Zero scale factors are invalid because they produce singular transformations.
- Negative scale factors represent reflection.
- The original transform precision must be preserved when no effective scaling occurs.
- Scaling must not silently approximate or discard unsupported transformation components.

The Transform and Geometry architectures define the supported transform representation and its numerical constraints.

## 5. Selection Context and Tool Availability

The Scale Tool operates on the current `SelectionContext` provided through `ToolContext.selection`.

Selection is Application/UI state and is not stored in the Scene Core.

### 5.1 Availability, Activation, and Interaction Readiness

Three distinct conditions govern Tool operation:

| Condition | Meaning |
|---|---|
| Available | The Tool is registered and permitted in the current application context |
| Activated | The Tool is the current interaction mode |
| Interaction-ready | A valid set of transformable targets is available for manipulation |

Activation does not require an existing selection.

The Tool may remain activated while the user changes the selection. When no valid targets exist, the Tool displays no manipulator and cannot initiate a scaling operation.

A selection change may make the Tool interaction-ready without requiring reactivation.

The absence of a selection or the presence of ineligible objects does not, by itself, deactivate the Tool.

### 5.2 Manipulator Presentation

| Selection context | Behavior |
|---|---|
| No selection | No manipulator is displayed |
| Selection without effective transformable targets | No manipulator is displayed; the restriction is communicated when applicable |
| One transformable hierarchy root | Manipulator displayed at the object's scaling pivot |
| Multiple transformable hierarchy roots | Manipulator displayed at the group pivot |

The initial pivot policy is:

- Individual scaling: the object's transform origin.
- Group scaling: the center of the combined bounding box of effective hierarchy roots.

The manipulator is an interaction representation and does not alter the underlying object transforms.

## 6. Reference Frames and Manipulator Orientation

The Scale Tool supports two interaction reference frames:

- **Local:** manipulator axes are aligned with the selected object's orientation in Scene coordinates.
- **Scene:** manipulator axes are aligned with the Scene coordinate system.

The reference frame determines the orientation of the scaling axes and the interpretation of axis-constrained scaling.

### 6.1 Individual Object Scaling

For an individual object:

| Reference frame | Manipulator orientation | Scaling interpretation |
|---|---|---|
| Local | Aligned with the object's global orientation | Scale along the object's oriented axes |
| Scene | Aligned with Scene axes | Scale along global Scene axes |

Local orientation is derived from the object's composed spatial orientation, including the orientation of its ancestors.

It is not necessarily equivalent to the object's stored local rotation or its parent's coordinate axes.

For an object with a rotated parent, the Local manipulator follows the object's orientation in the Scene, while the persistent transform remains relative to its spatial parent.

Individual scaling is performed around the object's transform origin.

### 6.2 Group Scaling

Group scaling always uses the Scene reference frame.

The group manipulator is aligned with the Scene coordinate system, independently of the Local/Scene setting used for individual manipulation.

Group scaling is performed around the group pivot, initially defined as the center of the combined bounding box of effective hierarchy roots.

The same group scaling operation is applied to all effective targets while preserving their relative spatial arrangement under the supported transformation model.

### 6.3 Coordinate Conversion

The Scale Tool resolves the interaction into a canonical Scene-space scaling operation before dispatching the Command.

The operation must preserve:

- The scaling reference frame.
- The scaling pivot.
- The requested scale factors.
- The resulting spatial relationship between the targets.

For Local scaling, the interaction axes are converted into the corresponding Scene-space transformation.

For Scene scaling, the operation is already expressed in the Scene coordinate system.

The Application/Domain transformation operation is responsible for converting the resulting Scene-space operation into the appropriate parent-relative transform representation for persistence.

The stored transform remains relative to the object's spatial parent.

The Command does not need to interpret the original manipulator orientation or interaction reference frame.

## 7. Group Transformation Semantics

Group scaling applies a common spatial scaling operation to all effective transformation targets around a shared group pivot.

The following rules apply:

- Individual object transforms remain distinct.
- Relative spatial arrangement is preserved according to the common group operation.
- All targets participate in the same logical scaling operation.
- Descendant transforms are not independently modified when a hierarchy root is scaled.
- One group operation produces one logical Command and transaction.

### 7.1 Group Scaling Mathematics

For a group pivot \(C\), Scene-space position \(P_i\), and scaling matrix \(M\), the resulting position is:

\[
P'_i=C+M(P_i-C)
\]

For axis-aligned Scene scaling:

\[
M=
\begin{bmatrix}
s_x & 0 & 0\\
0 & s_y & 0\\
0 & 0 & s_z
\end{bmatrix}
\]

where \(s_x\), \(s_y\), and \(s_z\) are the requested scale factors.

This operation scales both the spatial arrangement of the group and the individual objects' spatial representations according to the supported transform composition.

Uniform scaling preserves relative angular relationships and does not introduce shear through the scaling operation itself.

Non-uniform scaling may introduce shear when composed with rotated object transforms or rotated spatial parents. Such cases must be handled according to the Geometry architecture and must not silently lose transformation information.

### 7.2 Selection Hierarchy

When multiple selected objects belong to the same spatial hierarchy, the Tool must avoid applying the same group operation more than once through parent-child composition.

Only **selected hierarchy roots** are directly transformed.

A selected object is a transformation root when none of its ancestors is also selected.

For disjoint selected branches, each selected hierarchy root receives the same group scaling operation.

Descendants inherit the resulting spatial transformation through hierarchy composition.

The Application layer resolves the effective transformation targets before the interaction session begins.

The resulting target set must remain stable throughout that session.

## 8. Tool Lifecycle

The Scale Tool follows the Interactive Tool lifecycle defined in `tools.md` §11.

The interaction lifecycle is:

```text
Idle
  |
  v
Activated
  |
  v
Interacting
  |
  +------> Completed
  |
  +------> Cancelled
  |
  +------> Interrupted
  |
  v
Deactivated
```

`Completed`, `Cancelled`, and `Interrupted` are terminal outcomes of an interaction session. They do not necessarily imply Tool deactivation.

### 8.1 ToolSession

The Tool definition must be separated from an individual interaction session.

`ToolSession` represents the execution context of a specific interaction and must contain, at minimum:

- Tool reference (`core.scale`).
- Current interaction state.
- Execution context (`ToolContext`).
- Interaction start and finish timestamps, when maintained for diagnostics.
- **Frozen targets:** immutable snapshot of effective transformation targets captured at drag start.
- **Base state:** initial transforms of the frozen targets and the version information required for conflict detection.
- **Relevant hierarchy state:** version information for ancestors and structural relationships that affect spatial composition.
- **Scaling pivot:** the initial pivot used for the operation.
- **ToolSettings snapshot:** immutable configuration values applicable to the interaction.
- Temporary interaction data, including provisional scale factors.
- Interaction geometry and initial camera-dependent parameters required to maintain a stable drag mapping.

The frozen targets, base state, pivot, and settings snapshot remain bound to the session until it terminates.

Temporary interaction data must not be committed to the Scene or DomainObjectStore unless explicitly confirmed through a Command.

### 8.2 ToolManager Responsibilities

`ToolManager` manages Tool activation and deactivation and owns the lifecycle of `ToolSession`.

Its responsibilities include:

1. Creating a session when a valid interaction begins.
2. Providing the execution context and applicable Tool settings.
3. Managing interaction state transitions.
4. Terminating the session after completion, cancellation, or interruption.
5. Discarding temporary session data and releasing associated resources.

The Scale Tool executes its interaction within the session but does not independently manage the ToolManager's lifecycle.

### 8.3 ToolSettings Snapshot

The Scale Tool declares its configurable properties through the ToolSettings mechanism defined by the Tool Properties Editor architecture.

Candidate properties include:

- Reference frame (Local/Scene).
- Uniform scaling constraint.
- Axis and plane constraints.
- Snapping enabled/disabled.
- Scale snapping increment.
- Mirroring behavior.
- Manipulator presentation options, where applicable.

The exact settings schema and persistence rules are defined by the Tool Properties Editor architecture.

Settings relevant to an active interaction are captured when the session begins. Changes made through the Tool Properties Editor during an active drag apply to subsequent interactions, not retroactively to the current session.

## 9. Interaction and Commit Behavior

The Scale Tool provides continuous visual feedback during interaction and dispatches a single Command when the interaction is completed.

### 9.1 Interaction Geometry

The initial manipulator provides the following scaling interaction modes:

- **Axis scaling:** dragging an axis handle scales along the corresponding axis.
- **Plane scaling:** dragging a plane handle scales along the corresponding pair of axes.
- **Uniform scaling:** dragging the central handle scales equally along all axes.

The precise interaction algorithms belong to the interaction implementation and must remain independent of the Rendering Adapter.

The interaction geometry is established at drag start. Camera-dependent parameters required for the drag mapping are captured at that point.

Subsequent camera changes must not retroactively alter the interaction mapping or the scale factors already calculated for the active session.

### 9.2 Scaling Factors

Scaling factors are calculated relative to the initial state captured at drag start.

Intermediate pointer movement must always derive provisional factors from the original interaction baseline, rather than repeatedly multiplying the current preview state.

This avoids cumulative numerical drift.

For uniform scaling:

\[
F=(s,s,s)
\]

For non-uniform scaling:

\[
F=(s_x,s_y,s_z)
\]

The interaction must preserve the sign of the scaling factors and distinguish valid mirroring from invalid singular transformations.

### 9.3 Interaction Sequence

The expected interaction sequence is:

1. The user presses a scaling manipulator handle.
2. The Application layer resolves the effective transformation targets.
3. Target eligibility and permissions are checked.
4. The ToolManager creates a ToolSession.
5. Initial transforms, pivot, relevant revisions, and ToolSettings are captured.
6. The interaction geometry is established.
7. The TransformPreviewService begins the temporary preview.
8. Mouse movement updates the provisional scale factors.
9. The Rendering Adapter presents the updated preview.
10. Pointer release confirms the operation.
11. The Tool prepares and dispatches one scaling Command.
12. The CommandHandler validates and executes the operation.
13. The Scene is updated transactionally.
14. Successful commit publishes the corresponding semantic events.
15. The preview is finalized and the ToolSession is discarded.

### 9.4 Commit Rules

| Interaction | Behavior | Command |
|---|---|---|
| Drag start | Freeze targets, base state, and pivot; begin preview | None |
| Drag/move | Update temporary scale factors | None |
| Drag end/release | Confirm scaling | One, if changed |
| Cancel | Discard preview | None |
| Interrupt | Discard preview | None |
| No effective scaling | Preserve original transform | None |

Intermediate preview updates must never dispatch persistent scaling Commands.

One confirmed drag corresponds to one logical operation, regardless of the number of intermediate updates.

### 9.5 Selection Change During an Active Drag

The pending scaling operation remains bound to the frozen targets captured at drag start.

If the selection changes during an active drag:

- The pending operation continues to use its original frozen targets.
- Newly selected objects are not added to the operation.
- Objects removed from the selection remain part of the pending operation.
- The active interaction is not redirected or rebased.
- The new selection becomes relevant to subsequent interactions.

Selection changes are therefore ignored for the purpose of the active session.

After the session terminates, the manipulator reflects the current selection.

### 9.6 Cancellation and Interruption

The following events terminate an active interaction:

| Event | Resulting state | Preview |
|---|---|---|
| `Esc` key | Cancelled | Discarded |
| Tool switch | Interrupted | Discarded |
| Window focus loss during drag | Interrupted | Discarded |
| Project close during drag | Interrupted | Discarded |
| Application shutdown | Interrupted | Discarded |

`Cancelled` represents an explicit user cancellation.

`Interrupted` represents termination caused by an external lifecycle or application event.

Neither outcome dispatches a scaling Command.

### 9.7 No-op Confirmation

Confirming a scaling operation without changing its effective value must not generate a Command.

The Tool must preserve the original underlying transform precision.

The decision to dispatch a Command must be based on the effective operation, not merely on whether intermediate pointer movement occurred.

A provisional scaling operation that returns to the original effective state is a no-op.

## 10. Command Integration

Every persistent scaling operation must be executed through an Application Command.

The Scale Tool and Transform Editor use the same canonical scaling Command:

`ScaleObjectsCommand`

The Command represents the requested persistent operation independently of the interaction mechanism that originated it.

Its contract includes:

- **Targets:** effective transformation targets, represented by stable object identifiers.
- **Scaling operation:** canonical Scene-space affine scaling operation.
- **Pivot:** Scene-space pivot around which the operation is evaluated.
- **Expected state:** version information for target transforms and relevant hierarchy state.

Conceptually:

```python
ScaleObjectsCommand(
    targets=...,
    scene_transform=...,
    pivot=...,
    expected_revisions=...,
)
```

The exact implementation and serialization contract follow the Commands and Geometry architectures.

### 10.1 Canonical Scaling Representation

The Command receives a canonical scaling operation expressed in Scene coordinates.

The operation must encode sufficient information to preserve the requested scaling orientation and pivot.

For Local scaling, the interaction axes are converted into the corresponding Scene-space operation before dispatch.

For Scene scaling, the operation is already expressed in the Scene coordinate system.

For group scaling, the operation always uses the Scene reference frame and the shared group pivot.

The CommandHandler and corresponding Scene transformation operation are responsible for converting the requested Scene-space operation into the appropriate parent-relative transform representation for persistence.

The Command does not need to retain the original manipulator orientation or interaction reference frame.

### 10.2 Command Lifecycle

The expected lifecycle is:

1. The user initiates a scaling interaction or numerical scaling edit.
2. The originating interface resolves the effective targets and pivot.
3. The operation is prepared using the current base state.
4. The interface dispatches `ScaleObjectsCommand`.
5. The CommandHandler authorizes and validates the operation.
6. The Application Core executes the transaction.
7. The Scene is updated.
8. The transaction commits.
9. Semantic events are published.
10. Editors and rendering representations reflect the committed state.

The Scale Tool and Transform Editor must not implement independent persistent scaling mechanisms.

### 10.3 Command Granularity

One confirmed scaling operation corresponds to one Command and one logical transaction.

A multi-object scaling must not generate independent Commands for each selected object when the user performed one logical group operation.

Undo/Redo must restore or reapply the entire operation as a single logical unit.

### 10.4 Expected Base State and Conflict Validation

The Command must identify the expected base state of its targets.

Version information must be sufficient to detect relevant changes occurring after the operation was prepared.

Conflict validation must account for:

- Changes to target transforms.
- Changes to ancestor transforms affecting the targets' composed spatial positions.
- Relevant structural changes in the hierarchy.
- Changes affecting the validity of the scaling operation.

A global Scene revision may be used as an additional safeguard, but unrelated Scene changes should not automatically invalidate an otherwise valid scaling operation.

If the relevant base state no longer matches the expected state, the Command must be rejected as a conflict rather than silently overwriting external changes.

Conflict handling belongs to the Application layer.

## 11. Temporary Transform Preview

Interactive scaling requires continuous visual feedback before a scaling operation is committed.

Preview state is temporary and must remain distinct from persistent Scene state.

The Scene must not be modified by intermediate preview updates.

### 11.1 Preview Infrastructure

The Scale Tool communicates with the rendering infrastructure through the shared `TransformPreviewService`.

The service coordinates:

- Preview initialization.
- Provisional scaling updates.
- Preview cancellation.
- Preview finalization after successful commit.

The service must not become an alternative authority for Scene transforms.

Its responsibility is limited to coordinating temporary visual state through the appropriate rendering adapter.

The Rendering Adapter is responsible for presenting the provisional transform without modifying persistent domain data.

### 11.2 Preview State

During an active interaction:

- The rendering representation may display the provisional transform.
- Provisional values must be identifiable as uncommitted state.
- Canceling or interrupting the operation discards the preview.
- Completing the operation dispatches the corresponding Command.
- Successful commit synchronizes the rendering representation with the committed Scene state.

Preview updates are not semantic Scene events.

Only successful committed mutations publish events such as `ObjectTransformed`.

The preview infrastructure must ensure that the provisional transform is not applied twice when the committed state replaces the temporary representation.

### 11.3 Preview Cost and Geometry Integrity

The preview must remain lightweight and must not recalculate derived geometry or invoke spatial services.

The Rendering Adapter should apply the provisional transformation through the rendering representation rather than modifying source mesh data or rebuilding geometric structures.

This is particularly important for large anatomical meshes and complex Scene representations.

Preview updates must not:

- Mutate persistent Scene transforms.
- Recalculate derived geometry.
- Trigger spatial processing services.
- Publish semantic Scene events.
- Create transaction history entries.

For mirrored previews, the Rendering Adapter must also handle reflection-related rendering properties, such as normal orientation and face culling, without modifying the underlying geometric data.

## 12. Object Transformability and Constraints

Not every Scene member necessarily exposes an editable transform.

Transformability is determined by Domain Object capabilities and Application-level constraints.

Examples include:

- Editable objects.
- Locked objects.
- Read-only objects.
- Objects with derived or externally constrained transforms.
- Abstract or organizational objects without spatial transforms.
- Objects whose transform representation does not support the requested scaling operation.

### 12.1 Eligibility at Session Start

Eligibility of the effective transformation targets must be verified when the interaction session begins.

The Application layer resolves the effective targets and verifies:

- Whether they expose editable transforms.
- Whether the current permissions allow scaling.
- Whether any object or hierarchy constraint prevents the operation.
- Whether the requested scaling mode is supported.
- Whether the operation is valid for the entire target set.

If the effective target set contains ineligible objects, the session must not begin.

The Tool must communicate the restriction when its reason is available.

For multiple selection, the Tool must not silently scale only an eligible subset.

The operation must be validated as a whole and rejected when its effective targets violate applicable constraints.

### 12.2 Scaling Constraints

The following constraints apply:

- Scale factors must be finite.
- Zero scale factors are invalid.
- Negative scale factors represent mirroring.
- Singular transformations must not be committed.
- Unsupported shear must not be silently discarded.
- Scaling must preserve the validity of the Scene's spatial hierarchy.

The Geometry architecture defines the supported transformation representation and how non-uniform scaling interacts with rotations, parent transforms, and shear.

### 12.3 Mirroring

Mirroring is represented through negative scale factors.

A mirroring operation must preserve the mathematical meaning of the requested reflection and must not be treated as an ordinary positive scaling operation.

The interaction and Command infrastructure must distinguish a sign change from an ordinary scale magnitude change.

The initial UI may require explicit confirmation when a scaling operation changes the sign of one or more scale factors. The exact feedback and confirmation policy remains a presentation-level decision.

### 12.4 Authoritative Commit Validation

Session-start eligibility checks provide early feedback but do not replace authoritative validation.

The CommandHandler must revalidate permissions, transformability, constraints, transformation validity, and expected base state when the Command is executed.

A target that becomes ineligible after drag start must not be modified by the pending operation.

## 13. Synchronization and External Changes

The Scale Tool must reflect committed transform changes regardless of their origin.

It must not maintain an independent authoritative copy of Scene transforms.

Committed changes may originate from:

- Transform Editor.
- Other interactive Tools.
- Application Commands.
- Scene operations.
- Other authorized application services.

### 13.1 External Changes During Preview

An external committed change may occur while a preview is pending.

The Tool should monitor relevant committed events or revision changes affecting the frozen targets and their spatial dependencies.

If an external change invalidates the captured base state, the Tool may detect it before pointer release.

The initial conflict policy is:

- Do not silently overwrite the external committed state.
- Do not automatically rebase the pending scaling.
- Preserve the original frozen targets and pivot.
- Cancel the preview when a relevant conflict is detected, or notify the user that the operation can no longer be committed.
- Validate the expected base state again when dispatching the Command.
- Reject conflicting Commands.
- Refresh the Tool from the latest committed state after the interaction terminates.

Changes unrelated to the effective targets and their spatial dependencies should not unnecessarily invalidate the interaction.

Detection during preview is an early feedback mechanism. The CommandHandler remains the authoritative validation boundary.

### 13.2 Frozen Targets Invariant

A pending scaling operation remains bound to its effective targets, base state, and pivot captured at drag start.

Selection changes do not redirect the operation.

External committed changes do not alter the frozen target set or automatically rebase the pending scaling.

The interaction must either complete against its validated original base state or terminate without committing.

## 14. Relationship with Other Tools and Editors

| Component | Responsibility |
|---|---|
| `core.move` | Interactive translation |
| `core.rotate` | Interactive rotation |
| `core.scale` | Interactive scaling |
| `core.align` | Alignment against a defined reference |
| Transform Editor | Numerical inspection and editing of transforms |
| Tool Properties Editor | Configuration of active Tool properties |

The Scale Tool and Transform Editor are complementary interfaces to the same transformation capabilities.

The Transform Editor provides numerical inspection and editing.

The Scale Tool provides interactive spatial manipulation.

Both dispatch the same canonical `ScaleObjectsCommand` through the Command infrastructure.

The Scale Tool must not implement a separate transformation mechanism.

### 14.1 Shared Interactive Transform Infrastructure

Interactive translation, rotation, and scaling share common interaction responsibilities.

The architecture should support reuse of:

- ToolSession lifecycle.
- Effective target resolution.
- Frozen target snapshots.
- Base-state validation.
- Manipulator interaction.
- Temporary transform previews.
- Interaction constraints.
- Cancellation and interruption.
- Command dispatch.

These responsibilities may be provided by shared interactive transform infrastructure as the corresponding Tools are developed.

The shared infrastructure must not become the owner of persistent transformations. The Scene and Command infrastructure remain authoritative.

The implementation must avoid duplicating interaction and preview mechanisms across individual transformation Tools.

## 15. Architectural Invariants

1. The Scene owns Scene-specific object transforms.
2. Selection is Application/UI state, not Scene Core state.
3. The Scale Tool does not own or directly mutate persistent transforms.
4. Persistent scaling operations are executed through Application Commands.
5. The CommandHandler and Domain layer remain authoritative for validation.
6. One confirmed logical scaling corresponds to one Command and transaction.
7. Intermediate interactive updates remain temporary.
8. Preview state must not be confused with committed Scene state.
9. Parent transformations propagate through hierarchy composition.
10. Descendant local transforms are not independently modified when a hierarchy root is scaled.
11. Group scaling uses Scene coordinates and a shared pivot.
12. Multiple-selection hierarchy operations transform only selected hierarchy roots.
13. Frozen targets remain bound to the interaction session until termination.
14. Selection changes do not redirect an active scaling operation.
15. External committed changes must not be silently overwritten or automatically rebased.
16. No-op confirmations do not generate Commands or reduce transform precision.
17. Commands validate the expected base state to detect relevant conflicts.
18. Ineligible objects must not be silently excluded from group operations.
19. Transform representation and coordinate conventions follow the Geometry architecture.
20. Scale factors must be finite and non-zero.
21. Negative scale factors represent mirroring.
22. Unsupported shear must not be silently approximated or discarded.
23. ToolSettings relevant to an interaction remain stable for the lifetime of its ToolSession.
24. Temporary previews do not mutate persistent Scene state or publish semantic Scene events.
25. The canonical scaling Command receives a Scene-space operation and its corresponding pivot.
26. The preview infrastructure must not become an alternative authority for persistent transformations.

## 16. Deferred Implementation Decisions

The following details may be refined during implementation without changing the architectural contracts defined above:

- Exact snapping behavior and supported snapping targets.
- Default scale snapping increment.
- Detailed axis and plane constraint presentation.
- Numeric input during an active drag.
- Whether mirroring requires explicit user confirmation.
- Visual representation of the manipulator and preview.
- Detailed interaction geometry and numerical handling of pointer-to-scale mapping.
- Accessibility and alternative input methods.
- Fine-grained feedback for eligibility failures and concurrent modification conflicts.
- Supported decomposition and representation of transformations that introduce shear.

The initial implementation should provide uniform scaling, non-uniform axis scaling, Local/Scene reference frames, multi-selection, group scaling around a shared pivot, temporary preview, and transactional commit.

### 16.1 Pivot Behavior

Unlike pure translation, scaling is dependent on the pivot.

Changing the pivot changes the resulting spatial positions of objects and the spatial arrangement of a group.

The initial pivot policy is therefore fixed:

- Individual scaling uses the object's transform origin.
- Group scaling uses the center of the combined bounding box of effective hierarchy roots.

Alternative pivot modes may be considered in a future extension, but are outside the scope of the initial Scale Tool implementation.