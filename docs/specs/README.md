# Phased Specifications

This directory holds the normative, phased specifications for **USBIP GUI**.
Each specification is small, incremental, and maps back to
[docs/requirements.md](../requirements.md) and the rules in
[AGENTS.md](../../AGENTS.md).

## Index

| Spec | Title | Status | Traces to |
|---|---|---|---|
| [0001](0001-tooling-and-testing.md) | Tooling, Packaging & Testing Harness | Implemented | NFR-002, NFR-003 |
| [0002](0002-boundary-validation-and-errors.md) | Boundary Validation, Explicit Errors & HTMX Hygiene | Implemented | FR-102, FR-103, FR-105, FR-106, FR-202, FR-203, FR-205, NFR-004, SR-002 |
| [0003](0003-ports-and-service-decoupling.md) | Thin Injectable OS Boundaries & Clean Imports | Implemented | NFR-002, NFR-006 |
| [0004](0004-parsers-and-usbip-compatibility.md) | Parser Contracts & USB/IP Output Compatibility | Implemented | FR-104, FR-202, FR-204, FR-301, FR-302 |
| [0005](0005-service-packaging-and-operations.md) | Service Operations, Defaults & Health Endpoint | Implemented | NFR-005, SR-003, SR-006, OR-001, OR-002, OR-003, OR-004 |

## How to use these specs

1. Implement one spec (or one slice of a spec) per branch/PR.
2. Follow the six-stage workflow in [AGENTS.md](../../AGENTS.md): start with
   RED tests matching the spec's acceptance criteria, then implement the
   smallest GREEN change.
3. Update the status column (`Proposed` -> `In Progress` -> `Implemented`) in
   the PR that completes the spec.
