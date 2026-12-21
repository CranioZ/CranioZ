# Material Editor — Architectural Specification

## 1. Purpose and Scope

The Material Editor is an independent CranioZ Editor responsible for creating, inspecting, modifying, organizing, importing, and exporting material definitions.

It provides a unified interface for managing reusable material properties that may be assigned to compatible Domain Objects.

The Material System is independent of the Renderer, Scene, Object Properties Editor, and specialized clinical modules.

Its fundamental principles are:

- A **Material Definition** describes what a material is.
- A **Material Assignment** associates a material definition with a Domain Object.
- A **Material Library** organizes available material definitions.
- The **Project** owns the persistent Project Material Library.
- The **Material System** manages material-specific operations.
- The **Project Manager** remains the single authority for Project lifecycle.
- Renderers and specialized modules consume material information without owning material definitions.

The initial implementation prioritizes straightforward clinical workflows. Advanced mechanical properties and heterogeneous material distribution are supported as architectural extension points, not mandatory requirements.

---

## 2. Architectural Model

The Material System is an application-level subsystem responsible for material-specific domain and application operations.

| Component | Responsibility |
|---|---|
| Material Editor | User interface for managing material definitions |
| Material System | Coordinates material operations and application contracts |
| Material Library | Organizes definitions within an ownership scope |
| Material Application Service | Executes material-specific operations |
| Material Definition | Represents a reusable material |
| Material Assignment | Associates a Domain Object with a definition |
| Project Manager | Owns Project lifecycle and persistence coordination |
| Project Repository | Loads and persists Project state |
| Project Storage | Provides physical storage infrastructure |
| Object Properties Editor | Manages object-specific material assignments |
| Renderer | Consumes visual material properties |
| Specialized Modules | Consume material information for specific workflows |

The Material System must not:

- create, open, close, or delete Projects;
- independently manage Project lifecycle;
- access Project Storage or filesystem paths directly;
- own Scene lifecycle;
- implement rendering;
- execute specialized clinical operations.

Its operations must use the appropriate application contracts and active Project context.

### 2.1 Ownership Model

CranioZ distinguishes between application-owned built-in definitions and Project-owned definitions.

```text
APPLICATION
│
├── Project Management
│   ├── Project Manager
│   └── Project Repository
│
├── Material System
│   ├── Application Material Catalog
│   ├── Material Application Service
│   └── Material Import / Export
│
└── Application Event Bus

PROJECT
│
├── Project Material Library
├── Domain Objects
│   └── Material Assignments
├── Scenes
├── Imaging
├── Planning
└── Workflow State

WORKSPACE
│
├── Material Editor
├── Object Properties Editor
└── Viewports
```

The Application Material Catalog contains built-in definitions. Each Project owns its persistent collection of custom, imported, and duplicated definitions.

The Material System does not become a second Project Manager or an independent persistence authority.

---

## 3. Material Data Model

The Material System is based on three principal entities and an independent classification system.

### 3.1 Material Definition

A Material Definition is a reusable domain entity describing a material.

It contains:

- Identity;
- Classification;
- Visual Properties;
- optional Mechanical Properties;
- Metadata and Provenance;
- version and revision information.

Possible examples include:

- Bone;
- Titanium Grade 4;
- Titanium Grade 5;
- Stainless Steel 316L;
- PEEK;
- CFR-PEEK;
- Zirconia.

Different material grades and specifications must not be assumed equivalent.

### 3.2 Material Library

The Material Library organizes available definitions according to ownership.

**Application Material Catalog**
- Contains built-in definitions distributed with CranioZ.
- Definitions are immutable within a given version.
- Updates are delivered through application releases.

**Project Material Library**
- Contains project-created definitions.
- Contains imported definitions.
- Contains duplicated built-in definitions.
- Is part of the persistent Project state.

The Material Editor may present both catalogs in a unified browsing interface, but their ownership and modification rules must remain distinct.

### 3.3 Material Assignment

A Material Assignment establishes an explicit relationship between a Domain Object and a Material Definition.

The initial implementation supports one material assignment per entire object.

Multiple objects may reference the same definition. Changes to a shared definition affect all objects referencing it.

