# Spatial Interaction Framework
## Architectural Specification

**Status:** Proposed  
**Version:** 3.0

---

## 1. Purpose and Scope

The Spatial Interaction Framework coordinates user interactions with spatial entities in CranioZ.

It provides a device-independent interaction architecture connecting input events, selection, interaction modes, manipulators, coordinate contexts, constraints, previews, validation, and committed operations.

The framework is responsible for coordinating interactions, not for owning spatial data, defining clinical semantics, performing geometric transformations, or rendering objects.

Its primary responsibilities are:

- Abstracting input devices and interface-specific events.
- Resolving interaction targets and compatible manipulators.
- Coordinating Global and Anatomical interaction modes.
- Managing interaction sessions and previews.
- Integrating view context, constraints, and collision evaluation.
- Coordinating application validation and atomic execution.
- Supporting clinical traceability and deterministic testing.

Detailed implementation and domain-specific behavior are delegated to specialized systems.

## 2. Architectural Concepts

The framework coordinates the following concepts:

| Concept | Responsibility |
|---|---|
| Input Adapter | Converts device-specific input into abstract Interaction Events. |
| Interaction Event | Represents a device-independent input action. |
| Selection System | Identifies selected entities and provides selection context. |
| Target Resolver | Resolves selected entities into effective interaction targets. |
| Interaction Mode | Defines the interaction strategy. |
| Manipulator | Defines the available spatial operation. |
| Handle | Provides a visual and interactive control for a manipulator. |
| Coordinate Space | Defines the spatial reference used by an operation. |
| Pivot | Defines the center or origin of an operation. |
| Constraint | Restricts or modifies a candidate operation. |
| Interaction Session | Manages an operation from initiation to completion or cancellation. |
| View Context | Provides camera, projection, and viewport information. |

These concepts must remain independent of specific UI widgets and rendering implementations.

## 3. Input Abstraction

Input Adapters translate device-specific events into device-independent Interaction Events.

Supported input sources include:

- Mouse and trackpad.
- Touchscreen and multitouch.
- Keyboard.
- Numeric input.
- 3D spatial devices and controllers.
- Other supported interaction devices.

Interaction Events may include:

- Press and Release.
- Pointer Move and Drag.
- Key Press and Key Release.
- Value Changed.
- Increment and Decrement.
- Spatial Pose Updated.

Input adapters must not contain transformation logic, clinical rules, or application authorization.

Continuous and discrete inputs must use the same interaction contracts and validation pathway.

## 4. Selection and Target Resolution

### 4.1 Selection

The Selection System identifies user-selected entities through picking, selection tools, and other supported selection mechanisms.

Picking and selection are separate from manipulator resolution:

- Picking identifies an entity from a visual or spatial interaction.
- Selection maintains the selected entity set.
- Target Resolution determines which entities will participate in an operation.

The framework consumes selection information through explicit contracts and does not own selection state.

### 4.2 Target Resolution

Before resolving a manipulator, the framework must resolve the effective interaction targets.

Target resolution must account for:

- Selected entities.
- Hierarchical relationships.
- Selected ancestors and descendants.
- Grouped or composite entities.
- Interaction eligibility.
- Explicit workflow-defined target expansion.

The same entity must not be counted multiple times because it is reachable through more than one selected hierarchy path.

### 4.3 Selection Cardinality

Interaction cardinality is determined by the number of **resolved interaction targets**, not by the number of items clicked or selected in the interface.

For example, selecting a segmented mandible through its hierarchy root may resolve to one target if the root represents the complete operational entity. It may resolve to multiple targets if the workflow explicitly expands the selection into independently transformable segments.

The Target Resolver must make this distinction explicit.

### 4.4 Target Compatibility

Every resolved target must be evaluated individually for compatibility with the requested operation.

Compatibility includes:

- Supported operation.
- Object Type and Semantic.
- Components and relevant Properties.
- Capabilities.
- Scene and hierarchy context.
- Transform restrictions.
- Clinical or workflow constraints.

Tags alone must not determine interaction compatibility.

## 5. Interaction Modes

### 5.1 Selected Mode and Effective Mode

The framework distinguishes:

- **Selected Mode:** the interaction mode explicitly selected by the user.
- **Effective Mode:** the mode actually used after resolving the current targets and interaction context.

The Selected Mode must not be silently modified by automatic resolution.

The Effective Mode may differ from the Selected Mode when selection cardinality or compatibility rules require it.

The UI must communicate the Effective Mode and indicate when it differs from the Selected Mode.

### 5.2 Global Mode

