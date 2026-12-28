# Library — Architectural Specification

**Project:** CranioZ  
**Status:** Proposed architectural specification  
**Scope:** Asset discovery, acquisition, cataloging, organization, community resources, and access to reusable assets.

---

## 1. Purpose and Scope

The Library provides a centralized environment for discovering, acquiring, browsing, organizing, and managing reusable assets within CranioZ.

It supports locally available resources, assets derived from project data, and resources distributed through community collections and external providers.

The Library separates four distinct operations:

1. **Discovery:** finding and inspecting available assets.
2. **Acquisition:** obtaining and verifying an asset's underlying resources.
3. **Cataloging:** registering an asset in the user's local Library.
4. **Import:** incorporating an asset into a project Scene through the Unified Import architecture.

These operations have different responsibilities and lifecycles. They must not be treated as a single operation.

### 1.1. Primary objectives

- Discover reusable assets through categories, search, and filters.
- Browse and manage locally available assets.
- Acquire assets from external providers.
- Register local files and eligible Scene Objects as reusable assets.
- Preview assets before acquisition or import.
- Preserve asset identity, version, integrity, and provenance.
- Manage favorites and asset metadata.
- Provide consistent access to asset import and export operations.

### 1.2. Scope boundaries

The Library is responsible for asset discovery, acquisition coordination, catalog organization, metadata presentation, and library-level management.

It is not responsible for:

- Implementing format-specific readers or geometric processing.
- Directly modifying Scene membership.
- Managing project lifecycle.
- Replacing filesystem navigation.
- Duplicating the Unified Import Application Service.
- Managing clinical object membership.
- Automatically publishing patient-derived data.

---

## 2. Architectural Model

The Library follows a separation between presentation, application services, catalog definitions, provider integrations, and infrastructure.

Its architecture consists of:

1. **Library UI:** user-facing navigation and asset presentation.
2. **Library Application Services:** catalog queries, asset registration, favorites, acquisition orchestration, and provider coordination.
3. **Asset Catalog:** structured metadata describing available assets.
4. **Provider Integrations:** access to community and external asset collections.
5. **Acquisition Infrastructure:** downloading, verification, staging, and local resource registration.
6. **Storage Infrastructure:** persistence of catalog metadata and associated resources.
7. **Import Integration:** delegation of asset import operations to the Unified Import architecture.

### 2.1. Conceptual architecture

```text
Library UI
│
├── Library Workspace
│   ├── Discover
│   ├── My Assets
│   └── Online
│
└── Reusable UI Components
    ├── Asset Browser
    ├── Asset Card
    ├── Asset Grid
    └── Asset Preview
        │
        ▼
Library Application Services
│
├── Catalog Query
├── Asset Registration
├── Asset Management
├── Favorites
├── Acquisition Orchestration
└── Provider Coordination
    │
    ├── Asset Catalog
    ├── Provider Adapters
    ├── Acquisition Service
    └── Storage Contracts
        │
        ▼
Unified Import Application Service
│
└── Processing and Scene Integration
```

This diagram represents logical responsibilities, not a mandatory class hierarchy.

---

## 3. Library Navigation Model

The Library has three primary navigation destinations.

### 3.1. Discover

Discover is the main entry point for exploring available assets.

It provides a curated view of assets accessible through CranioZ, including local and community resources when appropriate.

Responsibilities:

- Display featured and recently added assets.
- Present asset categories.
- Provide search and filtering.
- Highlight relevant collections.
- Allow users to inspect asset details.
- Provide access to acquisition or import actions.

Discover supports exploration rather than filesystem navigation.

### 3.2. My Assets

My Assets provides access to assets registered in the user's local Library catalog.

An asset can enter My Assets through three supported acquisition paths:

1. Registration from a local file or resource.
2. Registration from an eligible Scene Object.
3. Acquisition from a remote provider or community collection.

These paths must preserve the asset's origin and provenance.

Responsibilities:

- Browse locally registered assets.
- Organize assets by category and metadata.
- Display favorites and user-managed collections when supported.
- Inspect asset details and previews.
- Manage supported asset operations.
- Initiate import or export through the appropriate application contracts.

The presence of an asset in My Assets does not imply that it belongs to the active project Scene.

### 3.3. Online

Online provides access to assets available through community collections and external providers.

Responsibilities:

- Display available sources.
- Browse provider catalogs.
- Search remote collections.
- Display asset metadata, licensing, and attribution.
- Support authentication when required.
- Initiate asset acquisition.
- Display remote availability and acquisition progress.
- Provide access to supported import operations after acquisition.

Online discovery does not imply local availability.

### 3.4. Navigation invariants

- Discover, My Assets, and Online are distinct destinations.
- Navigation must not change the active project or Scene.
- Asset browsing must not implicitly import assets.
- Remote discovery must not be confused with local registration.
- Provider-specific behavior must not leak into reusable presentation widgets.

---

## 4. Terminology and UI Responsibilities

### 4.1. Library Workspace

`LibraryWorkspace` is the primary Library interface.

It provides the complete experience, including:

- Discover.
- My Assets.
- Online.
- Provider navigation.
- Favorites.
- Asset management.
- Acquisition and import entry points.

It is intended for the full Library experience available through the CranioZ Home Page or another dedicated Library entry point.

### 4.2. Asset Browser

`AssetBrowser` is a reusable asset browsing component.

It provides:

- Asset categories.
- Search and filtering.
- Tag-based navigation.
- Asset cards or list presentation.
- Preview.
- Asset selection.

It does not own provider management, external repository discovery, or the complete Library navigation structure.

It can be embedded in other interfaces that require asset browsing.

### 4.3. File Navigator

`FileNavigator` provides filesystem navigation.

Responsibilities:

- Browse directories.
- Navigate filesystem locations.
- Select files and directories.
- Display filesystem entries.
- Support file-oriented operations.

It does not implement asset catalog semantics.

A filesystem file is not automatically a cataloged Library asset.

### 4.4. Responsibility comparison

| Capability | File Navigator | Asset Browser | Library Workspace |
|---|---|---|---|
| Filesystem browsing | Yes | No | No |
| Asset categories | No | Yes | Yes |
| Asset tags and filters | No | Yes | Yes |
| Asset preview | File-dependent | Yes | Yes |
| Asset selection | File selection | Asset selection | Yes |
| Discover | No | No | Yes |
| My Assets | No | Browse content | Yes |
| Online | No | No | Yes |
| Provider management | No | No | Yes |
| Acquisition management | No | No | Yes |
| Import integration | Delegated | Delegated | Delegated |

These components must not become interchangeable abstractions merely because they display collections of items.

---

## 5. Integration with CranioZ Interfaces

### 5.1. Home Page — Full Library Experience

The Home Page provides access to the complete Library Workspace.

Users can navigate between Discover, My Assets, and Online without entering a clinical project workflow.

This experience supports exploration, organization, acquisition, and management of reusable assets.

### 5.2. Unified Import Window — Compact Asset Browsing

The Unified Import Window provides a compact Asset Browser when the user selects the Library origin.

It should reuse the same catalog query and presentation contracts rather than embedding the complete Library Workspace.

The compact experience should provide:

- Browse available assets.
- Search and filter.
- Inspect previews and metadata.
- Select one or more assets.
- Identify whether acquisition is required.
- Submit locally available resources to the import workflow.

The compact browser may display remote assets, provided their remote status is explicit.

Selecting a remote asset must initiate or request acquisition before the asset is submitted for import.

The Import Window must not implement its own download mechanism.

Provider discovery and account management remain responsibilities of the full Library experience.

---

## 6. Asset Entry and Registration

My Assets is a catalog of locally registered reusable assets. It is not simply a list of files or Scene Objects.

An asset can enter the catalog through three distinct paths.

### 6.1. Registration from a local file

