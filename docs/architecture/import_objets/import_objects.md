# Unified Import Window

**Status:** Architectural Specification  
**Scope:** Import Interface, Import Definitions, Application Coordination, and Integration with Project, Geometry, Scene, and Object Manager.

---

## 1. Purpose

The Unified Import Window provides a centralized interface for importing external data into the active CranioZ project.

It supports multiple import categories, subcategories, and origins through a shared interface, avoiding independent windows for each import type.

The architecture separates:

- **Import Interface:** presents the import workflow and collects user input.
- **Import Definitions:** declare available categories, subcategories, accepted formats, and supported source types.
- **Import Registry:** discovers definitions and resolves registered import handlers.
- **Import Application Service:** coordinates import requests and execution.
- **Import Handlers:** perform category- or format-specific processing.
- **Geometry:** reads, validates, and processes geometric data.
- **Scene:** incorporates successfully imported objects and their associated metadata.
- **Object Manager:** organizes and presents objects from the active Scene.

The central principle is:

> One shared import window, multiple declarative import definitions, and independent import handlers.

The system must support incremental implementation. New categories and subcategories can be introduced without restructuring the main window.

---

## 2. Architectural Responsibilities

| Component | Responsibility |
|---|---|
| Unified Import Window | Presents the import workflow and collects user selections |
| Import Components | Provide reusable interface elements |
| Import Definitions | Declare categories, subcategories, accepted formats, and source types |
| Import Registry | Loads definitions and resolves registered handlers |
| Import Application Service | Validates and coordinates import operations |
| Import Handlers | Perform format-specific or category-specific processing |
| ProjectContext | Identifies the active project |
| Workspace | Provides the active project context and runtime capabilities |
| ProjectPathResolver | Resolves logical project resources into physical storage locations |
| Geometry | Reads, validates, and processes geometric data |
| Scene | Maintains imported objects, classification, and associated metadata |
| Object Manager | Presents and organizes objects incorporated into the Scene |

The Unified Import Window is an interface component. It must not become an independent project, storage, geometry, or Scene manager.

---

## 3. Import Workflow

The standard interaction sequence is:

**Category → Subcategory → Origin → Source Selection → Import**

Example:

**VOLUME → VTI → From File → Archive.vti → Import**

Another example:

**DENTAL IMPLANTS → Pins → From File → pin.stl → Import**

The selected category and subcategory explicitly define the intended clinical classification of the imported data.

The system must not infer the complete clinical classification solely from the file extension or geometric representation.

The selected import definition determines:

- Available origins.
- Accepted source formats.
- Expected geometric representation.
- Source selection behavior.
- Associated import handler.

The interface may adapt its selection controls according to these definitions.

---

## 4. Unified Import Window

The Unified Import Window is a shared interface that dynamically presents available import options.

Its conceptual structure consists of:

1. Category Selector
2. Subcategory Selector
3. Origin Selector
4. Source Selection Panel
5. Import Action Panel

The main window structure remains shared across categories.

### 4.1 Reusable Components

| Component | Responsibility |
|---|---|
| CategorySelector | Displays available import categories |
| SubcategorySelector | Displays subcategories associated with the selected category |
| OriginSelector | Displays supported import origins |
| SourceSelectionPanel | Provides source selection and displays selected sources |
| ImportActionPanel | Presents the import action and its availability |

These components must be reusable and independent of specific clinical categories.

### 4.2 Source Selection

The initial implementation supports **From File** as an import origin.

The source selection component must support different source forms according to the selected definition, including:

- Individual files.
- Multiple files.
- Directories.
- File collections or other compound sources.

For example, a DICOM series may be represented by a directory containing multiple files rather than a single file.

The selection component must not assume that every import operation corresponds to one file.

The selected definition determines the applicable selection behavior and file filters.

Additional origins may be introduced later without requiring a new import window.

---

## 5. Import Definitions

