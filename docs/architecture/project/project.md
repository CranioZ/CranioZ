# Project Management — Architectural Specification

## 1. Purpose and Scope

The Project Management subsystem defines how CranioZ creates, identifies, discovers, opens, maintains, persists, closes, and deletes clinical projects.

A **Project** is the persistent clinical container associated with a Patient and one or more clinical workflows. It organizes patient-related information, imaging, domain objects, scenes, analysis, planning data, material definitions, workflow state, documents, and other clinical artifacts.

Project Management establishes the application-level boundaries for Project lifecycle and persistence coordination. It does not execute clinical workflows or implement subsystem-specific domain operations.

The central architectural principle is:

> **The Project Manager owns the Project lifecycle. The Project Repository is the authoritative persistence abstraction. The Project Catalog provides read-only discovery. The Workspace operates on an opened Project without owning its lifecycle.**

All Project-owned persistent resources participate in the Project persistence boundary, even when their internal domain models and application operations belong to independent subsystems.

### Scope

This document defines:

- Project and Patient relationships;
- Project lifecycle ownership;
- Project discovery and indexing;
- persistence responsibilities and boundaries;
- Project storage abstraction;
- Project runtime context;
- Workspace integration;
- authorization and lifecycle events;
- concurrency, consistency, and recovery boundaries;
- architectural invariants.

Clinical workflow execution, Domain Object behavior, Scene management, Material System behavior, and module-specific persistence details belong to their respective architectural documents.

---

## 2. Project Domain and Identity

### 2.1 Project

A Project is the persistent boundary within which CranioZ organizes a clinical case.

Conceptually:

```text
Project
│
├── Identity and Metadata
├── Patient Reference
├── Clinical Workflows
├── Imaging
├── Domain Objects
├── Scenes
├── Analysis
├── Planning
├── Material Library
├── Documents
└── Workflow State
```

The Project provides the persistence and organizational boundary for these resources. It does not necessarily own their internal domain logic.

Individual subsystems remain responsible for their domain models, application operations, and specialized persistence contracts. Their persistent state participates in the Project persistence boundary.

Examples include:

- Imaging data and metadata;
- Domain Objects and their intrinsic properties;
- Scene organization and presentation state;
- Project-owned Material Definitions;
- clinical analysis and planning data;
- workflow and module state;
- documents and supporting files.

The Project boundary coordinates their persistence and lifecycle without merging their domain responsibilities into a single model.

### 2.2 Patient

Patient and Project are distinct domain concepts.

A **Patient** represents the person associated with clinical information. A **Project** represents a clinical case and its associated planning and data.

A Patient may be referenced by a Project rather than being represented merely as an anonymous collection of fields embedded in it.

```text
Patient
   │
   │ referenced by
   ▼
Project
   │
   ├── Imaging
   ├── Domain Objects
   ├── Scenes
   ├── Analysis
   ├── Planning
   ├── Material Library
   ├── Documents
   └── Workflow State
```

CranioZ does not introduce an independent `PatientManager` in this architecture.

Patient-related Project operations remain within the Project Management boundary. The Patient domain entity retains its own domain representation, but Project lifecycle is not divided between separate managers.

### 2.3 Project Identity

Every Project has a stable unique identifier (`ProjectId`).

The identifier must be independent of:

- Patient name;
- Project display name;
- filesystem path;
- selected clinical workflow;
- Workspace instance;
- UI representation.

The identifier is the canonical reference used by application services, repositories, events, indexes, and runtime contexts.

Project metadata may include:

```text
Project ID
Project Name
Patient Reference
Created At
Updated At
Last Opened At
Project Status
Schema Version
Workflow References
```

The exact domain attributes and status model belong to the Project domain documentation.

---

## 3. Architectural Responsibilities

Project Management separates lifecycle authority, persistence, discovery, infrastructure, and runtime execution.

