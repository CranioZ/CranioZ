# Unified Import Window — Architectural Specification

**Document Type:** Architectural Specification  
**Status:** Revised Specification  
**Scope:** Import Interface, Definitions, Registry, Application Coordination, and Integration with Project, Geometry, Imaging, Scene, and Object Manager.

---

# 1. Purpose

The Unified Import Window provides a centralized interface for importing external data into the active CranioZ project.

It supports multiple categories, subcategories, and import origins through a shared interface, avoiding independent import windows for different data types.

The architecture separates:

- **Import Interface:** Presents the import workflow and collects user input.
- **Import Definitions:** Declaratively describe available categories, subcategories, formats, origins, and requirements.
- **Import Registry:** Discovers definitions, validates availability, and resolves registered handlers.
- **Import Application Service:** Coordinates requests, processing, and Scene integration.
- **Import Handlers:** Perform format-specific or category-specific interpretation and processing.
- **Format Readers:** Read and decode source formats when required.
- **Geometry and Imaging:** Provide specialized processing and validation capabilities.
- **Scene:** Maintains imported objects, classification, and associated metadata.
- **Object Manager:** Organizes and presents objects from the active Scene.

The central principle is:

**One shared import window, multiple declarative import definitions, and independent import handlers.**

New categories, subcategories, formats, and origins must be introduced without restructuring the main interface.

**Terminology:** Unified Import Window is the canonical component name. Import Interface refers to its architectural role.

# 2. Architectural Responsibilities

| Component | Responsibility |
|---|---|
| Unified Import Window | Presents the import workflow and collects user selections |
| Import Components | Provide reusable interface elements |
| Import Definitions | Declare categories, formats, origins, source types, and requirements |
| Import Registry | Discovers definitions, validates availability, and resolves handlers |
| Import Application Service | Validates and coordinates import operations |
| Import Handlers | Interpret and process category-specific or format-specific sources |
| Format Readers | Read and decode supported source formats |
| ProjectContext | Identifies the active project |
| Workspace | Provides active project context and runtime capabilities |
| ProjectPathResolver | Resolves logical project resources into physical storage locations |
| Geometry | Processes and validates geometric representations |
| Imaging | Processes and validates image and volumetric representations |
| Scene | Maintains object membership, classification, and associated metadata |
| Object Manager | Organizes and presents Scene objects |
| TaskManager | Executes and monitors asynchronous operations |

The Unified Import Window is an interface component. It must not become an independent project, storage, geometry, or Scene manager.

# 3. Import Workflow

The standard interaction sequence is:

**Category → Subcategory → Origin → Source Selection → Import**

Example:

`SCANS → Arches → From File → arch.stl → Import`

Another example:

`VOLUME → DICOM → From File → series_directory/ → Import`

The selected category and subcategory explicitly define the intended clinical classification.

Clinical classification must not be inferred solely from file extensions, source formats, or geometric representations.

The selected definition determines:

- Available import origins.
- Accepted source formats.
- Supported source structures.
- Expected resulting geometric type.
- Applicable source selection behavior.
- Associated import handler.
- Required modules or capabilities.
- Declarative metadata and tags.

The interface adapts its selection controls according to the operational definition.

# 4. Unified Import Window

The Unified Import Window dynamically presents available import options through a shared structure.

Its conceptual components are:

1. Category Selector.
2. Subcategory Selector.
3. Origin Selector.
4. Source Selection Panel.
5. Import Action Panel.

The main window structure remains independent of specific clinical categories.

## 4.1. Reusable Components

| Component | Responsibility |
|---|---|
| CategorySelector | Displays available import categories |
| SubcategorySelector | Displays subcategories associated with the selected category |
| OriginSelector | Displays supported import origins |
| SourceSelectionPanel | Selects and presents source files or collections |
| ImportActionPanel | Presents the import action and its availability |

These components must remain reusable and independent of clinical processing logic.

## 4.2. Source Selection

The initial implementation supports the `From File` origin.

Source selection must accommodate different source structures:

- Individual files.
- Multiple files.
- Directories.
- File collections.
- Compound sources.

For example, a DICOM series may be represented by a directory containing multiple files rather than a single file.

The selection component must not assume that every import operation corresponds to one physical file.

The selected definition determines the applicable selection behavior and file filters.

Additional origins, such as `Online`, may be introduced without restructuring the main window.

# 5. Import Definitions

Categories and subcategories are declared independently of the interface implementation.

Definitions describe available import options and their processing requirements.

This prevents category-specific conditions from accumulating in the Unified Import Window.

## 5.1. Definition Structure

The proposed organization is:

```text
definitions/
    categories/
        volume.toml
        radiographs.toml
        scans.toml
        photographs.toml
        graphics.toml
        meshes.toml
        teeth.toml
        dental_implants.toml
        facial_implants.toml
    schema/
        import_category.schema.json
```

TOML is the proposed configuration format because it is readable and suitable for declarative definitions.

Each definition must conform to the established schema.

## 5.2. Identifiers and Labels

Each category and subcategory must have a stable identifier.

Rules:

- IDs use lowercase snake_case.
- IDs must remain independent of displayed labels.
- Labels are intended for presentation and localization.
- Category IDs must be unique among categories.
- Subcategory IDs must be unique within their parent category.
- Subcategory IDs must not redundantly repeat the category ID.
- Handler identifiers use stable, namespaced conventions.

Example:

```toml
schema_version = 1

id = "dental_implants"
label = "Dental Implants"

[[subcategories]]
id = "pins"
label = "Pins"
handler = "dental_implants.pins"
```

Displayed labels must never be used as programmatic identifiers.

`schema_version` identifies the definition format version, independently of category and handler versions.

## 5.3. Definition Example: Volume

```toml
schema_version = 1

id = "volume"
label = "Volume"
description = "Volumetric imaging data"

[[subcategories]]
id = "dicom"
label = "DICOM"
handler = "volume.dicom"
origins = ["from_file"]
accepted_formats = ["dcm"]
source_types = ["file_collection", "directory"]
geometric_type = "scalar_volume"
enabled = true

[[subcategories]]
id = "vti"
label = "VTI"
handler = "volume.vti"
origins = ["from_file"]
accepted_formats = ["vti"]
source_types = ["file"]
geometric_type = "scalar_volume"
enabled = true

[[subcategories]]
id = "volume_other"
label = "VTK, NRRD, NIfTI"
handler = "volume.other"
origins = ["from_file"]
accepted_formats = ["vtk", "nrrd", "nii", "nii.gz"]
source_types = ["file"]
geometric_type = "scalar_volume"
enabled = false
```

The `volume.other` handler dispatches to the appropriate reader internally.

The interface must not contain format-specific processing logic.

The reader must verify the actual dataset representation. File extensions alone are insufficient to establish compatibility with `scalar_volume`.

## 5.4. Definition Example: Scans

```toml
schema_version = 1

id = "scans"
label = "Scans"
description = "Surface scans of face and dental arches"

[[subcategories]]
id = "arches"
label = "Arches"
handler = "scans.mesh"
origins = ["from_file"]
accepted_formats = ["stl", "obj", "ply"]
source_types = ["file", "file_collection"]
geometric_type = "mesh"
enabled = true

[[subcategories]]
id = "face_scan"
label = "Face"
handler = "scans.mesh"
origins = ["from_file"]
accepted_formats = ["stl", "obj", "ply"]
source_types = ["file", "file_collection"]
geometric_type = "mesh"
enabled = true

[[subcategories]]
id = "face_photogrammetry"
label = "Face Photogrammetry"
handler = "scans.photogrammetry"
origins = ["from_file"]
accepted_formats = ["obj", "ply"]
source_types = ["file_collection"]
geometric_type = "mesh"
requires = ["module.photogrammetry"]
enabled = true
```

`arches` and `face_scan` share the same Handler because their processing behavior is equivalent.

Their clinical classifications and associated tags are supplied through the import context and definition.

## 5.5. Definition Example: Dental Implants

```toml
schema_version = 1

id = "dental_implants"
label = "Dental Implants"
description = "Dental implant components"

[[subcategories]]
id = "implants"
label = "Dental Implants"
handler = "dental_implants.implants"
origins = ["from_file"]
accepted_formats = ["stl", "obj", "ply"]
source_types = ["file", "file_collection"]
geometric_type = "mesh"
requires = ["module.dental_implants"]
enabled = true
```

The `requires` property declares module or capability dependencies.

The Registry exposes the option only when all declared dependencies are resolvable.

## 5.6. Definition Properties

| Property | Purpose |
|---|---|
| `schema_version` | Identifies the definition schema version |
| `id` | Stable category or subcategory identifier |
| `label` | User-facing name |
| `description` | Optional explanatory text |
| `handler` | Registered Handler identifier |
| `origins` | Supported import origins |
| `accepted_formats` | Accepted source formats |
| `source_types` | Supported source structures |
| `geometric_type` | Expected resulting representation |
| `requires` | Required modules or capabilities |
| `enabled` | Declarative availability intent |
| `default_tags` | Optional tags applied during import |

The exact schema may evolve as additional import capabilities are introduced.

## 5.7. Origin versus Source Type

Import Origin and Source Type represent independent concepts.

**Origin** identifies where the content is obtained.

Examples:

- `from_file`
- `online`
- `internal_library`
- `connected_repository`

**Source Type** identifies the physical or logical structure received by the import operation.

Examples:

- `file`
- `file_collection`
- `directory`
- `compound_source`

These properties must remain independent.

For example:

```toml
origins = ["from_file", "online"]
source_types = ["file", "file_collection"]
```

This allows the same import definition to support different origins without confusing the origin with the structure of the imported data.

The initial implementation supports only `from_file`.

## 5.8. Availability and Validation

A definition may exist before its corresponding import functionality is implemented.

The `enabled` property expresses declarative intent. It does not establish runtime availability.

An option is operational only when:

1. Its definition is valid.
2. Its schema version is supported.
3. It is enabled.
4. All declared dependencies are resolvable.
5. Its referenced Handler is registered and resolvable.
6. Its supported origins and source types are valid.

The Import Registry must never expose an operational option whose Handler or declared dependencies are unavailable.

Invalid definitions, missing Handlers, and unresolved dependencies must generate developer-facing diagnostics.

