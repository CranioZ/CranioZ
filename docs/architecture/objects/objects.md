# Object Model — Architectural Specification

## 1. Purpose and Scope

The Object Model defines how CranioZ represents, identifies, organizes, and interacts with the entities used throughout the application.

Its primary purpose is to separate data representation, semantic identity, structural composition, configurable properties, operational capabilities, and organizational classification.

This separation prevents the architecture from becoming dependent on large collections of specialized classes or conditional logic based on specific object types.

The Object Model must support:

- Different data representations with independent clinical meanings.
- Semantic identification independent of geometric representation.
- Extensible object composition.
- Configurable object properties and operational states.
- Context-dependent capability resolution.
- Flexible classification through user-defined and system-defined tags.
- Integration with Scene, RelationshipGraph, Tools, Commands, and application services.
- Future extensions without requiring changes to the fundamental Object abstraction.

The model must remain independent of UI widgets, Viewports, rendering frameworks, and specific clinical modules.

---

## 2. The Conceptual Model

An Object can be understood through six complementary dimensions:

    Object
    │
    ├── Data
    │     └── What data does this Object contain?
    │
    ├── Semantic
    │     └── What does this Object represent?
    │
    ├── Components
    │     └── What additional structures or information does it have?
    │
    ├── Properties
    │     └── What characteristics and configurable states does it have?
    │
    ├── Capabilities
    │     └── What operations can be performed with this Object?
    │
    └── Tags
          └── How is this Object grouped and filtered?

These dimensions have different responsibilities and must not be treated as interchangeable.

For example:

    Mandible
    │
    ├── Data
    │     └── Mesh
    │
    ├── Semantic
    │     └── Anatomy.Bone.Mandible
    │
    ├── Components
    │     ├── LandmarkSet
    │     └── AnatomicalProperties
    │
    ├── Properties
    │     ├── SolidBehavior
    │     └── TransformLock
    │
    ├── Capabilities (resolved)
    │     ├── Transform
    │     ├── Measure
    │     ├── Boolean
    │     ├── Cut
    │     ├── Osteotomy
    │     └── Landmark
    │
    └── Tags
          ├── Bones
          └── Mandible

This is preferable to creating specialized classes such as:

    MandibleMesh
    MandibleSurgicalMesh
    MandibleOrthognathicMesh
    MandibleSegmentedMesh
    MandibleOsteotomyMesh

The Object Model should favor composition and explicit metadata over inheritance based on clinical specialization.

---

## 3. Data: The Physical Representation

Data defines the representation contained by an Object.

The question is:

"What data does this Object contain or represent?"

Examples:

    Mesh
    Volume
    Image
    ImageSeries
    Point
    Curve
    Surface
    Region

Data representation has no inherent clinical semantics.

A Mesh can represent:

    Mandible
    Maxilla
    Tooth
    Implant
    Plate
    Scan
    SurgicalGuide

Therefore:

    Mesh ≠ Mandible

and:

    Mandible ≠ Mesh

The mandible may use a Mesh as its geometric representation, but its semantic identity must remain independent of that representation.

Similarly, the same semantic entity may have different representations depending on the workflow.

For example, a tooth may be represented by:

- A surface Mesh.
- A segmented Region.
- A combination of geometric and anatomical data.

Changing the data representation must not inherently change the semantic identity of the Object.

The Data dimension is responsible for identifying and accessing the underlying representation, not for defining clinical meaning or operational behavior.

---

## 4. Semantic: The Meaning of the Object

Semantic defines what an Object represents.

The question is:

"What does this data represent?"

Examples:

    Anatomy.Bone.Mandible
    Anatomy.Bone.Maxilla
    Anatomy.Tooth
    Anatomy.Zygoma

    Implant.Dental
    Implant.Facial

    Surgical.Osteotomy
    Surgical.Guide
    Surgical.Splint

    Imaging.CT
    Imaging.CBCT
    Imaging.Panoramic

