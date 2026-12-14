# Unified Import Window — Architectural Specification

**Document Type:** Architectural Specification  
**Status:** Revised Architectural Specification  
**Scope:** Progressive import selection, declarative definitions, operational availability, import and generation contracts, application coordination, transactional Scene integration, and project data governance.

---

# 1. Purpose

The Unified Import Window provides a centralized interface for importing external data into the active CranioZ project.

It supports multiple categories, subcategories, and import origins through a shared interface, avoiding independent import windows for different data types.

The architecture separates:

- **Import Interface:** Presents the import workflow and collects user input.
- **Import Definitions:** Declaratively describe available categories, subcategories, formats, origins, and requirements.
- **Import Registry:** Discovers definitions, validates availability, and resolves registered handlers.
- **Import Application Service:** Coordinates requests, processing, and Scene integration.
- **Import Handlers:** Interpret and prepare imported source data.
- **Generation Workflows:** Produce new data from typed inputs through application-controlled workflows.
- **Format Readers:** Read and decode source formats when required.
- **Geometry and Imaging:** Provide specialized processing and validation capabilities.
- **Scene:** Maintains imported objects, classification, and associated metadata.
- **Object Manager:** Organizes and presents objects from the active Scene.

The central principle is:

**One shared import window, declarative import definitions, Registry-owned availability, explicit Import Handlers, specialized Generation Workflows, and consistent Scene integration.**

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

The standard interaction sequence is progressive:

**Category → Subcategory → Origin → Origin-Specific Selection → Import or Generate**

The user must select a category and subcategory before the interface presents the available origins. The user must then select an origin before the Source Selection Panel displays any browser, catalog, provider list, or generation interface.

Examples:

- `VOLUME → DICOM → From File → DICOM directory or file collection → Import`
- `MESHES → 3D Objects → From Library → Library item → Import`
- `RADIOGRAPHS → Reconstructed Panoramic → Generate → Generation Workflow`
- `SCANS → Face Photogrammetry → Generate → Photographic inputs → Generate`

The selected category and subcategory explicitly define the intended clinical or functional classification. Classification must not be inferred solely from file extensions, source formats, providers, or geometric representations.

The selected definition and the Registry's operational evaluation determine:

- Which origins are declared for the subcategory.
- Which declared origins are operational in the current runtime.
- Which source structures and formats are accepted for each origin.
- Which origin-specific selection component is presented.
- Which Import Handler or Generation Workflow is invoked.
- Which requirements and providers apply.
- Which output representation, classification, metadata, and tags are expected.

The interface must not independently interpret definition properties, dependencies, feature flags, or Handler registration. It consumes the operational options exposed by the Import Registry.

Import and generation are distinct application operations. An import operation interprets an existing source and prepares data for Scene integration. A generation operation executes a workflow that produces new data, which may subsequently be incorporated through the same established preparation and Scene-integration boundaries.

# 4. Unified Import Window

The Unified Import Window presents a progressive selection workflow through a stable, category-independent layout.

Its conceptual regions are:

1. **Category of Data:** Category and subcategory selection.
2. **Source of Data:** Origin options available for the selected subcategory.
3. **Selection Area:** Origin-specific browser, catalog, provider selection, or generation interface.
4. **Import Action Area:** Import or Generate action, cancellation, and operation feedback.

The Selection Area is empty until the user has selected a valid category, subcategory, and origin. In particular, the system file browser must never be displayed before the user selects the `from_file` origin.

The layout remains stable while the content of the Source of Data and Selection Area regions changes according to the current selection.

## 4.1. Reusable Components

| Component | Responsibility |
|---|---|
| `CategorySelector` | Displays available import categories |
| `SubcategorySelector` | Displays subcategories associated with the selected category |
| `OriginSelector` | Displays operational origins returned by the Registry |
| `SourceSelectionPanel` | Hosts the component associated with the selected origin |
| `ProjectBrowser` | Selects eligible resources from the target project |
| `FileBrowser` | Selects files, directories, or file collections from the file system |
| `LibraryBrowser` | Selects resources from CranioZ libraries |
| `OnlineBrowser` | Selects a provider and browses its available resources |
| `GenerationPanel` | Collects workflow-specific inputs and parameters |
| `ImportActionPanel` | Presents the applicable action and its availability |

These components must remain reusable and independent of clinical processing logic. The Selection Area acts as a host; it does not implement file parsing, project storage, provider access, or generation algorithms.

## 4.2. Progressive Selection and UI State Contract

The interface follows the state model below.

| State | Category | Subcategory | Origin | Selection Area |
|---|---|---|---|---|
| `INITIAL` | None | None | Hidden | Empty |
| `CATEGORY_SELECTED` | Selected | None | Hidden | Empty |
| `SUBCATEGORY_SELECTED` | Selected | Selected | Operational origins displayed | Empty |
| `ORIGIN_SELECTED` | Selected | Selected | Selected | Origin-specific component displayed |
| `SOURCE_SELECTED` | Selected | Selected | Selected | Valid source or inputs displayed |
| `EXECUTING` | Frozen for this request | Frozen | Frozen | Selection protected; task feedback displayed |
| `COMPLETED` | Request context retained or reset by UI policy | — | — | Result feedback |
| `FAILED` | Request context retained | — | — | Error feedback |
| `CANCELLED` | Request context retained | — | — | Cancellation feedback |

The following transitions are mandatory:

- Selecting a category clears the subcategory, origin, and all source selections.
- Selecting a subcategory refreshes operational origins and clears the previous origin and source selection.
- Selecting an origin replaces the Selection Area content with the component associated with that origin.
- Changing origin clears the previous origin's selection. A component may preserve temporary navigation state only when that state remains valid and cannot be confused with a committed selection.
- A category or subcategory change must never leave a source selection from a previous definition active.
- Import or Generate is enabled only when the required selection and validation conditions are satisfied.
- During execution, the submitted request is immutable. The interface may protect selection controls or allow a new independent window, but it must not mutate the in-flight request.

This state model is an architectural contract and must be covered by automated UI tests.

## 4.3. Origin-Specific Selection Components

The Selection Area displays exactly the component appropriate to the selected operational origin.

| Origin | Selection Area |
|---|---|
| `from_project` | `ProjectBrowser`, showing eligible project resources and objects |
| `from_file` | `FileBrowser`, supporting the declared source structures |
| `from_library` | `LibraryBrowser`, showing resources available from CranioZ libraries |
| `online` | `OnlineBrowser`, showing available providers and their catalogs |
| `generated` | `GenerationPanel`, presenting the selected Generation Workflow's inputs and parameters |

A Project Browser is not a generic file browser. It presents project-managed resources through application contracts and must not enumerate physical project storage directly.