Unavailable options must not be exposed as functional import operations.

The interface consumes only operational options returned by the Registry. It must not independently interpret `enabled` or `requires`.

## 5.9. Handler Resolution and Instantiation

The Registry resolves Handler identifiers but does not necessarily instantiate Handler objects.

- **Resolution:** Determines whether a Handler identifier is registered and can be produced through a factory or provider.
- **Instantiation:** Creates the actual Handler instance.

Handlers should be instantiated on demand whenever practical.

Instantiation normally occurs when an import operation is executed.

Configuration strings must not trigger arbitrary dynamic imports.

## 5.10. Tag Generation

Tags may originate from:

1. Definition-declared `default_tags`.
2. Handler-produced metadata.

Rules:

- Tags representing predefined classification or organizational attributes should be declared in definitions when possible.
- Tags depending on information discovered during processing must be produced by the Handler.
- Both sources may be combined.
- The Import Application Service merges them consistently.
- Clinical classification must never be inferred from tags.
- Tags must not replace the object's classification.

# 6. Import Registry

The Import Registry provides access to operational import definitions and their corresponding Handlers.

Responsibilities:

- Discover category definitions.
- Load and validate definitions.
- Validate schema versions.
- Provide available categories and subcategories.
- Evaluate declared dependencies.
- Resolve registered Handlers.
- Expose only operational import options.
- Report invalid definitions and unresolved dependencies.

## 6.1. Explicit Handler Registration

Handlers are registered explicitly.

Conceptually:

```python
registry.register(
    handler_id="volume.vti",
    handler_factory=lambda: VtiImportHandler(),
)
```

The Registry resolves the identifier declared in the definition.

It must not instantiate every registered Handler during initialization.

A missing Handler must:

- Prevent the corresponding option from becoming available.
- Generate a developer-facing diagnostic.
- Avoid exposing implementation details in the clinical interface.

The Registry does not execute imports or coordinate import operations.

# 7. Project and Workspace Integration

The Unified Import Window operates within the active Workspace.

It receives project identification through the `ProjectContext` supplied to the Workspace.

The import system must not access the Project Manager, Project Repository, or Project Storage directly.

Conceptual flow:

```text
Project Manager
       |
       v
ProjectContext
       |
       v
Workspace
       |
       | Active context and runtime capabilities
       v
Unified Import Window
       |
       | ImportRequest
       v
Import Application Service
```

The Workspace and application dependency-injection mechanism provide the runtime capabilities required by the import operation.

These may include:

- Active ProjectContext.
- Scene application services.
- Command dispatching.
- Project resource resolution.
- Import Registry access.
- TaskManager integration.

Dependencies must be injected into the appropriate application services.

`ProjectContext` must not become a service locator.

## 7.1. Project Resource Resolution

The import system must not construct physical project paths manually.

Project resources must be resolved through the appropriate infrastructure contracts, including `ProjectPathResolver` when applicable.

The source-copying, referencing, and persistence policies are addressed separately in Section 15.

# 8. Import Contracts

The import operation requires explicit contracts for context, request, source, options, and result.

These contracts must remain independent of the visual implementation.

## 8.1. ImportContext

`ImportContext` represents the user's import intent within an active project.

Conceptually:

```python
ImportContext(
    project_id=active_project.project_id,
    scene_id=active_scene.scene_id,
    category="volume",
    subcategory="vti",
)
```

It identifies:

- Target project.
- Target Scene, when applicable.
- Import category.
- Import subcategory.

It does not own project state or runtime services and does not replace `ProjectContext`.

The contract must include `scene_id` when multiple Scenes are supported.

If the architecture guarantees a single active Scene, omission may be permitted.

The final decision must remain consistent with the Scene architecture.

The Application Service must validate that the target project and Scene remain valid before committing the operation, particularly when execution is asynchronous.

## 8.2. ImportSource

`ImportSource` represents the selected input independently of its physical structure.

It must support:

- Individual files.
- Multiple files.
- Directories.
- File collections.
- Compound sources.

It must preserve sufficient source identification and information for the selected Handler to interpret the input.

The source structure must be compatible with the selected definition.

## 8.3. ImportOptions

`ImportOptions` contains operation-specific parameters relevant to the selected definition and Handler.

The contract should be immutable and typed whenever practical.

Examples include:

- Coordinate system interpretation.
- Unit conversion.
- Image orientation options.
- Mesh processing options.
- Format-specific reading parameters.

Validation belongs to the appropriate application or processing boundary.

The options object must not become responsible for executing its own processing or managing application services.

## 8.4. ImportRequest

`ImportRequest` represents a complete import operation submitted to the Import Application Service.

Conceptually:

```python
@dataclass(frozen=True)
class ImportRequest:
    context: ImportContext
    source: ImportSource
    options: ImportOptions
```

The request must contain sufficient information to execute the operation independently of the window's visual state.

## 8.5. ImportResult

`ImportResult` represents a successfully completed import.

A single request may generate one or multiple Scene objects.

Therefore, the result must support multiple imported objects.

Conceptually:

```python
@dataclass(frozen=True)
class ImportedObject:
    object_id: ObjectId
    geometric_type: GeometricType
    classification: ObjectClassification
    metadata: ImportMetadata


@dataclass(frozen=True)
class ImportResult:
    imported_objects: tuple[ImportedObject, ...]
    warnings: tuple[ImportWarning, ...]
```

A successful result must represent objects that have been incorporated into the target Scene.

Failed operations must not return a successful `ImportResult`.

Failures are represented through typed application-level errors.

## 8.6. Import Metadata

`ImportMetadata` preserves relevant source and processing information.

It should accommodate:

- Original source name.
- Original format.
- Source identification or reference.
- Import date and time.
- Source hash, when applicable.
- Units.
- Coordinate system.
- Relevant processing information.
- Other applicable provenance data.

Metadata must distinguish original source properties from resulting object properties.

The final provenance schema and persistence requirements may evolve independently.

# 9. Import Application Service

The Import Application Service coordinates the complete import operation.

Responsibilities:

- Receive `ImportRequest`.
- Validate the request and selected definition.
- Resolve the appropriate Handler.
- Receive runtime capabilities through dependency injection.
- Coordinate source validation and processing.
- Validate the resulting representation.
- Merge definition-declared and Handler-produced tags.
- Coordinate Scene incorporation.
- Preserve classification and provenance.
- Manage operation state, progress, and cancellation.
- Return `ImportResult` or a typed application-level failure.

The service receives runtime capabilities through dependency injection. It does not construct or own the Workspace runtime environment.

It must remain independent of the visual implementation of the Unified Import Window.

Different Editors and clinical modules may request import operations through the same application-level contract.

Examples:

- The 3D Editor requests a Mesh import.
- The Implant Dentistry module requests a Dental Implant import.
- An imaging Editor requests a Volume import.

The requesting component may provide an initial import context but must not execute the import independently.

# 10. Import Handlers and Data Processing

Import Handlers perform category-specific or format-specific processing.

Responsibilities:

- Interpret the selected source.
- Validate source structure and format.
- Coordinate the appropriate Format Reader.
- Apply format-specific interpretation.
- Invoke the required Geometry or Imaging capabilities.
- Prepare the resulting domain objects.
- Produce processing metadata and warnings.

The Unified Import Window must never read or parse original files.

## 10.1. Format Readers

Format Readers are responsible for reading and decoding source formats.

Examples include:

- STL, OBJ, and PLY readers.
- DICOM readers.
- VTI and VTK readers.
- NRRD and NIfTI readers.
- Raster image readers.

A reader may be implemented internally by a Handler or reused from an existing subsystem.

The architecture does not require a separate Reader class for every format.

The responsibility for interpreting the source format must remain distinct from the responsibility for processing the resulting representation.

## 10.2. Geometry and Imaging Independence

Geometry and Imaging provide specialized processing capabilities.

**Geometry** is responsible for geometric representations, including:

- Mesh processing.
- Geometric validation.
- Geometric transformations.
- Relevant geometric data conversion.

**Imaging** is responsible for image and volumetric representations, including:

- Image reading and interpretation.
- Volumetric data validation.
- Spatial orientation and image geometry.
- Relevant image processing.

The exact capabilities depend on the established Geometry and Imaging architecture.

Neither subsystem should become dependent on clinical categories.

For example, Geometry may process a Mesh representing an anatomical structure, dental implant, or facial implant without knowing its clinical classification.

Similarly, Imaging must not determine whether an image represents a panoramic radiograph, cephalometric radiograph, or photograph.

## 10.3. Expected Geometric Type

The `geometric_type` declared in the definition identifies the expected resulting representation.

The Import Application Service must verify compatibility before Scene incorporation.

A mismatch must prevent the import from being committed.

The distinction is:

| Property | Meaning |
|---|---|
| `accepted_formats` | Accepted source formats |
| `source_types` | Supported source structures |
| `origins` | Supported content origins |
| `geometric_type` | Expected resulting representation |
| `category/subcategory` | Intended clinical classification |

A source format must never determine clinical classification.

# 11. Classification and Scene Integration

The selected classification must remain associated with every imported object throughout the operation.

`ImportContext` explicitly carries the intended category and subcategory.

The Handler must preserve the import context in the prepared result or provide an equivalent association with the original request.

Geometry and Imaging must not interpret or modify clinical classification.

The Import Application Service coordinates the incorporation of:

- Geometric or imaging representation.
- Clinical classification.
- Associated metadata.
- Definition-declared tags.
- Handler-produced tags.
- Required project resource references.

Conceptual flow:

```text
ImportRequest
     |
     ├── ImportContext
     |      ├── project_id
     |      ├── scene_id
     |      ├── category
     |      └── subcategory
     |
     ├── ImportSource
     |
     └── ImportOptions
            |
            v
      Import Application Service
            |
            v
        Import Handler
            |
            v
       Format Reader
            |
            v
    Geometry / Imaging
            |
            v
    Prepared Import Objects
            |
            ├── Representation
            ├── Classification
            ├── Tags
            └── Metadata
                    |
                    v
            Scene Integration
                    |
                    v
               ImportResult
```

The Scene remains the authoritative representation of object membership and associated domain metadata.

## 11.1. Object Manager Integration