| Component | Responsibility |
|---|---|
| Project Manager | Owns and coordinates Project lifecycle |
| Project Catalog | Provides read-only Project discovery |
| ProjectIndex | Maintains the discovery projection |
| ProjectIndexSynchronizer | Synchronizes the index with accepted Project changes |
| Project Repository | Provides authoritative Project persistence |
| Project Storage | Provides physical storage infrastructure |
| Project Access Policy | Evaluates authorization |
| ProjectContext | Represents the active Project runtime context |
| Home Page | Discovers and selects Projects |
| Workspace | Executes clinical workflows using an opened Project |

### 3.1 Project Manager

The Project Manager is the single application-level authority for Project lifecycle.

It coordinates:

- creation and initialization;
- opening;
- metadata updates;
- closure;
- deletion;
- archival and restoration, when supported;
- validation;
- access checks;
- persistence coordination;
- Project-scoped runtime initialization and release;
- lifecycle event publication.

The Project Manager may delegate operations to application services, policies, repositories, subsystem contracts, and infrastructure adapters. Delegation does not transfer lifecycle authority.

Subsystems may manage their own runtime resources and domain operations, but must respect Project lifecycle transitions coordinated by the Project Manager.

### 3.2 Project Repository

The Project Repository is the authoritative persistence abstraction for Project state.

It coordinates the loading and persistence of the Project representation through configured persistence infrastructure and the appropriate subsystem persistence contracts.

It does not independently decide whether a Project should be created, opened, updated, closed, or deleted.

Subsystem-specific repositories or persistence adapters may exist, but they must remain integrated with the Project persistence boundary. They must not establish independent Project lifecycle or bypass Project-level coordination.

### 3.3 Project Catalog

The Project Catalog is a read-only application interface for discovering available Projects.

It exposes lightweight Project summaries without requiring complete clinical Project loading.

The Catalog does not own Project state or lifecycle.

### 3.4 Project Storage

Project Storage provides the physical representation of persisted Project data.

It is an infrastructure concern and must not contain Project lifecycle or clinical business logic.

### 3.5 Architectural Relationship

```text
                  PROJECT MANAGEMENT
                         │
          ┌──────────────┼──────────────┐
          │              │              │
          ▼              ▼              ▼
    Project Manager  Project Catalog  Project Repository
          │              │              │
          │              ▼              ▼
          │          ProjectIndex   Project Storage
          │              ▲
          │              │
          │     ProjectIndexSynchronizer
          │              ▲
          │              │
          └──── Application Event Bus
                         │
                         ▼
                     Home Page


    Project Manager
          │
          │ ProjectContext + Workflow Configuration
          ▼
       Workspace
          │
          ▼
  Clinical Flows / Modules
```

The diagram represents responsibility boundaries, not a requirement for a specific class structure.

---

## 4. Project Discovery and Indexing

### 4.1 Project Catalog

The Project Catalog provides the discovery interface consumed by the Home Page.

Its conceptual operations include:

```python
class ProjectCatalog(Protocol):
    def list_projects(...) -> list[ProjectSummary]: ...

    def get_project_summary(
        self,
        project_id: ProjectId,
    ) -> ProjectSummary: ...

    def search_projects(
        self,
        query: str,
    ) -> list[ProjectSummary]: ...
```

A `ProjectSummary` contains only the information needed for discovery, such as:

```text
Project ID
Project Name
Patient Display Name
Project Status
Procedure / Workflow
Created At
Updated At
Last Opened At
Thumbnail / Preview Reference
```

The summary must not require loading complete clinical datasets.

### 4.2 ProjectIndex

The ProjectIndex is the read-optimized projection used to support Project discovery.

It may maintain searchable and display-oriented metadata derived from authoritative Project state.

The ProjectIndex is not:

- the authoritative Project repository;
- a replacement for Project persistence;
- a second Project lifecycle manager;
- a source of truth for clinical data.

The Project Repository remains authoritative for persisted Project state.

The ProjectIndex exists to make discovery, listing, and searching efficient without loading complete Projects.

### 4.3 ProjectIndexSynchronizer

The ProjectIndexSynchronizer is responsible for keeping the ProjectIndex synchronized with accepted Project lifecycle and metadata changes.

Synchronization must be coordinated by the Project Management/application architecture, not implemented independently by the Home Page.

Relevant changes include:

- Project creation;
- Project metadata updates affecting discovery;
- Project deletion;
- changes to indexed status or workflow metadata;
- other changes explicitly defined as relevant to discovery.

Changes to internal Project data that do not affect discovery metadata must not trigger unnecessary index updates.

For example:

- modifying a Material Definition;
- changing a Material Assignment;
- modifying a Scene;
- changing an object's presentation properties;
- updating internal imaging or analysis data.

These operations do not automatically invalidate the ProjectIndex.

### 4.4 Synchronization Strategy

The established architecture uses application events and the ProjectIndexSynchronizer to coordinate updates.

```text
Project Manager
      │
      ▼
Project Repository
      │
      ▼
Authoritative Project State
      │
      ▼
Application Event Bus
      │
      ▼
ProjectIndexSynchronizer
      │
      ▼
ProjectIndex
      │
      ▼
Project Catalog
      │
      ▼
Home Page
```

The ProjectIndex must never become an independent authority.

Synchronization failures must be recoverable without compromising the authoritative Project state.

The specific synchronization guarantees, transactional boundaries, and recovery mechanisms belong to ADR-0016 and related persistence decisions.

---

## 5. Project Lifecycle

All authoritative Project lifecycle operations pass through the Project Manager.

### 5.1 Creation

Project creation is exclusively coordinated by the Project Manager.

A typical sequence is:

```text
User
 │
 ▼
Project Creation UI
 │
 ▼
Project Manager
 │
 ├── Authorization
 ├── Input Validation
 ├── Generate Project ID
 ├── Initialize Project
 ├── Initialize Patient Reference
 ├── Initialize Project Metadata
 └── Persist Project
         │
         ▼
  Project Repository
         │
         ▼
   Project Storage
```

Project-owned subsystem resources may be initialized as part of Project creation through their respective application contracts.

For example, the Project Material Library may be initialized without duplicating the Application-level built-in Material Catalog.

After successful creation, the Project Management subsystem publishes the appropriate lifecycle event.

The ProjectIndexSynchronizer updates the discovery projection according to the approved synchronization mechanism.

The Home Page must not manually maintain an authoritative Project list.

### 5.2 Opening

Opening a Project is a runtime lifecycle operation.

The normal sequence is:

1. The user selects a Project from the Home Page.
2. The Home Page requests the Project to be opened.
3. The Project Manager evaluates access.
4. The Project Manager loads authoritative Project state through the Repository.
5. The Project Manager validates the loaded Project.
6. Project-scoped subsystem resources are initialized through their application contracts.
7. The appropriate clinical workflow is resolved.
8. An immutable ProjectContext is created.
9. The Workspace receives the ProjectContext and workflow configuration.
10. The Workspace initializes the clinical workflow.

```text
Home Page
    │
    ▼
Project Manager
    │
    ├── Access Check
    ├── Repository Load
    ├── Project Validation
    ├── Initialize Project-scoped Resources
    ├── Workflow Resolution
    └── ProjectContext Creation
             │
             ▼
          Workspace
             │
             ▼
      Clinical Workflow
```

Project-scoped resources may include:

- Project Material Library;
- Project-specific repositories or adapters;
- caches and indexes;
- event subscriptions;
- workflow runtime state;
- other resources required by active subsystems.

The Home Page does not load or own the complete Project.

### 5.3 Update

Project-level metadata changes must pass through the Project Manager.

Examples include:

- renaming a Project;
- changing Project metadata;
- changing Patient-related Project information;
- updating Project status;
- changing Project-level configuration;
- updating indexed workflow metadata.

Clinical operations performed within the Workspace may modify clinical domain state through their own application commands and services.

Subsystem operations may persist their own state through specialized contracts, but must remain within the Project persistence boundary.

Changes that affect Project metadata or discovery must be coordinated with the Project Management subsystem.

Internal changes that do not affect Project discovery must not trigger unnecessary ProjectIndex synchronization.

### 5.4 Closing

Closing a Project ends its active runtime context. It does not delete the persisted Project.

The Project Manager coordinates:

1. checking for pending changes;
2. persistence according to the configured policy;
3. publication of `ProjectClosing`;
4. release of Project-scoped subsystem resources;
5. invalidation of the active ProjectContext;
6. publication of `ProjectClosed`.

```text
Active Project
      │
      ▼
ProjectClosing
      │
      ├── Resolve pending changes
      ├── Persist pending state
      ├── Release Project-scoped resources
      ├── Release libraries and caches
      ├── Release subscriptions and previews
      ├── Invalidate ProjectContext
      │
      ▼
ProjectClosed
      │
      ▼
Persisted and discoverable Project
```

Project-scoped resources must not remain accessible as active resources after closure.

For example, the Project Material Library must release its active runtime state, caches, subscriptions, and previews. An Editor may remain instantiated, but it must not continue displaying or modifying a library belonging to a closed Project.

Application-level resources, such as the built-in Material Catalog, are not owned by an individual Project and must remain available.

Closing does not remove a Project from the ProjectIndex or Project Catalog.

### 5.5 Deletion

Project deletion is exclusively controlled by the Project Manager.

The deletion operation coordinates:

- authorization;
- validation;
- dependency checks;
- persistence coordination;
- release of active runtime resources, if necessary;
- deletion of the authoritative Project representation;
- deletion of Project-owned subsystem resources;
- lifecycle event publication;
- ProjectIndex synchronization.

The Repository and Storage layers perform the persistence and physical deletion requested through the Project Management boundary.

Project-owned resources, such as the Project Material Library, are deleted as part of the Project deletion process. Application-level built-in resources must not be affected.

The Home Page must never delete Project folders or files directly.

Deletion is distinct from closing and must not be treated as a normal Workspace transition.

### 5.6 Archival and Restoration

Archival and restoration may be supported as Project lifecycle operations.

Their exact semantics, persistence representation, and effect on discovery belong to the Project domain and dedicated ADRs.

They must remain coordinated by the Project Manager.

---

## 6. Persistence and Storage Architecture

### 6.1 Project Repository

The Project Repository is the authoritative persistence abstraction for Project state.

It coordinates persistence through the configured infrastructure and appropriate subsystem persistence contracts.

Conceptually:

```python
class ProjectRepository(Protocol):
    def create(self, project: Project) -> None: ...

    def get(self, project_id: ProjectId) -> Project: ...

    def update(self, project: Project) -> None: ...

    def delete(self, project_id: ProjectId) -> None: ...

    def exists(self, project_id: ProjectId) -> bool: ...
```

These operations represent persistence capabilities, not lifecycle authority.

The Repository does not decide:

- whether a Project should be created;
- whether a user may open a Project;
- which clinical workflow should be selected;
- whether a Project should be deleted;
- when a Project should be closed.

These decisions belong to Project Management.

The Repository remains the authoritative persistence abstraction even when specialized subsystems use dedicated persistence contracts and adapters.

### 6.2 Project Storage

Project Storage is responsible for the physical representation of Project data.

An initial filesystem implementation may use:

```text
Projects/
└── <project-id>/
    ├── project.json
    ├── patient.json
    ├── imaging/
    ├── objects/
    ├── scenes/
    ├── analysis/
    ├── planning/
    ├── materials/
    ├── workflows/
    └── documents/
```

This structure is illustrative. The exact directory layout and serialization format are infrastructure decisions.

A configurable default local root may be:

```text
%USERPROFILE%/Documents/CranioZ/Projects/
```

The architecture must not depend on this specific location.

Alternative storage implementations may include databases, institutional storage, remote storage, or other persistence mechanisms.

### 6.3 Persistence Boundary

The Project Manager coordinates Project lifecycle and persistence through the Project Repository.

The Repository coordinates persistence with Project Storage and the relevant subsystem persistence contracts.

```text
                Project Manager
                       │
                       ▼
               Project Repository
                       │
          ┌────────────┼────────────┐
          │            │            │
          ▼            ▼            ▼
    Project State  Subsystem    Project Storage
                   Contracts
                       │
             ┌─────────┼──────────┐
             │         │          │
             ▼         ▼          ▼
          Imaging   Materials   Other Data
```

This diagram represents conceptual responsibilities, not mandatory repository or adapter structure.