This distinction allows different data representations to share the same semantic identity.

For example:

    data:
        Mesh

    semantic:
        Anatomy.Bone.Mandible

The same data representation could instead be:

    data:
        Mesh

    semantic:
        Scan.Intraoral

or:

    data:
        Mesh

    semantic:
        Implant.Facial

The geometry does not need to know these semantics.

### 4.1 Semantic Identity

Semantic identity belongs to the system's domain ontology.

Unlike Tags, semantics are not intended to be arbitrary user-defined organizational labels.

They provide a consistent classification that can be interpreted by:

- Capability resolution.
- Clinical modules.
- Tools and Commands.
- Domain services.
- Import and export workflows.
- Relationship definitions.

Semantic identity should be stable and explicitly defined.

A semantic definition may include metadata such as:

- Semantic identifier.
- Display name.
- Parent semantic.
- Description.
- Applicable constraints.
- Associated object types.

### 4.2 Semantic Hierarchy

Semantic identifiers should support hierarchical organization.

For example:

    Anatomy
        └── Bone
              ├── Mandible
              ├── Maxilla
              └── Zygoma

    Implant
        ├── Dental
        └── Facial

This hierarchy supports semantic queries without requiring specialized Object subclasses.

---

## 5. Components: Additional Structures and Information

A Component represents an additional structure, dataset, or cohesive set of information associated with an Object.

The question is:

"What additional structures or information does this Object have?"

Examples:

    Mandible
    │
    ├── Mesh
    ├── LandmarkSet
    └── AnatomicalProperties

Or:

    PanoramicRadiograph
    │
    ├── Image
    └── ImageProperties

Or:

    DentalImplant
    │
    ├── Mesh
    ├── ImplantProperties
    └── ConnectionGeometry

Components allow an Object to aggregate information without requiring a dedicated class for every possible combination.

### 5.1 Components vs. Properties

A Component represents a cohesive structure or set of information.

A Property describes a characteristic or configurable state.

For example:

    Object
    │
    ├── Components
    │     ├── LandmarkSet
    │     └── AnatomicalProperties
    │
    └── Properties
          ├── SolidBehavior
          └── TransformLock

A structured collection of properties may be represented by a Component when it has sufficient domain meaning or internal complexity.

Not every property needs to become a Component.

### 5.2 Components vs. Data

The underlying Data representation and its associated Components must remain conceptually distinct.

Data identifies the primary representation of the Object.

Components provide additional structures or information that extend that representation.

The exact implementation may reuse the same underlying data abstractions, but the conceptual responsibilities must remain separate.

### 5.3 Spatial Transformations

Spatial transformations require special consideration.

The spatial placement of an Object within a planning context belongs to the Scene model.

Therefore, a Scene Transform should not automatically be treated as an intrinsic Object Component.

An Object may be referenced by a Scene, where its spatial state is defined in relation to the Scene's coordinate system and hierarchy.

This distinction allows the same underlying Object data to participate in different spatial contexts without conflating intrinsic data with contextual placement.

---

## 6. Properties: Characteristics and Configurable States

A Property represents a configurable characteristic, attribute, or operational state associated with an Object or its contextual instance.

The question is:

"What characteristics or states define this Object in the current context?"

Properties describe how an Object is configured or how it should behave under specific conditions.

Examples:

    SolidBehavior
    TransformLock
    DataLock
    Visibility
    Opacity
    Color
    CollisionResponse
    CollisionGroup

Properties are distinct from Components, Capabilities, and Tags.

### 6.1 Property Categories

Properties may be organized into conceptual categories.

    Visual Properties
        Color
        Opacity
        Visibility

    Spatial Properties
        TransformLock
        PivotConfiguration

    Interaction Properties
        SolidBehavior
        CollisionResponse

    Data Protection Properties
        DataLock
        ReadOnly

    Clinical Properties
        AnatomicalRole
        ReferenceAssociation