The user selects a local file or resource and requests its registration in My Assets.

The registration workflow must:

1. Resolve the selected resource.
2. Inspect its structure and supported format.
3. Validate its content against the intended asset category.
4. Collect or derive required metadata.
5. Determine whether the resource will be referenced externally or managed locally.
6. Generate or retrieve a thumbnail when supported.
7. Calculate a content hash.
8. Create the catalog entry.
9. Report registration success or failure.

The registration process must not assume that file extension alone establishes format or validity.

Registration does not automatically incorporate the resource into a Scene.

### 6.2. Registration from a Scene Object

An eligible Scene Object may be registered as a reusable Library asset.

This workflow must:

1. Retrieve the object through established Scene read contracts.
2. Verify that the object is eligible for Library registration.
3. Identify its underlying data and dependencies.
4. Determine whether the resource can be copied or referenced.
5. Capture relevant domain metadata and provenance.
6. Generate a preview when supported.
7. Calculate a content hash for the registered resource.
8. Create the Library catalog entry.

The Scene Object remains owned by its project Scene.

Registering an asset must not transfer ownership of the original Scene Object or modify its clinical identity.

If the resource is copied into the Library, the new Library resource has its own lifecycle and identity.

If the Library references the original project resource, that reference must remain valid and must not imply that the Library owns the underlying data.

### 6.3. Registration after remote acquisition

A remote asset becomes eligible for My Assets only after successful acquisition and verification.

The acquisition workflow is described in Section 7.

An incomplete or failed acquisition must not produce a catalog entry that claims local availability.

### 6.4. Registration invariants

- Every catalog entry must have a stable `asset_id`.
- Catalog metadata and resource ownership must be represented separately.
- Registration must not implicitly modify a Scene.
- Thumbnail generation must not replace resource validation.
- Failed registration must not leave incomplete catalog entries.
- The original resource must not be deleted as a side effect of catalog registration.

---

## 7. Remote Asset Acquisition

Remote acquisition is a distinct application workflow.

It must be completed before a remote asset is treated as a locally available resource for import.

### 7.1. Acquisition responsibilities

The Library Application layer coordinates acquisition through an acquisition service and provider adapters.

The acquisition service is responsible for:

- Resolving the remote asset reference.
- Initiating download or retrieval.
- Coordinating progress and cancellation.
- Staging downloaded resources.
- Verifying integrity.
- Validating resource structure.
- Registering the acquired asset locally.
- Reporting the acquisition result.

Provider adapters handle provider-specific protocols, authentication, and resource retrieval.

The UI must not perform downloads directly.

### 7.2. Acquisition workflow

```text
Remote Asset Discovery
        │
        ▼
Asset Selection
        │
        ▼
Resolve Provider Reference
        │
        ▼
Check License and Access
        │
        ▼
Download to Staging
        │
        ▼
Verify Integrity
        │
        ▼
Validate Resource Structure
        │
        ▼
Register Local Resource
        │
        ▼
Create / Update Catalog Entry
        │
        ▼
Asset Available in My Assets
        │
        ▼
Optional Import Request
```

### 7.3. Integrity verification

The acquisition workflow must verify resource integrity before local registration.

When the provider supplies a trusted checksum, the downloaded resource must be checked against it.

When no provider checksum is available, the Library must calculate a local content hash after download.

A mismatch against an authoritative provider checksum must fail acquisition.

The initial implementation should use SHA-256 for local content hashing unless a documented infrastructure requirement justifies another algorithm.

A calculated hash establishes content identity and supports integrity checks; it does not establish that the asset is clinically valid.

### 7.4. Staging and registration

Downloaded resources must first be written to a staging location.

Only after successful verification and validation may the resource be promoted to its managed local location and registered in the catalog.

If acquisition fails:

- The catalog must not report the asset as locally available.
- Incomplete staged resources must be cleaned up or retained under an explicit recovery policy.
- The acquisition task must report its failure independently of the asset's remote availability.