The following restrictions apply:

- Domain entities must not depend on physical filesystem paths.
- The Workspace must not construct Project paths manually.
- Clinical modules must not write Project files directly.
- Subsystems must not bypass the Project persistence boundary.
- The Home Page must not access Project persistence.
- Infrastructure adapters must not implement lifecycle policy.
- ProjectContext must not become a persistence service locator.

Subsystems may define persistence contracts and repositories for their own domain resources. These contracts must integrate with Project-level persistence coordination and lifecycle.

### 6.4 Subsystem Persistence

Subsystems may require specialized persistence mechanisms because their data models and operational requirements differ.

Examples include:

- Imaging data repositories;
- Domain Object persistence;
- Scene persistence;
- Project Material Library persistence;
- workflow-specific persistence;
- analysis and planning data persistence.

These mechanisms do not establish independent Project ownership.

The Project remains the persistent boundary, and Project Management remains responsible for coordinating Project lifecycle.

For example, the Material System may define a Material Library persistence contract and corresponding repository adapter. The adapter handles Material Definition persistence, while Project Management coordinates its initialization, availability, closure, and deletion as part of the Project lifecycle.

The Material System must not access Project Storage directly or establish a separate Project persistence authority.

### 6.5 Project Path Resolution

Filesystem-specific path resolution belongs to infrastructure.

A `ProjectPathResolver` or equivalent infrastructure abstraction may translate logical Project resource references into physical paths.

For example:

```python
resolve("imaging/ct")
resolve("objects/mandible")
resolve("scenes/preoperative")
resolve("materials/library")
resolve("planning/splint")
```

The Workspace and clinical modules must use the appropriate application contracts rather than manually constructing physical paths.

This preserves the ability to change the storage implementation without modifying domain or UI layers.

### 6.6 Persistence Representation and Schema

Files such as `project.json` and `patient.json` are persistence representations, not architectural authorities.

The Project Schema Version defines the compatibility of the persisted Project representation.

It is independent of:

- Material Definition Version;
- Material revision;
- Material Package Schema Version;
- other subsystem-specific versioning.

Subsystem-specific schemas and migrations remain the responsibility of their respective subsystems, while their execution and compatibility must respect the Project persistence boundary.

Project schema migration and recovery belong to the Project persistence architecture.

---

## 7. ProjectContext and Workspace Integration

### 7.1 ProjectContext

`ProjectContext` is an immutable runtime context created when a Project is opened.

It is not:

- the Project domain entity;
- a persistent aggregate;
- a repository;
- a lifecycle manager;
- a service locator;
- a mutable container for subsystem libraries.

Its purpose is to identify the active Project and provide the minimal runtime information required by the Workspace.

Conceptually:

```python
@dataclass(frozen=True)
class ProjectContext:
    project_id: ProjectId
    project_metadata: ProjectMetadata
    patient_reference: PatientId
```

The exact fields should remain minimal and be determined by concrete Workspace requirements.

ProjectContext must not contain mutable services, repositories, Material Libraries, or arbitrary application dependencies.

Runtime services and capabilities are supplied through the application's dependency-injection mechanisms.

Project-scoped resources are initialized and released through their respective application contracts, coordinated by Project Management.

### 7.2 Clinical Workflow Handoff

A Project may be associated with one or more clinical workflows.

Examples include:

```text
Orthognathic Surgery
Facial Implant Planning
Osteosynthesis Planning
Airway Analysis
Cephalometric Analysis
Fibula Reconstruction
```

The Project Management layer resolves the appropriate workflow reference or configuration during opening.

Clinical workflow execution belongs to the Flow, Module, and Workspace architecture.

```text
Persistent Project
      │
      ▼
Project Manager
      │
      ├── ProjectContext
      │
      └── Clinical Workflow Configuration
                    │
                    ▼
                 Workspace
                    │
                    ▼
              Clinical Flows
                    │
                    ▼
                  Modules
```

Project Management does not execute clinical operations or control the internal lifecycle of clinical modules.

### 7.3 Workspace

The Workspace is the active clinical execution environment.

It is responsible for:

- displaying Project data;
- executing clinical workflows;
- hosting and coordinating Editors;
- invoking application commands;
- interacting with Domain Objects through application contracts;
- displaying imaging and 3D data;
- executing planning operations;
- managing Workspace layout;
- maintaining temporary UI state.

The Workspace does not:

- create or delete Projects independently;
- maintain the authoritative Project list;
- implement Project lifecycle policy;
- persist Project files directly;
- manage physical Project storage;
- become a second Project Manager.

Clinical changes made in the Workspace must use the appropriate commands, application services, and persistence contracts.

---

## 8. Authorization, Events and Error Handling

### 8.1 Project Access Policy

Authorization is evaluated at the Project Management boundary.

The architecture provides a `ProjectAccessPolicy` abstraction.

Conceptually:

```python
class ProjectAccessPolicy(Protocol):
    def can_create(self, actor: Actor) -> bool: ...

    def can_open(
        self,
        actor: Actor,
        project_id: ProjectId,
    ) -> bool: ...

    def can_update(
        self,
        actor: Actor,
        project_id: ProjectId,
    ) -> bool: ...

    def can_delete(
        self,
        actor: Actor,
        project_id: ProjectId,
    ) -> bool: ...
```

The initial implementation may use an `AllowAllProjectAccessPolicy`.

The important architectural requirement is that authorization must not be implemented independently by the Home Page, Workspace, or individual clinical modules.

The abstraction allows future integration of:

- user accounts;
- roles and permissions;
- institutional access policies;
- restricted operations;
- audit requirements.

Authorization and audit logging remain distinct concerns.

### 8.2 Project Events

Project lifecycle changes are communicated through the Application Event Bus.

Relevant events may include:

| Event | Meaning |
|---|---|
| `ProjectCreated` | A Project was successfully created |
| `ProjectOpened` | A Project was successfully opened |
| `ProjectUpdated` | Relevant Project state was updated |
| `ProjectClosing` | Project closure has started |
| `ProjectClosed` | Project runtime resources were released |
| `ProjectDeleted` | A Project was successfully deleted |

Events communicate accepted state transitions. They do not transfer ownership or replace application commands.

Potential subscribers include:

- ProjectIndexSynchronizer;
- Home Page;
- Workspace;
- Project-scoped subsystem resource managers;
- audit services;
- other application-level components.

Subsystem-specific events, such as Material Definition or Scene changes, remain within their respective application contracts.

They do not automatically become Project lifecycle events.

The exact event payloads and delivery guarantees belong to the application event architecture and relevant ADRs.

### 8.3 Error Handling

Project lifecycle failures must be represented through application-level errors rather than exposing infrastructure-specific exceptions to UI components.

Examples include:

```text
ProjectNotFound
ProjectAlreadyExists
ProjectValidationError
ProjectStorageError
ProjectCorrupted
ProjectAccessDenied
ProjectInUse
ProjectDeletionError
ProjectConcurrencyError
ProjectMigrationError
```

The Home Page and Workspace present appropriate user-facing feedback but must not interpret filesystem or database exceptions directly.

Subsystem-specific failures may be propagated or translated into appropriate application-level Project operation errors.

### 8.4 Security, Privacy and Auditability

Projects may contain patient-related information.

The Project Management boundary must provide extension points for:

- authorization;
- controlled deletion;
- data export;
- data retention;
- audit events;
- institutional storage policies.

Audit logging should consume application-level events or dedicated audit contracts rather than being implemented independently by UI components.

The initial implementation may use permissive access and minimal auditing, but the architectural boundaries must remain compatible with future access control and audit requirements.

---

## 9. Concurrency, Consistency and Recovery

Project-level concurrency and consistency are Project Management and persistence concerns.

The architecture must protect persisted clinical data against conflicting or interrupted modifications.

Potential mechanisms include:

- Project revision numbers;
- optimistic concurrency;
- filesystem locking;
- transactions;
- conflict detection;
- atomic persistence;
- recovery after interrupted writes;
- autosave coordination.

Subsystems may also require their own revision and concurrency mechanisms.