These categories provide organizational clarity. They do not necessarily require separate implementation subsystems.

### 6.2 Properties vs. Components

A Property describes a characteristic or state.

A Component represents a cohesive structure or additional information.

For example:

    LandmarkSet
        Component

    TransformLock
        Property

    SolidBehavior
        Property

A Component may contain structured information that is not adequately represented by a single property.

### 6.3 Properties vs. Capabilities

A Property does not automatically grant an operational capability.

For example:

    SolidBehavior:
        CollisionResponse

does not necessarily mean that the Object supports collision response.

The system must verify whether the Object has the required geometry, data representation, and operational conditions.

Likewise:

    TransformLock:
        Locked

does not mean that the Object has lost its underlying Transform capability.

It means that the corresponding operation is currently restricted.

This distinction is essential:

- A Capability defines what the system can potentially do.
- A Property defines how the Object is configured.
- Operational authorization determines whether an operation is currently permitted.

### 6.4 Property Definitions and Values

Property definitions must be distinguished from their assigned values.

For example:

    Property Definition:
        SolidBehavior

        Allowed values:
            NonSolid
            Detection
            CollisionResponse

    Property Value:
        CollisionResponse

Property definitions should specify:

- Identifier.
- Data type.
- Allowed values or validation rules.
- Default value, when applicable.
- Scope.
- Description.
- Persistence behavior.

Properties should be typed and validated rather than stored as an unrestricted collection of arbitrary attributes.

### 6.5 Property Scope

Not every property belongs to the same conceptual scope.

The architecture must distinguish:

**Object Properties**

Characteristics intrinsic to the Object or its persistent configuration.

Examples:

- Data protection settings.
- Intrinsic material information.
- Object-specific clinical characteristics.

**Scene Instance State**

Properties associated with the participation of an Object in a particular Scene.

Examples:

- TransformLock.
- Scene-specific SolidBehavior.
- Scene-specific PivotConfiguration.

**View State**

Properties associated with the presentation of an Object in a particular Viewport.

Examples:

- View-specific Visibility.
- View-specific Opacity.
- Temporary highlighting.

The same Object may participate in multiple Scenes or Views with different contextual states.

Consequently, contextual properties must not unintentionally modify the Object globally.

The appropriate scope must be explicitly defined for each Property.

---

## 7. Capabilities

A Capability represents an operational capability that can be applied to an Object.

The question is:

"What operations can the system perform with this Object?"

Examples:

    Transform
    Measure
    Boolean
    Cut
    Osteotomy
    Landmark
    Register
    Segment
    Annotation
    CollisionQueryable
    CollisionResponse

For example:

    Mandible
        capabilities:
            Transform
            Measure
            Boolean
            Cut
            Osteotomy
            Landmark

While:

    PanoramicRadiograph
        capabilities:
            Transform2D
            WindowLevel
            Crop
            Annotation
            Measure2D
            Export

This avoids:

    if object.semantic_type == "Mandible":
        show_osteotomy_tool()

Instead, the architecture follows:

    Object
        ↓
    Capability Resolution
        ↓
    Available Capabilities
        ↓
    Compatible Tools

The Toolbar, context, or module can then ask:

"Which Tools are compatible with the capabilities of this Object?"

### 7.1 Capabilities Are Not Static Object Labels

Capabilities should not be treated as a static list manually assigned to the Object as the definitive source of the architecture.

The system resolves capabilities from:

- Object type.
- Semantic identity.
- Available Components.
- Property values.
- Object state.
- Scene context.
- Active application or clinical context.
- Operational requirements.

For example:

    Mandible
        semantic:
            Anatomy.Bone.Mandible

    components:
        Mesh
        LandmarkSet

            ↓

    CapabilityResolver

            ↓

        Transform
        Measure
        Landmark
        Boolean
        Cut
        Osteotomy