### 7.5. Import Window behavior

The Import Window may display remote assets when the selected Library origin supports remote discovery.

However:

- Locally available assets may be submitted directly to the import workflow.
- Remote-only assets must first undergo acquisition.
- Acquisition must be coordinated by the Library acquisition service.
- The Import Application Service receives the resulting local resource reference only after acquisition succeeds.
- Import validation and Scene integration remain responsibilities of the Unified Import architecture.

The Import Window must not create a second acquisition implementation.

### 7.6. Task management

Acquisition is an asynchronous operation and must use the existing CranioZ TaskManager.

The acquisition task must expose:

- Progress.
- Cancellation.
- Success or failure.
- Relevant diagnostics.
- Resulting local asset reference when successful.

The task lifecycle is independent of the Library window lifecycle.

Closing the window must not implicitly cancel an acquisition already submitted to the TaskManager.

---

## 8. Asset Data Model

The Library requires a consistent metadata representation for cataloged assets.

A catalog entry is a reusable resource description with a reference to its underlying content.

The catalog representation must remain independent of the asset's concrete file format or rendering technology.

### 8.1. Core asset information

| Property | Responsibility |
|---|---|
| `asset_id` | Stable asset identifier |
| `name` | Display name |
| `description` | Asset description |
| `category` | Primary asset classification |
| `subcategory` | More specific classification |
| `tags` | Search and filtering metadata |
| `thumbnail` | Preview representation |
| `preview` | Optional richer preview information |
| `origin_type` | Local, community, or external provider origin |
| `provider_id` | External provider identifier, when applicable |
| `license` | Usage and redistribution terms |
| `version` | Asset version, when available |
| `created_at` | Creation or publication date |
| `updated_at` | Last metadata update |
| `resource_reference` | Reference to the underlying resource |
| `content_hash` | Content integrity and identity reference |
| `availability` | Local and remote availability information |
| `provenance` | Origin and derivation information |

### 8.2. Clinical 3D metadata

Assets representing clinical 3D geometry require additional metadata.

These fields are essential for interpreting geometric data safely and consistently.

| Property | Responsibility |
|---|---|
| `geometric_type` | Expected geometric representation |
| `units` | Physical measurement unit |
| `coordinate_system` | Coordinate convention or reference frame |
| `coordinate_frame` | Spatial reference information |
| `laterality` | Left, right, bilateral, midline, or not applicable |
| `anatomical_region` | Relevant anatomical structure or region |
| `manufacturer` | Manufacturer, when applicable |
| `product_reference` | Manufacturer product or catalog reference |
| `content_hash` | Hash of the underlying resource |
| `validation_status` | Result of applicable structural validation |

The metadata model must distinguish the coordinate convention from the coordinate frame of a particular resource.

For example, a model expressed in millimeters using RAS coordinates must not be interpreted as an LPS model without an explicit conversion.

Missing or unknown units and coordinate systems must not be silently assumed for clinical use.

### 8.3. Clinical metadata validation

Before an asset is accepted for a clinical workflow, the relevant metadata must be checked against the expected requirements of its category and representation.

The Library may display incomplete assets for discovery, but must not imply that they are ready for clinical use.

Validation rules must be defined according to asset type.

### 8.4. Asset origin terminology

The following terms have distinct meanings:

**Local:** An asset registered and available in the user's local Library, regardless of how it was originally obtained.

**Community:** An asset published or curated through a CranioZ-managed community catalog or collection.

**External provider:** An asset distributed and managed by an independent third-party repository or service.

A community asset may originally have been contributed by a user or obtained from an external source. Its community classification describes its distribution channel, not necessarily its original creator.

Origin and current local availability are independent properties.

### 8.5. Asset versus Scene Object

A Library asset is a reusable resource.

A Scene Object is a domain object incorporated into a clinical project.

These concepts must remain separate.

An asset may be imported to create a Scene Object, but the two must not share an identity or lifecycle merely because they reference the same underlying content.

---

