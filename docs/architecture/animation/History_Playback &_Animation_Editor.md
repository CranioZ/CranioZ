# Temporal and Animation System
## History Playback & Animation Editor

**Project:** CranioZ  
**Document Type:** Architectural and Functional Specification  
**Status:** Proposed  
**Scope:** Core Infrastructure, Modules, Editors and Workspace

---

## 1. Overview

CranioZ will provide two complementary temporal features for reviewing clinical workflows and creating 3D animations:

1. **History Playback:** A contextual component that allows users to navigate through the successive stages of operations performed by a clinical module, visualizing the corresponding states in the 3D Editor.
2. **Animation Editor:** An independent Editor dedicated to creating, editing and playing animations using objects and properties available in the project.

Although both features involve temporal navigation and playback controls, they have fundamentally different purposes and data models.

History Playback represents the evolution of operations performed during a workflow. Animation Editor provides an environment for authoring visual sequences.

These features should share appropriate playback infrastructure without sharing their domain responsibilities.

## 2. Architectural Principles

The implementation must follow the existing CranioZ architecture.

### 2.1 Separation of Responsibilities

- Modules own their clinical operations and provide the stages available for History Playback.
- History Playback controls navigation through module-provided stages.
- The 3D Editor presents the corresponding visual state.
- Animation Editor provides an independent environment for animation authoring.
- Animation infrastructure manages temporal evaluation, playback and interpolation.
- Animation data must remain independent of the original clinical planning data.

### 2.2 Editor Independence

Animation Editor must be implemented as a regular CranioZ Editor.

Its initial placement will be the Workspace's Bottom Area, alongside other Editors such as Console, History, Nodes and AI Assistant.

Its identity must not depend on its Workspace position. Users should be able to rearrange it according to the existing Editor and Area architecture.

History Playback, in contrast, is a contextual interface component associated with the 3D Editor. It is not an independent Editor.

### 2.3 Reusable Infrastructure

The two features may share generic playback primitives, such as:

- Play and Pause.
- Stop.
- Previous and Next.
- Current temporal position.
- Playback speed.
- Playback state.

However, their execution mechanisms must remain distinct.

History Playback navigates discrete workflow stages, whereas Animation Editor evaluates continuous or interpolated temporal sequences.

---

# 3. History Playback

## 3.1 Purpose

History Playback allows users to review the evolution of operations performed within a clinical module.

It provides a visual representation of the successive stages of a workflow, enabling users to understand how the current result was obtained.

It is primarily intended for:

- Reviewing clinical operations.
- Understanding the evolution of a planning procedure.
- Inspecting intermediate results.
- Identifying problems introduced during a workflow.
- Comparing different stages of a procedure.
- Supporting clinical documentation and traceability.

## 3.2 User Interface

History Playback will be presented as a compact contextual component associated with the 3D Editor.

It may be activated through an appropriate Editor interface control and displayed as an overlay without permanently consuming the main visualization area.

The component should provide:

| Control | Responsibility |
|---|---|
| First | Navigate to the first available stage |
| Previous | Navigate to the previous stage |
| Play | Automatically advance through available stages |
| Pause | Suspend automatic playback |
| Next | Navigate to the next stage |
| Last | Navigate to the final stage |
| Settings | Access playback configuration |

The component should also communicate the current stage and the total number of available stages.

The visual representation should remain compact and consistent across different modules.

## 3.3 Module Integration

History Playback must be reusable across clinical modules.

Each module provides its own sequence of stages according to its functional domain.

Examples:

| Module | Possible History Stages |
|---|---|
| Segmentation | Initial volume, threshold configuration, segmentation refinement and final segmentation |
| Registration | Initial alignment, registration execution, refinement and final registration |
| Osteotomy | Original anatomy, osteotomy definition, osteotomy execution, segment separation and repositioning |
| Fixation Planning | Initial configuration, device positioning, adjustment and final fixation planning |
| Cephalometry | Landmark identification, measurement generation and analysis results |

These examples illustrate possible applications and do not impose a mandatory workflow on individual modules.

## 3.4 Stage Representation

Each stage should provide sufficient information for the 3D Editor to present its corresponding visual state.

A conceptual stage representation may include:

- Stage identifier.
- Display name.
- Description.
- Sequence position.
- Associated operation or workflow reference.
- Visual state reference.
- Optional metadata.

The implementation must distinguish between the historical record of an operation and the mechanism responsible for presenting its resulting state.

History Playback must not independently execute clinical operations to reconstruct historical states.

The mechanism for accessing historical visual states must be defined according to the underlying module and project data architecture.

## 3.5 Visualization Behavior

When the user selects a stage:

1. History Playback updates its current stage.
2. The module provides or resolves the corresponding visual state.
3. The 3D Editor updates its presentation.
4. The user can continue navigating through the available stages.

The 3D Editor remains responsible for visualization.

History Playback must not directly own or manipulate the internal rendering implementation.

## 3.6 Relationship with History and Undo/Redo