The resolved capabilities may change when the Object's configuration, state, or context changes.

### 7.2 Capability Requirements

A Capability may require specific conditions before it can be resolved or executed.

For example:

    Osteotomy

Requirements may include:

    Mesh
    + valid geometry
    + compatible anatomical semantics
    + appropriate clinical context

Similarly:

    CollisionResponse

may require:

    compatible geometric representation
    + valid collision geometry
    + supported collision algorithm
    + appropriate interaction configuration

A Capability should represent a verifiable operational capability, not merely a descriptive label.

### 7.3 Capability Availability vs. Operation Authorization

The existence of a Capability does not imply that every operation is currently authorized.

For example:

    Object:
        Mandible

    Capability:
        Transform

    Scene Instance State:
        TransformLock = Locked

The Object supports transformation, but the current Scene instance does not permit it.

The system must distinguish:

- Capability resolution.
- Contextual availability.
- Operation authorization.
- Operation execution.

This distinction prevents operational restrictions from being incorrectly encoded as changes to the Object's fundamental capabilities.

---

## 8. Capability is Not Tool

A Capability and a Tool represent different architectural concepts.

For example:

    Capability:
        Osteotomy

means:

This Object can participate in osteotomy operations.

The corresponding Tools may include:

    Create Osteotomy Plane
    Create BSSO
    Create Le Fort I
    Split Segment
    Move Segment

Therefore:

    Object
        ↓
    Capability
        ↓
    Tool
        ↓
    Command
        ↓
    Domain / Application Service

A Capability does not define a UI control.

Tools provide user-facing operations and workflows that use the available capabilities.

Commands represent executable requests.

Domain and Application Services implement the corresponding business and application logic.

This separation keeps the Object Model independent of the UI architecture.

---

## 9. ObjectRegistry

The ObjectRegistry answers:

"Which Objects exist in this context?"

For example:

    ObjectRegistry
    │
    ├── Object #001
    │     semantic = Anatomy.Bone.Mandible
    │
    ├── Object #002
    │     semantic = Anatomy.Bone.Maxilla
    │
    ├── Object #003
    │     semantic = Anatomy.Tooth
    │
    └── Object #004
          semantic = Imaging.CBCT

The ObjectRegistry is responsible for object registration and lookup according to its defined scope.

It should not be responsible for determining the clinical meaning of an Object or resolving its operational capabilities.

Those responsibilities belong to their respective architectural services and registries.

---

## 10. ObjectTypeRegistry

The ObjectTypeRegistry answers:

"Which types of Objects does the system know about?"

Examples:

    ObjectTypeRegistry

        Mesh
        Volume
        Image
        ImageSeries
        Point
        Curve
        Surface
        Region
        Measurement
        CoordinateSystem
        Scan
        SurgicalGuide

This is different from the SemanticRegistry.

For example:

    Object Type:
        Mesh

    Semantic:
        Anatomy.Bone.Mandible

The ObjectTypeRegistry defines recognized structural or representation types.

It does not define the clinical meaning of those types.

---

## 11. SemanticRegistry

The SemanticRegistry answers:

"What semantic definitions are recognized by the system?"

Examples:

    SemanticRegistry

        Anatomy.Bone.Mandible
        Anatomy.Bone.Maxilla
        Anatomy.Tooth
        Implant.Dental
        Implant.Facial
        Imaging.CBCT
        Imaging.Panoramic
        Surgical.Osteotomy
        Surgical.Guide

It provides access to semantic definitions and their hierarchical relationships.

The SemanticRegistry must support consistent semantic identification across modules and workflows.

It must not become a repository of arbitrary user-defined organizational labels.

Those belong to the TagRegistry.

---

## 12. CapabilityRegistry

The CapabilityRegistry answers:

"Which operational capabilities are known by the system?"

