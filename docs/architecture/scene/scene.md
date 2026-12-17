# Scene — Architectural Specification

## 1. Purpose and Scope

A **Scene** represents the spatial organization of domain objects within a specific planning context in CranioZ.

It is a domain-level concept, independent of UI, rendering engines, Viewports, and visualization frameworks.

A Scene defines:

- Object membership.
- Spatial hierarchy.
- Scene-specific object transforms.
- Coordinate-system conventions.
- Reference-frame associations.
- Spatial relationships between participating objects.

A Scene does not own domain objects, their lifecycle, their intrinsic data, or their visual presentation.

> **The DomainObjectStore owns objects. The Scene organizes their spatial state within a planning context.**

The fundamental distinction is:

| Concept | Responsibility |
|---|---|
| Domain Object | What an object is and what data it contains |
| DomainObjectStore | Canonical object identity and lifecycle |
| Scene | Where objects participate and how they are spatially organized |
| Presentation State | How objects are displayed |
| Rendering Representation | Technical representation used to visualize an object |
| Viewport | Where a View is presented |

A Domain Object, Scene, Rendering Actor, and Viewport are distinct entities.

---

## 2. Architectural Position

The Scene belongs to the Domain layer.

The architecture separates:

- **UI:** Areas, Editors, Toolbars, Overlays, and Viewports.
- **Application:** Tools, Commands, Services, Flows, Transactions, and Event Coordination.
- **Domain:** Project, DomainObjectStore, Scenes, Domain Objects, and spatial models.
- **Infrastructure:** Persistence adapters, DICOM, VTK, ITK, geometry libraries, rendering adapters, and spatial indexes.

The Scene must not depend on Infrastructure implementations.

A View is a visual representation of an aspect of the Scene. It is rendered inside a Viewport, hosted by an Editor, which is hosted by an Area.

The Scene does not know about Views, Viewports, Editors, or Areas.

---

## 3. Project and Scene Context

A Scene always belongs to a Project. The Project provides its persistent boundary.

Conceptually:

```text
Project
├── DomainObjectStore
│   ├── Maxilla
│   ├── Mandible
│   ├── CT Volume
│   └── Surgical Splint
│
└── Scenes
    ├── Initial State
    ├── Surgical Plan
    └── Simulation
```

A Project may contain multiple Scenes. Each Scene represents a distinct spatial planning context and may reference the same canonical Domain Objects.

The Project is responsible for coordinating the persistence of its complete state. The Scene does not independently manage storage or Project lifecycle.

---

## 4. DomainObjectStore and Object Identity

The **DomainObjectStore** is the Project-scoped registry and lifecycle authority for Domain Objects.

It provides:

- Canonical object identity.
- Object registration and removal.
- Object lookup.
- Project-level lifecycle management.
- A consistent reference boundary for Scenes.

Object identity must be stable and independent of Scene membership, display name, filesystem path, or rendering representation.

The same Domain Object may participate in multiple Scenes without creating canonical copies.

The detailed DomainObjectStore contract belongs to the Domain Object architecture.

---

## 5. Ownership and Membership

Object ownership and Scene membership are distinct.

**Ownership**

The DomainObjectStore owns the canonical lifecycle of a Domain Object.

**Membership**

A Scene references a Domain Object through its stable identifier.

```text
DomainObjectStore
├── Mandible
├── Maxilla
└── Splint

Scene A
├── Mandible
└── Maxilla

Scene B
├── Mandible
└── Splint
```

A Scene must not duplicate canonical Domain Objects.

Every membership reference must resolve to an object registered in the DomainObjectStore of the same Project.

An object may belong to multiple Scenes, with different spatial configurations in each.

---

## 6. Membership Integrity and Removal

Scene membership must remain consistent with the DomainObjectStore.

The following operations have different meanings:

```python
scene.remove_object(object_id)
```

Removes the object's membership from one Scene. The Domain Object remains in the Project.

```python
domain_object_store.remove(object_id)
```

Removes the canonical Domain Object from the Project.

An object cannot be removed from the DomainObjectStore while it remains a member of any Scene.

Project-level object removal must therefore be coordinated by the Application layer:

```text
Remove Object from Project
        │
        ▼
Check Scene Memberships
        │
        ├── Membership exists → Reject or resolve dependencies
        │
        └── No membership → Remove from DomainObjectStore
```