For example, Material Definitions may use independent revisions to detect conflicting edits. These revisions do not replace Project-level persistence consistency.

The specific concurrency strategy is not prescribed by this document.

The Project Repository remains the authoritative persistence abstraction, and the ProjectIndex remains a derived discovery projection.

A synchronization failure must not turn the ProjectIndex into an alternative source of truth or compromise the authoritative Project representation.

Project recovery, autosave, transaction boundaries, and concurrency guarantees should be defined through dedicated ADRs.

---

## 10. Architectural Invariants

The following rules define the mandatory Project Management boundaries.

1. The Project Manager is the single application-level authority for Project lifecycle.
2. Project creation, opening, metadata updates, closure, deletion, archival, and restoration pass through the Project Manager.
3. The Project Repository is the authoritative persistence abstraction, not a lifecycle authority.
4. Project Storage is infrastructure and must not contain Project business logic.
5. The Project Catalog is read-only and provides discovery capabilities.
6. ProjectIndex is a derived discovery projection, not authoritative Project persistence.
7. ProjectIndexSynchronizer coordinates index updates; the Home Page must not implement independent synchronization.
8. The Home Page discovers and selects Projects but does not own their lifecycle or persistence.
9. The Workspace operates on an opened Project without managing its lifecycle.
10. Clinical modules and plugins must use public application contracts and must not bypass Project Management or Project persistence boundaries.
11. Patient is a domain entity referenced by a Project; this architecture does not introduce a separate PatientManager.
12. ProjectContext is an immutable runtime context, not the Project itself, a lifecycle authority, or a service locator.
13. Runtime services and mutable subsystem dependencies are supplied through application dependency injection, not embedded in ProjectContext.
14. Clinical workflow execution belongs to the Workspace/Flow/Module architecture.
15. Project paths and physical storage representations belong to infrastructure.
16. Clinical operations must not write Project files directly.
17. Subsystem-specific persistence contracts may exist but must participate in the Project persistence boundary.
18. Project lifecycle changes may be communicated through the Application Event Bus.
19. Only changes relevant to discovery metadata should update the ProjectIndex.
20. Closing a Project releases its runtime state and Project-scoped resources but does not delete its persistent representation or remove it from discovery.
21. Project-owned resources are deleted as part of Project deletion; Application-level resources remain independent.
22. ProjectContext must not contain mutable subsystem libraries, repositories, or services.
23. Project Schema Version is independent of subsystem-specific versioning.
24. Authorization is evaluated at the Project Management boundary.
25. Project concurrency, recovery, and persistence guarantees must protect authoritative clinical data.
26. Subsystems must not establish independent Project lifecycle or persistence authorities.

---

## 11. Conceptual API and Lifecycle Flows

The following interfaces illustrate responsibility boundaries. They do not prescribe concrete implementation details.

### 11.1 Project Manager

```python
class ProjectManager(Protocol):
    def create_project(...) -> Project: ...

    def open_project(
        self,
        project_id: ProjectId,
    ) -> ProjectContext: ...

    def update_project(...) -> None: ...

    def close_project(
        self,
        project_id: ProjectId,
    ) -> None: ...

    def delete_project(
        self,
        project_id: ProjectId,
    ) -> None: ...
```

### 11.2 Project Catalog

```python
class ProjectCatalog(Protocol):
    def list_projects(...) -> list[ProjectSummary]: ...

    def get_project_summary(
        self,
        project_id: ProjectId,
    ) -> ProjectSummary: ...

    def search_projects(
        self,
        query: str,
    ) -> list[ProjectSummary]: ...
```

### 11.3 Project Repository

```python
class ProjectRepository(Protocol):
    def create(self, project: Project) -> None: ...

    def get(self, project_id: ProjectId) -> Project: ...

    def update(self, project: Project) -> None: ...

    def delete(self, project_id: ProjectId) -> None: ...
```

### 11.4 Normal Project Opening

