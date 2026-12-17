# Rotate Tool — Architectural Specification

## 1. Purpose and Scope

The **Rotate Tool** (`core.rotate`) is an interactive Modeling tool for applying rotational transformations to objects in the active Scene.

It provides viewport-based rotation through an interactive manipulator. It does not own persistent transforms, modify Scene state directly, or implement an independent transformation model.

All committed rotations are executed through the canonical `RotateObjectsCommand`, shared with the Transform Editor.

The Rotate Tool is responsible for:

- presenting an interactive rotation manipulator;
- capturing and interpreting user interaction;
- maintaining a temporary transformation preview;
- dispatching a validated rotation operation on commit.

Numeric rotation input and direct transform editing belong to the Transform Editor.

## 2. Architectural Position

The Rotate Tool participates in the existing Tool architecture:

- **Scene** owns object membership, hierarchy, coordinate conventions, and persistent transforms.
- **SelectionService** provides the current selection.
- **Application layer** resolves effective targets and evaluates their eligibility.
- **ToolManager** manages tool activation and `ToolSession` lifecycle.
- **Rotate Tool** captures interaction and produces a rotation operation.
- **Shared transform preview infrastructure** presents temporary transformations without modifying persistent Scene state.
- **CommandDispatcher** dispatches the canonical command.
- **RotateObjectsCommand** validates and commits the operation through the Application layer.

The Tool must not directly access Scene mutation APIs, CommandHandlers, transaction internals, or rendering actors.

## 3. Transform Model

Rotation is a rigid spatial transformation represented by a normalized quaternion or an equivalent rotation matrix.

The operation is defined in Scene coordinates:

\[
R = \operatorname{Rotation}(A,\theta)
\]

where:

- \(A\) is the normalized rotation axis expressed in Scene coordinates;
- \(\theta\) is the signed angular displacement;
- \(R\) is the resulting rotation.

For a point \(P\) rotated around pivot \(C\):

\[
P' = C + R(P-C)
\]

The operation must preserve the distinction between:

- the rotational operation applied by the Tool;
- the resulting object transform;
- the transform representation persisted by the Scene.

The Scene remains authoritative for persistent transforms.

Rotation inputs must be finite and geometrically valid. Invalid axes, non-finite angles, and degenerate operations must be rejected.

## 4. Selection and Target Resolution

The Rotate Tool uses the current selection as input but does not operate directly on every selected object.

Before an interaction begins, the Application layer resolves the **effective target set**:

- selected objects are reduced to their effective hierarchy roots;
- descendants of selected ancestors are not transformed independently;
- object eligibility is evaluated for the complete target set;
- the operation is rejected if the complete target set cannot be transformed.

The operation must not silently transform only a subset of the requested targets.

### 4.1 Availability and Interaction Readiness

Tool availability, activation, and interaction readiness are separate states.

- **Available:** the Tool is registered and permitted in the current context.
- **Activated:** the ToolManager has activated the Tool.
- **Interaction-ready:** a valid target set exists and a rotation manipulator can be presented.

The Rotate Tool may remain activated without a selection. In that state, no manipulator is displayed.

When a valid selection becomes available, the Tool becomes interaction-ready without requiring reactivation.

### 4.2 Manipulator Placement and Group Pivot

For individual-object rotation, the manipulator is positioned at the object's transform origin.

For group rotation, the manipulator is positioned at the center of the combined bounding box of the **effective hierarchy roots** resolved from the selection.

This is the canonical group-pivot definition for rotational transformations. The Transform Editor and other transform interfaces must use the same definition rather than independently calculating a pivot from the raw selection.

The pivot is expressed in Scene coordinates and captured when the interaction begins.

## 5. Reference Frames

The Rotate Tool supports two reference frames:

- **Local:** manipulator axes follow the composed global orientation of the selected object in Scene coordinates, including the orientation contributed by its ancestors.
- **Scene:** manipulator axes follow the Scene coordinate system.

For individual-object operations, Local uses the object's composed global orientation. It must not be interpreted as merely the object's stored local rotation or its parent's orientation.