## 9. Provenance and Traceability

Traceability is required when a Library asset is incorporated into a clinical project.

The imported Scene Object must retain sufficient information to identify the source asset and the exact resource used during the import operation.

### 9.1. Import provenance

When a Scene Object originates from a Library asset, its provenance should include:

| Property | Responsibility |
|---|---|
| `source_asset_id` | Original Library asset identity |
| `source_asset_version` | Asset version used during import |
| `source_content_hash` | Hash of the acquired resource |
| `source_provider_id` | Provider or catalog source, when applicable |
| `source_license` | Relevant license reference |
| `acquired_at` | Acquisition timestamp, when applicable |
| `imported_at` | Import timestamp |
| `import_operation_id` | Reference to the import operation |
| `source_resource_reference` | Original resource reference, when retained |

These fields are provenance metadata, not replacements for the Scene Object's own identity.

### 9.2. Version and content identity

Asset version and content hash serve different purposes.

- **Version** identifies a publisher-defined release.
- **Content hash** identifies the exact bytes of a resource.

A provider may publish a new version without changing every file, or modify a resource without providing reliable version information.

The content hash therefore provides an independent integrity and traceability reference.

For multi-file assets, the hash strategy must define how the complete resource is represented, such as a canonical manifest containing the individual file hashes.

### 9.3. Provenance preservation

The import process must preserve the source asset's provenance when creating or incorporating the Scene Object.

The Scene must remain the authority for Scene Object membership and associated domain metadata.

The Library must not maintain a conflicting copy of Scene membership.

### 9.4. Clinical traceability

For clinical assets such as dental implants, facial implants, and anatomical models, provenance should allow the user to identify:

- Which catalog asset was used.
- Which published version was selected.
- Which exact content was imported.
- Which manufacturer or provider supplied it.
- Which license or usage restrictions apply.

Updating an asset in the Library must not silently modify an already imported Scene Object.

A new asset version must require an explicit update or replacement workflow.

---

## 10. Asset Presentation and Reusable Components

### 10.1. Asset Card

`AssetCard` represents an individual catalog entry.

It may display:

- Thumbnail.
- Asset name.
- Category.
- Relevant tags.
- Provider or source information.
- Local availability.
- Remote availability.
- Favorite state.
- Selection state.

It must not implement catalog queries, provider access, acquisition, or import processing.

### 10.2. Asset Grid

`AssetGrid` displays a collection of Asset Cards.

Responsibilities:

- Arrange cards in a responsive grid.
- Support selection.
- Present empty and loading states.
- Preserve stable asset identity.
- Support pagination or incremental loading when necessary.

The grid should not own the underlying asset catalog or duplicate filtering logic.

### 10.3. Asset Preview

Asset preview provides information that helps users evaluate an asset before acquisition or import.

Depending on asset type, the preview may include:

- Thumbnail or image.
- 3D representation.
- Basic geometric information.
- File or resource information.
- Description and tags.
- Units and coordinate system.
- Laterality and anatomical region.
- Licensing information.
- Provider attribution.
- Local or remote availability.

Preview rendering must use the appropriate presentation and visualization infrastructure.

The Library must not create a separate geometry or imaging engine for previews.

---

## 11. Availability and Acquisition State

Availability, remote access, and acquisition task results must be represented independently.

### 11.1. Local availability

Describes whether a verified local resource is present.

Suggested values:

- `available`
- `missing`
- `not_registered`

### 11.2. Remote availability

Describes whether the asset can currently be accessed through its provider.

Suggested values:

- `available`
- `unavailable`
- `unknown`
- `not_applicable`

### 11.3. Acquisition task state

Describes the result or current state of an acquisition operation.

Suggested values:

- `not_started`
- `queued`
- `running`
- `completed`
- `failed`
- `cancelled`

Acquisition task state must not be stored as a permanent asset availability value.

For example, a failed download does not mean that the remote asset is unavailable. It means that a particular acquisition attempt failed.