The Object Manager organizes and presents objects incorporated into the active Scene.

It may expose:

- Geometric or imaging representation.
- Clinical classification.
- Color.
- Opacity.
- Tags.
- Visibility.
- Other supported object properties.

For example, an imported dental implant component may be represented as a Mesh and classified as a Prosthetic Component.

The Object Manager obtains this information through the Scene's established read contracts.

It must not:

- Parse original import files.
- Independently reconstruct clinical classification.
- Maintain a conflicting record of Scene objects.
- Execute import processing.

## 11.2. Independent Concepts

| Concept | Responsibility |
|---|---|
| Category | Clinical or functional import classification |
| Subcategory | More specific classification within a category |
| Geometric Type | Representation of the resulting object |
| Tags | Descriptive and organizational metadata |
| Object Properties | Attributes used to organize or present objects |
| Provenance | Information about source and processing history |

These concepts must remain independent.

# 12. Atomicity and Failure Handling

Import operations must not leave the Scene or project storage in an inconsistent partially updated state.

The import operation is treated as an application-level transaction coordinated by the Import Application Service.

## 12.1. Execution Stages

The conceptual operation consists of three stages.

**1. Preparation**

- Validate definition and source.
- Read and decode source data.
- Process Geometry or Imaging representations.
- Validate resulting objects.
- Generate metadata.
- Prepare temporary resources.

No Scene objects are committed during this stage.

**2. Commit**

- Incorporate objects into the target Scene.
- Associate classification and metadata.
- Register required resource references.
- Ensure consistent Scene membership.

The commit must be atomic from the Scene's perspective.

**3. Finalization**

- Confirm required resource persistence.
- Complete the operation.
- Release temporary resources.
- Clean up obsolete temporary data.

The exact coordination between Scene persistence and project storage must follow their established transaction contracts.

## 12.2. Atomicity versus Reversibility

Atomicity and reversibility are distinct properties.

- **Atomicity:** The operation either commits fully or has no effect.
- **Reversibility:** A successfully committed operation can subsequently be undone.

This specification establishes atomicity only.

Reversibility is addressed in Section 16.

## 12.3. Rollback and Resource Cleanup

If preparation fails, no object must be committed to the Scene.

Temporary processing resources must be released.

If commit fails, the operation must restore the previous Scene state or use an equivalent transactional mechanism.

If project resources were created before a failed commit, they must be cleaned up or handled through the established recovery mechanism.

The import system must not leave orphaned resources or silently accept partial success.

The exact transaction and rollback implementation must be consistent with Scene and project persistence architecture.

## 12.4. Error Taxonomy

Import failures must be represented through typed application-level errors.

| Error | Meaning |
|---|---|
| `ImportDefinitionError` | Invalid or incomplete definition |
| `ImportHandlerUnavailable` | Referenced Handler is not operational |
| `ImportDependencyUnavailable` | Declared dependency is unavailable |
| `ImportSourceNotFound` | Selected source does not exist |
| `ImportSourceError` | Source cannot be accessed or interpreted |
| `UnsupportedImportFormat` | Source format is not accepted |
| `ImportGeometryError` | Geometric processing or validation failed |
| `ImportImagingError` | Image or volumetric processing failed |
| `ImportCompatibilityError` | Result is incompatible with the declared type |
| `ImportClassificationError` | Classification is invalid or incompatible |
| `ImportIntegrationError` | Scene incorporation failed |
| `ImportCancelled` | Operation was cancelled before commit |
| `ImportStorageError` | Required project resource operation failed |

Infrastructure-specific exceptions must be translated at the appropriate application boundary.

The Unified Import Window presents understandable feedback without interpreting low-level infrastructure exceptions.

Detailed diagnostics remain available through the application's diagnostic infrastructure.

# 13. Asynchronous Execution, Progress, and Cancellation

Import operations may involve large volumes, extensive file collections, or expensive processing.

They must not block the user interface.

The Import Application Service must support execution through the existing TaskManager.

Asynchronous execution must be supported from the first functional import Handler rather than introduced only after the import catalog is complete.

The operation should expose:

- Execution state.
- Progress information when available.
- User cancellation.
- Completion result.
- Typed failure information.

Cancellation is permitted during preparation and processing.

Once commit begins, cancellation must not leave partially modified Scene state.

The commit must complete or roll back according to its transactional contract.

Expensive operations should occur during preparation, keeping commit operations short whenever practical.

If a commit is unavoidably long, cancellation must be deferred until it completes, with appropriate interface feedback.

The import system must reuse the existing TaskManager rather than introduce independent import-specific task management infrastructure.

# 14. Multiple Sources and Compound Imports

The architecture must not assume that one ImportRequest corresponds to one physical file or one resulting object.

An ImportSource may represent:

- One file.
- Multiple files.
- A directory.
- A compound source.
- A collection of related resources.

The selected definition determines which source structures are supported.

The Handler interprets the selected source structure and determines whether it represents a valid import unit.

One request may generate one or multiple Scene objects.

The exact user interaction for selecting and reviewing multiple sources may vary according to the import definition.

Batch behavior and partial failure policies require a dedicated decision.

# 15. Data Provenance, Privacy, and Storage

Clinical imports may contain sensitive patient information.