Examples:

    CapabilityRegistry

        Transform
        Transform2D
        Measure
        Measure2D
        Boolean
        Cut
        Osteotomy
        Landmark
        Register
        Segment
        Annotation
        CollisionQueryable
        CollisionResponse

The CapabilityRegistry provides definitions and metadata for recognized capabilities.

Capability resolution is a separate responsibility.

A CapabilityResolver evaluates the Object, its Components, Properties, state, and execution context to determine which capabilities are available.

The registry defines what capabilities exist.

The resolver determines whether they apply.

---

## 13. Property Definitions and Validation

Property definitions describe the available properties and their valid configurations.

The system must be able to identify:

- Which properties are supported.
- Which values are valid.
- Which scopes are allowed.
- Which defaults apply.
- Which conditions are required.
- Whether a property is editable in the current context.

For example:

    SolidBehavior

        type:
            Enum

        values:
            NonSolid
            Detection
            CollisionResponse

        scope:
            SceneInstance

    TransformLock

        type:
            Boolean

        scope:
            SceneInstance

A dedicated PropertyRegistry may be introduced if the architecture requires dynamic registration, extensibility, or discovery of property definitions.

It should not be created merely to store Property values.

Property storage, validation, and definition registration are separate concerns and should be implemented according to actual architectural requirements.

---

## 14. TagRegistry

The TagRegistry answers:

"Which tags are available and which Objects are associated with them?"

It supports the creation, registration, lookup, and association of tags.

Tags are organizational metadata.

They must not define semantic identity or directly grant operational capabilities.

---

## 15. Tags: Visual and Contextual Classification

Tags define flexible classifications used for filtering, searching, grouping, and visual organization.

The question is:

"How is this Object being grouped in this context?"

A Tag does not replace Semantic identity.

A Mandible Object may have:

    semantic:
        Anatomy.Bone.Mandible

    tags:
        Bones
        Mandible
        DistalSegment

### 15.1 Semantic vs. Tag

**Semantic**

- Defines what the Object represents.
- Belongs to the system's domain ontology.
- Uses controlled identifiers.
- Provides consistent meaning across modules.
- Is not intended for arbitrary user classification.

**Tag**

- Defines how the Object is grouped.
- Supports system-defined and user-defined values.
- Can be added or removed according to the user's workflow.
- Supports filtering and organization.
- Does not change the Object's semantic identity.

For example:

    Semantic:
        Anatomy.Tooth

    Tags:
        Teeth
        Abutments
        Antagonists
        StudyGroupA

### 15.2 Tag Characteristics

Tags should support:

- System-defined tags.
- User-defined tags.
- Multiple tags per Object.
- Reuse across Objects.
- Filtering and search.
- Renaming and deletion according to ownership and usage rules.

Tags should remain lightweight.

They should not be used to represent complex semantic relationships or operational rules.

### 15.3 Tags and the Object Manager

Tags allow the Object Manager to provide flexible organization without requiring specialized filtering logic for every clinical category.

For example:

    All
    Bones
    Teeth
    Implants
    Surgical Guides

These groupings can be derived from tag associations.

The Object Manager should not need to create complex conditional rules based on specific semantic identifiers for ordinary organizational filtering.

### 15.4 Tags vs. Properties

Tags classify Objects.

Properties configure Objects or their contextual instances.

For example:

    Tag:
        Mandible

    Property:
        SolidBehavior = Detection

The tag identifies an organizational category.

The property defines an operational configuration.

A Tag must not be interpreted as an instruction to change the behavior of an Object.

---

## 16. ObjectFactory

The ObjectFactory answers:

"How are Objects created?"

It is responsible for constructing Objects according to their recognized types and required initialization rules.

Depending on the creation workflow, the factory may coordinate:

- Object identity generation.
- Data representation initialization.
- Semantic assignment.
- Component initialization.
- Default Property configuration.
- Validation of the resulting Object.

The ObjectFactory should not become responsible for every subsequent operation performed on an Object.