For group operations, rotation is always performed in the Scene reference frame around the shared group pivot defined in Section 4.2.

The manipulator's displayed axes define the interaction frame. Before dispatch, the resulting rotation must be converted into the canonical Scene-space operation.

Persistence must preserve the resulting spatial transformation when converting it into the object's parent-relative representation.

## 6. Rotation Semantics

### 6.1 Individual Rotation

Each effective target is rotated around its own transform origin.

The same angular operation is applied to each target, expressed in the selected reference frame.

Each target's descendants inherit the transformation through the hierarchy. They are not independently transformed by the command.

### 6.2 Group Rotation

All effective targets are rotated around the shared group pivot defined in Section 4.2.

For each target origin \(P_i\):

\[
P'_i = C + R(P_i-C)
\]

where \(C\) is the shared Scene-space pivot.

The operation changes both the spatial position and orientation of each target. The relative spatial arrangement of the effective targets is preserved under the rigid group rotation.

This definition also applies when the selection contains roots with different parents. The operation is evaluated in Scene coordinates, independently of the targets' parent relationships. Each target's resulting transform is then represented relative to its own parent.

### 6.3 Hierarchy Handling

Only effective hierarchy roots are explicit command targets.

Descendants inherit the transformation through the Scene hierarchy and must not receive duplicate transformations.

For individual rotation, each root rotates around its own origin; its descendants follow through the hierarchy.

For group rotation, all roots rotate around the same Scene-space pivot, including roots belonging to different parent hierarchies.

These cases are valid group and hierarchy semantics. They must not be confused with a transform-representation limitation involving shear.

If the Scene uses a rigid-only transform model and all relevant ancestors are rigid, converting a Scene-space rotation into parent-relative transforms does not introduce shear.

If non-uniform scale is permitted in ancestors, however, the resulting parent-relative transform may require shear. The transform model must either represent this result exactly or reject the operation. It must never silently approximate or discard spatial information.

The applicability of this restriction therefore depends on the Scene's final scale and transform representation contract.

## 7. Tool Session and Interaction Lifecycle

Every rotation interaction is associated with a `ToolSession` managed by the ToolManager.

At drag start, the session captures:

- effective target identifiers;
- initial target transforms;
- relevant hierarchy state;
- target and dependency revisions;
- reference frame;
- pivot;
- initial interaction geometry;
- initial camera-dependent mapping parameters;
- an immutable snapshot of relevant `ToolSettings`;
- current preview rotation;
- continuous angular displacement, when applicable.

These values define the operation's baseline.

The session must not depend on mutable selection or settings after initialization.

### 7.1 Frozen Targets

The effective target set is frozen when the interaction begins.

Selection changes during an active drag do not alter the operation:

- newly selected objects are not included;
- deselected objects remain targets;
- the current selection is considered only after the session ends.

### 7.2 Settings Snapshot and Precedence

The Tool Properties Editor owns the persistent settings of `core.rotate`.

Candidate settings include:

- `default_reference_frame`: Local or Scene;
- `angle_snap_enabled`: whether angular snapping is active;
- `angle_snap_increment`: angular increment used for snapping.

The default reference frame is a persistent Tool setting. It is captured at session initialization and cannot change the reference frame of an active interaction.

If a viewport interaction control is later introduced to switch reference frames, it must update the effective setting before a new session begins. It must not modify an active session.

The session snapshot has precedence over subsequent settings changes. Changes made during an interaction apply only to subsequent interactions.

## 8. Interactive Manipulation

The initial interaction model provides:

- rotation around the X axis;
- rotation around the Y axis;
- rotation around the Z axis;
- optional free or trackball rotation.

The exact visual presentation and drag mapping are UI decisions and must not alter the canonical transformation model.

### 8.1 Axis Rotation and Continuous Angle

For axis-based rotation, the session stores an **unwrapped angular displacement** relative to the initial interaction state.

This value must preserve the continuous angular movement, including rotations beyond 180° and complete revolutions.

The resulting rotation may be represented by a normalized quaternion or matrix, but this representation alone is insufficient for continuous angle feedback or angular snapping.