An Online Browser must obtain provider availability and results through provider-specific application capabilities. The Unified Import Window must not implement network access or provider-specific protocols.

A Generation Panel is not an Import Handler. It collects typed inputs and parameters for a Generation Workflow.

## 4.4. Selection Validation and Import Actions

The Import Registry determines which origins are operational. The selected origin component performs user-level selection and preliminary validation. The application boundary performs authoritative validation before execution.

The primary action label depends on the operation:

- `Import` for `from_project`, `from_file`, `from_library`, and `online`.
- `Generate` for `generated`.

Generated output may require a subsequent incorporation step. The workflow contract must define whether generation automatically requests Scene integration or returns a prepared result for explicit confirmation. This detail remains workflow-specific and must not be assumed globally.

## 4.5. Asynchronous UI Behavior

Once an operation has been submitted:

- The request is independent of the window's visual state.
- Closing the window does not automatically cancel the task.
- Cancellation is an explicit operation submitted through the TaskManager/application contract.
- Changing the active project or Scene does not redirect the in-flight request.
- The target project and Scene are those captured in the request context.
- The application service revalidates the target before commit.
- If the original target is no longer valid, the operation fails safely and does not commit to another project or Scene.

The UI may close while the task continues. Task progress and final status remain available through the existing TaskManager and application notification mechanisms.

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
        import_subcategory.schema.json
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
origins = ["from_project", "from_file"]
accepted_formats = ["dicom"]
source_types = ["file", "file_collection", "directory"]
geometric_type = "scalar_volume"
enabled = true

[[subcategories]]
id = "vti"
label = "VTI"
handler = "volume.vti"
origins = ["from_project", "from_file"]
accepted_formats = ["vti"]
source_types = ["file"]
geometric_type = "scalar_volume"
enabled = true

[[subcategories]]
id = "volume_other"
label = "VTK, NRRD, NIfTI"
handler = "volume.other"
origins = ["from_project", "from_file"]
accepted_formats = ["vtk", "nrrd", "nii", "nii.gz"]
source_types = ["file"]
geometric_type = "scalar_volume"
enabled = false
```

The `volume.other` Import Handler dispatches to the appropriate reader internally.

The DICOM format identifier represents the DICOM data format, not a mandatory `.dcm` filename extension. DICOM instances may be extensionless and may be presented as individual files, file collections, or directories.

`accepted_formats` describes the format of the content being interpreted. It is not a rule that a directory itself must have an extension. For directory and collection sources, the Import Handler validates the contained items and the collection-level requirements defined for that subcategory.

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
origins = ["from_project", "from_file"]
accepted_formats = ["stl", "obj", "ply"]
source_types = ["file", "file_collection"]
geometric_type = "mesh"
enabled = true

[[subcategories]]
id = "face_scan"
label = "Face"
handler = "scans.mesh"
origins = ["from_project", "from_file"]
accepted_formats = ["stl", "obj", "ply"]
source_types = ["file", "file_collection"]
geometric_type = "mesh"
enabled = true

[[subcategories]]
id = "face_photogrammetry"
label = "Face Photogrammetry"
handler = "scans.mesh"
origins = ["generated", "from_project", "from_file"]
accepted_formats = ["obj", "ply"]
source_types = ["file", "file_collection"]
geometric_type = "mesh"
requires = ["module.photogrammetry"]
enabled = true

[subcategories.generation_workflow]
id = "scans.face_photogrammetry"
generation_inputs = [
    { input_id = "photographs", accepted_formats = ["jpg", "jpeg", "png"], source_types = ["file_collection"] }
]
output_geometric_type = "mesh"
```

`arches` and `face_scan` share the same Import Handler because their import processing behavior is equivalent.

`accepted_formats` describes files imported as the resulting Mesh. The `generation_workflow.generation_inputs` property describes the photographs consumed by the photogrammetry workflow. These are different contracts and must not be conflated.

A workflow may produce an output that is subsequently validated and incorporated through the established application integration boundary.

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
origins = ["from_library", "from_project", "from_file"]
accepted_formats = ["stl", "obj", "ply"]
source_types = ["file", "file_collection"]
geometric_type = "mesh"
requires = ["module.dental_implants"]
enabled = true
```

The example illustrates that a subcategory may support multiple origins while retaining one clinical classification and an appropriate Import Handler. The Registry evaluates the operational status of each declared origin independently.

## 5.6. Definition Properties

| Property | Purpose |
|---|---|
| `schema_version` | Identifies the definition schema version |
| `id` | Stable category or subcategory identifier |
| `label` | User-facing name |
| `description` | Optional explanatory text |
| `handler` | Registered Import Handler identifier |
| `origins` | Declared content acquisition/creation origins |
| `accepted_formats` | Formats accepted by the import operation |
| `source_types` | Source structures accepted by the import operation |
| `geometric_type` | Expected resulting representation |
| `requires` | Required modules or capabilities |
| `enabled` | Product feature flag; not runtime availability |
| `default_tags` | Optional tags applied during import |
| `providers` | Provider declarations required when `online` is declared |
| `generation_workflow` | Workflow declaration required when `generated` is declared |
| `implementation_status` | Implementation lifecycle metadata for catalog entries |

The schema may evolve as additional import capabilities are introduced. Schema evolution must remain versioned and validated.

## 5.7. Origin versus Source Type

Import Origin and Source Type represent independent concepts.

**Origin** identifies how the content is obtained or created:

- `from_project`
- `from_file`
- `from_library`
- `online`
- `generated`

**Source Type** identifies the physical or logical structure presented to an Import Handler or Generation Workflow:

- `file`
- `file_collection`
- `directory`
- `compound_source`
- Typed project or Scene references, where applicable

These properties must remain independent. For example, a resource retrieved from an online provider may ultimately be delivered as a file or file collection. A generated workflow may consume photographs as a file collection and produce a Mesh.

`source_types` describes the input structures accepted by the import operation. Generation input structures are declared separately inside `generation_workflow`.

## 5.8. Format Semantics

`accepted_formats` describes the data formats that an Import Handler can interpret. It does not imply that every source structure has a filename extension.

The following rules apply:

- **File:** Format identification may use extensions, MIME information, signatures, or reader-level inspection. Extensions are hints, not definitive proof of format.
- **Directory:** The directory itself is not matched against `accepted_formats`. The Import Handler inspects its contents and validates the directory-level structure required by the format.
- **File collection:** Each item is inspected as appropriate, and the Import Handler validates collection composition, required members, and consistency.
- **Compound source:** Each component is validated according to its declared role and format requirements.

For DICOM, the Handler must support valid DICOM instances that do not use a `.dcm` extension. A DICOM directory or file collection is validated by examining its contents and series-level consistency.

Format validation and source-structure validation are separate checks. The JSON Schema validates the declared source types and format declarations; the Import Handler validates actual runtime content.

## 5.9. Conditional Definition Schema

The JSON Schema must validate origin-dependent properties conditionally.

Minimum requirements:

- If `origins` contains `online`, a non-empty `providers` declaration is required.
- If `origins` contains `generated`, a valid `generation_workflow` declaration is required.
- If `origins` does not contain `online`, `providers` must be absent unless a future schema version explicitly defines another use.
- If `origins` does not contain `generated`, `generation_workflow` must be absent unless a future schema version explicitly defines another use.
- Generation input formats and source types must be declared separately from `accepted_formats` and `source_types` for import.
- `geometric_type` must be a valid supported representation for enabled operational entries.
- An entry whose implementation is pending may be represented in the catalog only with `enabled = false` and explicit `implementation_status = "pending"`; it must not become an operational option.
- Unknown origin identifiers, duplicate provider IDs, invalid Handler identifiers, and unsupported schema versions must fail validation.

The JSON Schema should use conditional validation (`if`/`then`/`else` or equivalent) to enforce these rules. Conditional validation and negative test cases are acceptance criteria for Implementation Stage 4.

## 5.9.1. Online Provider Definition Example

```toml
schema_version = 1