Object creation, capability resolution, and operational execution remain separate responsibilities.

---

## 17. SceneGraph and RelationshipGraph

The Object Model must integrate with two distinct graph structures.

### 17.1 SceneGraph

The SceneGraph answers:

"How are Objects spatially and hierarchically organized within a Scene?"

For example:

    Scene
    │
    ├── Patient
    │   ├── Maxilla
    │   ├── Mandible
    │   ├── Teeth
    │   └── FacialScan
    │
    └── Planning
        ├── Osteotomy
        ├── Segments
        └── SurgicalGuide

The SceneGraph represents spatial organization and hierarchy.

It is responsible for relationships such as:

- Parent-child hierarchy.
- Spatial organization.
- Scene membership.
- Contextual object placement.

The SceneGraph must not be used as a substitute for semantic or domain relationships.

### 17.2 RelationshipGraph

The RelationshipGraph answers:

"What semantic, structural, or dependency relationships exist between Objects?"

Examples:

    Measurement
        ├── references → Landmark A
        └── references → Landmark B

    Segmentation
        └── derived-from → Volume

    Mesh
        └── representation-of → Mandible

These relationships express domain meaning and dependencies.

They are not necessarily spatial or visual hierarchy relationships.

### 17.3 Separation of Responsibilities

SceneGraph and RelationshipGraph must remain distinct.

An Object may be spatially organized under another Object without having a corresponding semantic dependency.

Likewise, two Objects may have a meaningful domain relationship without being parent and child in the SceneGraph.

This separation prevents the Scene hierarchy from becoming a general-purpose repository for every relationship in the application.

---

## 18. Example: Mandible

A Mandible Object may be represented as follows:

    Object
    │
    ├── id
    │
    ├── data
    │   └── Mesh
    │
    ├── semantic
    │   └── Anatomy.Bone.Mandible
    │
    ├── components
    │   ├── LandmarkSet
    │   └── AnatomicalProperties
    │
    ├── properties
    │   ├── SolidBehavior
    │   └── TransformLock
    │
    ├── capabilities (resolved)
    │   ├── Transform
    │   ├── Measure
    │   ├── Boolean
    │   ├── Cut
    │   ├── Osteotomy
    │   └── Landmark
    │
    └── tags
        ├── Bones
        └── Mandible

The Scene may additionally define:

    Scene Instance
        ├── Scene Transform
        ├── TransformLock
        └── SolidBehavior

The exact property scope depends on the intended behavior and persistence requirements.

The Object does not need to become:

    MandibleMesh
    MandibleSurgicalMesh
    MandibleOrthognathicMesh

Clinical specialization should be expressed through semantics, components, properties, capabilities, and contextual relationships.

---

## 19. Example: Panoramic Radiograph

A Panoramic Radiograph may be represented as:

    Object
    │
    ├── id
    │
    ├── data
    │   └── Image
    │
    ├── semantic
    │   └── Imaging.Radiography.Panoramic
    │
    ├── components
    │   └── ImageProperties
    │
    ├── properties
    │   ├── Visibility
    │   └── Opacity
    │
    ├── capabilities (resolved)
    │   ├── Transform2D
    │   ├── WindowLevel
    │   ├── Crop
    │   ├── Annotation
    │   ├── Measure2D
    │   └── Export
    │
    └── tags
        ├── Radiographs
        └── 2D

The Object does not need to know that these capabilities correspond to buttons on a Toolbar.

Its capabilities are resolved by the application architecture and exposed to compatible Tools.

---

## 20. Example: Dental Implant