Global Mode provides general-purpose, semantic-independent spatial transformations.

It supports generic manipulators such as:

- Translation.
- Rotation.
- Scale, when permitted.
- Combined Transform.

Global Mode is the mandatory Effective Mode whenever the resolved interaction target set contains more than one target.

### 5.3 Anatomical Mode

Anatomical Mode provides context-sensitive interactions based on:

- Object Type and Semantic.
- Components and Properties.
- Capabilities.
- Anatomical reference frames.
- Hierarchy.
- Active clinical context.

It supports specialized manipulators for entities such as the mandible, teeth, implants, landmarks, and surgical segments.

### 5.4 Multi-Selection Rule

Any interaction involving more than one resolved target must use:

**Global Mode + Global Manipulator.**

This rule applies to homogeneous and heterogeneous selections, regardless of the Selected Mode.

The framework must not combine independent anatomical manipulators for individual targets within a multi-selection operation.

The Global Manipulator operates on the resolved target set as one logical operation. Compatibility and authorization must still be evaluated individually for every target.

Incompatible, restricted, or locked targets must never be silently omitted.

The operation must be rejected if the complete target set cannot participate validly.

## 6. Manipulator Architecture

### 6.1 Manipulator Categories

Manipulators are divided into two categories.

**Generic Manipulators**

- Translation Manipulator.
- Rotation Manipulator.
- Scale Manipulator.
- Combined Transform Manipulator.

**Specialized Manipulators**

- Mandibular Manipulator.
- Dental Manipulator.
- Implant Manipulator.
- Landmark Manipulator.
- Surgical Segment Manipulator.

Specialized manipulators may reuse generic transformation mechanisms while enforcing domain-specific interaction semantics.

### 6.2 Manipulator Registry and Resolver

The Manipulator Registry supports registration and discovery of available manipulators.

The Manipulator Resolver determines the compatible manipulator for the current interaction context.

Resolution follows these rules:

1. Multiple resolved targets require Global Mode and a compatible Global Manipulator.
2. A single target in Global Mode uses a compatible generic manipulator.
3. A single target in Anatomical Mode uses the most specific compatible specialized manipulator.
4. If no specialized manipulator is compatible, a generic fallback may be used when permitted.
5. If no compatible manipulator exists, the operation is unavailable.
6. Equally applicable specialized manipulators produce an explicit ambiguity.

Specificity must be determined through declared, deterministic criteria:

- Explicit workflow-specific manipulator binding, when configured.
- Semantic hierarchy specificity.
- Declared operation and capability compatibility.
- Explicit manipulator priority, when defined by the relevant extension contract.

Registration order must never determine the result.

If equally applicable candidates remain, the Resolver must report the ambiguity. Resolution may be provided by an explicit workflow configuration or user choice. If neither resolves it, the operation must remain unavailable.

The Resolver must not invent a preference or select an arbitrary candidate.

## 7. Handles, Pivots, and Reference Frames

### 7.1 Handles

Handles are interaction elements associated with Manipulators. They do not possess independent transformation authority.

Handle states include:

- **Available:** the operation can be initiated.
- **Restricted:** the operation is subject to a visible restriction.
- **Disabled:** the handle remains identifiable but cannot currently be activated.
- **Unavailable:** the handle is not applicable to the current context.
- **Active:** the handle is currently controlling an interaction.

Restricted or disabled handles must not disappear silently when their presence helps explain an operational limitation.

### 7.2 Pivot Point

The Pivot defines the center or origin of a transformation operation.

Possible pivot definitions include:

- Object Origin.
- Object Centroid.
- Bounding Box Center.
- Anatomical Reference.
- Custom Pivot.

A pivot is independent of the coordinate frame and the anatomical reference.

Changing the pivot must not itself transform the target geometry.

Only one active pivot definition is used for a given transformation operation unless a specialized manipulator explicitly defines another model.

### 7.3 Coordinate and Anatomical References

The framework distinguishes:

- **Coordinate Space:** the mathematical space in which an operation is expressed.
- **Reference Frame:** the spatial frame used to interpret coordinates.
- **Anatomical Reference:** a clinically meaningful landmark, axis, plane, or structure.
- **Pivot:** the center or origin of an operation.

Supported coordinate spaces include:

- World.
- Local.
- Anatomical.
- Reference-Based.

For mandibular interaction, anatomical references may include the right and left condylar references, the incisal midline, and the mandibular body.

These references must not be conflated with the pivot.

Mandibular rotation around a selected pivot does not imply that the condyles are fixed or that the mandible follows a predefined hinge movement.

