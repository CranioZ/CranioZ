# Import Provenance and Tags — Implementation Plan

**Document type:** Planning proposal
**Status:** Deliveries A implemented (2026-12-21); Deliveries B–C pending; no further implementation authorized beyond A.
**Date:** 2026-12-21
**Scope:** Unified Import pipeline → canonical Scene object record (`StoredObject`)
**Authoritative sources:**
- `architecture/import_objets/import_objects.md` §5.12, §8.5–8.7, §9, §11
- `architecture/scene/scene.md` §12 (object metadata belongs to Domain Object)
- `architecture/objects/objects.md` §14–15 (tags)
- ADR-0007 (Commands and Transactions)
- ADR-0008 (Scene and DomainObjectStore)
- `development/planning/import_objects.md` (Slice 4B.3)
- `development/planning/implementation_plan.md` §17 (Deferred Work)

> **Governance note:** `implementation_plan.md` currently defers
> `ImportMetadata` persistence on `StoredObject` to Phase 8 and definition
> `default_tags` to 4B.3.5+. Implementing Delivery A now anticipates those
> items and was explicitly approved by the user. This document does not
> modify `implementation_plan.md`, `next_steps.md`, or any approved
> architecture specification.

---

## 1. Problem Statement

The Unified Import Window captures the selected source paths correctly in
`ImportRequest.source.paths`. Handlers also populate `ImportMetadata`
(including `source_reference = str(path)`). However, the canonical object
record does not retain this information:

- `ImportObjectHandler.handle()` receives `ImportObjectCommand.import_metadata`
  but does not pass it to `DomainObjectStore.add()`.
- `StoredObject` has no provenance field, so source location is lost for Mesh
  imports (the `Mesh` payload carries no path). It survives only incidentally
  for Volume (`Volume.provenance.source_reference`) and placeholder payloads
  (`.path`).
- `StoredObject.tags` is never populated during import:
  - `PreparedImportObject` has no `tags` field.
  - `ImportSubcategoryDefinition` has no `default_tags` field, and the loader
    and schema do not read it.
  - Handlers produce no tags, and `ImportObjectHandler` passes no tags to the
    store.
- DICOM raw tags are intentionally not preserved; only curated fields are
  mapped to `ImageMetadata` (`architecture/imaging` contract). That remains
  out of scope here.

This blocks Phase 8 project persistence from serializing provenance and
import-assigned tags consistently.

---

## 2. Scope

### 2.1 In scope (Deliveries A–C)

| Item | Delivery |
|---|---|
| Canonical provenance value object accessible from Domain | A |
| `StoredObject.import_metadata` and `DomainObjectStore.add()` support | A |
| Propagation through commit, restore, and duplicate handlers | A |
| "Show in explorer" resolving source reference from `StoredObject` | A |
| `PreparedImportObject.tags` (handler-produced tags) | B |
| Definition `default_tags` in model, loader, schema | B |
| Deterministic merge of definition + handler tags in the service | B |
| `ImportObjectCommand.tags` and commit into `StoredObject.tags` | B |
| End-to-end verification and documentation consistency | C |

### 2.2 Out of scope (deferred)

| Item | Deferred to |
|---|---|
| Persistent object payloads, metadata, tags, and source assets on disk | Phase 8 (Delivery D) |
| Source persistence policy (external reference vs. project copy) | Dedicated ADR before Phase 8 persistence |
| DICOM raw tag preservation / anonymization policy | Dedicated ADR / imaging work |
| Normalizing or canonicalizing stored source paths | Decision in Delivery D |
| Adding clinical tag values to packaged TOML definitions | Requires clinical/content approval |
| Additional import origins (`from_project`, `online`, etc.) | Future import work |
| Undo/redo of imports | Requires dedicated ADR |

---

## 3. Architectural Decisions Required

### 3.1 Provenance value object location (blocks Delivery A)