A Dental Implant may be represented as:

    Object
    │
    ├── id
    │
    ├── data
    │   └── Mesh
    │
    ├── semantic
    │   └── Implant.Dental
    │
    ├── components
    │   ├── ConnectionGeometry
    │   └── ImplantProperties
    │
    ├── properties
    │   ├── SolidBehavior
    │   ├── TransformLock
    │   └── Visibility
    │
    ├── capabilities (resolved)
    │   ├── Transform
    │   ├── Measure
    │   ├── CollisionQueryable
    │   └── CollisionResponse
    │
    └── tags
        ├── Implants
        └── Dental

The SolidBehavior property configures how the implant participates in spatial collision interactions.

It does not guarantee that collision operations are available.

The system must verify the geometric representation and operational requirements before resolving the corresponding capabilities.

---

## 21. Architectural Responsibilities

The Object Model must preserve clear boundaries between its main architectural services.

    ObjectRegistry
        "Which Objects exist?"

    ObjectTypeRegistry
        "Which Object types are recognized?"

    SemanticRegistry
        "What do these Objects represent?"

    CapabilityRegistry
        "Which operational capabilities are defined?"

    CapabilityResolver
        "Which capabilities apply in this context?"

    Property Definitions
        "Which properties and values are supported?"

    TagRegistry
        "Which organizational tags are available?"

    ObjectFactory
        "How are Objects created?"

These responsibilities should not be merged into a single ObjectManager or Registry.

The Object Manager in the UI may present and coordinate access to these concepts, but it must not become their domain authority.

---

## 22. Architectural Principles

The Object Model follows these principles:

### 22.1 Composition over Specialized Inheritance

Objects should be assembled from reusable data representations and Components rather than requiring a specialized class for every clinical combination.

### 22.2 Semantic Independence

Clinical identity must remain independent of the underlying geometric or image representation.

### 22.3 Explicit Property Configuration

Operational and visual characteristics must be represented through typed, validated Properties with clearly defined scopes.

### 22.4 Context-Dependent Capability Resolution

Capabilities must be resolved from the Object's semantics, components, properties, state, and execution context.

### 22.5 Capability Does Not Imply Authorization

An Object may support an operation while the current Scene state or execution context prevents its execution.

### 22.6 Tags Are Organizational Metadata

Tags must support classification and filtering without defining semantic identity or operational behavior.

### 22.7 Separation of Spatial and Domain Relationships

SceneGraph defines spatial organization and hierarchy.

RelationshipGraph defines semantic and dependency relationships.

### 22.8 UI Independence

The Object Model must not depend on Qt Widgets, VTK, Viewports, Toolbars, or specific UI implementations.

### 22.9 Extensibility

New clinical modules, data representations, Components, Properties, Capabilities, and Tags should be introduced without requiring fundamental changes to the Object abstraction.

---

## 23. Final Conceptual Model

The resulting architecture can be summarized as:

                         OBJECT
                            │
       ┌────────────┬───────┼────────┬───────────┐
       │            │       │        │           │
      DATA       SEMANTIC COMPONENTS PROPERTIES  TAGS
       │            │       │        │           │
      Mesh       Mandible  Landmark Solid      Bones
      Volume     Maxilla   Set      Behavior   Teeth
      Image      Tooth     Anatomy  Transform  Implants
      Point      Implant  Data     Lock       Custom
      Curve      Scan     ...      ...
       │            │       │        │
       └────────────┴───────┼────────┘
                            │
                            ▼
                   CAPABILITY RESOLUTION
                            │
                            ▼
                  RESOLVED CAPABILITIES
                            │
                            ▼
                          TOOLS
                            │
                            ▼
                         COMMANDS
                            │
                            ▼
                  APPLICATION / DOMAIN

The Object Model provides the foundation for the interaction between clinical data, semantic meaning, object configuration, operational capabilities, and application workflows.

Its central architectural principle is the separation of:

- What the Object contains.
- What the Object represents.
- What structures it has.
- How it is configured.
- What the system can do with it.
- How it is organized.

This separation allows CranioZ to grow into a modular clinical planning platform without coupling its domain model to individual data formats, specialized UI elements, or specific surgical workflows.