Material Assignment belongs to the Domain Object, not to the Scene. Therefore, an object participating in multiple Scenes retains the same material assignment.

The initial implementation does not support independent per-Scene assignments.

### 3.4 Material Classification

Material Classification organizes definitions according to their physical or engineering nature.

An illustrative hierarchy is:

```text
Biological
└── Bone

Metallic
├── Titanium
│   ├── Grade 4
│   └── Grade 5
└── Stainless Steel
    └── 316L

Polymer
├── PEEK
└── CFR-PEEK

Ceramic
└── Zirconia
```

This hierarchy is illustrative and must remain extensible.

Material Classification is independent of:

| Concept | Responsibility |
|---|---|
| Object Type | Defines the structural data type |
| Clinical Classification | Describes clinical or anatomical meaning |
| Material Classification | Describes the material |
| Tags | Provide contextual grouping and filtering |

Clinical Classification may suggest a material, such as Bone for a mandibular object or Titanium for an osteosynthesis plate. These suggestions are advisory, not mandatory.

Tags must never determine material classification, compatibility, or assignment.

---

## 4. Material Properties

### 4.1 Identity

A Material Definition should expose the following conceptual fields:

- `id`
- `name`
- `description`
- `classification`
- `origin`
- `version`
- `revision`

The identifier must be stable and independent of the display name. Renaming a material must not invalidate existing assignments.

### 4.2 Visual Properties

Visual Properties describe material appearance.

The initial model may include:

| Property | Description |
|---|---|
| `base_color` | Base material color |
| `opacity` | Material-level opacity |
| `roughness` | Surface roughness |
| `metallic` | Metallic response |

These must be renderer-independent domain values.

The Renderer translates them into its own rendering representation. The Material System must not store renderer-specific shader objects, GPU resources, or executable shader code.

Textures and advanced surface maps are future extensions, not initial requirements.

### 4.3 Mechanical Properties

Mechanical Properties are optional. A material may exist with visual properties only.

The initial conceptual model may support:

| Property | Description |
|---|---|
| `young_modulus` | Elastic modulus |
| `poisson_ratio` | Poisson's ratio |
| `density` | Mass density |
| `constitutive_model` | Constitutive behavior identifier |
| `anisotropy` | Anisotropic behavior information |

These properties may be consumed by future FEA, structural simulation, implant engineering, and other material-dependent workflows.

Their presence does not imply that CranioZ currently supports simulation.

### 4.4 Units

Mechanical values must use a consistent canonical internal unit system.

The initial recommendation is SI:

| Quantity | Canonical Unit |
|---|---|
| Length | m |
| Force | N |
| Stress | Pa |
| Young's Modulus | Pa |
| Density | kg/m³ |
| Poisson's Ratio | Dimensionless |

The interface may display convenient alternatives, such as MPa, GPa, or mm.

Conversions must occur at well-defined interface or application boundaries. Geometry unit conventions remain independently defined by the Geometry and Imaging architecture.

### 4.5 Metadata and Provenance

Optional metadata may include:

- manufacturer;
- supplier;
- material standard;
- commercial designation;
- source reference;
- author;
- creation and modification dates;
- provenance;
- notes.

Provenance must distinguish built-in, project-created, imported, and derived definitions.

Duplicated materials must preserve their origin through a `derived_from` reference containing the source material identifier and definition version.

---

## 5. Material Editor

The Material Editor is an independent Editor that may be placed in any compatible Workspace Area.

It is not embedded exclusively in the Object Properties Editor and does not depend on a specific Workspace location.

Its content is composed of a fixed Material Preview above a vertically
scrollable section stack. The sections are ordered as Library, General, Visual
Properties, Mechanical Properties, and Metadata and Provenance. Only Visual
Properties is expanded by default; all other sections are collapsed.

The Library section contains the selected material context and the Material
Library Browser. Selecting another material in the Library updates the preview
and the property groups. The editor uses one embedded surface and does not open
a floating Material presets window.

### 5.1 Material Library Browser

The browser provides:

- material browsing and searching;
- classification filtering;
- distinction between built-in and Project materials;
- material selection;
- material creation and duplication;
- import and export;
- identification of materials currently in use.