`StoredObject` is in `domain/scene/` and must not import `application/`.
`tests/architecture/test_dependency_boundaries.py::test_domain_imports_no_higher_layers`
enforces this. `ImportMetadata` currently lives in
`application/importing/contracts.py`.

**Recommended option A1 — move the canonical model to Domain.**
- Create `src/cranioz/domain/scene/object_provenance.py` (or
  `domain/provenance.py`) containing the frozen `ImportMetadata` dataclass
  (only `datetime`, `str`, `tuple` fields; no higher-layer dependencies).
- Re-export `ImportMetadata` from `application/importing/contracts.py` and
  `ui/dialogs/system/import_contracts.py` so existing imports remain valid.
- Keeps a single canonical model without duplication.

**Alternative A2 — introduce domain `ObjectProvenance` and map from
`ImportMetadata`.**
- Semantically explicit, but duplicates concepts and requires mapping in the
  service/handler.

Recommendation: **A1** for the smallest coherent change.

### 3.2 Tag validation policy

For `default_tags` in TOML definitions, recommend:
- Reject non-list values and non-string items via `ImportDefinitionError`.
- Reject empty/whitespace-only items.
- Deduplicate preserving order.
- Absence of `default_tags` yields `()`.

### 3.3 Planning document updates

If Deliveries A–C are approved, updating `implementation_plan.md` and
`import_objects.md` (planning) to record the anticipation requires explicit
authorization. Approved architecture specifications must not be changed
without separate approval.

---

## 4. Delivery A — Provenance on `StoredObject`

### Objective
Preserve `ImportMetadata` (source name, format, reference/path, timestamp,
hash, units, coordinate system, processing notes) on the canonical stored
object.

### Steps

1. **Domain provenance model**
   - Add `domain/scene/object_provenance.py` with `ImportMetadata`
     (per decision A1) or `ObjectProvenance` (per A2).
   - Re-export from `application/importing/contracts.py`.

2. **`StoredObject` and `DomainObjectStore`**
   - `src/cranioz/domain/scene/domain_object_store.py`
   - Add `import_metadata: ImportMetadata | None = None` to `StoredObject`.
   - Add optional keyword argument `import_metadata: ImportMetadata | None = None`
     to `DomainObjectStore.add()` and pass it through.
   - Do **not** add `import_metadata` to `_UPDATABLE_FIELDS`: provenance is
     immutable after import, like `classification`.

3. **Scene handlers**
   - `src/cranioz/application/scene/handlers/scene_handlers.py`
   - `ImportObjectHandler.handle()`: pass
     `import_metadata=command.import_metadata` to `store.add()`.
   - `RestoreObjectHandler.handle()`: pass
     `import_metadata=record.import_metadata`.
   - `DuplicateObjectHandler.handle()`: pass
     `import_metadata=source_record.import_metadata`.

4. **Service and command**
   - No signature change required: `ImportApplicationService` already sends
     `prepared.metadata` in `ImportObjectCommand.import_metadata`.
   - Confirm `ImportMetadata` remains immutable and carries `source_reference`.

5. **Source-location consumer**
   - `src/cranioz/editors/builtin/object_list/context_actions.py`
   - Update `_show_in_explorer` / `_source_reference` to read
     `record.import_metadata.source_reference` first, falling back to payload
     inspection for legacy/placeholder objects.

### Tests
- `tests/unit/domain/scene/test_stored_object.py`
  - Default `import_metadata is None`.
  - Record equality includes provenance.
  - `update_record` rejects `import_metadata`.
- `tests/unit/application/scene/test_import_object_handler.py`
  - Committed record preserves `import_metadata`.
  - Compensation behavior unchanged.
- `tests/unit/application/scene/test_object_mutation_handlers.py`
  - Restore and duplicate preserve `import_metadata`.
- `tests/unit/ui/editors/object_list/test_object_list_context_actions.py`
  - "Show in explorer" resolves from `record.import_metadata` when payload has
    no path (Mesh STL case).