Import categories and subcategories must be defined independently of the main interface implementation.

Definitions describe the available import options and their processing requirements.

This prevents the main window from accumulating category-specific conditions and interface logic.

### 5.1 Definition Structure

Each category has an independent definition.

Proposed structure:

```text
definitions/
    categories/
        volume.toml
        meshes.toml
        dental_implants.toml
        documents.toml
    schema/
        import_category.schema.json
```

TOML is the proposed format because it is readable and suitable for declarative configuration.

### 5.2 Identifiers and Labels

Each category and subcategory must have a stable identifier.

Rules:

- `id` uses lowercase `snake_case`.
- IDs are stable and must not depend on displayed text.
- `label` is intended for presentation.
- Labels may be localized independently of identifiers.
- Handler identifiers follow a stable, namespaced convention.

For example:

```toml
id = "dental_implants"
label = "Dental Implants"

[[subcategories]]
id = "pins"
label = "Pins"
handler = "dental_implants.pins"
```

The displayed labels must never be used as programmatic identifiers.

### 5.3 Example: Volume

```toml
id = "volume"
label = "Volume"
description = "Volumetric imaging data"

[[subcategories]]
id = "dicom"
label = "DICOM"
handler = "volume.dicom"
accepted_formats = ["dcm"]
source_types = ["file_collection", "directory"]
geometric_type = "scalar_volume"
enabled = true

[[subcategories]]
id = "vti"
label = "VTI"
handler = "volume.vti"
accepted_formats = ["vti"]
source_types = ["file"]
geometric_type = "scalar_volume"
enabled = true

[[subcategories]]
id = "nifti"
label = "NIfTI"
handler = "volume.nifti"
accepted_formats = ["nii", "nii.gz"]
source_types = ["file"]
geometric_type = "scalar_volume"
enabled = false
```

### 5.4 Example: Dental Implants

```toml
id = "dental_implants"
label = "Dental Implants"
description = "Dental implant components"

[[subcategories]]
id = "pins"
label = "Pins"
handler = "dental_implants.pins"
accepted_formats = ["stl", "obj", "ply"]
source_types = ["file", "file_collection"]
geometric_type = "mesh"
enabled = false
```

These examples illustrate the proposed structure. The complete catalog will be defined incrementally.

### 5.5 Definition Properties

The principal properties are:

| Property | Purpose |
|---|---|
| `id` | Stable category or subcategory identifier |
| `label` | User-facing name |
| `description` | Optional explanatory text |
| `handler` | Registered handler identifier |
| `accepted_formats` | Accepted source formats |
| `source_types` | Supported source structures |
| `geometric_type` | Expected resulting geometric representation |
| `enabled` | Controls intended availability |

The exact schema may evolve as additional import types are introduced.

### 5.6 Availability and Validation

A definition may exist before its corresponding import functionality is implemented.

The `enabled` property indicates whether an option is intended to be available.

An option is available only when:

1. Its definition is valid.
2. It is enabled.
3. Its referenced handler is registered and resolvable.
4. Its required dependencies are available.

The Import Registry must never return an available option whose handler cannot be resolved.

Invalid definitions and missing handlers must generate developer-facing diagnostics. Unavailable options must not be exposed as functional import operations.

---

## 6. Import Registry

The Import Registry provides access to available import definitions and their corresponding handlers.

Its responsibilities include:

- Discovering category definitions.
- Loading and validating definitions.
- Providing available categories and subcategories.
- Resolving handlers by stable identifier.
- Exposing only operational import options.
- Reporting invalid definitions and unresolved handler references.

The Registry does not execute imports and does not manage project or Scene state.

### 6.1 Handler Registration

Definitions reference handlers through stable identifiers.

Handlers are registered explicitly with the Registry.

Conceptually:

```python
registry.register(
    handler_id="volume.vti",
    handler=VtiImportHandler(),
)
```