### 11.4. UI presentation

The UI may combine these independent properties to present a comprehensible status.

For example:

- Remote asset, not locally available.
- Locally available, remote source unavailable.
- Acquisition in progress.
- Acquisition failed, retry available.
- Local resource missing.

The underlying model must retain the separate states.

---

## 12. Application Services and Infrastructure

Library behavior must be implemented outside the presentation layer.

### 12.1. Catalog Query

Responsible for:

- Searching assets.
- Filtering by category and subcategory.
- Filtering by tags.
- Retrieving asset details.
- Retrieving featured or recently added assets.
- Sorting and paginating results.

Queries must operate on catalog metadata and must not require loading the full underlying resource.

### 12.2. Asset Registration

Responsible for:

- Registering eligible local resources.
- Registering eligible Scene-derived resources.
- Registering successfully acquired remote resources.
- Validating required metadata.
- Creating catalog entries.
- Coordinating thumbnail and hash generation through appropriate services.

Registration must preserve the original resource ownership and provenance.

### 12.3. Asset Management

Responsible for supported operations on locally managed assets, including:

- Updating descriptive metadata.
- Removing catalog entries.
- Managing local availability.
- Resolving asset references.
- Coordinating resource cleanup when ownership rules permit it.

Removing an asset from the catalog must be distinguished from deleting its underlying resource.

### 12.4. Favorites

Favorites are user-level organization metadata.

They must not alter the underlying asset definition or its clinical classification.

Favorite persistence and synchronization are application/infrastructure responsibilities.

### 12.5. Acquisition Service

Responsible for coordinating remote asset acquisition.

It must:

- Resolve provider references.
- Coordinate downloads.
- Use staging resources.
- Verify content integrity.
- Validate resource structure.
- Register verified local resources.
- Report task results.

It must use the existing TaskManager rather than introducing a separate task system.

### 12.6. Provider Coordination

Provider coordination is responsible for:

- Discovering available providers.
- Retrieving provider catalog information.
- Searching external catalogs.
- Resolving provider asset references.
- Coordinating acquisition requests.
- Reporting provider availability and failures.

Each provider must be isolated behind a consistent integration contract.

### 12.7. Storage

Storage infrastructure is responsible for persisting Library metadata and managing references to underlying resources.

The Library application layer must depend on contracts rather than concrete filesystem or database implementations.

Storage decisions must account for:

- Resource ownership.
- Local availability.
- External references.
- Resource integrity.
- Version information.
- Deletion behavior.

### 12.8. No parallel managers

The Library must not introduce a general-purpose manager that duplicates responsibilities already owned by established CranioZ services.

Responsibilities should remain separated into focused application services and infrastructure adapters.

---

## 13. Data Governance and Patient Privacy

The Library may contain clinical and anatomical assets. Some resources may originate from patient imaging or other identifiable clinical data.

Data governance must therefore be an architectural requirement.

### 13.1. Patient-derived assets

Assets derived from patient data must not be published to community collections or external providers unless the applicable anonymization, authorization, and legal requirements have been satisfied.

This applies to:

- DICOM data.
- 3D anatomical reconstructions.
- Facial scans.
- Photographs.
- Radiographs.
- Segmented structures.
- Derived meshes and other representations.

Removing direct identifiers from filenames or metadata is not sufficient to guarantee anonymization.

Facial geometry and anatomical reconstructions may remain identifiable even after metadata removal.

### 13.2. Sharing requirements

Before a patient-derived asset can be shared, the workflow must establish:

- Whether the resource contains personal or sensitive data.
- Whether anonymization or de-identification is adequate for the intended use.
- Whether the required authorization or legal basis exists.
- Whether embedded metadata and visual content have been reviewed.
- Whether licensing and redistribution conditions permit publication.

### 13.3. Default policy

The default behavior must be restrictive:

- Patient-derived assets are not publicly shareable by default.
- Importing an asset into a local Library does not authorize publication.
- Local catalog registration does not imply community contribution permission.
- Sharing must require an explicit and separately validated workflow.