- `tests/unit/application/importing/test_service.py`
  - Assert dispatched `ImportObjectCommand.import_metadata` equals handler
    metadata.

### Acceptance criteria
- After an import commit, `StoredObject.import_metadata` equals the handler's
  `ImportMetadata`, including `source_reference`.
- Mesh STL imported via `scans.arches` can reveal its source location.
- Existing atomicity/compensation tests remain green.

---

## 5. Delivery B — Tags in the Import Pipeline

### Objective
Merge definition-declared `default_tags` and handler-produced tags and commit
them to `StoredObject.tags`, without deriving or replacing clinical
classification.

### Steps

1. **Definitions**
   - `src/cranioz/application/importing/definitions/model.py`
     - Add `default_tags: tuple[str, ...] = field(default_factory=tuple)` to
       `ImportSubcategoryDefinition`.
   - `src/cranioz/application/importing/definitions/loader.py`
     - Parse optional `default_tags` from TOML; enforce list-of-strings.
   - `src/cranioz/application/importing/definitions/schema.py`
     - Validate per §3.2 policy.
   - Do not add tag values to packaged TOML files without content approval.

2. **Handler contract**
   - `src/cranioz/application/importing/handler.py`
     - Add `tags: tuple[str, ...] = ()` to `PreparedImportObject`.
     - Existing handlers remain unchanged (default empty).

3. **Service merge**
   - `src/cranioz/application/importing/service.py`
     - Merge `definition.default_tags` followed by `prepared.tags`,
       deduplicating while preserving order (`dict.fromkeys`).
     - Tags remain independent from `ObjectClassification`.

4. **Command and commit**
   - `src/cranioz/application/scene/commands/scene_commands.py`
     - Add `tags: tuple[str, ...] = ()` to `ImportObjectCommand`.
   - `src/cranioz/application/importing/service.py`
     - Populate `tags=` in `ImportObjectCommand`.
   - `src/cranioz/application/scene/handlers/scene_handlers.py`
     - `ImportObjectHandler.handle()` passes `tags=command.tags` to
       `store.add()`.
   - `RestoreObjectHandler` and `DuplicateObjectHandler` already copy `tags`.

### Tests
- `tests/unit/application/importing/test_definitions_model.py`
  - Default `default_tags == ()`.
- `tests/unit/application/importing/test_definitions_loader.py`
  - Loads `default_tags`; absent yields `()`; invalid type raises
    `ImportDefinitionError`.
- `tests/unit/application/importing/test_definitions_schema.py`
  - Valid and invalid `default_tags` cases.
- `tests/unit/application/importing/test_service.py`
  - Merge of definition + handler tags, order and deduplication.
  - `ImportObjectCommand.tags` populated.
- `tests/unit/application/scene/test_import_object_handler.py`
  - `StoredObject.tags` receives command tags.
- `tests/unit/application/importing/test_handlers_mesh.py`
  - `test_handlers_volume.py`: default handler tags are `()`.

### Acceptance criteria
- Imported objects receive merged tags in `StoredObject.tags`.
- No duplicate tags; deterministic order.
- Clinical classification is unchanged and never inferred from tags.

---

## 6. Delivery C — End-to-End Verification

### Steps
- Add an integration test covering the full flow:
  `ImportRequest` → `ImportApplicationService` → registered handler →
  `ImportObjectCommand` → `ImportObjectHandler` → `DomainObjectStore` + `Scene`.
  Assert the resulting `StoredObject` has:
  - canonical `classification`,
  - `import_metadata.source_reference`,
  - merged `tags`.
- Confirm `ObjectListEditor` presents `StoredObject.tags` (existing canonical
  path) without additional UI changes.
- Update docstrings in modified modules to reflect the new contracts.

### Files affected (A–C)