The import architecture must preserve relevant provenance and respect the project's data protection boundaries.

The system should distinguish:

- Original source identification.
- Imported object metadata.
- Processing metadata.
- Project storage references.

DICOM and other patient-related formats require particular attention to identifying information.

Patient-identifying information must not be unnecessarily exposed through diagnostic logs.

## 15.1. Source Persistence

The storage policy must explicitly define whether source data is:

- Copied into project storage.
- Referenced from an external location.
- Transformed into a project-managed representation.
- Retained according to another defined policy.

Physical storage operations must use the appropriate infrastructure contracts, including `ProjectPathResolver` when applicable.

The exact source-copying, anonymization, retention, and privacy policies are not established by this specification.

They require dedicated decisions consistent with Project Management, persistence, and LGPD architecture.

# 16. Undo and Redo

Import operations must remain compatible with the CranioZ command architecture.

The import operation may be represented by an application command, allowing future integration with undo and redo.

Reversibility must not be assumed automatically.

A dedicated decision must establish:

- Whether imported objects can be removed through undo.
- How associated metadata and references are restored.
- How external source files and generated resources are handled.
- Whether a multiple-object import is undone as one operation or several.

The import architecture must not introduce an independent undo/redo mechanism.

# 17. Integration with Clinical Modules and Editors

Clinical modules and Editors may request the Unified Import Window with an initial import context.

Example:

```text
Implant Dentistry Module
          |
          | Initial import context
          v
Unified Import Window
          |
          | DENTAL IMPLANTS
          | IMPLANTS
          v
Import Application Service
          |
          v
Import Handler
```

The requesting module establishes the intended initial context.

The Unified Import Window presents the selection interface and collects the final import request.

Clinical modules and Editors must use the shared import contracts rather than implement independent import windows or bypass the application-level import workflow.

## 17.1. Dependency Direction

The Unified Import Window depends on an application-level import contract (interface or port), not on a concrete Import Application Service implementation.

The Import Application Service does not construct, own, or control the window.

Conceptual dependency direction:

```text
Workspace / Clinical Module
          |
          v
Unified Import Window
          |
          | Application Contract
          v
Import Application Service
          |
          ├── Import Registry
          ├── Import Handlers
          ├── Geometry capabilities
          ├── Imaging capabilities
          ├── Scene capabilities
          ├── Project resource services
          └── TaskManager
```

The service receives runtime dependencies through dependency injection.

The diagram describes interaction and dependency direction, not necessarily the concrete object construction sequence.

# 18. Incremental Implementation

The architecture must support progressive implementation.

The main window and shared components should be implemented independently of the complete import catalog.

The implementation should validate the complete architecture through an initial functional Mesh import before expanding to other data types.

| Stage | Scope |
|---|---|
| 1 | Unified Import Window and basic interaction flow |
| 2 | Reusable interface components |
| 3 | ImportContext, ImportSource, ImportOptions, ImportRequest, and ImportResult contracts |
| 4 | Definition schema, validation, and dependency evaluation |
| 5 | Import Registry and explicit Handler registration |
| 6 | Initial Scans category: Arches, shared Mesh Handler, Geometry and Scene integration |
| 7 | TaskManager integration, asynchronous execution, progress, and cancellation |
| 8 | Volume category and DICOM Handler |
| 9 | Radiographs category |
| 10 | Photographs category |
| 11 | Graphics and Meshes categories |
| 12 | Module-dependent categories: Teeth, Dental Implants, and Facial Implants |
| 13 | Additional formats and origins, including VTI, VTK, NRRD, NIfTI, and Online |

The first functional import must validate:

- Definition discovery.
- Registry availability.
- Handler resolution.
- Source selection.
- ImportRequest execution.
- Geometry processing.
- Classification preservation.
- Scene integration.
- Object Manager presentation.
- TaskManager execution.
- Failure handling.

New categories should normally require new definitions and corresponding Handlers, not modifications to the main window.

A new Handler is required only when processing behavior is genuinely distinct.

Subcategories that share equivalent processing behavior should reuse existing Handlers.

The architecture must avoid creating a separate class or window for every subcategory by default.

# 19. Architectural Invariants

The following rules are mandatory:

**Interface and definitions**

- CranioZ uses one shared Unified Import Window.
- Interface components are reusable and independent of clinical processing.
- Categories and subcategories are declared independently of the main interface.
- Definitions use stable identifiers independent of displayed labels.
- The interface consumes only operational options exposed by the Registry.
- The initial supported origin is `from_file`.
- Origin and Source Type remain independent concepts.
- Source selection supports the structures required by each definition.

**Registry and Handlers**

- Definitions must conform to a supported schema version.
- The Registry never exposes an option without a valid definition, resolvable Handler, and satisfied declared dependencies.
- Missing Handlers, invalid definitions, and unmet dependencies generate developer-facing diagnostics.
- Handler registration is explicit.
- Handler resolution is distinct from instantiation.
- Handler instantiation may be deferred until execution.
- Configuration strings must not trigger arbitrary dynamic imports.

**Contracts and application coordination**