The Scene does not independently coordinate Project-wide object deletion.

---

## 7. Scene Core

The Scene Core contains only the state required to define its spatial context:

- Scene identity and metadata.
- Object membership.
- Spatial hierarchy.
- Scene-specific transforms.
- Coordinate-system definition.
- Persistent reference-frame associations.
- Spatial relationships.

The Scene must remain deliberately focused. It is not a general-purpose container for Project state.

The following responsibilities remain outside the Scene Core:

- Domain Object lifecycle and intrinsic data.
- Material definitions and material assignments.
- Clinical classification and tags.
- Rendering and presentation state.
- UI selection and interaction.
- Project lifecycle and persistence infrastructure.
- Clinical workflow execution.

---

## 8. Spatial Hierarchy

Spatial hierarchy represents parent-child relationships within a Scene.

It provides a structure for organizing objects and composing their transforms.

Example:

```text
Scene
└── Mandible
    ├── Left Segment
    └── Right Segment
```

A hierarchy may also include persistent reference objects:

```text
Scene
└── Patient Reference
    ├── Maxilla
    └── Mandible
```

Hierarchy belongs to the Scene because the same object may have different spatial parents in different planning contexts.

### Hierarchy Constraints

- An object may have at most one parent within a Scene.
- The hierarchy must not contain cycles.
- Parent and child references must resolve to valid Scene members.
- An object without a parent is a root member.
- Hierarchy changes must preserve transform consistency.

Conceptual operations:

```python
set_parent(child_id, parent_id)
get_parent(object_id)
iter_children(object_id)
iter_subtree(object_id)
```

The hierarchy does not establish ownership or clinical dependency.

---

## 9. Scene Transforms

The Scene maintains the spatial transforms of its members relative to the Scene coordinate system or their spatial parents.

A transform is contextual: the same Domain Object may have different transforms in different Scenes.

```text
Scene A                 Scene B
└── Mandible            └── Mandible
    └── Transform A         └── Transform B
```

Transforms are represented through domain-level geometry abstractions.

For a parent-child hierarchy:

\[
T_{\text{scene,child}} =
T_{\text{scene,parent}} \cdot T_{\text{parent,child}}
\]

For deeper hierarchies, the global transform is obtained by composing the transforms along the parent chain.

The Scene must not depend directly on NumPy, VTK, OCCT, or another concrete geometry implementation.

### Rigid Transformations

Rigid transformations are first-class Scene operations.

They are appropriate for spatial movement of:

- Bone segments.
- Dental models.
- Implants.
- Plates.
- Splints.
- Surgical guides.
- Reference objects.

A rigid transformation preserves distances, angles, and topology.

The Scene uses a validated domain-level rigid transformation type.

### Deformable Transformations

Deformation is distinct from rigid Scene transformation.

Examples include:

- Displacement fields.
- Morph targets.
- Facial rigs.
- Mesh deformation models.
- Simulation-specific deformation fields.

The deformation representation belongs to the relevant Domain Object or specialized domain model. The Scene may provide the spatial context and rigid placement in which that representation is interpreted.

The Scene must not become a general deformation engine.

---

## 10. Coordinate System and Reference Frames

Each Scene defines a global technical coordinate system.

The project-wide geometry convention establishes:

- Units.
- Handedness.
- Axis orientation.
- Origin convention.

CranioZ uses millimetres (mm) for Scene spatial measurements. The canonical internal coordinate convention and transformations between external conventions are defined in the geometry architecture and relevant ADRs.

The Scene origin is a technical reference frame. It must not be confused with clinically meaningful anatomical reference frames.

Examples:

```text
Scene Coordinate System
├── Patient Reference Frame
├── Cranial Reference Frame
├── Maxillary Reference Frame
└── Mandibular Reference Frame
```

A persistent reference frame with clinical meaning may be represented by a Domain Object. A temporary mathematical frame may exist only as transient computational state.

The Scene stores the associations and transformations required to interpret its spatial context.

---

## 11. Spatial Relationships

Not all relationships are parent-child relationships.

The Scene may maintain spatial relationships between valid Scene members when those relationships are necessary to describe their spatial context.

A conceptual relationship may contain:

```python
SpatialRelationship:
    source_id
    target_id
    relationship_type
    directed
    data
```

Examples include:

- Spatial registration between imaging datasets.
- Spatial attachment between a plate and a bone.
- Alignment between reference frames.
- Other explicitly defined spatial constraints.

Relationship types define their own cardinality and validation rules. They may be directed or symmetric, unique or non-unique, and one-to-one or many-to-many.

Duplicate relationships must not be silently created.

### Relationship Boundaries

The Scene must not become the repository for every relationship between Domain Objects.

The following distinctions apply:

| Relationship | Appropriate responsibility |
|---|---|
| Parent-child spatial hierarchy | Scene |
| Spatial registration | Scene spatial state |
| Spatial attachment or alignment | Scene, when spatially meaningful |
| DerivedFrom / provenance | Domain or Project relationship model |
| Workflow dependency | Application / workflow model |
| Clinical classification | Domain Object semantics |
| Object tags | Domain Object metadata |

A relationship belongs to the Scene only when it describes spatial organization or spatial interpretation within that Scene.

### Relationship Integrity

All required relationship endpoints must resolve to valid Scene members.

Removing membership must remove or explicitly resolve relationships that depend on that membership.

The Scene must never retain active relationships with invalid endpoints.

---

## 12. Object Data, Regions, and Materials

The Scene organizes objects spatially but does not own their intrinsic data or specialized properties.

**Geometry and imaging data** belong to their respective Domain Objects.

**Clinical classification and tags** belong to Domain Object metadata. Tags support filtering and organization and do not influence Scene membership or spatial behavior.

**Material Assignment** belongs to the Domain Object, not to the Scene. A material assignment remains consistent when an object participates in multiple Scenes.

**Material Definitions** are managed by the Material System and Project Material Library.

**Regions** represent spatial or semantic subdivisions associated with an object. Their representation and lifecycle belong to the appropriate Domain Object or region model. The Scene may provide the coordinate context in which regions are interpreted, but it does not own region-painting or deformation workflows.

These boundaries prevent Scene from becoming a general-purpose container for object properties.

---

## 13. Registration and Derived Objects

Registration establishes spatial correspondence between coordinate systems.

For example:

```text
CT
│ T_ct_to_scene
▼
Scene
▲ T_ios_to_scene
│
IOS
```

Registration algorithms belong to domain/application services or infrastructure-backed computation. The Scene stores the accepted transformations and relevant spatial relationships.

Derived objects are different from spatial relationships.

Examples:

```text
CT → Segmentation → Bone Mesh

Mandible → Osteotomy Operation → Osteotomy Segments

CT + Facial Scan → Registration → Registered Facial Model
```

The application or module performs these operations.

The Domain Object model or Project relationship model records provenance and derivation dependencies. The Scene maintains the spatial organization of the resulting objects.

This separation supports reproducibility, dependency tracking, invalidation, regeneration, and persistence without making the Scene responsible for clinical algorithms.

---

## 14. Measurements

Measurements are interpreted within the Scene coordinate system unless explicitly associated with another reference frame.

Examples include:

- Distance.
- Angle.
- Plane relationships.
- Spatial displacement.

Measurement algorithms belong to domain or application services.

The Scene provides the spatial context required for consistent interpretation.

---

## 15. Presentation and Rendering Independence

The Scene is independent of rendering engines and visual presentation.

It must not contain:

- `vtkActor`, `vtkRenderer`, or `vtkMapper`.
- Cameras, lights, or OpenGL state.
- Viewport or Editor instances.
- Rendering-specific visibility or selection state.

Presentation properties include:

- Color.
- Opacity.
- Visibility.
- Representation mode.
- Shading.
- Edge display.
- Viewport-specific selection and highlighting.

These properties belong to the appropriate presentation state, not the Scene Core.

The same Scene member may have different visual states in different Viewports.

```text
Scene
  │
  ├── Viewport A → Visible, opaque surface
  │
  ├── Viewport B → Hidden
  │
  └── Viewport C → Translucent surface
```

Scene membership does not imply visibility.

Selection is an Application/UI concern and must not be stored as intrinsic Scene state.

### Rendering Architecture

The Editor consumes Scene state through read-only application contracts, such as `SceneQuery`.

A Rendering Adapter translates the relevant domain and application representations into rendering-specific objects.

```text
Scene
  │
  ▼
SceneQuery
  │
  ▼
Editor / Viewport
  │
  ▼
Rendering Adapter
  │
  ▼
Rendering Representation
  │
  ▼
View
```