History Playback must not be confused with the application's general History system or Undo/Redo functionality.

These features have different responsibilities:

- **History Playback:** Reviews the evolution of operations and their resulting visual states.
- **History:** Provides access to recorded application or project events according to its own responsibilities.
- **Undo/Redo:** Reverses or reapplies supported modifications.

Navigating through History Playback must not automatically undo, redo or modify clinical operations.

---

# 4. Animation Editor

## 4.1 Purpose

Animation Editor provides a dedicated environment for creating and editing animations using objects and properties available in the CranioZ project.

Unlike History Playback, which presents an existing sequence of workflow stages, Animation Editor allows users to define their own temporal sequences.

Its primary objectives include:

- Creating surgical animations.
- Demonstrating osteotomy procedures.
- Visualizing bone segment movements.
- Presenting maxillary and mandibular repositioning.
- Demonstrating fixation device positioning.
- Creating educational and clinical presentations.
- Exporting animations as video.

## 4.2 Editor Placement

Animation Editor will initially be positioned in the Workspace's Bottom Area.

It will coexist with other Editors using the existing EditorStack and Area infrastructure.

Its initial placement is a workspace configuration, not a permanent architectural restriction.

Animation Editor must remain independent of the 3D Editor and must not be implemented as a specialized panel embedded inside it.

## 4.3 User Interface

The primary interface will be organized around a horizontal animation timeline.

Its main components include:

### Playback Controls

- Play.
- Pause.
- Stop.
- Previous keyframe.
- Next keyframe.
- Playback speed.
- Loop.

### Timeline

The Timeline represents the temporal extent of the animation.

It must support:

- Temporal navigation.
- Current-time indicator.
- Timeline zoom.
- Frame or time-based positioning.
- Animation duration.
- Keyframe visualization.

### Tracks

Tracks organize animated objects and properties.

Possible tracks include:

| Track | Example Properties |
|---|---|
| Maxilla | Position and rotation |
| Mandible | Position and rotation |
| Bone Segments | Individual segment transformations |
| Fixation | Device transformations and visibility |
| Camera | Position, orientation and camera parameters |
| Soft Tissue | Deformation data, when supported by an appropriate simulation system |

Tracks should support grouping to organize complex animations.

### Keyframes

Keyframes define the values of animated properties at specific temporal positions.

Examples include:

- Object position.
- Object rotation.
- Object visibility.
- Camera position.
- Camera orientation.
- Other supported animatable properties.

The animation engine evaluates intermediate values according to the interpolation configuration.

## 4.4 Animation Data

Animation data must be independent of the clinical planning state.

The animation may reference clinical objects, but its presentation transformations must not directly modify the original clinical planning data.

For example, animating the maxilla should not change the actual planned maxillary position.

The animation system must distinguish between:

- Clinical object data.
- Animation object references.
- Presentation transformations.
- Keyframe data.
- Temporal evaluation.

This separation is essential to prevent animation authoring from compromising clinical planning integrity.

## 4.5 Animation Workflow

A typical animation authoring workflow may include:

1. Open Animation Editor.
2. Select objects available in the project.
3. Create animation tracks.
4. Define initial object states.
5. Insert keyframes.
6. Define subsequent transformations.
7. Configure interpolation and timing.
8. Preview the animation.
9. Adjust camera movements and presentation properties.
10. Export the final animation.

The user must be able to modify the animation independently of the clinical operations that produced the referenced objects.

## 4.6 Surgical Animation Example

A possible orthognathic surgery animation could contain the following sequence:

| Time | Event |
|---|---|
| 0 s | Initial craniofacial anatomy |
| 2 s | Osteotomy planes visualization |
| 4 s | Bone segment separation |
| 6 s | Maxillary repositioning |
| 8 s | Mandibular repositioning |
| 10 s | Fixation device presentation |
| 12 s | Final surgical result |

This sequence is illustrative. Actual animation timing and content must remain user-configurable.

## 4.7 Video Export

Animation Editor should support exporting completed animations as video.

Export configuration may include:

- Resolution.
- Frame rate.
- Duration.
- Output format.
- Camera configuration.
- Rendering quality.

The implementation must ensure that exported animations reproduce the same temporal sequence evaluated in the Editor.

---

# 5. Relationship Between History Playback and Animation Editor

The two features are complementary but independent.

| Characteristic | History Playback | Animation Editor |
|---|---|---|
| Primary purpose | Review workflow evolution | Create animations |
| Main data | Workflow stages | Tracks and keyframes |
| Content origin | Clinical module | User-authored animation |
| Temporal navigation | Discrete stages | Continuous timeline |
| Main interface | Contextual component | Independent Editor |
| Primary visualization | 3D Editor | 3D Editor |
| Editing responsibility | No animation authoring | Animation authoring |
| Clinical data modification | No | No direct modification |

## 5.1 Potential Integration

A future integration may allow users to use module-provided workflow stages as references when constructing an animation.