id = "meshes"
label = "Meshes"

[[subcategories]]
id = "objects_3d_online"
label = "3D Objects (Online)"
handler = "meshes.mesh"
origins = ["online"]
accepted_formats = ["stl", "obj", "ply"]
source_types = ["file", "file_collection"]
geometric_type = "mesh"
enabled = true
providers = [
    { id = "nih_3d", label = "NIH 3D Print Exchange" },
    { id = "bodyparts3d", label = "BodyParts3D" },
    { id = "primitives", label = "Primitives" },
    { id = "embodi3d", label = "Embodi3D" },
    { id = "sketchfab", label = "Sketchfab" },
    { id = "morphosource", label = "MorphoSource" }
]
```

`origins` remains an array of stable origin identifiers. Provider declarations are a separate, consistently structured array of objects. The JSON Schema validates that `providers` is present and non-empty when `online` is declared, and rejects it when `online` is absent unless a future schema version explicitly permits another use.

## 5.10. Product Feature Flags, Dependencies, and Implementation Status

The three concepts have distinct responsibilities:

- `enabled`: product-level feature flag controlled by product configuration. It is not a dependency declaration and does not represent runtime readiness.
- `requires`: the single declarative source of module and capability dependencies.
- `implementation_status`: catalog lifecycle information such as `implemented`, `experimental`, or `pending`. A pending entry must not be enabled.

The Registry computes operational availability. A definition does not declare its own runtime status.

A Handler being registered is necessary but not sufficient for an origin to be operational. The Registry must also verify the feature flag, requirements, provider or workflow registration, and definition validity.

## 5.11. Handler Resolution and Instantiation

The Registry resolves Import Handler identifiers but does not necessarily instantiate Handler objects.

- **Resolution:** Determines whether an Import Handler identifier is registered and can be produced through a factory or provider.
- **Instantiation:** Creates the actual Import Handler instance.

Import Handlers should be instantiated on demand whenever practical. Instantiation normally occurs when an import operation is executed.

Configuration strings must not trigger arbitrary dynamic imports.

## 5.12. Tag Generation

Tags may originate from:

1. Definition-declared `default_tags`.
2. Import Handler-produced metadata.

Rules:

- Tags representing predefined classification or organizational attributes should be declared in definitions when possible.
- Tags depending on information discovered during processing must be produced by the Import Handler.
- Both sources may be combined.
- The Import Application Service merges them consistently.
- Clinical classification must never be inferred from tags.
- Tags must not replace the object's classification.

# 6. Import Registry

The Import Registry provides access to valid definitions, operational origins, registered Import Handlers, registered providers, and Generation Workflows.

Responsibilities:

- Discover category definitions.
- Load and validate definitions and schema versions.
- Provide categories and subcategories.
- Evaluate product feature flags.
- Evaluate the dependencies declared by `requires`.
- Verify Import Handler registration and resolvability.
- Verify provider availability for `online`.
- Verify Generation Workflow availability for `generated`.
- Compute operational status per subcategory and origin.
- Expose structured availability results to the interface.
- Report invalid definitions and unavailable capabilities through developer-facing diagnostics.

The Registry is the sole authority for determining which origin options are operational. The interface must not reproduce Registry logic.

## 6.1. Operational Status

The Registry returns a structured status rather than a boolean alone.

Conceptually:

```python
@dataclass(frozen=True)
class OperationalStatus:
    operational: bool
    reason: str | None
    missing_requirements: tuple[str, ...] = ()
```

`reason` uses a stable diagnostic code, for example:

- `disabled_by_feature_flag`
- `missing_requirement`
- `missing_import_handler`
- `missing_provider`
- `missing_generation_workflow`
- `invalid_definition`
- `unsupported_schema_version`

Developer-facing diagnostics may include details. The clinical interface should present concise, understandable explanations and must not expose internal stack traces or sensitive information.

## 6.2. Operational Origins API

The Registry must expose operational availability at the subcategory-origin level.

Conceptual API:

```python
get_operational_origins(
    category_id: str,
    subcategory_id: str,
) -> tuple[OperationalOrigin, ...]
```

Each `OperationalOrigin` includes:

- Stable origin identifier.
- Display label or localization key.
- `OperationalStatus`.
- Optional origin-specific metadata required by the interface.

The Registry may also expose a query for all declared origins and their unavailable reasons in developer mode. The standard UI must present only operational choices unless the product explicitly enables an explanatory developer view.

## 6.3. Explicit Import Handler Registration

Import Handlers are registered explicitly.

Conceptually:

```python
registry.register_import_handler(
    handler_id="volume.vti",
    handler_factory=lambda: VtiImportHandler(),
)
```

The Registry resolves the identifier declared in the definition. It must not instantiate every registered Import Handler during initialization.

A missing Import Handler prevents the corresponding origin from becoming operational and generates a developer-facing diagnostic.

The Registry does not execute imports or coordinate import operations.

## 6.4. Provider and Generation Workflow Registration

Online providers and Generation Workflows are registered through explicit application capabilities or registries.

The Registry verifies that each provider or workflow referenced by a definition is available. It does not implement provider protocols, network access, image reconstruction, photogrammetry, or other processing algorithms.

A provider or workflow identifier in TOML must resolve through an explicit registration mechanism. Configuration strings must not trigger arbitrary dynamic imports.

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

The ImportRequest captures the target project and Scene identity at submission time. The Application Service must revalidate that the same target remains available and valid immediately before commit. It must never silently redirect an operation to whichever project or Scene becomes active later.

## 8.2. ImportSource

`ImportSource` represents a selected input independently of its physical structure and independently of the origin through which it was obtained.

It must support typed variants appropriate to the selected origin, including:

- File source.
- File collection.
- Directory source.
- Compound source.
- Project resource reference.
- Library resource reference.
- Online provider resource reference.

A project resource reference identifies a resource through application-level project contracts. It must not expose a physical storage path to the interface.

The selected definition and origin determine which variants are valid. A `ProjectResourceReference` is not interchangeable with a file path, even if the project resource is physically stored as a file.

The exact semantics of selecting an existing project object—reuse, linked reference, or duplication—remain a pending architectural decision and must be resolved before implementing `from_project` execution.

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
    request_id: ImportRequestId
    context: ImportContext
    source: ImportSource
    options: ImportOptions
```

