# CranioZ Documentation

Technical documentation for the CranioZ platform. This directory contains the
architecture contracts, decision records, domain specifications, and developer
guides that define how the system is built.

Documentation is normative. When a document and the code disagree, the document
is the contract and the code is the defect. When two documents disagree, the ADR
that resolved the conflict wins, and the losing document is corrected.

---

## 1. Structure

    docs/
    ├── README.md (this file)
    ├── PRINCIPLES.md Founding principles of the project
    ├── GLOSSARY.md Canonical definitions of all terms
    ├── adr/ Architecture Decision Records
    │ ├── ADR-0001_Area_and_Editor.md
    │ ├── ADR-0002_EditorContext_and_Toolbar_Materialization.md
    │ ├── ADR-0003_UI_Widgets_and_Editor_Overlays.md
    │ ├── ADR-0004_Patient_Domain.md
    │ ├── ADR-0005_TopBar_Structural_and_Floating.md
    │ ├── ADR-0006_MainWindow_Navigation_and_Window-Lifecycle_Orchestrator.md
    │ ├── ADR-0007_Commands_and_Transactions.md
    │ ├── ADR-0008_Scene_and_DomainObjectStore.md
    │ ├── ADR-0009_Project_Persistence_Format.md
    │ ├── ADR-0010_Layout_Persistence.md
    │ ├── ADR-0011_Threading_and_Task_Execution.md
    │ ├── ADR-0012—Telemetry_and_Observability.md
    │ ├── ADR-0013_Editor_Layout_Tree_View_Layout_Tree_and_Toolbar_Placement.md
    │ ├── ADR-0014-widget-toolkit-selection.md
    │ ├── ADR-0015_Editor_and_Module_Package_Reorganization.md
    │ ├── ADR-0016_Project_Catalog_Synchronization.md
    │ ├── ADR-0017_startup_project_opening_workflow.md
    │ ├── ADR-0018_Professional_Module_SQLite_Persistence.md
    │ ├── ADR-0019_Independent_Quality_Assurance.md
    │ └── startup_project_opening_workflow.md Boot-to-Workspace flow
    ├── architecture/ Architecture contracts and specifications
    │ ├── README.md High-level system architecture
    │ ├── appearance/ Themes, tokens, surfaces, overlays, icons
    │ ├── animation/ History Playback & Animation Editor
    │ ├── clinical_workflows/ Flows, steps_panel, orthognathic reference
    │ ├── commands/ Command mechanism (ADR-0007)
    │ ├── dialogs/ Dialog system
    │ ├── editors/ Editor implementations
    │ ├── geometry/ Geometry infrastructure
    │ ├── gizmos/ Spatial interaction framework
    │ ├── home_page/ HomePage responsibilities
    │ ├── imaging/ Medical imaging infrastructure
    │ ├── import_objets/ Import objects
    │ ├── internationalization/ i18n contract and catalog format
    │ ├── library/ Library module
    │ ├── logs/ Monitor logs
    │ ├── main_window/ MainWindow responsibilities
    │ ├── menus/ Menu system
    │ ├── modules/ Module contract and lifecycle
    │ ├── objects/ Object model and Datatypes
    │ ├── patient/ Patient domain specification
    │ ├── project/ Project domain specification
    │ ├── scene/ Scene and DomainObjectStore (ADR-0008)
    │ ├── settings/ Configuration and settings
    │ ├── toolbar/ Toolbar system
    │ ├── tools/ Tool infrastructure
    │ ├── ui/ Workspace, Areas, Editors, Toolbars, Tools
    │ └── widgets/ Widget catalog
    ├── development/ Contributor-facing guides
    │ ├── planning/ Execution plans and design decisions
    │ ├── standards/ Coding standards and conventions
    │ └── tools/ Development tools documentation
    └── known_issues/ Known issues and bug notes

---

## 2. Where to start

    If you need to…	                                    Read
    Understand the project's founding rules	            PRINCIPLES.md
    Understand what a term means	                    GLOSSARY.md
    Understand the layers and boundaries	            architecture/README.md
    Understand why a decision was made	                adr/ (start at ADR-0001)
    Understand the current implementation status	    development/planning/implementation_plan.md
    Work on the Workspace or Editors	                architecture/ui/workspace/workspace.md, architecture/ui/editors/editors.md
    Work on Commands, Tasks, or Telemetry	            adr/ADR-0007, adr/ADR-0011, adr/ADR-0012
    Work on the Scene	                                adr/ADR-0008, architecture/scene/scene.md
    Work on the Patient or Project domain	            architecture/patient/patient.md, architecture/project/project.md
    Work on Editor and Module package boundaries        adr/ADR-0015
    Write or review tests	                            development/standards/testing.md

## 3. Document types

Every document declares its type in its header. The types are:

* **Principle** — a founding rule that other documents must not contradict
* (PRINCIPLES.md).
* Reference — a canonical definition, kept current (GLOSSARY.md).
* **ADR** — a recorded architectural decision with context, rationale, and consequences. ADRs are immutable after acceptance; new decisions are recorded as new ADRs, not by editing old ones.
* Architecture specification — a detailed contract for a subsystem (commands.md, scene.md, modules.md, workspace.md, editors.md, …).
* **Domain specification** — the conceptual model of a domain entity (patient.md, project.md).
* **Roadmap** — an execution plan and status record (implementation_plan.md, next_steps.md, refactoring_plan.md, architectural_consolidation_plan.md).
* **Developer guide** — practical guidance for contributors (testing.md).

## 4. Conventions

* **Language**. All documentation is written in English. User-facing labels are localized; identifiers and internal terminology are not.
* **Normative terms**. MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY follow RFC 2119.
* **Cross-references**. Documents reference each other by relative path and section, never by page number.
* **Glossary first**. A new term is added to GLOSSARY.md before it is used in a document. A deprecated term is moved to GLOSSARY.md §9 and must not be reintroduced.
* **ADRs are append-only**. A wrong decision is superseded by a new ADR that explicitly states which ADR it replaces.
* **Status fields**. ADRs and specifications declare Status: (Proposed, Accepted, Deprecated) and Last updated:. A document without a status is a draft and must not be used as a contract.

## 5. Keeping documentation in sync

Documentation is part of the code. A change that alters a contract must update
the documents in the same commit. The Definition of Done in
development/planning/implementation_plan.md §8 makes this explicit:

Documentation is updated (including ADRs if a new decision was made).

When the code and the document disagree:

1. If the document is correct, the code is a defect. Fix the code.
2. If the code reflects a new decision, write a new ADR and update the affected document. Do not silently edit the old ADR.

## 6. Reviewing documentation

A document is reviewable when:

* It declares its type, status, and scope.
* Its terms are defined in GLOSSARY.md or are standard technical terms.
* It references the ADRs it depends on.
* It does not contradict PRINCIPLES.md or an Accepted ADR.
* It states its error contracts and boundaries explicitly.
* It distinguishes what is a contract from what is an implementation.

## 7. Known gaps

The following are tracked in development/planning/implementation_plan.md §10:

* ADR-0003 is Proposed, not Accepted.
* Some documents still reference EditorHost, which ADR-0001 removed.
* architecture/domain/project/project.md and architecture/README.md contain editorial artifacts that must be removed.
* The i18n test directory is empty; the i18n contract has no automated validation yet.