A VTK implementation may include:

- `VTKActorFactory` — creates VTK representations.
- `ActorRegistry` — maps object IDs to rendering instances.
- `VTKSceneRenderer` — coordinates the VTK rendering context.
- `SceneBridge` — synchronizes committed Scene changes with rendering representations.

These components belong to Infrastructure or UI integration. They do not transfer ownership of spatial state to the rendering layer.

The same Domain Object may have multiple rendering representations across different Viewports and Editors.

---

## 16. Temporary and Preview Objects

Temporary computational objects may include:

- Cutting planes.
- Boolean operands.
- Collision proxies.
- Registration markers.
- Preview osteotomies.
- Temporary splints.
- Simulation results.
- Construction geometry.

Temporary objects must not automatically become persistent Project objects.

Only objects intended to become part of the persistent domain model are registered in the DomainObjectStore.

Transient preview state belongs to the relevant application operation, module, or session context. If a temporary object must participate in Scene queries, its lifetime and membership must be explicitly scoped and must not imply persistent registration.

---

## 17. Scene API and Mutations

The Scene exposes domain operations independent of UI and rendering frameworks.

Conceptual operations include:

**Membership**

```python
add_object(object_id)
remove_object(object_id)
contains(object_id)
iter_objects()
```

**Hierarchy**

```python
set_parent(child_id, parent_id)
get_parent(object_id)
iter_children(object_id)
iter_subtree(object_id)
```

**Transforms**

```python
get_transform(object_id)
set_transform(object_id, transform)
```

**Spatial relationships**

```python
add_relationship(relationship)
remove_relationship(relationship_id)
get_relationships(object_id)
iter_relationships()
```

The API must validate membership, hierarchy, transforms, and relationship integrity.

Scene mutations should be initiated through Application Commands rather than direct UI manipulation.

Examples:

- `AddObjectToScene`
- `RemoveObjectFromScene`
- `SetParent`
- `TransformObject`
- `AddSpatialRelationship`
- `RemoveSpatialRelationship`

The Application layer coordinates validation, transactions, undo/redo, and event publication.

---

## 18. Transactions and Snapshots

Complex planning operations may modify multiple Domain Objects and Scene state.

For example, a Le Fort I movement may affect:

- Maxillary segment transforms.
- Dental model alignment.
- Cephalometric landmarks.
- Surgical splint geometry.
- Relevant spatial relationships.

The Application Core coordinates such operations as logical transactions.

The Scene provides a state model that can be captured and restored, but does not own transaction orchestration.

### Transaction Snapshot

A transaction snapshot contains the state necessary to restore the affected logical operation.

It may include:

- Membership changes.
- Hierarchy changes.
- Previous transforms.
- Spatial relationship changes.
- Modified Domain Object state, when required.

Large geometry payloads should not be duplicated unnecessarily. Immutable payloads may be shared by reference when safe.

### Computation Snapshot

A computation snapshot provides stable input for asynchronous processing.

It may contain:

- Geometry and volume data.
- Landmarks.
- Transforms.
- Reference frames.
- Relevant metadata.

Requirements include stable read access, immutability, worker-thread safety, and efficient transfer or sharing.

Transaction and computation snapshots may share infrastructure but have distinct contracts.

### Transaction Semantics

Events generated during a transaction are not interpreted as committed state until the transaction succeeds.

A failed operation must restore the affected state without exposing a partially committed planning result.

---

## 19. Scene Events

Meaningful Scene mutations generate semantic events.

Examples:

| Event | Meaning |
|---|---|
| `ObjectAddedToScene` | An object became a Scene member |
| `ObjectRemovedFromScene` | An object ceased to be a Scene member |
| `ObjectTransformed` | An object's Scene transform changed |
| `ParentChanged` | Spatial hierarchy changed |
| `SpatialRelationshipAdded` | A spatial relationship was created |
| `SpatialRelationshipRemoved` | A spatial relationship was removed |

Events describe accepted state changes, not UI interactions.

For example, `ObjectTransformed` is a semantic event; `MouseDragged` is not.

A generic `SceneChanged` event should not replace meaningful event types.

### Event Semantics

Events should provide sufficient information for observers to identify the committed change.

For example:

```text
ObjectTransformed
├── scene_id
├── object_id
├── previous_transform
└── new_transform
```