- Every import operation is represented by an explicit ImportRequest.
- ImportContext identifies the target project, Scene when applicable, and intended classification.
- ProjectContext is not a service locator.
- The Import Application Service receives runtime capabilities through dependency injection.
- The Unified Import Window depends on an application-level contract.
- The Import Application Service does not own or construct the window.
- Successful operations return an ImportResult representing all incorporated objects.
- Failed operations must not return a successful ImportResult.

**Processing and classification**

- Import Handlers interpret and process their respective sources.
- Format reading and geometric processing remain distinct responsibilities.
- Geometry and Imaging remain independent of clinical classification.
- The resulting representation must be compatible with the selected definition.
- File extensions must not determine clinical classification.
- Classification and provenance must remain associated with imported objects.
- Definition-declared and Handler-produced tags must be merged consistently.
- Tags never replace clinical classification.

**Scene and Object Manager**

- Scene is authoritative for object membership and associated domain metadata.
- Scene integration incorporates representation, classification, and metadata consistently.
- Object Manager obtains object information through established Scene read contracts.
- Object Manager does not parse original import files or independently reconstruct classification.
- Object Manager must not maintain a conflicting record of Scene objects.

**Integrity and execution**

- Import operations must not leave partially incorporated Scene state.
- Required project resources must not be left inconsistent or orphaned.
- Import execution must not block the user interface.
- Long-running operations must integrate with the existing TaskManager.
- Cancellation must not leave partially committed Scene state.
- Import operations remain compatible with the command architecture.

**Project and privacy**

- Project identity is obtained through ProjectContext.
- The import system must not access Project Manager, Project Repository, or Project Storage directly.
- Physical project resources must be resolved through appropriate infrastructure contracts.
- Diagnostics and logs must not unnecessarily expose patient-identifying information.

# 20. Pending Architectural Decisions

The following topics require dedicated decisions or coordination with related architecture documents.

| Topic | Required decision |
|---|---|
| Scene identity | Whether ImportContext requires scene_id when projects may contain multiple Scenes |
| Import transactions | Concrete commit and rollback mechanism across Scene and project resources |
| Concurrency | Behavior when concurrent imports target the same Scene |
| Source persistence | Copying, referencing, and lifecycle of original source data |
| DICOM privacy | Anonymization, sensitive metadata, and retention policy |
| Provenance | Final metadata model and persistence requirements |
| Undo/redo | Reversibility and command semantics |
| Cancellation | Detailed behavior during processing and commit |
| Multiple imports | Batch behavior and partial failure policy |
| Handler distribution | Future extension and plugin registration mechanism |
| Dependency model | Whether `requires` is the canonical dependency mechanism and how it interacts with `enabled` |
| Tag generation | Final division between definition-declared and Handler-produced tags |
| Smile Template | Whether the representation is raster (`scalar_image_2d`) or vector (`vector_graphic`) |
| Intraoral radiographs | Whether each exposure is an individual file or a `file_collection` |
| Teeth dependency | Whether Teeth requires the Dental Implants module or a more appropriate capability |
| Dental implant resources | Whether Resources is user-importable or an internal module asset |
| VTK datasets | Which VTK dataset types are accepted by each relevant Handler |

These decisions must be resolved without weakening the architectural invariants established in this specification.

# 21. Relationship to Other Architecture Documents

This specification must be read together with:

- `domain/project.md` — Project domain representation.
- `domain/scene.md` — Scene and object membership.
- Object and Datatype documentation — Geometric and domain object representations.
- Application documentation — Application services, commands, events, and orchestration.
- Infrastructure documentation — Storage, resource resolution, and persistence.
- Workspace documentation — Active project context and runtime capabilities.
- Geometry documentation — Geometric data processing and validation.
- Imaging documentation — Image and volumetric data processing, when established.
- TaskManager documentation — Asynchronous execution and cancellation.
- Object Manager documentation — Object organization and presentation.
- ADR documentation — Decisions governing persistence, transactions, concurrency, and data integrity.

# 22. Architectural Summary

The Unified Import Window provides a centralized interface for importing external data into the active CranioZ project.

Its architecture separates user interaction, declarative definitions, handler discovery, processing, and Scene integration.

The Workspace provides the active project context and runtime capabilities. The Unified Import Window collects the user's import intent and submits an ImportRequest through an application-level contract.

Import Definitions declare available categories, subcategories, origins, source structures, expected representations, dependencies, and declarative tags.

The Import Registry validates definitions, evaluates dependencies, and resolves operational Handlers.

The Import Application Service coordinates execution, validates results, merges metadata and tags, and performs transactional Scene integration.

Import Handlers interpret their sources through appropriate Format Readers and invoke Geometry or Imaging capabilities as required.

The Scene retains the resulting objects, classification, and provenance. The Object Manager organizes and presents the resulting Scene state.

The architectural principle is:

**One shared interface, declarative import definitions, explicit Handler registration, specialized data processing, and consistent Scene integration.**

This structure provides a stable foundation for progressively expanding CranioZ import capabilities without fragmenting the application into independent windows or coupling clinical classification to geometric processing.

---

# Appendix A — Canonical Import Taxonomy

The following taxonomy establishes the proposed import catalog.

Identifiers follow Section 5.2. The implementation order follows Section 18.

## A.1. Categories and Subcategories