For example, a user could review the stages of an Osteotomy workflow through History Playback and subsequently create a surgical animation using the resulting clinical objects and transformations.

This integration must not imply that the clinical history itself becomes an editable animation timeline.

The two data models must remain independent.

---

# 6. Shared Temporal Infrastructure

Although History Playback and Animation Editor have different responsibilities, they may reuse selected infrastructure.

Potential shared services and primitives include:

- Playback state management.
- Playback controls.
- Temporal position management.
- Playback speed configuration.
- Loop configuration.
- Frame and time conversion utilities.

The animation engine must additionally provide:

- Track evaluation.
- Keyframe management.
- Interpolation.
- Object transformation evaluation.
- Animation sequence management.

History Playback does not require the complete animation engine. Its primary responsibility is navigating a discrete sequence of module-provided stages.

The architecture should avoid introducing unnecessary abstractions or coupling between clinical workflow management and animation authoring.

---

# 7. Architectural Boundaries

The following responsibilities must remain explicit:

| Component | Responsibility | Must Not |
|---|---|---|
| Clinical Module | Define and execute clinical operations | Depend on Animation Editor implementation |
| Module Stage Provider | Expose stages and associated visual state references | Own the 3D rendering implementation |
| History Playback | Navigate through module-provided stages | Modify clinical operations |
| 3D Editor | Present the corresponding visual state | Own clinical workflow logic |
| Animation Editor | Provide animation authoring interface | Modify original clinical planning data |
| Animation Engine | Evaluate temporal animation data | Own clinical planning operations |
| Playback Controls | Provide reusable playback interactions | Contain module-specific business logic |

These boundaries should guide future implementation decisions.

---

# 8. Non-Goals

The initial implementation does not aim to provide:

- A universal clinical workflow reconstruction engine.
- A replacement for the application's History or Undo/Redo systems.
- A biomechanical simulation engine.
- Finite Element Analysis (FEA).
- Automatic soft-tissue deformation simulation.
- Automatic conversion of every clinical operation into an animation.
- A requirement that every module implement History Playback.
- A separate animation engine for each clinical module.

Biomechanical simulation and soft-tissue deformation may be considered future integrations.

---

# 9. Open Architectural Decisions

The following decisions require further discussion before implementation:

1. **Historical State Representation:** Determine how modules provide access to the visual states associated with historical stages.
2. **Stage Persistence:** Define whether stage records are persisted in the project or generated from existing operation records.
3. **Manual Review Markers:** Determine whether users can create custom review points in addition to module-generated stages.
4. **Animation Persistence:** Define the project-level storage model for animation sequences.
5. **Object References:** Define how animations reference clinical objects while preserving their identity and lifecycle.
6. **Interpolation:** Determine the initial supported interpolation methods.
7. **Camera Animation:** Define how camera transformations are represented and evaluated.
8. **Timeline Units:** Determine whether the timeline operates primarily in seconds, frames or both.
9. **Animation Export:** Define the initial video export formats and rendering pipeline.
10. **History Playback Presentation:** Determine whether the contextual component is activated through the Editor toolbar, an overlay control or another existing interface mechanism.

These decisions should be resolved through architectural discussion and, when necessary, dedicated ADRs.

---

# 10. Proposed Development Strategy

Implementation should proceed incrementally.

### Phase 1 — History Playback Foundation

- Define the module stage contract.
- Define the visual state reference mechanism.
- Implement the reusable History Playback component.
- Integrate it with the 3D Editor.
- Validate the implementation using the Osteotomy module.

### Phase 2 — Animation Infrastructure

- Define animation data structures.
- Implement temporal evaluation.
- Implement keyframe management.
- Implement interpolation.
- Define object reference handling.

### Phase 3 — Animation Editor

- Implement the independent Editor.
- Integrate it into the Workspace.
- Implement the Timeline.
- Implement Tracks and Keyframes.
- Integrate Playback Controls.
- Support initial object and camera transformations.

### Phase 4 — Surgical Animation

- Validate the animation workflow using orthognathic surgery cases.
- Support animation of maxillary and mandibular segments.
- Support fixation device presentation.
- Implement video export.
- Evaluate future integration with module-provided workflow stages.

---

# 11. Final Architectural Definition

CranioZ will provide two distinct temporal features:

**History Playback** is a reusable contextual component that allows clinical modules to expose and navigate through the successive stages of their operations, with the 3D Editor presenting the corresponding visual states.

**Animation Editor** is an independent Editor, initially positioned in the Workspace's Bottom Area, dedicated to creating, editing and playing animations using project objects and presentation transformations.

Both features may reuse generic temporal infrastructure, but their data models, responsibilities and interaction workflows must remain independent.

The fundamental distinction is:

- History Playback shows how the clinical work evolved.
- Animation Editor allows the user to decide how the clinical result should be visually presented.

This architecture provides a common foundation for clinical workflow review and professional surgical animation without compromising modularity, Editor independence or clinical data integrity.