Within a committed transaction, event ordering must be deterministic.

Observers must not depend on another observer having processed an event first. If an operation depends on another operation, that dependency belongs in the Application layer.

Transaction boundaries distinguish pending changes from committed state:

```text
TransactionStarted
        │
        ▼
Scene Mutations
        │
        ├── TransactionCommitted
        │
        └── TransactionRolledBack
```

Events are published through the Application Event Bus according to the application's event contracts.

---

## 20. Spatial Services and Concurrency

The Scene does not directly manage spatial indexing or computational performance.

External services may maintain derived spatial structures, including:

- Spatial indexes.
- Bounding-volume hierarchies.
- Collision structures.
- Nearest-neighbor indexes.
- Proximity and intersection queries.
- Region-of-interest queries.

These services observe committed Scene changes and update their derived state.

The Scene remains the authority for its spatial domain state; spatial indexes are derived representations.

### Threading

The live Scene is application-thread confined by default.

Worker threads must not mutate the live Scene.

Long-running operations such as segmentation, registration, mesh processing, collision computation, and deformation simulation operate on stable computation snapshots.

```text
Application Thread
        │
        ▼
      Scene
        │
        ▼
Computation Snapshot
        │
        ▼
    Worker Thread
        │
        ▼
  Computation Result
        │
        ▼
Application Command
        │
        ▼
Application Thread
        │
        ▼
Validated Scene Update
```

When concurrent access is required, immutable snapshots or explicitly defined read models must be used.

---

## 21. Persistence and Serialization

Scene state is persisted as part of the Project.

The Project Management subsystem coordinates the persistence lifecycle. The Project Repository remains the authoritative persistence abstraction.

The Scene must not access Project Storage, filesystem paths, or persistence infrastructure directly.

The serialized Scene representation includes:

- Scene identity and metadata.
- Coordinate-system definition.
- Object membership references.
- Spatial hierarchy.
- Scene-specific transforms.
- Persistent spatial relationships.
- Persistent reference-frame associations.

Large binary assets, such as DICOM data and mesh payloads, are managed through the corresponding Domain Object and Project persistence contracts.

Conceptually:

```text
Project Persistence
├── Domain Object State
│   ├── Object Identity
│   ├── Metadata
│   └── Data Asset References
│
└── Scene State
    ├── Membership
    ├── Hierarchy
    ├── Transforms
    ├── Relationships
    └── Reference Frames
```

### Deserialization and Integrity

Deserialization must resolve Scene references against the Project's DomainObjectStore.

It must reject or explicitly handle:

- Missing object references.
- Cross-Project references.
- Invalid hierarchy references.
- Hierarchy cycles.
- Invalid relationship endpoints.
- Invalid transforms or coordinate conventions.
- Unsupported schema versions.
- Missing required assets.

Schema migration belongs to the Project persistence architecture. The Scene must not independently implement Project schema migration.

---

## 22. Multiple Scenes

A Project may contain multiple Scenes.

Examples include:

- Initial State.
- Surgical Plan.
- Simulation.
- Postoperative Comparison.

Different Scenes may reference the same Domain Objects while maintaining different memberships, hierarchies, transforms, and spatial relationships.

For example, a Mandible may participate in both an Initial State Scene and a Surgical Plan Scene with different transforms.

The DomainObjectStore owns the canonical Mandible. Each Scene maintains its own spatial organization.

The active Scene is application/runtime state, not a global property of the Domain Object or an intrinsic property of the Project.

A Flow may operate on one or more Scenes. Flow orchestration remains outside the Scene.

---

## 23. Integration with Flows, Modules, and Editors

### Flows

A Flow coordinates clinical operations across modules and may consume or modify one or more Scenes.

```text
Orthognathic Flow
├── Tomography
├── Models
├── Cephalometry
├── Registration
├── Osteotomy
└── Splint
```

The Flow orchestrates operations. The Scene provides spatial state.

The Scene does not know which Flow is executing.

### Modules

Modules create, modify, and consume Scene state through Application Commands and Services.

For example:

```text
Segmentation Module
        │
        ▼
Create Bone Object
        │
        ▼
DomainObjectStore
        │
        ▼
Add Object to Scene

Osteotomy Module
        │
        ▼
Create Osteotomy Segments
        │
        ▼
DomainObjectStore
        │
        ▼
Add to Scene Hierarchy
        │
        ▼
Apply Scene Transforms
```