The interface must make ownership and editability clear. Built-in definitions must not appear directly editable.

### 5.2 Material Definition Inspector

The inspector displays and edits the selected definition.

Possible property groups:

**General**
- Name;
- Description;
- Classification;
- Origin;
- Version information.

**Visual Properties**
- Base Color;
- Opacity;
- Roughness;
- Metallic.

**Mechanical Properties**
- Young's Modulus;
- Poisson's Ratio;
- Density;
- Constitutive Model;
- Anisotropy.

**Metadata**
- Manufacturer;
- Standard;
- Source;
- Provenance;
- Notes.

Groups should be displayed according to the definition and supported properties. Mechanical Properties remain optional and must not complicate ordinary clinical use.

### 5.3 Material Preview

The Editor should provide a visual preview using standardized preview geometry
or another controlled presentation method. The preview is hosted above the
scrollable section stack and remains visible while that stack is scrolled or
when the Library section is collapsed.

The preview consumes the same renderer-independent Visual Properties used by the application.

It is a presentation feature, not the authoritative material representation, and must not modify the definition.

---

## 6. Material Assignment and Object Integration

The Material Editor and Object Properties Editor have separate responsibilities.

**Material Editor:** defines and manages material definitions.

**Object Properties Editor:** determines which material is assigned to a compatible Domain Object.

The Object Properties Editor may expose a contextual Material Assignment section containing:

- Assigned Material;
- material preview;
- Change Material;
- Edit Material;
- Remove Assignment.

The section is available only when the selected object supports material assignment.

Selecting Edit Material should open or focus the Material Editor with the corresponding definition selected.

The Object Properties Editor must not duplicate the complete Material Definition Inspector or modify Material Library persistence directly.

### 6.1 Assignment States

Two states must be distinguished.

**No Material Assignment**

A valid state in which the object has no explicit material. The Renderer uses its standard default appearance.

**Missing Material Reference**

An unresolved reference to a definition that cannot be recovered from the available catalog or persisted snapshot.

The original reference must be preserved and a warning displayed.

If a valid snapshot exists, the application may use it to recover the material's appearance and expose a recoverable or detached-reference state.

The application must never silently substitute an unrelated material.

### 6.2 Compatibility and Suggestions

Material compatibility may consider:

- Object Type;
- Clinical Classification;
- available capabilities;
- Material Classification;
- application context;
- specialized module requirements.

The Material System may provide compatibility information and advisory suggestions.

The initial implementation does not require a complex universal compatibility engine. Specific rules should be introduced only when justified by a concrete workflow.

Tags must not participate in material compatibility.

---

## 7. Project Integration and Persistence

The Project owns the persistent Project Material Library.

This follows the Project Management architecture, in which the Project Manager is the single application-level authority for Project lifecycle.

### 7.1 Project and Runtime Ownership

The Project Manager coordinates:

- project creation and initialization;
- project opening and closure;
- project metadata updates;
- persistence;
- project deletion;
- lifecycle events.

It does not implement material-specific operations.

The Material System performs material operations through application contracts and modifies the active Project state through the established persistence boundary.

`ProjectContext` is a runtime initialization context, not the Project itself and not a service locator.

The Material Editor must not require mutable Material Library instances or Material Services to be embedded in ProjectContext.

Runtime dependencies are supplied through application dependency injection.

Conceptually:

```text
Application Dependency Injection
│
├── Project Manager
├── Material Application Service
├── Material Persistence Contract
├── Command Dispatcher
└── Event Bus
        │
        ▼
     Workspace
        │
        └── Material Editor
```

### 7.2 Domain Object and Scene Relationship

The Project stores both the Material Library and Domain Objects with their assignments.

```text
Project
│
├── Material Library
│   ├── Bone
│   ├── Titanium Grade 4
│   └── PEEK
│
├── Domain Objects
│   ├── Mandible → Bone
│   ├── Osteosynthesis Plate → Titanium Grade 4
│   └── Surgical Guide → PEEK
│
└── Scenes
    ├── Preoperative Scene
    └── Planning Scene
```

The Domain Object owns its assignment. The Scene organizes object participation and spatial context but does not own Material Definitions or Material Assignments.

### 7.3 Persistence Boundary