The request is immutable and contains sufficient information to execute independently of the window's visual state.

It captures the target project and Scene identity. The application service must not consult the current active project or Scene as a substitute during execution.

## 8.5. PreparedImportObject and ImportedObject

`PreparedImportObject` and `ImportedObject` represent different lifecycle states and must not be conflated.

`PreparedImportObject` is produced during preparation. It contains a validated representation and all information required for integration, but it is not yet a member of the target Scene.

Conceptually:

```python
@dataclass(frozen=True)
class PreparedImportObject:
    representation: GeometryOrImagingData
    geometric_type: GeometricType
    classification: ObjectClassification
    metadata: ImportMetadata
    tags: tuple[ObjectTag, ...]
    staged_resources: tuple[StagedProjectResource, ...]
```

`ImportedObject` represents an object successfully incorporated into the target Scene.

```python
@dataclass(frozen=True)
class ImportedObject:
    object_id: ObjectId
    geometric_type: GeometricType
    classification: ObjectClassification
    metadata: ImportMetadata
    resource_references: tuple[ProjectResourceReference, ...]
```

The concrete representation and resource-reference types must follow the established Domain, Scene, and Infrastructure contracts. These examples define lifecycle semantics, not permission to introduce duplicate domain models.

## 8.6. ImportResult

`ImportResult` represents a successfully completed import operation.

A single request may produce one or multiple Scene objects.

```python
@dataclass(frozen=True)
class ImportResult:
    imported_objects: tuple[ImportedObject, ...]
    warnings: tuple[ImportWarning, ...]
```

For the initial import contract, `imported_objects` contains objects newly incorporated into the target Scene. Reuse or linked-reference operations selected through `from_project` may require a broader result model and must be decided before that origin is implemented.

A successful result must represent objects that have been incorporated into the target Scene and whose required project resources have been finalized.

Failed operations must not return a successful `ImportResult`. Failures are represented through typed application-level errors.

## 8.7. Import Metadata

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

Metadata must distinguish original source properties from resulting object properties. The final provenance schema and persistence requirements may evolve independently.

# 8.8. Generation Contracts

Generation is an application operation distinct from importing an existing source.

A Generation Workflow receives typed inputs and parameters, executes a defined process, and produces an output that must be validated before Scene integration.

## 8.8.1. GenerationInput

Generation inputs must not be restricted to `ImportSource`. Workflows may consume files, project resources, or objects already incorporated into a Scene.

Conceptually:

```python
GenerationInput = (
    FileSource
    | FileCollectionSource
    | ProjectResourceReference
    | SceneObjectReference
)
```

`SceneObjectReference` identifies an existing object through the Scene's application-level read contract. It is not a file path and must not be reconstructed as an artificial `ImportSource`.

The exact set of supported variants is defined by each Generation Workflow.

## 8.8.2. GenerationRequest

```python
@dataclass(frozen=True)
class GenerationRequest:
    request_id: GenerationRequestId
    context: ImportContext
    workflow_id: str
    inputs: tuple[GenerationInput, ...]
    parameters: Mapping[str, object]
```

The request is immutable and captures the target project and Scene context. The application service revalidates referenced project resources and Scene objects before execution and before commit when required.

## 8.8.3. GenerationResult

A Generation Workflow returns a typed result containing prepared output data, provenance, warnings, and any staged resources required for persistence.

Generated output must be validated against the declared `output_geometric_type` and the selected subcategory definition.

Generation does not bypass the established Scene integration and transaction boundaries. Whether the generated result is committed automatically or presented for confirmation is defined by the specific workflow contract.

## 8.8.4. Generation Workflow Responsibility

A Generation Workflow owns workflow orchestration and processing-specific behavior. It does not own the Unified Import Window and must not depend on its widgets.

The Generation Panel collects inputs and parameters. The application layer submits a `GenerationRequest` to the registered workflow capability and coordinates the resulting prepared output.

# 9. Import Application Service

The Import Application Service coordinates the complete import operation.

Responsibilities:

- Receive `ImportRequest` or `GenerationRequest` through their respective application contracts.
- Validate the request and selected definition.
- Resolve the appropriate Import Handler or Generation Workflow.
- Receive runtime capabilities through dependency injection.
- Coordinate source validation, generation inputs, and processing.
- Validate the resulting representation.
- Merge definition-declared and Handler-produced tags.
- Coordinate staged resource persistence and transactional Scene incorporation.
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

Import and generation operations must not leave the Scene or project storage in an inconsistent partially updated state.

The Import Application Service coordinates an application-level transaction spanning prepared data, project-managed resources, and Scene integration. Physical storage and Scene persistence may not share one ACID transaction. The implementation must therefore use staging and compensating rollback to preserve the required consistency guarantees.

## 12.1. Transaction Strategy

The preferred strategy is:

**Prepare → Stage Resources → Validate → Commit Scene → Finalize Resources**

1. **Prepare:** Validate definitions and inputs, read or generate data, process Geometry or Imaging representations, validate prepared objects, and produce metadata.
2. **Stage Resources:** Write required project resources into a temporary staging area managed through infrastructure contracts. Staged resources are not yet treated as finalized project resources.
3. **Validate:** Verify staged resource integrity, expected representations, target project and Scene identity, and all commit preconditions.
4. **Commit Scene:** Incorporate the prepared objects and their resource references into the target Scene through the established Scene application contract. Scene commit must be atomic from the Scene's perspective.
5. **Finalize Resources:** Promote staged resources to their final project-managed locations using the strongest atomic operation supported by the storage backend. Complete the transaction and release temporary resources.

The concrete ordering of Scene commit and resource promotion must be implemented so that no committed Scene object can reference a resource that has not been made available under the transaction's consistency protocol. The transaction coordinator must record sufficient state to compensate if a later step fails.