| Category ID | Label | Subcategory ID | Label | Geometric Type | Source Types | Handler | Requires |
|---|---|---|---|---|---|---|---|
| `volume` | Volume | `dicom` | DICOM | scalar_volume | file_collection, directory | volume.dicom | — |
| `volume` | Volume | `vti` | VTI | scalar_volume | file | volume.vti | — |
| `volume` | Volume | `volume_other` | VTK, NRRD, NIfTI | scalar_volume | file | volume.other | — |
| `radiographs` | Radiographs | `panoramic` | Panoramic | scalar_image_2d | file | radiographs.raster_image | — |
| `radiographs` | Radiographs | `cephalometric` | Cephalometric | scalar_image_2d | file | radiographs.raster_image | — |
| `radiographs` | Radiographs | `intraoral` | Intraoral | scalar_image_2d | file, file_collection | radiographs.raster_image | — |
| `radiographs` | Radiographs | `reconstructed_panoramic` | Reconstructed Panoramic | scalar_image_2d | file | radiographs.reconstructed_image | module.tomography |
| `radiographs` | Radiographs | `reconstructed_cephalometric` | Reconstructed Cephalometric | scalar_image_2d | file | radiographs.reconstructed_image | module.tomography |
| `scans` | Scans | `arches` | Arches | mesh | file, file_collection | scans.mesh | — |
| `scans` | Scans | `face_scan` | Face | mesh | file, file_collection | scans.mesh | — |
| `scans` | Scans | `face_photogrammetry` | Face Photogrammetry | mesh | file_collection | scans.photogrammetry | module.photogrammetry |
| `photographs` | Photographs | `face_photographs` | Face Photographs | scalar_image_2d | file, file_collection | photographs.raster_image | — |
| `photographs` | Photographs | `intraoral_photographs` | Intraoral Photographs | scalar_image_2d | file, file_collection | photographs.raster_image | — |
| `graphics` | Graphics | `smile_template` | Smile Template | pending | file | graphics.smile_template | — |
| `meshes` | Meshes | `objects_3d` | 3D Objects | mesh | file, file_collection | meshes.mesh | — |
| `meshes` | Meshes | `objects_3d_online` | 3D Objects (Online) | mesh | file, file_collection | meshes.mesh | module.online_library |
| `teeth` | Teeth | `individual` | Individual Teeth | mesh | file, file_collection | teeth.individual | pending |
| `dental_implants` | Dental Implants | `implants` | Dental Implants | mesh | file, file_collection | dental_implants.implants | module.dental_implants |
| `dental_implants` | Dental Implants | `resources` | Resources | pending | pending | pending | module.dental_implants |
| `facial_implants` | Facial Implants | `mandibular_angle` | Mandibular Angle | mesh | file, file_collection | facial_implants.mesh | module.facial_implants |
| `facial_implants` | Facial Implants | `zygomatic` | Zygomatic | mesh | file, file_collection | facial_implants.mesh | module.facial_implants |
| `facial_implants` | Facial Implants | `paranasal` | Paranasal | mesh | file, file_collection | facial_implants.mesh | module.facial_implants |
| `facial_implants` | Facial Implants | `mento` | Mento | mesh | file, file_collection | facial_implants.mesh | module.facial_implants |

**Note:** `origins` are intentionally omitted from this table for readability. The initial catalog uses `from_file`, except `objects_3d_online`, which additionally requires the future `online` origin. Its source types describe the content received after retrieval, not the origin itself.

## A.2. Shared Handlers

The following Handlers are intentionally shared across subcategories with equivalent processing behavior.

| Handler | Subcategories |
|---|---|
| `radiographs.raster_image` | panoramic, cephalometric, intraoral |
| `radiographs.reconstructed_image` | reconstructed_panoramic, reconstructed_cephalometric |
| `scans.mesh` | arches, face_scan |
| `photographs.raster_image` | face_photographs, intraoral_photographs |
| `meshes.mesh` | objects_3d, objects_3d_online |
| `facial_implants.mesh` | mandibular_angle, zygomatic, paranasal, mento |

Shared Handlers process the source independently of clinical classification. The selected ImportContext and definition provide the appropriate classification and declarative metadata.

## A.3. Implementation Order

| Order | Category | Subcategory | Dependency |
|---|---|---|---|
| 1 | scans | arches | — |
| 2 | volume | dicom | — |
| 3A | radiographs | panoramic | — |
| 3B | photographs | face_photographs | — |
| 4 | meshes | objects_3d | — |
| Later | radiographs | cephalometric, intraoral | After panoramic |
| Later | photographs | intraoral_photographs | After face_photographs |
| Later | graphics | smile_template | After photograph import foundation |
| Later | scans | face_scan | After arches |
| Later | volume | vti, volume_other | When appropriate |
| Later | radiographs | reconstructed_panoramic, reconstructed_cephalometric | module.tomography |
| Later | scans | face_photogrammetry | module.photogrammetry |
| Later | teeth | individual | Dependency decision |
| Later | dental_implants | implants, resources | module.dental_implants |
| Later | facial_implants | All subcategories | module.facial_implants |
| Later | meshes | objects_3d_online | module.online_library and online origin |