### 13.4. LGPD

The Library must follow applicable LGPD requirements for personal and sensitive personal data.

The final implementation must coordinate with the project's privacy and security policies, including data retention, access control, provenance, and deletion requirements.

---

## 14. Extensibility and Community Providers

The Library must support additional asset categories and external providers without requiring changes to its core navigation architecture.

### 14.1. Provider integration

A provider integration should encapsulate:

- Provider identity.
- Catalog access.
- Search capabilities.
- Asset metadata mapping.
- Authentication requirements.
- Acquisition and download behavior.
- Licensing and attribution metadata.
- Error handling.

Provider-specific logic must remain outside reusable UI components.

### 14.2. Provider requirements

Before enabling a provider, its integration must define:

- Terms of service.
- Licensing restrictions.
- Attribution requirements.
- Authentication and authorization.
- Download behavior.
- Local caching policy.
- Resource provenance.
- Availability and failure handling.

### 14.3. Future extensibility

The architecture should allow future support for:

- Additional community repositories.
- User-created collections.
- Shared collections.
- Asset ratings or reviews.
- Version updates.
- Asset recommendations.
- Community contributions.

These are future capabilities, not requirements for the initial implementation.

---

## 15. Proposed UI Organization

The following directory structure establishes ownership between the full Library interface, reusable asset browsing, and filesystem navigation.

```text
src/cranioz/
│
├── ui/
│   │
│   ├── dialogs/
│   │   └── import_objects/
│   │       └── ...
│   │
│   ├── editors/
│   │   └── library/
│   │       └── library_workspace.py
│   │
│   └── widgets/
│       │
│       ├── files/
│       │   └── file_navigator.py
│       │
│       └── library/
│           ├── asset_browser.py
│           ├── asset_card.py
│           ├── asset_grid.py
│           └── ...
│
├── application/
│   └── library/
│       └── ...
│
├── domain/
│   └── library/
│       └── ...
│
└── infrastructure/
    └── library/
        └── ...
```

This structure defines architectural ownership, not a requirement to create every directory or class immediately.

### 15.1. UI ownership

| Component | Location | Responsibility |
|---|---|---|
| `LibraryWorkspace` | `ui/editors/library/` | Full Library experience |
| `AssetBrowser` | `ui/widgets/library/` | Reusable asset browsing |
| `AssetCard` | `ui/widgets/library/` | Individual asset presentation |
| `AssetGrid` | `ui/widgets/library/` | Asset collection presentation |
| `FileNavigator` | `ui/widgets/files/` | Filesystem navigation |
| Unified Import Window | `ui/dialogs/import_objects/` | Import workflow presentation |

Application services and domain contracts must remain outside `ui/`.

---

## 16. Architectural Invariants

The following principles govern the Library implementation.

### 16.1. Navigation and presentation

- Discover, My Assets, and Online remain distinct destinations.
- LibraryWorkspace provides the complete Library experience.
- AssetBrowser is a reusable catalog browsing component.
- FileNavigator remains dedicated to filesystem navigation.
- The compact Import Window experience must not embed the complete LibraryWorkspace.
- Reusable widgets must not own business logic.

### 16.2. Catalog and resource ownership

- Every catalog entry must have a stable identity.
- Catalog metadata and underlying resources must be treated separately.
- Local file registration, Scene-derived registration, and remote acquisition must follow distinct workflows.
- Resource ownership must be explicit.
- Removing a catalog entry must not implicitly delete an underlying resource.
- Scene Object and Library asset identities must remain separate.

### 16.3. Acquisition

- Remote discovery does not imply local availability.
- Acquisition must be completed and verified before a remote asset is considered locally available.
- Downloads must use staging and integrity verification.
- Failed acquisition must not create a catalog entry claiming local availability.
- Acquisition must use the existing TaskManager.
- Acquisition task state and asset availability must remain independent.

### 16.4. Import and Scene integration

