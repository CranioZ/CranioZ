"""Integration tests for the unified import pipeline.

These tests exercise the ImportApplicationService together with a
real ImportRegistry, a real DomainObjectStore, and the real
TaskManager implementations (NoOp for deterministic runs, Qt for the
async worker → GUI → commit path).

See Slice 4B.3.3.
"""