## 12.2. Staging and Compensating Rollback

Staging is the preferred initial strategy because it separates expensive preparation from final integration and makes cleanup explicit.

If preparation or staging fails:

- No Scene object is committed.
- Staged resources are removed.
- Temporary processing data is released.

If Scene commit fails:

- Scene state is restored to its pre-operation state.
- Staged resources are removed.
- The operation returns a typed failure.

If resource finalization fails after Scene commit:

- The transaction coordinator must execute compensating Scene rollback or another explicitly approved recovery operation.
- The operation must not report success while required resources are unavailable.
- Any recovery failure must be surfaced as a critical application-level integrity failure and recorded through diagnostics without exposing patient-identifying information.

Atomic rename or promotion is preferred when supported by the storage backend, but it does not by itself establish a transaction across Scene persistence and project storage. The application transaction coordinator must explicitly manage the cross-boundary failure cases.

The exact implementation must align with Scene persistence and Project Storage contracts. This section establishes the required strategy and guarantees, not an unapproved low-level storage API.

## 12.3. Atomicity versus Reversibility

Atomicity and reversibility are distinct properties.

- **Atomicity:** The operation either commits fully or has no effect.
- **Reversibility:** A successfully committed operation can subsequently be undone.

This specification establishes transactional atomicity for import and generation. Reversibility is addressed in Section 16.

## 12.4. Failure Handling

The operation must not leave orphaned permanent resources, partially incorporated Scene state, or objects referencing missing resources.

Temporary resources must be cleaned up or handled through an explicit recovery mechanism. Silent partial success is not permitted unless a future batch-import contract explicitly defines partial success semantics.

## 12.5. Error Taxonomy

Import and generation failures must be represented through typed application-level errors.

| Error | Meaning |
|---|---|
| `ImportDefinitionError` | Invalid or incomplete definition |
| `ImportHandlerUnavailable` | Referenced Import Handler is not operational |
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
| `GenerationWorkflowUnavailable` | Referenced Generation Workflow is not operational |
| `GenerationInputError` | Workflow input is missing or invalid |
| `GenerationExecutionError` | Generation processing failed |
| `ImportTargetUnavailable` | Captured target project or Scene is no longer valid |
| `ImportTransactionRecoveryError` | Transaction compensation or recovery failed |

Infrastructure-specific exceptions must be translated at the appropriate application boundary.

The Unified Import Window presents understandable feedback without interpreting low-level infrastructure exceptions. Detailed diagnostics remain available through the application's diagnostic infrastructure.

# 13. Asynchronous Execution, Progress, Cancellation, and Concurrency

Import and generation operations may involve large volumes, extensive file collections, online retrieval, or expensive processing. They must not block the user interface.

The Import Application Service and Generation Workflow execution must integrate with the existing TaskManager. The import system must not introduce independent task-management infrastructure.

## 13.1. Task Lifecycle

The operation should expose:

- Execution state.
- Progress information when available.
- Explicit user cancellation.
- Completion result.
- Typed failure information.

Cancellation is permitted during preparation and processing. Once commit begins, cancellation must not leave partially modified Scene state. The commit must complete or roll back according to its transactional contract.

Expensive operations should occur during preparation, keeping commit operations short whenever practical. If a commit is unavoidably long, cancellation must be deferred until it completes, with appropriate interface feedback.

## 13.2. Window Lifetime

The submitted request is independent of the Unified Import Window.

- Closing the window does not automatically cancel an already submitted task.
- A task continues under TaskManager ownership unless explicitly cancelled or invalidated by a defined application policy.
- Task progress and completion remain accessible through TaskManager/application notifications.
- Reopening the window does not recreate or duplicate the submitted operation.

The window may protect selection controls while execution is active. Regardless of UI behavior, the immutable request is the authoritative operation input.

## 13.3. Project and Scene Changes

The request captures its target `project_id` and `scene_id` at submission time.

Changing the active project or Scene does not change the request target. Before commit, the application service verifies that the captured target still exists, remains open or writable as required, and is otherwise valid.

If the target has been closed, deleted, replaced, or made unavailable, the operation must fail safely. It must never commit into the newly active project or Scene.

The exact lifecycle policy for a project closing while tasks are active must be coordinated with Workspace and Project Management. The minimum requirement is that no task may commit to an unintended target.

## 13.4. Commit Concurrency

The initial concurrency policy is:

- Preparation and processing may execute concurrently when their inputs and resources are independent.
- Scene commits targeting the same Scene are serialized.
- Commits targeting different Scenes may proceed independently.
- Concurrent operations that modify or finalize the same project resource must be coordinated by the relevant persistence contract.
- The transaction coordinator must revalidate commit preconditions after waiting for the Scene commit queue.

A per-Scene commit queue is the preferred initial implementation. This policy avoids serializing all processing while preventing concurrent mutation of the same Scene.

The implementation must reuse TaskManager and established application synchronization mechanisms.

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

Clinical imports may contain sensitive patient information. The import architecture must preserve relevant provenance and respect CranioZ data-protection boundaries.

The system should distinguish:

- Original source identification.
- Imported object metadata.
- Processing metadata.
- Project storage references.
- Generation input and output provenance.

DICOM and other patient-related formats require particular attention to identifying information. Patient-identifying information must not be unnecessarily exposed through diagnostic logs, progress messages, filenames in telemetry, or exception details.

## 15.1. Source Persistence

The storage policy must explicitly define whether source data is:

- Copied into project storage.
- Referenced from an external location.
- Transformed into a project-managed representation.
- Retained according to another defined policy.

Physical storage operations must use appropriate infrastructure contracts, including `ProjectPathResolver` when applicable. The import system must not construct physical project paths manually.

## 15.2. DICOM Privacy Gate

A documented DICOM privacy and data-governance policy is a prerequisite for accepting the DICOM Import Handler as implementation-complete or enabling it for clinical use.

The policy must address, at minimum:

- Patient Name, Patient ID, and other identifying DICOM attributes.
- Which workflows preserve identifiable clinical data and which require anonymization or de-identification.
- The relationship between original source data and anonymized derivatives.
- Access control and project storage protection.
- Diagnostic logging, exception reporting, and progress messages.
- Retention and deletion requirements.
- Provenance needed to document transformations without unnecessarily exposing identity.
- Applicable LGPD requirements and institutional governance.

Anonymization must not be assumed to be universally mandatory for every clinical workflow. The policy must define when identifiable data is retained for legitimate clinical use and when de-identification is required.

No DICOM implementation stage may be considered complete until the policy and its acceptance tests are approved.

## 15.3. Privacy-Safe Diagnostics