| File | Change |
|---|---|
| `src/cranioz/domain/scene/object_provenance.py` (new) | Canonical provenance model (per A1) |
| `src/cranioz/application/importing/contracts.py` | Re-export `ImportMetadata` |
| `src/cranioz/ui/dialogs/system/import_contracts.py` | Re-export compatibility |
| `src/cranioz/domain/scene/domain_object_store.py` | `import_metadata` field and `add()` argument |
| `src/cranioz/application/scene/handlers/scene_handlers.py` | Propagate metadata and tags on commit/restore/duplicate |
| `src/cranioz/application/importing/handler.py` | `PreparedImportObject.tags` |
| `src/cranioz/application/importing/definitions/model.py` | `default_tags` field |
| `src/cranioz/application/importing/definitions/loader.py` | Parse `default_tags` |
| `src/cranioz/application/importing/definitions/schema.py` | Validate `default_tags` |
| `src/cranioz/application/importing/service.py` | Tag merge and command population |
| `src/cranioz/application/scene/commands/scene_commands.py` | `ImportObjectCommand.tags` |
| `src/cranioz/editors/builtin/object_list/context_actions.py` | Source reference from `StoredObject` |
| Tests listed in §4–§6 | New/updated coverage |

---

## 7. Delivery D — Project Persistence (Phase 8, separate approval)

This plan prepares the in-memory canonical record. Persisting it to disk is
separate work and requires its own approval.

1. **Source persistence ADR**
   - Decide between external reference (provisional policy) and copying source
     assets into the project.
   - Address portability, missing/moved files, and lifecycle.
2. **Persistence contract**
   - `scene.json` currently persists only membership, hierarchy, transform, and
     relationships (`infrastructure/scene/scene_serialization.py`). Define
     where `StoredObject` (payload, classification, display properties, tags,
     `import_metadata`) is persisted.
3. **Schema evolution**
   - Bump schema version or add compatible fields; older projects without
     provenance/tags load with defaults (`None`, `()`).
4. **Privacy and LGPD**
   - Source paths can contain patient-identifying folder names. Define what
     may be persisted or logged (consider hashing or relativizing paths).
5. **Tests**
   - Persistence round-trip, legacy project compatibility, moved/missing
     source paths, and external-reference vs. copy behavior.

---

## 8. Verification Plan (Deliveries A–C)

Run focused validation only for affected areas:

```powershell
uv run pytest tests/unit/domain/scene tests/unit/application/scene tests/unit/application/importing tests/unit/ui/editors/object_list tests/integration/importing
uv run ruff check .
uv run ruff format --check .
uv run mypy src
```

Report actual pass/fail counts and any failures. Do not weaken tests or
clinical criteria to make checks pass.

---

## 9. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Domain importing application layer | Resolve decision §3.1 (A1 recommended); architecture test guards it |
| Breaking existing imports/tests | Re-export `ImportMetadata`; keep default `import_metadata=None` and `tags=()` |
| Provenance mutated after import | Exclude from `update_record` allowlist |
| Source paths contain PHI | Treat as sensitive; define logging/persistence policy in Delivery D |
| Paths become invalid when files move | External-reference semantics documented in ADR; consider missing-source handling |
| Tags confused with classification | Keep separate fields and contracts; test that classification is untouched |
| Scope creep into Phase 8 | Keep Deliveries A–C in-memory only; persistence gated by Delivery D approval |

---

## 10. Approval Checklist

Before implementation starts, confirm:

- [x] Decision §3.1: A1 (move `ImportMetadata` to Domain) — approved and implemented.
- [x] Approval to implement Delivery A now — approved and implemented.
- [x] Tag validation policy (§3.2) — deferred to Delivery B.
- [ ] Whether planning documents (`implementation_plan.md`, `import_objects.md`) may be updated to record the scope change — not done (requires separate authorization).
- [ ] Whether Delivery D is to be planned separately under Phase 8 — deferred.

Delivery A status: **implemented**. Source code changes verified with tests, ruff, and mypy.
No source code, planning status, or approved architecture document has been
modified beyond Delivery A.