Material-related state must be persisted through the Project persistence architecture.

The Project Repository remains the authoritative persistence abstraction. The Material System may define dedicated material persistence contracts, but their implementations must remain integrated with Project persistence.

```text
Material Editor
      │
      ▼
Material Application Service
      │
      ├── Material Library
      ├── Material Definitions
      └── Material Assignments
              │
              ▼
          Project State
              │
              ▼
      Project Persistence Boundary
              │
              ▼
       Project Repository
              │
              ▼
         Project Storage
```

The Material System must not access filesystem paths or write Project files directly.

The physical storage layout is an infrastructure decision.

### 7.4 Referential Integrity and Deletion

The Project must preserve definitions, assignments, built-in references, recovery snapshots, provenance, and relevant version information.

A Material Assignment must reference an existing or recoverable definition.

Deletion is blocked while active Domain Objects reference the definition.

The Material System must identify the referencing objects and require reassignment or removal of those assignments before allowing deletion.

### 7.5 Project Lifecycle

When a Project opens, the Material System resolves its Project Material Library and makes definitions available to the Workspace.

When a Project closes, project-specific runtime resources must be released or invalidated, including:

- loaded material definitions;
- project-specific caches;
- lookup services;
- event subscriptions;
- temporary previews and editing state.

The Material Editor may remain instantiated but must not display or modify the library of a closed Project.

Project deletion is controlled exclusively by the Project Manager. The Project Material Library is deleted as part of the Project's persistent representation. Application built-in definitions remain unaffected.

---

## 8. Material Operations

All accepted material operations must pass through application commands and Material Application Services.

The Material Editor must not directly modify persistent domain state.

The initial operations include:

- Create Material Definition;
- Update Material Definition;
- Duplicate Material Definition;
- Delete Material Definition;
- Assign Material;
- Remove Material Assignment;
- Import Material Package;
- Export Material Package.

### 8.1 Creation and Editing

Creating a material generates a unique identifier, validates the definition, assigns ownership to the active Project, and adds it to the Project Material Library.

New definitions must not be automatically assigned to the selected object.

Editing a Project-owned definition modifies the shared definition. All referencing objects observe the accepted changes.

Temporary interface edits must be distinguished from accepted application changes.

### 8.2 Built-in Duplication

Built-in definitions are immutable.

To customize one, the user must duplicate it. The duplicate:

- receives a new identifier;
- becomes Project-owned;
- preserves relevant properties and metadata;
- records its source identifier and version through `derived_from`.

Subsequent changes to the application catalog must not modify the duplicate.

### 8.3 Validation

Validation occurs at both interface and application/domain boundaries.

It includes identity, classification, numeric ranges, units, mechanical properties, provenance, and assignment references.

Application/domain validation is authoritative.

If an operation fails, the interface must restore the last accepted state and present an appropriate error.

### 8.4 Undo and Redo

Material operations integrate with the application undo/redo architecture.

Editing a shared Material Definition produces one logical history entry for that definition change, not one entry per referencing object.

Material Assignment changes are separate logical operations.

### 8.5 Concurrency

Material Definitions should expose a concurrency `revision`.

Editing follows an optimistic revision model:

1. Read the definition and its current revision.
2. Edit the definition.
3. Submit the change with the expected revision.
4. Validate the revision before committing.
5. Accept and increment the revision, or reject the stale update.

If another operation has modified the definition, the application must reject the stale edit, refresh the current definition, and allow reconciliation.

Silent last-write-wins behavior is not permitted.

Material Revision is independent of Material Definition Version and Project Revision. The broader Project concurrency strategy remains subject to its own ADR.

---

## 9. Import, Export and Versioning

Material import and export are Material System operations, independent of Project import and export.

Importing a material package adds definitions to the active Project Material Library. It must not create or open a Project.

Exporting produces a portable package independent of the internal Project persistence format.

### 9.1 Material Package

The Material System should define a dedicated, versioned interchange format.

The proposed `.czmaterial` extension is provisional and subject to an implementation decision.

The package should contain a manifest describing:

- package schema version;
- material identity;
- definition version;
- classification;
- visual properties;
- optional mechanical properties;
- metadata and provenance;
- derivation information;
- supported assets, when applicable.