Logs and diagnostic records must avoid unnecessary patient-identifying information. Prefer stable internal identifiers, operation IDs, error codes, and sanitized source descriptors.

The final source-copying, anonymization, retention, access-control, and privacy policies must be coordinated with Project Management, persistence, security, and LGPD architecture.

# 16. Undo and Redo

Import operations must remain compatible with the CranioZ command architecture.

The import operation may be represented by an application command, allowing future integration with undo and redo.

Reversibility must not be assumed automatically.

A dedicated decision must establish:

- Whether imported objects can be removed through undo.
- How undo interacts with staged and finalized project resources.
- Whether `from_project` reuse, linked-reference, or duplication operations are reversible.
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

The architecture must support progressive implementation. The main window and shared components must be implemented independently of the complete import catalog.

The first functional import should validate the complete architecture through an initial Mesh import from `from_file`. Before that stage, the application contracts for transaction coordination, Scene commit serialization, and object lifecycle must be sufficiently defined to prevent prototype behavior from becoming an accidental architectural contract.

| Stage | Scope and acceptance focus |
|---|---|
| 1 | Unified Import Window shell and progressive selection state model |
| 2 | Reusable interface components and origin-specific Selection Area host |
| 3 | Core contracts: ImportContext, typed ImportSource variants, ImportOptions, ImportRequest, PreparedImportObject, ImportedObject, ImportResult |
| 4 | Definition schema, conditional validation, origin-dependent properties, feature flags, `requires`, implementation status, and Registry operational status API |
| 5 | Explicit Import Handler, provider, and Generation Workflow registration |
| 6 | Transaction coordinator design, staging/rollback contracts, per-Scene commit serialization, and `from_project` semantics decision before implementing that origin |
| 7 | Initial Scans category: Arches, shared Mesh Import Handler, Geometry and Scene integration using `from_file` |
| 8 | TaskManager integration, asynchronous execution, progress, window-lifetime behavior, and cancellation |
| 9 | DICOM privacy policy approval and acceptance tests; only then implement and enable the DICOM Handler |
| 10 | Remaining Volume category formats and VTI/VTK/NRRD/NIfTI handlers |
| 11 | Radiographs category, including reconstructed-image Generation Workflows |
| 12 | Photographs category |
| 13 | Graphics and Meshes categories, including Library and Online capabilities |
| 14 | Scans: Face and Face Photogrammetry Generation Workflow |
| 15 | Module-dependent categories: Teeth, Dental Implants, and Facial Implants |
| 16 | Additional providers, formats, origins, and workflow-specific capabilities |

The first functional Mesh import must validate:

- Definition discovery and schema validation.
- Registry operational-origin evaluation.
- Import Handler resolution and on-demand instantiation.
- Progressive UI selection and origin-specific source selection.
- ImportRequest construction independent of the window.
- Source validation and Geometry processing.
- PreparedImportObject creation.
- Transactional resource staging and Scene integration.
- Classification and provenance preservation.
- Object Manager presentation.
- TaskManager execution.
- Per-Scene commit serialization.
- Failure, rollback, and cancellation behavior.

New categories should normally require new definitions and corresponding Import Handlers or Generation Workflows, not modifications to the main window.

A new Import Handler is required only when import processing behavior is genuinely distinct. Subcategories with equivalent processing behavior should reuse existing Import Handlers.

The architecture must avoid creating a separate class or window for every subcategory by default.

## 18.1. Architecture Tests

Automated architecture tests must enforce dependency direction and UI/application boundaries.

At minimum, tests must verify that:

- The Unified Import Window does not import or depend directly on Geometry or Imaging.
- The Unified Import Window does not access Project Storage, Project Repository, or physical project paths.
- The Unified Import Window does not instantiate Import Handlers or Generation Workflows.
- The Unified Import Window does not interpret `enabled` or `requires`.
- Operational origins are obtained exclusively through the Import Registry API.
- Generation Workflows do not depend on UI widgets.
- Scene integration occurs through the established application contract.
- Project resource operations use approved infrastructure ports.
- No import task can silently switch its captured project or Scene target.

These tests are part of the architecture acceptance criteria, not optional style checks.

# 19. Architectural Invariants

This section is the canonical source of mandatory architectural rules. Other sections explain behavior and rationale but must not restate or redefine these invariants.

## 19.1. Interface and Selection

- CranioZ uses one shared Unified Import Window.
- Category, subcategory, origin, and source selection follow the progressive state model defined in Section 4.
- The Selection Area remains empty until a valid origin is selected.
- The system File Browser is never displayed before `from_file` is selected.
- The Selection Area presents only the component associated with the selected operational origin.
- Interface components are reusable and independent of clinical processing.
- The interface consumes operational options returned by the Registry and does not interpret definitions or dependencies.
- Changes to category, subcategory, or origin invalidate dependent selections.
- Submitted requests are immutable and independent of window lifetime.

## 19.2. Definitions and Registry

- Categories and subcategories are declarative and independent of the main interface.
- Identifiers are stable and independent of displayed labels.
- Definitions conform to a supported schema version.
- Origin-dependent properties are validated conditionally.
- `accepted_formats` describes import content formats, not directory names or generation inputs.
- Generation input contracts are separate from import source-format contracts.
- `enabled` is a product feature flag only.
- `requires` is the single declarative source of module and capability dependencies.
- `implementation_status` does not establish runtime availability.
- The Registry computes operational availability per subcategory and origin.
- The Registry exposes structured operational status and reasons.
- The interface must not independently evaluate feature flags, dependencies, providers, or Handler registration.
- Missing Import Handlers, providers, workflows, invalid definitions, and unmet dependencies prevent the corresponding origin from becoming operational.
- Registration is explicit; configuration strings must not trigger arbitrary dynamic imports.

## 19.3. Contracts and Application Coordination

- Every import operation is represented by an immutable `ImportRequest`.
- Every generation operation is represented by an immutable `GenerationRequest`.
- `ImportContext` captures the target project, target Scene when applicable, and intended classification.
- A request never changes target because the active project or Scene changes.
- `ProjectContext` is not a service locator.
- The Import Application Service receives runtime capabilities through dependency injection.
- The Unified Import Window depends on an application-level contract.
- The Import Application Service does not own or construct the window.
- `PreparedImportObject` is not a Scene member.
- `ImportedObject` represents an object successfully incorporated into the target Scene.
- Failed operations must not return a successful `ImportResult`.

## 19.4. Processing and Classification