The Registry resolves the identifier declared in the definition.

The architecture must not depend on arbitrary dynamic imports derived from configuration strings.

Handlers should be initialized on demand whenever practical, avoiding unnecessary initialization of import functionality that is not being used.

A missing handler must:

- Prevent the corresponding option from becoming available.
- Produce a developer-facing diagnostic.
- Avoid exposing implementation details in the clinical interface.

The Registry does not become a second import coordinator.

---

## 7. Project and Workspace Integration

The Unified Import Window operates within the active Workspace.

It obtains project identification through the `ProjectContext` supplied to the Workspace.

The import system must not access the Project Manager, Project Repository, or Project Storage directly.

The conceptual flow is:

```text
Project Manager
       |
       | creates
       v
ProjectContext
       |
       v
Workspace
       |
       | provides active context and runtime capabilities
       v
Unified Import Window
       |
       | submits ImportRequest
       v
Import Application Service
```

The Workspace and application dependency-injection mechanism provide the runtime capabilities required by the import operation.

These may include:

- Active ProjectContext.
- Scene-related application services.
- Command dispatching.
- Project resource resolution.
- Import Registry access.
- TaskManager integration.

These capabilities are injected into the appropriate application services. They must not be embedded into ProjectContext as a service locator.

### 7.1 Project Resource Resolution

The import system must not construct physical project paths manually.

Whenever project resources need to be resolved, the appropriate infrastructure service, such as `ProjectPathResolver`, must be used.

The policy for copying, referencing, or otherwise storing imported source data remains subject to a dedicated persistence decision.

---

## 8. Import Context, Request, and Result

The import operation requires explicit contracts for its context, input, and successful output.

These concepts have different responsibilities.

### 8.1 ImportContext

`ImportContext` represents the user's import intent within an active project.

Conceptually:

```python
ImportContext(
    project_id=active_project.project_id,
    category="volume",
    subcategory="vti",
)
```

It identifies:

- Target project.
- Import category.
- Import subcategory.

It does not own project state, provide runtime services, or replace ProjectContext.

### 8.2 ImportRequest

`ImportRequest` represents a complete import operation submitted to the Import Application Service.

Conceptually:

```python
@dataclass(frozen=True)
class ImportRequest:
    context: ImportContext
    source: ImportSource
    options: ImportOptions
```

Its elements are:

| Element | Responsibility |
|---|---|
| `context` | Identifies project and intended classification |
| `source` | Identifies the selected source or source collection |
| `options` | Contains operation-specific import options |

`ImportSource` must support individual files, multiple files, directories, and other supported source structures.

`ImportOptions` contains only parameters relevant to the selected import definition and handler.

The request must carry sufficient information for the application service to execute the operation without depending on the visual state of the window.

### 8.3 ImportResult

`ImportResult` represents a successfully completed import.

Conceptually:

```python
@dataclass(frozen=True)
class ImportResult:
    object_id: ObjectId
    geometric_type: GeometricType
    classification: ObjectClassification
    metadata: ImportMetadata
    warnings: tuple[ImportWarning, ...]
```

It identifies:

- The created object.
- Its resulting geometric representation.
- Its clinical classification.
- Its import provenance metadata.
- Non-fatal warnings.

A successful result must represent an object that has been successfully incorporated into the active Scene.

Failed operations must not return a successful ImportResult.

Failures are represented through typed application-level errors.

### 8.4 Import Metadata

`ImportMetadata` preserves relevant information about the import operation and its source.

The model should accommodate:

- Original source name.
- Original format.
- Source identification or reference.
- Import date and time.
- Source hash, when applicable.
- Units.
- Coordinate system.
- Relevant processing information.

Metadata must preserve the distinction between source information and the resulting object's properties.

The exact provenance schema and storage policy may be refined independently.

---

## 9. Import Application Service

The Import Application Service coordinates the import operation.

Its responsibilities include:

- Receiving ImportRequest.
- Validating the request and selected definition.
- Resolving the appropriate handler.
- Receiving required runtime capabilities through dependency injection.
- Coordinating source validation and processing.
- Coordinating Scene incorporation.
- Preserving classification and provenance.
- Managing operation state, progress, and cancellation.
- Returning ImportResult or a typed application-level failure.

The service receives runtime capabilities through dependency injection. It does not provide or construct the Workspace's runtime environment.

The service is independent of the visual implementation of the Unified Import Window.

Different Editors or clinical modules may request import operations through the same application-level interface.

For example:

- The 3D Editor may request a Mesh import.
- The Implant Dentistry module may request a Dental Implant Pin import.
- An imaging-related Editor may request a Volume import.

The requesting component may provide an initial import context, but it does not execute the import itself.

---

## 10. Import Handler and Geometry Processing

Import handlers perform category- or format-specific processing.

Their responsibilities include:

- Reading the selected source.
- Validating source structure and format.
- Applying format-specific interpretation.
- Invoking the required Geometry capabilities.
- Preparing the resulting domain object.
- Returning processing metadata and warnings.

Geometry is responsible for reading, validating, and processing geometric data.

The Unified Import Window must not read or parse original files.

### 10.1 Geometry Independence

Geometry remains independent of clinical categories.

For example, different clinical categories may use the same geometric representation, such as a 3D Mesh, without requiring Geometry to know whether the object represents an implant, an anatomical structure, or another clinical component.

Clinical classification must not be embedded into the geometric representation.

### 10.2 Expected Geometric Type

The `geometric_type` declared in the import definition identifies the expected resulting representation.

The Import Application Service must verify that the processed object is compatible with the declared type before incorporation.

A mismatch must prevent the import from being committed.

The distinction is:

- `accepted_formats`: describes source formats.
- `geometric_type`: describes the resulting representation.
- `category/subcategory`: describes intended clinical classification.

A source format does not determine clinical classification.

---

## 11. Classification and Scene Integration

The selected classification must remain associated with the imported object throughout the entire operation.

The ImportContext explicitly carries the selected category and subcategory.

The import handler must preserve this context in the prepared import result or return an equivalent prepared object that can be associated with the original request.

Geometry does not interpret or modify clinical classification.

The Import Application Service coordinates the incorporation of the processed object and its classification into the active Scene.

Conceptually:

```text
ImportRequest
     |
     ├── ImportContext
     |      ├── project_id
     |      ├── category
     |      └── subcategory
     |
     └── ImportSource
            |
            v
      Import Handler
            |
            v
      Geometry Processing
            |
            v
      Prepared Import Object
            |
            ├── Geometric Representation
            ├── Classification
            └── Import Metadata
                    |
                    v
              Scene Integration
                    |
                    v
               ImportResult
```

The Scene must retain the object and its associated classification and metadata.

The Object Manager obtains this information through the Scene's established read contracts.

It must not independently reconstruct classification from filenames, file extensions, or geometric representations.

### 11.1 Object Manager Integration

The Object Manager organizes and presents objects incorporated into the active Scene.

It may expose:

- Geometric representation.
- Clinical classification.
- Color.
- Opacity.
- Tags.
- Visibility.

For example, an imported dental implant component may be represented as a 3D Mesh and classified as a Prosthetic Component.

The Object Manager presents and organizes these properties but does not parse original import files.

The Scene remains the authoritative representation of object membership and associated domain metadata. The Object Manager must not maintain a conflicting independent record of imported objects.

### 11.2 Independent Concepts

| Concept | Responsibility |
|---|---|
| Category | Clinical or functional import classification |
| Subcategory | More specific classification within a category |
| Geometric Type | Representation of the resulting geometric object |
| Tags | Descriptive or organizational metadata |
| Object Properties | Attributes used to organize or present the object |

These concepts are independent and must not be conflated.