- Import execution must use the Unified Import architecture.
- The Library must not implement a parallel import pipeline.
- The Library must not modify Scene membership directly.
- Imported Scene Objects must preserve source asset provenance.
- Updating a Library asset must not silently modify an existing Scene Object.

### 16.5. Clinical integrity and privacy

- Clinical 3D assets must preserve required units and coordinate metadata.
- Unknown clinical geometry metadata must not be silently assumed.
- Asset versions and content hashes must be independently traceable.
- Patient-derived assets must not be shared without adequate anonymization and authorization.
- Community publication must be an explicit, validated operation.

---

## 17. Pending Architectural Decisions

The following topics require further specification before their implementation.

| Topic | Required decision |
|---|---|
| Catalog persistence | Database schema and repository contracts |
| Asset identity | Identifier generation and uniqueness rules |
| Local storage | Managed resources versus external references |
| Scene registration | Eligibility and resource ownership rules |
| Scene provenance | Final domain metadata contract |
| Multi-file hashes | Canonical manifest and hash strategy |
| Clinical metadata | Required fields by asset category |
| Coordinate systems | Supported conventions and validation rules |
| Collections | Whether user-created collections are required initially |
| Favorites | Local persistence and future synchronization |
| Asset versions | Version identity and update behavior |
| Provider contracts | Common interface and capability model |
| Provider authentication | Credential and session management |
| Download management | Staging, caching, cancellation, and recovery |
| Licensing | Validation and presentation requirements |
| Asset deletion | Ownership, reference checks, and cleanup |
| Preview generation | Thumbnail and preview lifecycle |
| Search | Local indexing and external provider search |
| Permissions | Access control for shared assets |
| Privacy workflow | Anonymization, authorization, and publication review |
| Import mapping | Mapping catalog assets to Unified Import source contracts |

These decisions should be resolved incrementally, without introducing abstractions before a concrete requirement exists.

---

## 18. Relationship to Other Architecture Documents

This specification must be read together with:

- `domain/project.md` — Project domain representation.
- `domain/scene.md` — Scene and object membership.
- Object and Datatype documentation — Geometric and domain object representations.
- Application documentation — Application services, commands, events, and orchestration.
- Infrastructure documentation — Storage, resource resolution, and persistence.
- Workspace documentation — Active project context and runtime capabilities.
- Geometry documentation — Geometric data processing and validation.
- Imaging documentation — Image and volumetric data processing.
- TaskManager documentation — Asynchronous execution and cancellation.
- Object Manager documentation — Object organization and presentation.
- Unified Import Window specification — Import requests, processing, and Scene integration.
- Privacy and security documentation — Patient data governance and sharing policies.
- ADR documentation — Decisions governing persistence, transactions, concurrency, and data integrity.

---

## 19. Architectural Summary

The CranioZ Library is a centralized asset discovery, acquisition, and management system with three primary destinations: Discover, My Assets, and Online.

Its architecture separates asset discovery, local registration, remote acquisition, and clinical import.

LibraryWorkspace provides the complete Library experience, while AssetBrowser provides reusable catalog browsing. FileNavigator remains responsible for filesystem navigation.

Assets may enter My Assets through local file registration, eligible Scene Object registration, or successful remote acquisition.

Remote acquisition is coordinated by a dedicated application service. Resources must be downloaded, verified, and registered locally before they are submitted to the Unified Import architecture.

Catalog entries, underlying resources, and Scene Objects maintain separate identities and lifecycles. Imported Scene Objects preserve source provenance, including asset identity, version, and content hash.

Clinical 3D assets require explicit geometric metadata, including units, coordinate conventions, and laterality where applicable.

Patient-derived resources are not shareable by default. Community publication requires appropriate anonymization, authorization, and compliance with applicable data protection requirements.

This architecture allows the Library to evolve into a broader community asset ecosystem without duplicating the responsibilities of CranioZ's existing subsystems or compromising clinical traceability and data integrity.