- Import Handlers interpret and process their respective import sources.
- Generation Workflows execute generation operations from typed inputs.
- Import Handlers and Generation Workflows are distinct responsibilities.
- Format reading and geometric or imaging processing remain distinct responsibilities.
- Geometry and Imaging remain independent of clinical classification.
- The resulting representation must be compatible with the selected definition.
- File extensions and online providers must not determine clinical classification.
- Classification and provenance remain associated with resulting objects.
- Definition-declared and Handler-produced tags are merged consistently.
- Tags never replace clinical classification.
- Generation inputs may reference files, project resources, or existing Scene objects through typed contracts.

## 19.5. Scene and Object Manager

- Scene is authoritative for object membership and associated domain metadata.
- Scene integration incorporates representation, classification, metadata, tags, and resource references consistently.
- Object Manager obtains object information through established Scene read contracts.
- Object Manager does not parse original import files or independently reconstruct classification.
- Object Manager must not maintain a conflicting record of Scene objects.

## 19.6. Integrity, Transactions, and Concurrency

- Import and generation operations must not leave partially incorporated Scene state.
- Required project resources must not be left inconsistent or orphaned.
- Resource staging and compensating rollback are the preferred initial cross-boundary transaction strategy.
- Scene commit is atomic from the Scene's perspective.
- Commits targeting the same Scene are serialized.
- Preparation may run concurrently when inputs and resources are independent.
- Cancellation must not leave partially committed Scene state.
- Closing the window does not automatically cancel a submitted task.
- A task must never commit to a different project or Scene than the one captured in its request.
- Import and generation execution must not block the user interface.
- Long-running operations integrate with the existing TaskManager.
- Import operations remain compatible with the command architecture.

## 19.7. Project, Privacy, and Storage

- Project identity is captured through the application context and request contracts.
- The import system must not access Project Manager, Project Repository, or Project Storage directly.
- Physical project resources are resolved through appropriate infrastructure contracts.
- Diagnostics and logs must not unnecessarily expose patient-identifying information.
- The DICOM privacy and data-governance policy is a prerequisite for DICOM Handler acceptance and clinical enablement.

# 20. Pending Architectural Decisions

The following topics remain unresolved and must be decided before the implementation stages identified below.

| Topic | Required decision | Required before |
|---|---|---|
| Scene identity | Whether `ImportContext` always requires `scene_id` when projects may contain multiple Scenes | Finalization of core contracts |
| Cross-boundary transaction details | Concrete transaction coordinator, storage promotion semantics, recovery journal, and compensation behavior | First functional Scene import (Stage 7) |
| Project resource staging | Exact staging location, atomic promotion guarantees, and cleanup/recovery contracts | First functional Scene import (Stage 7) |
| `from_project` semantics | Whether selecting a project object means reuse, linked reference, or duplication; corresponding `ImportResult` semantics | Implementing `from_project` |
| Concurrency | Per-Scene commit queue implementation and resource-level conflict policy | First functional Scene import (Stage 7) |
| Project close lifecycle | Whether active tasks delay project close, are cancelled, or fail at target revalidation | Asynchronous integration |
| Source persistence | Copying, referencing, and lifecycle of original source data | Before persistence-dependent handlers |
| DICOM privacy | Identification, de-identification, logs, access, retention, provenance, and LGPD policy | Before DICOM Handler acceptance or clinical enablement |
| Provenance | Final metadata model and persistence requirements | Before production import workflows |
| Undo/redo | Reversibility and command semantics, including resource cleanup | Before undoable import operations |
| Cancellation | Detailed behavior during processing and commit | Before asynchronous production use |
| Multiple imports | Batch behavior and partial failure policy | Before batch import |
| Handler distribution | Future extension and plugin registration mechanism | Before external Handler extensions |
| Provider contracts | Authentication, licensing, attribution, download, and cache policies for each online provider | Before each provider integration |
| Generation commit policy | Whether generated output is committed automatically or presented for confirmation | Per Generation Workflow |
| Smile Template | Whether the representation is raster (`scalar_image_2d`) or vector (`vector_graphic`) | Before enabling the subcategory |
| Dental implant Resources | Whether Resources is user-importable or an internal module asset | Before enabling the subcategory |
| VTK datasets | Which VTK dataset types are accepted by each relevant Import Handler | Before enabling corresponding formats |
| `from_project` result model | Whether reuse/link operations return existing references or new Scene objects | Before implementing `from_project` |

Pending decisions must not be silently converted into implementation assumptions. Their resolution must be recorded in the relevant architecture document or ADR.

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

The Unified Import Window provides one centralized, progressive interface for obtaining existing data and initiating supported generation workflows within the active CranioZ project.

The user selects a category and subcategory, then selects an operational origin. Only after an origin is selected does the Selection Area display the corresponding Project Browser, File Browser, Library Browser, Online Browser, or Generation Panel.

Import Definitions declaratively describe categories, subcategories, formats, source structures, origins, providers, Generation Workflows, requirements, expected representations, and metadata.

The Import Registry validates definitions, evaluates product feature flags and declared requirements, verifies registered capabilities, and exposes structured operational availability per subcategory and origin.

The Unified Import Window collects user intent and submits immutable application requests. Import Handlers interpret existing sources. Generation Workflows produce new data from typed inputs. The Import Application Service coordinates validation, processing, staging, transactional Scene integration, TaskManager execution, and typed results.

Prepared data is distinct from data incorporated into the Scene. Project resources are staged and finalized through an application-level transaction strategy with compensating rollback. Commits targeting the same Scene are serialized.

The Scene retains resulting objects, classification, metadata, and resource references. The Object Manager organizes and presents the resulting Scene state.

The architectural principle is:

**One progressive interface, declarative definitions, Registry-owned availability, explicit Import Handlers, independent Generation Workflows, typed application contracts, and consistent transactional Scene integration.**

This structure allows CranioZ to expand formats, libraries, online providers, and generation capabilities without fragmenting the application into independent windows or coupling clinical classification to data processing.

# Appendix A — Canonical Import Taxonomy

The following taxonomy establishes the import catalog and the origins declared for each subcategory.

Origins listed in this appendix are catalog declarations. They do not imply that the corresponding feature, provider, Import Handler, or Generation Workflow is already operational. Runtime availability is computed by the Registry.

Origin identifiers:

| Identifier | User-facing label |
|---|---|
| `from_project` | Project |
| `from_file` | File |
| `from_library` | Library |
| `online` | Online |
| `generated` | Generate |

## A.1. Categories, Subcategories, and Origins