## 8. View-Aware Interaction

Manipulators must consider the active Viewport context when determining the usability and precision of direct manipulation.

Relevant context includes:

- Camera orientation and viewing direction.
- Screen horizontal and vertical directions.
- Projection type.
- Zoom and pixel-to-world scale.
- Viewport dimensions.
- Current interaction target and handle orientation.

A manipulation axis may be Available, Restricted, or Unavailable in a particular view.

For example, anterior-posterior translation through direct dragging in a frontal view may provide insufficient precision. The same movement may be more controllable in a lateral view.

An unavailable direct-manipulation direction must not automatically disable the corresponding operation globally. Numeric input, keyboard increments, commands, or another suitable viewport may remain available.

During an active drag, the input-owning Viewport must maintain pointer capture or an equivalent mechanism. Pointer movement outside its visible bounds must not prematurely terminate the interaction. Capture must be released on commit, cancellation, invalidation, or input-device termination.

## 9. Constraints and Restrictions

Constraints govern candidate transformations before they can be committed.

Supported categories include:

- Axis and plane constraints.
- Translation and angular limits.
- Anatomical constraints.
- Geometric constraints.
- Snapping and alignment.
- Collision policies.
- Application-level validation.

### 9.1 Evaluation Sequence

The conceptual evaluation sequence is:

`Input Interpretation → Target Resolution → Coordinate Resolution → Manipulator Constraints → Geometric Constraints → Snapping → Collision Evaluation/Response → Final Application Validation → Commit`

Each stage must operate on the candidate resulting from the preceding stage.

If collision response modifies a candidate, the modified result must pass final application validation before commit.

### 9.2 Constraint Conflicts

Constraint conflicts must follow explicit resolution policies.

The default policy is to reject an incompatible candidate. Where the relevant constraint contract explicitly permits it, the most restrictive compatible constraint may be applied.

Any rejection or adjustment must produce understandable feedback.

The framework must never resolve conflicting constraints through arbitrary or silent transformation changes.

### 9.3 Capabilities and Authorization

Capabilities indicate which operations an entity can support. They do not grant authorization by themselves.

TransformLock and other operational restrictions must be enforced by authoritative application contracts.

A disabled handle is a user-interface indication, not a substitute for application-level validation.

## 10. Interaction Lifecycle

An Interaction Session follows these stages:

1. Input initiation.
2. Selection and target resolution.
3. Effective mode and manipulator resolution.
4. Initial target state and revision capture.
5. Input interpretation and coordinate resolution.
6. Constraint evaluation.
7. Preview generation and propagation.
8. Validation.
9. Commit or cancellation.

### 10.1 Preview and Commit

Preview state is distinct from committed Scene state.

Preview updates must not generate independent undo operations.

A successful interaction commits one coherent logical operation and produces one corresponding undoable operation.

Cancellation restores the last accepted state without committing the preview.

### 10.2 State Consistency and Invalidation

At initiation, the session captures the resolved target set and relevant state revision.

If an external change invalidates the captured state, including changes from another editor, viewport, undo operation, or background process, the session must:

- Invalidate the active preview.
- Restore the last accepted state.
- Cancel the session.
- Release input capture and interaction resources.
- Notify the user that the operation was interrupted because the target state changed.

Automatic rebase or merge is outside the scope of this framework.

### 10.3 Discrete Input and Coalescing

Numeric input and keyboard increments must use the same session and commit contracts as direct manipulation.

A discrete input event does not necessarily create an independent session or undo operation.

Consecutive compatible events may be coalesced into one logical operation according to an explicit coalescing policy, considering target set, operation type, interaction context, and temporal continuity.

The coalescing policy must preserve predictable undo and redo behavior.

### 10.4 Concurrent Sessions

The default policy permits only one active Interaction Session for a given resolved target set.

Independent sessions may operate concurrently only when their target sets and state dependencies do not conflict and the application layer supports their consistency requirements.

Multitouch or multiple Viewports do not automatically authorize concurrent sessions on the same targets.

## 11. Multi-Viewport Integration

The Viewport receiving the initiating input owns the interaction control for that session.

Preview changes must propagate to all relevant Viewports displaying affected targets.

Each Viewport renders the resulting preview according to its own camera, projection, and presentation context.

The framework coordinates preview propagation and session lifecycle but does not implement rendering.

Commit and cancellation must be consistently reflected in all affected Viewports.

## 12. Transform Feedback

The framework must provide feedback about the effective operation rather than merely reproducing raw pointer movement.

Feedback may include:

- Translation distance and direction.
- Rotation angle and axis.
- Scale factor or percentage.
- Active coordinate space and pivot.
- Applied constraints and snapping.
- Collision warnings or restrictions.
- Operation rejection and cancellation reasons.

Units must be explicit and consistent, using millimeters for spatial distances and degrees for angular values where appropriate.

Display rounding must not modify stored transformation values.

The Transform Feedback System defines detailed presentation, formatting, and visual behavior.

## 13. Spatial Transformation and Dimensional Fidelity

The framework coordinates transformations through explicit spatial transformation contracts.

### 13.1 Mathematical Representation

Spatial transformations must use mathematically appropriate representations:

- Matrices for affine transformations and transformation composition.
- Quaternions for rotation representation and interpolation where appropriate.
- Euler angles only as a presentation or input representation when required by the interface or a specialized workflow.

Euler angles must not be treated as the authoritative internal representation of arbitrary 3D rotation.

Coordinate conventions and transformation composition order must be explicitly defined by the Spatial Transformation system.

### 13.2 Transformation Semantics

Translation, rotation, and scale must preserve their defined mathematical and spatial semantics.

The framework must not independently implement transformation mathematics or alter transformation conventions.

### 13.3 Scale and Dimensional Fidelity

Scale operations must respect object-specific dimensional properties and application constraints.

The framework must not permit accidental deformation or dimensional changes in objects for which scale is unsupported or clinically inappropriate.

Uniform and non-uniform scale must be explicitly distinguished where supported.

For medical volumes, transformations must preserve the original voxel data unless a separate resampling operation is explicitly requested.

Volume placement, reorientation, registration, and resampling are distinct operations and must not be implicitly conflated.

## 14. Collision Integration

The framework may request collision evaluation through the Collision System.

The Collision System owns geometric detection and collision response. It does not assign clinical meaning to detected intersections.

Supported collision policies include:

- **Allow:** no collision restriction is applied.
- **Warn:** the operation is allowed with feedback.
- **Prevent:** the operation is rejected or constrained according to the defined response policy.

Not every geometric intersection is invalid. Contact or intersection may be intentional or clinically desirable, including occlusal contact, bone segment positioning, and guide adaptation.

Collision behavior must be configured according to the relevant object and interaction context.

The framework coordinates collision evaluation and response but does not implement collision algorithms.

## 15. Specialized Interaction Contexts

Specialized manipulators may define domain-specific interaction semantics.

Examples include:

- Mandibular transformation using anatomical references and controlled pivots.
- Dental manipulation using tooth long axes, tip, torque, and axial rotation.
- Implant manipulation using insertion axes and orientation constraints.
- Landmark manipulation preserving anatomical or surface anchoring requirements.
- Surgical segment manipulation respecting hierarchy and segment relationships.
- Annotation manipulation preserving attachment and reference relationships.
- Image-guided interaction using image coordinates and spatial registration.

These contexts must not be treated as interchangeable generic transformations.

Detailed clinical rules, specialized mathematical models, and interaction workflows belong to their respective domain-specific specifications.

## 16. Object Model and Scene Integration

The framework consumes relevant context from the Object Model and Scene through explicit application contracts.

Relevant information may include:

- Object Type.
- Semantic.
- Components.
- Properties.
- Capabilities.
- Tags.
- Scene hierarchy and relationships.
- Transform restrictions.
- Reference frames and spatial state.

The framework does not own these properties or determine their persistence.

Scene owns spatial membership, hierarchy, and committed transformation state.

The Object Model provides entity identity, data, semantics, and capabilities.

Tags remain organizational labels and must not independently determine manipulator selection, transformation compatibility, or clinical authorization.

## 17. Rejection, Errors, and Atomicity

All spatial operations must follow an explicit failure and rejection contract.

Possible outcomes include:

- Unsupported operation.
- No compatible manipulator.
- Ambiguous manipulator resolution.
- Incompatible target.
- Transform restriction or lock.
- Constraint conflict.
- Collision prevention.
- Application validation failure.
- State revision invalidation.
- Input or interaction failure.

A failed operation must not produce partial mutation.

Multi-target operations must be atomic: either all resolved targets are successfully updated, or none are.

A target must never be silently excluded to allow the remaining targets to proceed.

The application layer is responsible for authoritative validation and atomic execution.

The framework must communicate rejection and failure through understandable user feedback, including the affected target or restriction when available.

Errors must also be available through the relevant diagnostic and audit contracts.

## 18. Clinical Traceability

Every attempted spatial operation must produce a traceability record, including committed, rejected, cancelled, and invalidated interactions.