Modules must not bypass Domain and Application boundaries by manipulating rendering actors directly.

### Editors

Editors consume Scene state through appropriate read contracts and present it through their Viewports.

Multiple Editors may consume the same Scene, each producing different Views.

Viewport-specific cameras, orientations, visibility, selection, and representation modes remain outside the Scene.

---

## 24. Architectural Invariants

The following rules define the mandatory Scene boundaries.

1. A Scene belongs to exactly one Project.
2. The DomainObjectStore is the canonical authority for Domain Object identity and lifecycle.
3. A Scene references Domain Objects through stable identifiers.
4. Scene membership does not transfer object ownership.
5. Every persistent Scene membership reference must resolve to a valid object in the same Project.
6. An object cannot be removed from the DomainObjectStore while it remains a member of any Scene.
7. An object may participate in multiple Scenes with different spatial configurations.
8. Each object may have at most one parent within a Scene.
9. Scene hierarchy must not contain cycles.
10. Parent-child relationships and transforms are Scene-specific.
11. Scene transforms use validated domain-level geometry abstractions.
12. Deformable representations are not equivalent to rigid Scene transforms.
13. Spatial relationships must have valid endpoints and explicit relationship semantics.
14. Non-spatial provenance and workflow dependencies must not be indiscriminately stored in the Scene.
15. Material Definitions and Material Assignments do not belong to the Scene.
16. Clinical classification and tags do not define Scene membership or spatial behavior.
17. Presentation state, selection, and viewport visibility are independent of Scene membership.
18. The Scene must not depend on rendering engines, UI components, or infrastructure implementations.
19. Scene mutations are coordinated through Application Commands and Services.
20. The Application Core owns transaction orchestration and rollback.
21. Worker threads must not mutate the live Scene.
22. Scene persistence is coordinated through the Project persistence boundary.
23. Spatial indexes and rendering representations are derived state, not Scene authorities.
24. Multiple Scenes may reference the same Domain Objects without duplicating their canonical identity.

---

## 25. Related Architecture Documents

This specification should be read together with:

- `project.md` — Project lifecycle and persistence boundary.
- `objects.md` / Datatypes documentation — Domain Object model and lifecycle.
- `patient.md` — Patient domain entity.
- Geometry documentation — Coordinate systems, transforms, and spatial conventions.
- Material System documentation — Material Definitions and Assignments.
- Object Properties Editor documentation — Object and presentation property editing.
- Workspace documentation — Areas, Editors, and runtime organization.
- Application documentation — Commands, Services, Transactions, and Events.
- Infrastructure documentation — Persistence, rendering adapters, and spatial services.
- Flow and Module documentation — Clinical workflow execution.

Relevant ADRs define the implementation-specific decisions for Scene persistence, spatial relationships, geometry conventions, transactions, and event delivery.

---

## Architectural Summary

The Scene is the domain-level spatial context of CranioZ.

```text
Project
├── DomainObjectStore
│   └── Canonical Domain Objects
│
└── Scenes
    ├── Membership
    ├── Spatial Hierarchy
    ├── Scene Transforms
    ├── Reference Frames
    └── Spatial Relationships
```

The architectural responsibilities remain distinct:

| Component | Authority |
|---|---|
| Project Manager | Project lifecycle |
| Project Repository | Authoritative Project persistence |
| DomainObjectStore | Canonical Domain Object identity and lifecycle |
| Scene | Spatial organization within a planning context |
| Application Core | Commands, Services, Transactions, and orchestration |
| Material System | Material Definitions and Library |
| Domain Object | Intrinsic data, metadata, and Material Assignment |
| Presentation State | Visual properties and viewport-specific state |
| Rendering Adapter | Translation into rendering representations |
| Viewport | Presentation of a View |
| Editor | Hosts Viewports and Tools |
| Area | Hosts Editors |
| Workspace | Hosts Areas and Overlays |

**The DomainObjectStore owns the objects. The Scene organizes their spatial state. The Application Core coordinates changes. The Project provides the persistence boundary. Rendering and presentation remain independent of the domain model.**

This separation provides CranioZ with a multi-Scene, rendering-independent spatial architecture suitable for clinical planning, simulation, visualization, and future extensions.