| Category ID | Category | Subcategory ID | Subcategory | Origins | Expected representation / status | Import Handler or Workflow |
|---|---|---|---|---|---|---|
| `volume` | Volume | `dicom` | DICOM | Project, File | `scalar_volume` | `volume.dicom` |
| `volume` | Volume | `vti` | VTI | Project, File | `scalar_volume` | `volume.vti` |
| `volume` | Volume | `volume_other` | VTK, NRRD, NIfTI | Project, File | `scalar_volume` | `volume.other` |
| `radiographs` | Radiographs | `panoramic` | Panoramic | Project, File | `scalar_image_2d` | `radiographs.raster_image` |
| `radiographs` | Radiographs | `cephalometric` | Cephalometric | Project, File | `scalar_image_2d` | `radiographs.raster_image` |
| `radiographs` | Radiographs | `intraoral` | Intraoral | Project, File | `scalar_image_2d` | `radiographs.raster_image` |
| `radiographs` | Radiographs | `reconstructed_panoramic` | Reconstructed Panoramic | Project, File, Generate | `scalar_image_2d` | `radiographs.reconstructed_image` / workflow pending |
| `radiographs` | Radiographs | `reconstructed_cephalometric` | Reconstructed Cephalometric | Project, File, Generate | `scalar_image_2d` | `radiographs.reconstructed_image` / workflow pending |
| `scans` | Scans | `face_scan` | Face | Project, File | `mesh` | `scans.mesh` |
| `scans` | Scans | `arches` | Arches | Project, File | `mesh` | `scans.mesh` |
| `scans` | Scans | `face_photogrammetry` | Face Photogrammetry | Generate, Project, File | `mesh` | `scans.photogrammetry` / workflow |
| `photographs` | Photographs | `face_photographs` | Face Photographs | Project, File | `scalar_image_2d` | `photographs.raster_image` |
| `photographs` | Photographs | `intraoral_photographs` | Intraoral Photographs | Project, File | `scalar_image_2d` | `photographs.raster_image` |
| `graphics` | Graphics | `smile_template` | Smile Template | Library, Project, File | Pending; disabled until resolved | Pending |
| `meshes` | Meshes | `objects_3d` | 3D Objects | Library, Project, File | `mesh` | `meshes.mesh` |
| `meshes` | Meshes | `objects_3d_online` | 3D Objects (Online) | Online | `mesh` | `meshes.mesh` / provider retrieval |
| `teeth` | Teeth | `individual` | Teeth | Library, Project, File | `mesh` | `teeth.individual` |
| `dental_implants` | Dental Implants | `implants` | Dental Implants | Library, Project, File | `mesh` | `dental_implants.implants` |
| `dental_implants` | Dental Implants | `resources` | Resources | Library, Project, File | Pending; disabled until resolved | Pending |
| `facial_implants` | Facial Implants | `mandibular_angle` | Mandibular Angle | Library, Project, File | `mesh` | `facial_implants.mesh` |
| `facial_implants` | Facial Implants | `zygomatic` | Zygomatic | Library, Project, File | `mesh` | `facial_implants.mesh` |
| `facial_implants` | Facial Implants | `paranasal` | Paranasal | Library, Project, File | `mesh` | `facial_implants.mesh` |
| `facial_implants` | Facial Implants | `mento` | Mento | Library, Project, File | `mesh` | `facial_implants.mesh` |

### A.1.1. Online Providers

The `objects_3d_online` subcategory declares the following providers:

- NIH 3D Print Exchange
- BodyParts3D
- Primitives
- Embodi3D
- Sketchfab
- MorphoSource

Each provider requires an explicit provider registration and a valid provider capability. Authentication, licensing, attribution, retrieval, and caching policies must be resolved for each provider before operational enablement.

### A.1.2. Origin-Specific Semantics

- **Project:** Browse eligible project-managed resources and objects through application contracts. The reuse, linked-reference, or duplication behavior remains pending.
- **File:** Browse the operating system file system and select only the source structures declared by the selected definition.
- **Library:** Browse CranioZ-managed libraries independently of the active project's own resources.
- **Online:** Select a declared provider and retrieve a supported resource through its provider capability.
- **Generate:** Open the Generation Panel and execute the declared Generation Workflow using its typed inputs.

The distinction between Project and Library is mandatory: Project refers to resources belonging to the active project; Library refers to resources made available independently of that project.

## A.2. Shared Import Handlers

The following Import Handlers are intentionally shared across subcategories with equivalent import processing behavior.

| Import Handler | Subcategories |
|---|---|
| `radiographs.raster_image` | panoramic, cephalometric, intraoral |
| `radiographs.reconstructed_image` | reconstructed_panoramic, reconstructed_cephalometric, when importing an existing reconstructed image |
| `scans.mesh` | arches, face_scan |
| `photographs.raster_image` | face_photographs, intraoral_photographs |
| `meshes.mesh` | objects_3d, objects_3d_online after provider retrieval |
| `facial_implants.mesh` | mandibular_angle, zygomatic, paranasal, mento |

Shared Import Handlers process source data independently of clinical classification. The selected ImportContext and definition provide the appropriate classification and declarative metadata.

Generation Workflows are not listed as Import Handlers. Each workflow has its own registration and typed input/output contract.

## A.3. Implementation Order

| Order | Category | Subcategory / capability | Dependency or gate |
|---|---|---|---|
| 1 | Foundation | Progressive window state model and reusable components | — |
| 2 | Foundation | Core contracts and typed source variants | Scene and Project contracts |
| 3 | Foundation | Conditional schema and Registry operational status | JSON Schema acceptance tests |
| 4 | Foundation | Import Handler/provider/workflow registration | — |
| 5 | Foundation | Transaction staging, rollback, and per-Scene commit serialization | Scene and Storage architecture |
| 6 | Scans | Arches via `from_file` | First end-to-end functional import |
| 7 | Foundation | TaskManager, async lifecycle, close behavior, cancellation | First functional import |
| 8 | Volume | DICOM | Approved DICOM privacy policy and tests |
| 9 | Volume | VTI and other volume formats | Relevant readers |
| 10 | Radiographs | Panoramic, cephalometric, intraoral | Raster image foundation |
| 11 | Photographs | Face and intraoral photographs | Raster image foundation |
| 12 | Scans | Face | Shared Mesh Import Handler |
| 13 | Graphics | Smile Template | Representation decision |
| 14 | Meshes | 3D Objects | Library and File origins |
| 15 | Meshes | 3D Objects (Online) | Provider contracts and registrations |
| 16 | Scans | Face Photogrammetry | Generation Workflow and module capability |
| 17 | Radiographs | Reconstructed Panoramic and Cephalometric | Generation Workflow contracts |
| 18 | Teeth | Teeth | Module and classification requirements |
| 19 | Dental Implants | Dental Implants and Resources | Resource semantics and module requirements |
| 20 | Facial Implants | All subcategories | Module requirements |

The implementation order is a planning baseline. It must not override the prerequisite gates established in Sections 18–20.