---

## 12. Atomicity and Failure Handling

Import operations must not leave the active Scene in a partially updated state.

The import operation is treated as an application-level transaction coordinated by the Import Application Service.

### 12.1 Conceptual Execution Stages

```text
Import Request
      |
      v
Validate Definition and Source
      |
      v
Process Geometry
      |
      v
Validate Result
      |
      v
Prepare Object and Metadata
      |
      v
Commit Scene Integration
      |
      v
Import Success
```

Processing and validation occur before the object is incorporated into the Scene.

If any preparation stage fails, no object must be committed.

If Scene integration fails, the operation must not leave a partially registered object.

The commit operation must ensure that object membership and associated classification and metadata are incorporated consistently.

The Object Manager presents the resulting Scene state rather than performing an independent registration transaction.

### 12.2 Rollback

If a failure occurs before commit, temporary processing resources must be released.

If a failure occurs during commit, the operation must restore the previous Scene state or use an equivalent transactional mechanism.

The exact transaction and rollback implementation depends on the Scene and persistence architecture and must be defined consistently with their contracts.

The import system must not silently accept partial success.

### 12.3 Error Taxonomy

Import failures must be represented through typed application-level errors.

The conceptual taxonomy includes:

| Error | Meaning |
|---|---|
| `ImportDefinitionError` | Invalid or incomplete import definition |
| `ImportHandlerUnavailable` | Referenced handler is not registered or operational |
| `ImportSourceNotFound` | Selected source does not exist or cannot be accessed |
| `ImportSourceError` | Source cannot be read or interpreted |
| `UnsupportedImportFormat` | Source format is not accepted |
| `ImportGeometryError` | Geometric processing or validation failed |
| `ImportCompatibilityError` | Result is incompatible with the declared geometric type |
| `ImportClassificationError` | Classification is invalid or incompatible |
| `ImportIntegrationError` | Scene incorporation failed |
| `ImportCancelled` | Operation was cancelled before commit |
| `ImportStorageError` | Required project resource operation failed |

Infrastructure-specific exceptions must be translated at the appropriate application boundary.

The Unified Import Window presents understandable feedback without interpreting low-level infrastructure exceptions.

Detailed diagnostics should remain available to the developer through the application's diagnostic infrastructure.

---

## 13. Asynchronous Execution, Progress, and Cancellation

Import operations may involve large volumes, extensive file collections, or expensive geometric processing.

Such operations must not block the user interface.

The Import Application Service must support execution through the existing TaskManager infrastructure.

The operation should expose:

- Current execution state.
- Progress information when available.
- User cancellation.
- Completion result.
- Typed failure information.

Cancellation is permitted during preparation and processing stages.

Once the commit stage begins, cancellation must not leave the Scene partially modified. The commit must complete or roll back according to its transactional contract.

The import system must reuse the existing TaskManager rather than introduce an independent import-specific task management infrastructure.

---

## 14. Multiple Sources and Compound Imports

The import architecture must not assume that one import request corresponds to one physical file.

`ImportSource` may represent:

- One file.
- Multiple files.
- A directory.
- A compound source.
- A collection of related resources.

The selected import definition determines which source structures are supported.

For example, DICOM import may require a directory or a collection of files representing a series.

The handler is responsible for interpreting the selected source structure and determining whether it represents a valid import unit.

The exact user interaction for selecting and reviewing multiple sources may vary according to the import definition.

---

## 15. Data Provenance, Privacy, and Storage

Clinical imports may contain sensitive patient information.

The import architecture must preserve relevant provenance and respect the project's data protection boundaries.

The system should distinguish:

- Original source identification.
- Imported object metadata.
- Processing metadata.
- Project storage references.

DICOM and other patient-related formats require particular attention to identifying information.

The import process must not expose patient-identifying information through diagnostic logs unnecessarily.

The storage policy must define whether source data is:

- Copied into project storage.
- Referenced from an external location.
- Transformed into a project-managed representation.
- Retained according to another explicit policy.

Physical storage operations must use the appropriate infrastructure contracts, including ProjectPathResolver when applicable.

The exact source-copying, anonymization, retention, and privacy policies are not established by this specification and require dedicated decisions consistent with the Project Management and LGPD architecture.

---

## 16. Undo and Redo

Import operations must remain compatible with the CranioZ application command architecture.

The import operation may be represented by an application command, allowing future integration with undo and redo.

However, reversibility must not be assumed automatically.

A dedicated decision must establish:

- Whether imported objects can be removed through undo.
- How associated metadata and references are restored.
- How external source files and generated resources are handled.
- Whether an import involving multiple objects is undone as one operation or several.

The import architecture must not introduce an independent undo/redo mechanism.

---

## 17. Integration with Clinical Modules and Editors

Clinical modules and Editors may request the Unified Import Window with an initial import context.

For example:

```text
Implant Dentistry Module
          |
          | Import Request
          v
Unified Import Window
          |
          | DENTAL IMPLANTS
          | PINS
          v
Import Application Service
          |
          v
Import Handler
```

The requesting module establishes the intended initial context.

The Unified Import Window remains responsible for presenting the selection interface and collecting the import request.

Clinical modules must not implement independent import windows or bypass the application import contracts.

The same principle applies to Editors.

### 17.1 Dependency Direction

The Unified Import Window depends on an application-level import contract.

The Import Application Service does not construct, own, or control the window.

The conceptual dependency direction is:

```text
Workspace / Clinical Module
          |
          v
Unified Import Window
          |
          | invokes application contract
          v
Import Application Service
          |
          ├── Import Registry
          ├── Import Handlers
          ├── Geometry capabilities
          ├── Scene capabilities
          └── TaskManager
```

The service receives its runtime dependencies through dependency injection.

The diagram describes the interaction and dependency direction, not necessarily the concrete object construction sequence.

---

## 18. Incremental Implementation

The import architecture must support progressive implementation.

The main window and shared components should be implemented independently of the complete import catalog.

A recommended implementation sequence is:

| Stage | Scope |
|---|---|
| 1 | Unified Import Window and basic interaction flow |
| 2 | Reusable interface components |
| 3 | ImportContext, ImportRequest, and ImportResult contracts |
| 4 | Import definitions and schema validation |
| 5 | Import Registry and explicit handler registration |
| 6 | Initial Volume category |
| 7 | DICOM and VTI handlers |
| 8 | Geometry and Scene integration |
| 9 | Classification and Object Manager presentation |
| 10 | Asynchronous execution, progress, and cancellation |
| 11 | Additional categories and handlers as required |

New categories should normally require new definitions and corresponding handlers, not modifications to the main window.

A new handler is required only when import behavior is genuinely distinct. Subcategories that share the same processing behavior may reuse an existing handler.

The architecture must avoid creating a separate class or window for every subcategory by default.

---

## 19. Architectural Invariants

The following rules are mandatory:

1. CranioZ uses one shared Unified Import Window.
2. The window uses reusable interface components and does not implement category-specific processing.
3. Categories and subcategories are declared independently of the main interface.
4. Import definitions use stable programmatic identifiers independent of displayed labels.
5. The Import Registry never exposes an option without a valid definition and resolvable operational handler.
6. Missing handlers and invalid definitions generate developer-facing diagnostics.
7. Import definitions declare accepted source formats, supported source structures, and expected geometric types.
8. Import functionality must be available incrementally.
9. The initial supported origin is From File.
10. Source selection must support the source structures required by each definition, including compound sources.
11. The selected category and subcategory explicitly define the intended import classification.
12. File extensions must not determine clinical classification.
13. Project identity is obtained through ProjectContext.
14. ProjectContext is not a service locator.
15. The import system must not access Project Manager, Project Repository, or Project Storage directly.
16. Physical project resources must be resolved through the appropriate infrastructure contracts.
17. The Unified Import Window depends on an application-level import contract; the Import Application Service does not own or construct the window.
18. The Import Application Service receives runtime capabilities through dependency injection.
19. Every operation is represented by an explicit ImportRequest.
20. Successful operations return an ImportResult representing an object incorporated into the active Scene.
21. Failed operations must not return a successful ImportResult.
22. Import handlers perform category- or format-specific processing.
23. Geometry reads, validates, and processes geometric data independently of clinical classification.
24. The resulting geometric type must be compatible with the selected import definition.
25. Classification and provenance must remain associated with the imported object.
26. Scene integration must incorporate object membership, classification, and associated metadata consistently.
27. The Object Manager obtains object information through the Scene's established read contracts.
28. The Object Manager does not parse original import files or independently reconstruct clinical classification.
29. Import operations must not leave partially incorporated objects in the Scene.
30. Import execution must not block the user interface.
31. Long-running operations must integrate with the existing TaskManager.
32. Cancellation must not leave partially committed Scene state.
33. Clinical modules and Editors use the shared import application contracts.
34. Import operations remain compatible with the CranioZ command architecture.
35. Adding a new category must not require creating a new import window.

---

## 20. Pending Architectural Decisions

The following topics require dedicated decisions or coordination with related architecture documents:

| Topic | Required decision |
|---|---|
| Import transactions | Concrete commit and rollback mechanism across Scene integration |
| Source persistence | Copying, referencing, and lifecycle of original source data |
| DICOM privacy | Anonymization, sensitive metadata, and retention policy |
| Provenance | Final metadata model and persistence requirements |
| Undo/redo | Reversibility and command semantics |
| Cancellation | Detailed behavior during processing and commit |
| Multiple imports | Batch behavior and partial failure policy |
| Handler distribution | Future extension and plugin registration mechanism |

These topics must be resolved without weakening the architectural invariants established in this specification.

---

## 21. Relationship to Other Architecture Documents

This document should be read together with:

1. `domain/project.md` — Project domain representation.
2. `domain/scene.md` — Scene and object membership.
3. Object and Datatype documentation — geometric and domain object representations.
4. Application documentation — application services, commands, events, and orchestration.
5. Infrastructure documentation — storage, resource resolution, and persistence.
6. Workspace documentation — active project context and runtime capabilities.
7. Geometry documentation — geometric data processing and validation.
8. TaskManager documentation — asynchronous execution and cancellation.
9. Object Manager documentation — object organization and presentation.
10. ADR documentation — decisions governing persistence, transactions, concurrency, and data integrity.

---

## 22. Architectural Summary

The Unified Import Window provides a shared interface for importing external data into the active CranioZ project.

Its architecture is based on independent responsibilities:

```text
Workspace / Clinical Module
          |
          v
Unified Import Window
          |
          | ImportRequest
          v
Import Application Service
          |
          ├── Import Registry
          |       |
          |       └── Import Definitions
          |
          ├── Import Handlers
          |
          ├── Geometry
          |
          ├── Scene
          |
          └── TaskManager
                  |
                  v
              ImportResult

Scene
  |
  | object membership, classification,
  | geometric representation, and metadata
  v
Object Manager
```

The architectural principle is:

**The Workspace provides the active project context and runtime capabilities. The Unified Import Window collects the user's import intent and submits an ImportRequest. Import Definitions declare available options and requirements. The Import Registry resolves operational handlers. The Import Application Service coordinates execution and transactional Scene integration. Import Handlers process the source through Geometry. The Scene retains the resulting object, classification, and provenance. The Object Manager organizes and presents the resulting Scene state.**

This structure provides a stable import interface, preserves clinical classification and data integrity, and allows CranioZ's import capabilities to expand progressively without fragmenting the application into numerous independent windows.