The record must distinguish the outcome and contain, as applicable:

- User identity.
- Software version.
- Timestamp.
- Target identifiers.
- Requested operation.
- Selected Mode and Effective Mode.
- Manipulator identity.
- Coordinate space and reference frame.
- Pivot definition.
- Applied constraints and collision policy.
- Initial and resulting transformation state, when available.
- Outcome and rejection or cancellation reason.

The record must represent the logical interaction operation rather than every raw pointer event.

The application and audit infrastructure own record persistence, retention, and access control.

Traceability records are distinct from Undo/Redo history. Undo/Redo supports reversible editing; traceability records document the attempted and executed operation.

## 19. Architectural Boundaries

| System | Responsibility |
|---|---|
| Spatial Interaction Framework | Coordinates spatial interaction and session lifecycle. |
| Input Adapters | Abstract input devices and UI-specific events. |
| Selection System | Picking and selection management. |
| Target Resolver | Resolves effective interaction targets. |
| Gizmo Framework | Provides manipulators, handles, and direct interaction elements. |
| Spatial Transformation | Defines mathematical transformations and composition. |
| Scene | Owns hierarchy, spatial state, and committed transforms. |
| Object Model | Owns entity data, semantics, properties, and capabilities. |
| Viewport | Provides camera, projection, and view context. |
| Rendering System | Presents committed and preview states. |
| Rendering Adapters | Bridge rendering implementations to framework contracts. |
| Collision System | Performs collision detection and response. |
| Application Layer | Validates, authorizes, and executes operations atomically. |
| Undo/Redo | Manages reversible committed operations. |
| Audit and Persistence | Records and persists traceability information. |

The framework core must not depend directly on VTK, Qt widgets, or concrete rendering classes.

VTK-specific behavior must be isolated behind rendering adapters and explicit contracts.

## 20. Testability

The framework must be testable without a real Viewport, rendering engine, or physical input device.

Tests must support synthetic:

- Interaction Events.
- Selection and target-resolution contexts.
- Interaction Contexts.
- View Contexts, including camera orientation, projection, zoom, and viewport dimensions.
- Constraint and collision responses.
- State revisions and invalidation events.

Tests must verify:

- Deterministic manipulator resolution.
- Independence from registration order, including tests using permutations of registration order.
- Selected Mode and Effective Mode behavior.
- Multi-selection cardinality and Global Manipulator enforcement.
- Atomicity and rejection of incompatible target sets.
- Constraint ordering and conflict handling.
- View-aware handle availability.
- Pointer capture and release behavior.
- Discrete input coalescing and undo behavior.
- Session invalidation and user feedback.
- Multi-Viewport preview propagation.
- Traceability outcomes.
- Independence from Qt and VTK in the framework core.

## 21. Architectural Invariants

The following rules are mandatory:

1. The framework coordinates interaction but does not own domain data or committed Scene state.
2. Input devices and UI implementations must remain abstracted from the framework core.
3. Selection and target resolution precede manipulator resolution.
4. Interaction cardinality is determined by resolved targets.
5. Any multi-target operation uses Global Mode and a Global Manipulator.
6. Every resolved target must be individually compatible with the operation.
7. Multi-target operations are atomic and must never silently omit targets.
8. Selected Mode and Effective Mode are distinct.
9. Manipulator resolution must be deterministic and independent of registration order.
10. Coordinate Space, Reference Frame, Anatomical Reference, and Pivot are distinct concepts.
11. Constraints must follow explicit evaluation and conflict-resolution policies.
12. Collision response must be followed by final application validation.
13. Preview state must remain distinct from committed state.
14. Invalidated sessions must be cancelled explicitly and communicated to the user.
15. Concurrent sessions must not introduce conflicting mutations.
16. Rendering and VTK dependencies must remain outside the framework core.
17. Failed operations must not produce partial mutation.
18. Every attempted spatial operation must be traceable.
19. Mathematical transformation semantics belong to the Spatial Transformation system.
20. Clinical semantics and authorization remain outside the framework's authority.

## 22. Extensibility

The framework must support future extensions without changing its core responsibilities, including:

- Additional manipulators and handles.
- New interaction modes and specialized contexts.
- Additional input devices and adapters.
- New coordinate spaces and reference systems.
- Advanced constraints and collision policies.
- Deformation and registration workflows.
- Measurement and annotation interactions.
- Image-guided and navigation-based interactions.
- External spatial controllers and devices.

Extensions must use explicit contracts and preserve the architectural invariants defined in this specification.