The accumulated angle is therefore maintained separately and used for:

- angular feedback;
- snapping to configured increments;
- determining the final signed angular displacement.

The preview rotation is calculated from the initial session baseline and the current accumulated angle, not by repeatedly composing the previous preview rotation.

### 8.2 Trackball Rotation

Trackball interaction does not have a fixed rotation axis.

Its current rotation is calculated as a baseline-relative orientation from the initial and current pointer positions, using the captured interaction geometry.

The resulting orientation must be recalculated from the session baseline rather than accumulated from successive preview frames.

The session may retain the resulting quaternion or equivalent orientation. An axis-based continuous angle must not be assumed for trackball interaction.

### 8.3 Camera and Pointer Mapping

At drag start, the Tool captures the interaction geometry and camera-dependent parameters required to interpret pointer movement.

The mapping between pointer movement and angular displacement must remain stable throughout the drag.

Camera navigation is suspended while the rotation interaction owns the pointer. Navigation input, including middle-button orbit and pan, must not modify the camera during the active session.

If camera navigation must be supported concurrently in a future interaction design, it requires an explicitly defined mapping update mechanism. It must not silently redefine the interaction baseline.

## 9. Preview and Commit

The Rotate Tool uses shared transform preview infrastructure.

Preview behavior must:

- apply temporary transforms to the rendered representation;
- leave persistent Scene transforms unchanged;
- avoid domain mutations and semantic events;
- avoid rebuilding mesh geometry;
- avoid recalculating derived geometry or unrelated spatial services;
- restore the original representation when the session ends without commit.

The preview must represent the same operation that will be committed by the command.

On successful release, the Tool dispatches one `RotateObjectsCommand`.

A no-op rotation must not generate a command or create an unnecessary Undo entry.

No-op detection must use the same transformation comparison policy and numerical tolerance as the Transform Editor. The comparison must account for rotational equivalence, rather than relying only on raw quaternion component equality.

The command handler must normalize the resulting rotational representation before persistence to prevent numerical drift and loss of orthonormality across repeated transformations.

## 10. Cancellation, Interruption, and Input Conflicts

An active rotation session can terminate in three ways:

- **Committed:** the user completes the interaction and the command succeeds.
- **Cancelled:** the user explicitly cancels the interaction.
- **Interrupted:** the application invalidates the interaction context.

Expected behavior:

| Event | Result |
|---|---|
| Pointer release | Commit |
| Escape | Cancelled |
| Tool switch | Interrupted |
| Loss of pointer capture | Interrupted |
| Project closure | Interrupted |
| Application shutdown | Interrupted |
| Relevant external transform or hierarchy change | Interrupted |
| Undo/Redo shortcut during active interaction | Ignored until the session ends |
| Window focus loss while pointer capture remains valid | No automatic interruption |

Window focus loss alone must not discard an active interaction if pointer capture remains valid. If the operating system or application releases pointer capture, the session is interrupted.

Undo and Redo operations must not execute against a partially previewed interaction. Their shortcuts are ignored while the session is active. They become available again after the session commits, is cancelled, or is interrupted.

Cancellation and interruption discard the preview and restore the original rendered representation. Neither condition may leave partial persistent transformations.

## 11. Command Contract

The canonical command is `RotateObjectsCommand`, shared by the Rotate Tool and Transform Editor.

Conceptually, the command receives:

```python
RotateObjectsCommand(
    targets=...,
    scene_rotation=...,
    pivot=...,
    expected_revisions=...,
)
```

The command represents a rotation in Scene coordinates, including its pivot.

The Tool converts Local-frame interaction into the canonical Scene-space operation before dispatch.

The command handler is responsible for:

- validating target existence and eligibility;
- validating expected revisions and relevant hierarchy dependencies;
- verifying that the operation is finite and geometrically valid;
- calculating the resulting transforms;
- preserving spatial equivalence in the persisted transform representation;
- normalizing rotational results;
- applying the operation atomically;
- producing one Undoable transaction.

The command handler must validate the operation again, even if the Tool already validated the targets at drag start.