The format must be independent of Project serialization, filesystem structure, runtime objects, and renderer-specific resources.

The initial implementation may use a single-file package. Arbitrary executable code and unrestricted shader payloads are prohibited.

### 9.2 Export and Import

Export should support individual or multiple selected definitions and preserve identity, properties, version, classification, and provenance.

Import must validate the entire package before modifying the Project Material Library.

Validation includes:

- package schema compatibility;
- definition structure;
- supported property types;
- numeric ranges and units;
- required identity fields;
- provenance;
- referenced assets, when supported;
- identifier conflicts.

Unsupported package schemas must be rejected without partial modification.

Import must not automatically assign materials to existing objects or silently overwrite definitions.

### 9.3 Identifier Conflicts

| Situation | Expected Behavior |
|---|---|
| Same ID and same definition version | Recognize as existing definition |
| Same ID and different definition version | Report conflict; do not overwrite |
| Same name and different ID | Preserve as distinct definitions and warn |
| New ID | Import as a new definition |

The user may explicitly resolve conflicts, for example by importing as a new definition with a new identifier.

### 9.4 Versioning

The following version concepts are independent:

| Version | Responsibility |
|---|---|
| Project Schema Version | Compatibility of persisted Project representation |
| Material Definition Version | Identity of a specific released or immutable definition |
| Material Package Schema Version | Compatibility of the interchange format |
| Material Revision | Optimistic concurrency during editing |

Built-in definitions are immutable within a given version. A changed built-in definition receives a new version.

Existing Projects must preserve the exact built-in identifier and version originally referenced, together with an immutable recovery snapshot sufficient to restore the definition.

Application updates must not silently replace definitions used by existing Projects.

Project-owned definitions may evolve through accepted edits. Their concurrency revision increments on each successful commit. Definition version metadata may be used when required for provenance, release, or interchange.

### 9.5 Portability and Migration

When resolving a built-in reference, the system should:

1. Resolve the exact built-in identifier and version if available.
2. Otherwise, recover the definition from its persisted snapshot.
3. If neither is available, preserve the reference and expose an unresolved Missing Material state.

The application must not silently substitute another definition.

Older material package schemas may be migrated when migration is safe and deterministic.

Unsupported future schemas must be rejected. Unknown properties must not be silently discarded.

Project Schema migrations remain under the Project persistence architecture. The Material System may provide material-specific migration logic through appropriate contracts but must not independently migrate the Project as a whole.

---

## 10. Application Integration

### 10.1 Application Events

Accepted material changes should be communicated through the Application Event Bus.

Possible events include:

| Event | Purpose |
|---|---|
| `MaterialDefinitionCreated` | A new definition was added |
| `MaterialDefinitionUpdated` | A definition was modified |
| `MaterialDefinitionDeleted` | A definition was removed |
| `MaterialAssigned` | A material was assigned |
| `MaterialAssignmentRemoved` | An assignment was removed |
| `MaterialLibraryChanged` | The library structure changed |

These events communicate accepted state changes and do not transfer ownership or replace application commands.

Subscribers may include the Material Editor, Object Properties Editor, Viewports, Renderer adapters, and specialized modules.

Project lifecycle events such as `ProjectOpened` and `ProjectClosed` initialize or release Project-scoped material resources.

Material changes must not independently invalidate the Project Catalog or Project Index. These are discovery projections, not representations of all internal Project state.

### 10.2 Renderer Integration

The Renderer consumes Visual Properties and translates them into its rendering representation.

It does not own, persist, or manage Material Definitions.

Effective opacity follows a consistent rule:

```text
effective_opacity =
    material_opacity × presentation_opacity
```

Where:

- `material_opacity` belongs to the Material Definition;
- `presentation_opacity` belongs to the object's presentation state in the relevant viewport or rendering context.

Presentation opacity is a multiplicative attenuation, not an absolute override.

Visibility is independent of opacity. An invisible object remains invisible regardless of its material opacity.

The Material System must not store viewport-specific visibility or opacity in the Material Definition.

### 10.3 Specialized Modules

Specialized modules consume material information according to their own requirements.

**Osteosynthesis**