```mermaid
flowchart TD
    Home[Home Page]
    Catalog[Project Catalog]
    Index[ProjectIndex]
    Manager[Project Manager]
    Policy[Project Access Policy]
    Repository[Project Repository]
    Project[Persistent Project]
    Resources[Project-scoped Resources]
    Context[ProjectContext]
    Workflow[Clinical Workflow]
    Workspace[Workspace]

    Home -->|list / search| Catalog
    Catalog --> Index

    Home -->|select Project| Manager
    Manager --> Policy
    Policy --> Manager

    Manager -->|load| Repository
    Repository --> Project
    Project --> Manager

    Manager --> Resources
    Manager --> Context
    Manager --> Workflow

    Resources --> Workspace
    Context --> Workspace
    Workflow --> Workspace
```

### 11.5 Project Creation and Index Synchronization

```mermaid
flowchart TD
    User[User]
    UI[Project Creation UI]
    Manager[Project Manager]
    Policy[Project Access Policy]
    Repository[Project Repository]
    Storage[Project Storage]
    Events[Application Event Bus]
    Synchronizer[ProjectIndexSynchronizer]
    Index[ProjectIndex]
    Catalog[Project Catalog]

    User --> UI
    UI --> Manager

    Manager --> Policy
    Policy --> Manager

    Manager -->|create and persist| Repository
    Repository --> Storage
    Storage --> Repository

    Repository --> Manager
    Manager -->|ProjectCreated| Events

    Events --> Synchronizer
    Synchronizer --> Index
    Index --> Catalog
```

### 11.6 Project Runtime Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Persisted

    Persisted --> Opening: open_project()
    Opening --> Active: Resources initialized and context created

    Active --> Closing: close_project()
    Closing --> Persisted: Resources released and context invalidated

    Persisted --> Deleted: delete_project()
    Deleted --> [*]
```

Closing releases the runtime context and Project-scoped resources. Deletion removes the persistent Project representation and its Project-owned resources, exclusively coordinated by the Project Manager.

---

## 12. Related Architecture Documents and ADRs

This document defines the application-level Project lifecycle, ownership, discovery, and persistence boundaries.

It should be read together with:

- `domain/patient.md` — Patient domain entity;
- `domain/project.md` — Project domain representation;
- `domain/scene.md` — Scene and object membership;
- `domain/objects.md` / Datatypes documentation — Domain Object model;
- Material System and Material Editor documentation — Material Definitions and Project Material Library;
- Object Properties Editor documentation — contextual object properties and presentation scopes;
- `workspace.md` — Workspace lifecycle and runtime context;
- `application/` — application services, commands, events, and orchestration;
- `infrastructure/` — storage and persistence implementations;
- `flows/` — clinical workflow execution;
- `modules/` — module lifecycle and contracts;
- `adr/` — architectural decisions.

Relevant architectural decisions include:

- **ADR-0016 — ProjectIndex:** Project discovery indexing and synchronization responsibilities.
- **ADR-0018 — Professional Module SQLite Persistence:** subsystem-specific persistence within the application architecture.
- Project persistence format and schema migration.
- Project concurrency and consistency.
- Project transactions and recovery.
- Project access control and auditability.
- Project lifecycle and autosave policies.
- Material Library persistence and integration with Project persistence.

The Project Management specification defines stable responsibility boundaries. ADRs define implementation-specific policies and decisions that require explicit architectural evaluation.

---

## Architectural Summary

CranioZ treats the Project as the persistent clinical container and establishes a single application-level authority for its lifecycle.

The architecture separates:

| Component | Architectural Authority |
|---|---|
| Project Manager | Project lifecycle |
| Project Repository | Authoritative Project persistence |
| Project Storage | Physical storage |
| Project Catalog | Read-only discovery |
| ProjectIndex | Discovery projection |
| ProjectIndexSynchronizer | Index synchronization |
| Project Access Policy | Authorization |
| ProjectContext | Active runtime context |
| Home Page | Project discovery and selection |
| Workspace | Clinical workflow execution |
| Subsystem Persistence Contracts | Specialized resource persistence within the Project boundary |

**The Project Manager controls the lifecycle. The Repository coordinates authoritative persistence. Subsystems manage their own domain resources through application contracts. The ProjectIndex supports discovery. The ProjectContext identifies the active runtime Project. The Workspace executes clinical workflows without managing Project lifecycle.**