A global Scene revision should not invalidate an operation because of an unrelated change when target and dependency revisions provide sufficient conflict detection.

## 12. External Changes and Conflict Handling

During an active session, the Tool must detect relevant committed changes affecting:

- frozen targets;
- their relevant ancestors;
- hierarchy relationships required to interpret the operation.

If a relevant external change invalidates the captured baseline, the session is interrupted, its preview is discarded, and the user must start a new interaction.

The Tool must not automatically rebase the operation onto a changed transform.

Unrelated Scene changes should not invalidate the session.

Undo and Redo are excluded while the session is active, as defined in Section 10.

The final command validation remains authoritative.

## 13. Relationship to Other Transform Tools

The transformation tools share a common architectural contract:

| Tool | Operation |
|---|---|
| Move Tool | Translation |
| Rotate Tool | Rotation |
| Scale Tool | Scaling |
| Align Tool | Spatial alignment |

The Transform Editor provides precise numeric editing and dispatches the same canonical commands.

Both the Transform Editor and interactive Tools must use the same effective-target resolution, group-pivot definition, transformation semantics, no-op comparison policy, and command contracts.

The Tool Properties Editor may expose interaction settings, such as snapping and angular increments, but does not own persistent transforms.

Shared interactive transform infrastructure may provide:

- ToolSession lifecycle;
- frozen target resolution;
- baseline and revision tracking;
- manipulator interaction;
- temporary preview;
- cancellation and interruption;
- command dispatch.

This infrastructure must not own persistent Scene transformations or duplicate the domain transformation model.

## 14. Invariants

1. The Scene is the authority for persistent transforms.
2. The Rotate Tool never mutates Scene state directly.
3. Every interaction uses a ToolSession managed by ToolManager.
4. Effective targets are resolved and validated before interaction.
5. Targets remain frozen for the duration of the session.
6. Relevant initial transforms and revisions are captured at drag start.
7. Reference frame and pivot remain stable during the interaction.
8. Group rotation uses the canonical pivot defined in Section 4.2.
9. Local operations are converted into canonical Scene-space operations.
10. Individual rotation uses each target's transform origin.
11. Group rotation uses a shared Scene-space pivot, including across different parent hierarchies.
12. Descendants of selected hierarchy roots are not transformed twice.
13. Preview does not mutate persistent Scene state.
14. Preview is calculated from the initial session baseline.
15. Axis rotation preserves continuous angular displacement independently of its normalized rotational representation.
16. Trackball rotation is calculated relative to the initial session baseline.
17. Camera navigation cannot redefine the active interaction mapping.
18. A completed interaction produces at most one command.
19. No-op detection follows the shared transformation comparison policy.
20. Cancellation and interruption discard the preview.
21. Undo and Redo do not execute during an active interaction.
22. Command validation is authoritative.
23. Rotational results are normalized before persistence.
24. Unsupported transform representations must not silently lose spatial information.
25. The Transform Editor and Rotate Tool use the same canonical command and transformation semantics.

## 15. Deferred Decisions

The following details do not change the architectural contract and may be specified during implementation:

- exact manipulator appearance and handle dimensions;
- trackball interaction design;
- angular snapping defaults and available increments;
- numeric input during viewport interaction;
- rotation feedback and angle indicators;
- accessibility and alternative interaction methods;
- visual behavior during external conflicts;
- final numerical tolerance for rotational no-op detection.

The initial implementation should prioritize axis-based rotation, Local and Scene reference frames, individual and group operations, frozen targets, continuous angular feedback, lightweight preview, and transactional commit.

## 16. Architectural Dependencies

The Rotate Tool depends on the following contracts:

- Tool and ToolManager lifecycle;
- ToolSession;
- SelectionService and effective target resolution;
- Scene transform and hierarchy semantics;
- shared transform preview infrastructure;
- CommandDispatcher;
- `RotateObjectsCommand`;
- shared transformation comparison and numerical tolerance policy;
- Undo/Redo and transactional persistence.

The implementation must reuse these contracts rather than introducing an independent rotation pipeline.