May use material information for implant selection, manufacturer-specific presets, material recommendations, and mechanical data when available.

**Finite Element Analysis**

May consume Young's Modulus, Poisson's Ratio, Density, Constitutive Model, and Anisotropy.

FEA remains responsible for discretization, solver configuration, boundary conditions, and simulation.

Other modules may consume material information when justified by concrete workflows.

The Material System remains independent of any specific module.

---

## 11. Extensibility

The initial implementation supports one material per entire Domain Object.

Regional and element-level material assignment are outside the initial Material Editor scope.

The architecture should nevertheless allow future heterogeneous material distribution for:

- cortical and trabecular bone;
- regional mechanical properties;
- finite element mesh assignments;
- tissue-specific simulation;
- heterogeneous implants or reconstructed structures.

A future implementation may introduce a distinct Material Distribution model associated with object regions, segmentation labels, mesh elements, or simulation regions.

The following concepts must remain independent:

| Concept | Responsibility |
|---|---|
| Region | Defines a spatial or structural subdivision |
| Material Assignment | Associates an object or region with a material |
| Deformation Constraint | Defines restrictions or behavior during deformation |
| Semantic Classification | Describes clinical meaning |

A Region must not automatically imply a Material Assignment, and a Material Assignment must not define a Region.

Other possible extensions include:

- additional material classifications and properties;
- manufacturer-specific catalogs;
- advanced mechanical models;
- anisotropic materials;
- richer compatibility rules;
- texture-based appearance;
- external material databases;
- institutional material catalogs;
- advanced interchange packages.

Extensions must be introduced according to concrete requirements, avoiding premature abstractions.

---

## 12. Architectural Invariants

The following rules define the mandatory architectural boundaries:

1. Material Definitions are reusable and independent of Domain Objects, Scenes, Renderers, and clinical workflows.
2. The Application owns the built-in Material Catalog; each Project owns its persistent Project Material Library.
3. Material Assignment belongs to the Domain Object, not to the Scene. The initial implementation supports one assignment per entire object.
4. Material Classification is independent of Object Type, Clinical Classification, and Tags. Tags never determine material compatibility or assignment.
5. The Material Editor manages definitions; the Object Properties Editor manages assignments.
6. The Renderer consumes Visual Properties but does not own Material Definitions.
7. Mechanical Properties are optional.
8. The Project Manager remains the single application-level authority for Project lifecycle. The Material System does not become a Project Manager.
9. Material persistence must pass through the Project persistence boundary. The Material System must not access Project Storage directly.
10. ProjectContext is not a service locator or mutable Material Library container. Runtime dependencies are supplied through application dependency injection.
11. Built-in definitions are immutable within a given version. Existing Projects preserve their exact built-in reference and recovery snapshot.
12. Objects without Material Assignment are valid. Missing Material References must be distinguished from the absence of an assignment.
13. Material deletion is blocked while active assignments reference the definition.
14. Material import validates packages before modifying the library, does not automatically assign definitions, and never silently overwrites existing materials.
15. Project Schema Version, Material Definition Version, Material Package Schema Version, and Material Revision are independent.
16. Shared definition edits produce one logical undo operation. Stale edits must not silently overwrite newer revisions.
17. Material changes are communicated through application events and must not independently invalidate the Project Catalog.
18. Effective opacity is multiplicative; visibility remains independent of opacity.
19. Regional and element-level material distribution is outside the initial implementation and must remain separate from Region, Semantic Classification, and Deformation Constraints.

---

## Architectural Summary

The Material Editor manages reusable Material Definitions through the Material System.

The Application Material Catalog provides immutable built-in definitions, while the Project owns its persistent Material Library.

Material Assignments associate Domain Objects with definitions independently of Scene membership.

The Object Properties Editor manages assignments. The Material Editor manages definitions. The Renderer consumes Visual Properties, and specialized modules consume material information according to their requirements.

The Project Manager remains the single authority for Project lifecycle and coordinates persistence through the Project Repository and Project Storage.

**The Material Editor defines what a material is. The Object Properties Editor defines which material a Domain Object uses. The Material System manages material-specific operations. The Project owns the persistent Project Material Library. The Project Manager owns the Project lifecycle.**
