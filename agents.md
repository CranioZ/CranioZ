# AGENTS.md
# CranioZ — Guidelines for AI Agent Development

## 1. Purpose

This document defines the operational guidelines for AI agents contributing to the CranioZ project.

All agents must follow these instructions when analyzing, creating, modifying, or debugging the project's code and documentation.

The primary objectives are:
- To maintain architectural consistency.
- To minimize unnecessary code changes.
- To optimize token consumption without compromising implementation quality.
- To keep development tasks focused and subject to independent verification.
- To treat testing as an integral part of development; Whenever appropriate, new files or functions should be accompanied by corresponding tests to validate system robustness.
- To define a restricted scope of actions, test them, and carry them through to completion.

These guidelines apply regardless of the AI ​​model or development tool being used.

## 2. General Development Principles

1. Be concise and objective in all development activities.
2. Prioritize minimal, targeted changes over sweeping refactors.
3. Preserve the existing architecture, naming conventions, and established patterns.
4. Do not introduce unnecessary abstractions, dependencies, files, or complexities.
5. Reuse existing implementations and components whenever appropriate.
6. Do not modify code unrelated to the task at hand.
7. Do not assume that a technically feasible change is necessarily architecturally desirable.
8. If requirements are unclear, request clarification rather than proceeding based on assumptions. Whenever possible, consolidate all relevant questions into a single message. **The agent must resolve the requested issue by making the smallest appropriate change.**

## 3. Documentation-Driven Workflow

The documentation located in the `..` directory serves as the primary reference for development.

Before implementing or modifying code, the agent must:

1. Identify the relevant documentation.
2. Read only the documents necessary for the task at hand.
3. Understand the intended architecture, responsibilities, and implementation status.
4. Verify that the proposed changes align with previously established decisions.

Documentation should guide the implementation; it must not be rewritten simply to justify an implementation that contradicts previously established decisions.

### 3.1 User Interface (UI) Implementation

When implementing or modifying user interface elements:

- Existing UI prototypes and design documentation serve as the primary visual references.
- Follow the documented layout, hierarchy, spacing, visual conventions, and interaction patterns.
- Reuse existing widgets and components whenever possible.
- Consult the widget catalog before creating new UI components.
- Do not redesign elements or introduce new visual patterns on your own without approval from a developer.

If a prototype does not cover an important interaction or visual detail, discuss the proposed solution before making significant design decisions.

### 3.2 Incomplete or Conflicting Documentation

If the documentation is incomplete, contradictory, or insufficient:

1. Identify the specific issue.
2. Explain its impact on the implementation.
3. Present a concise proposal.
4. Wait for approval from a developer when an architectural or structural decision is required.

## 4. Code Development Guidelines

### 4.1 Token Efficiency and Context Management

The development environment may operate using models with limited context windows and varying token costs. Agents must optimize consumption.