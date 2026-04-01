# Test Strategy: Voice-first Telegram LangGraph Agent Builder & Executor

## 1. Document Information

| Field | Value |
|-------|-------|
| Project Name | Voice-first Telegram LangGraph Agent Builder & Executor |
| Document Version | 1.0 |
| Specification Version | 0.1 |
| Date | 2026-04-01 |

## 2. Purpose

This document defines the overall testing approach for the Voice-first Telegram LangGraph Agent system. It explains what will be tested, which test levels will be used, how requirements will be covered, what will be automated, and which quality gates must be satisfied before release.

## 3. Scope

### 3.1 In Scope

- Telegram bot voice and text message intake (FR-1)
- Speech-to-text transcription and transcript persistence (FR-2)
- Goal normalization and structured intent extraction (FR-3)
- Human-in-the-loop clarification and interrupt flows (FR-4, FR-5, FR-9, FR-10)
- Task planning, decomposition to atomic actions (FR-6)
- Tool registry, capability matching, and binding (FR-7)
- Per-step critic evaluation and delivery gating (FR-8)
- Workflow compilation (spec YAML and Python code generation) (FR-11, FR-12)
- Auto-repair loop for generated code (FR-11, FR-12)
- Artifact creation and delivery (Google Docs, Telegram fallback)
- Sandboxed code execution (NFR-10)
- Performance: response latency, concurrent runs (NFR-1, NFR-9)
- Reliability: idempotent persistence, STT fallback, deterministic repair (NFR-2, NFR-3, NFR-11)
- Security: secret isolation in sandbox, timeout enforcement (NFR-10)

### 3.2 Out of Scope

- Load testing at production scale (>1000 concurrent users)
- Real external API integration testing (OpenAI, Google Docs, Telegram API)
- UI/UX testing of Telegram client rendering
- Mobile device compatibility testing
- Database migration testing
- Infrastructure provisioning and deployment pipeline testing
- Third-party LLM output quality evaluation

## 4. System Overview

The system is a Telegram bot backend that accepts voice or text messages, transcribes speech, extracts user intent, plans and decomposes tasks into atomic actions (LLM, tool, code, user_input), retrieves and binds tools, builds executable LangGraph workflows, executes them with per-step quality control via a critic, auto-repairs generated code on failure, and delivers results as artifacts to Telegram and/or external systems like Google Docs.

The system operates in two modes:
- **Task Execution Mode**: one-shot task execution via a runtime graph
- **Workflow Authoring Mode**: generates reusable workflow specs and Python code

## 5. Requirements Overview

**Functional Requirements (FR-1 through FR-12):** Define what the system must do - from accepting voice/text input, through planning and execution, to artifact delivery and auto-repair.

**Non-Functional Requirements (NFR-1 through NFR-11):** Define how well the system must perform - response latency, idempotency, fault tolerance, sandboxing, traceability, and reproducibility.

## 6. Test Objectives

1. Verify that all 12 functional requirements are correctly implemented
2. Validate critical business workflows: voice-to-artifact, interrupt-resume, repair loop
3. Ensure system behavior is stable under expected conditions (10+ concurrent runs)
4. Verify performance constraints (response latency, planning speed)
5. Validate security constraints (sandbox isolation, secret stripping)
6. Verify reliability properties (idempotency, fallback behavior, deterministic repair)
7. Ensure traceability of every execution step (input, output, critic verdict, retries)
8. Provide confidence for safe changes and releases via automated regression testing

## 7. Test Levels and Test Types

### 7.1 Unit Testing

**Purpose:** Validate isolated business logic, data models, and individual service methods.

**Coverage:**
- Pydantic state model validation (RunState, NormalizedGoal, AtomicAction, etc.)
- Enum completeness (RunStatus, ActionType, CriticVerdict, ErrorClass, etc.)
- RunManager CRUD operations
- Planner goal normalization and mode detection
- Decomposer action validation rules
- ToolRegistry registration, lookup, and binding logic
- StepCritic verdict logic (pass/retry/escalate based on result quality)
- BuildCritic file validation and traceback classification
- RepairService loop mechanics and attempt tracking
- WorkflowCompiler code generation and syntax validity
- RuntimeExecutor action dispatch and interrupt handling
- ArtifactService creation, rendering, and fallback delivery
- Sandbox compile/run checks and environment restriction
- InMemoryQueue publish/consume/subscribe mechanics
- Telegram webhook parsing (extract_update_type, extract_chat_id, etc.)
- TelegramBot message handling and interrupt formatting
- MessageRouter dispatch logic

### 7.2 Integration Testing

**Purpose:** Validate interaction between multiple services in realistic flows.

**Coverage:**
- Intake-to-plan pipeline: text/voice input -> goal normalization -> plan creation -> decomposition
- Tool binding and compilation pipeline: plan -> tool registry -> compiler -> 4 Python files
- Execution with critic: actions -> executor -> critic evaluation -> verdict handling
- Build and repair pipeline: generated files -> build critic -> repair loop -> validation
- Artifact delivery pipeline: create -> render -> deliver (with fallback)
- Telegram routing pipeline: webhook update -> message router -> bot handlers

### 7.3 End-to-End Testing

**Purpose:** Validate complete user workflows from message intake to artifact delivery.

**Coverage:**
- Full text message pipeline: text -> goal -> plan -> tools -> execute -> artifact -> deliver
- Full voice message pipeline: voice -> STT -> goal -> plan
- Ambiguous goal clarification flow: ambiguous input -> clarification request -> NOT failed status
- Execution with user_input interrupt: execute -> pause at user_input -> resume after response
- Workflow compilation and validation: plan -> compile -> validate all files
- Repair loop for broken code: broken files -> repair loop -> attempts recorded
- Telegram webhook to execution: webhook update -> route -> create run
- Workflow authoring mode: TO-BE description -> detect mode -> generate spec and code

### 7.4 Non-Functional Testing

**Purpose:** Validate system qualities beyond functional correctness.

**Types:**
- **Performance testing:** First response latency (< 5s), planning latency (< 1s), concurrent run handling (10 runs)
- **Security testing:** Sandbox environment variable stripping, timeout enforcement, default settings contain no secrets
- **Reliability testing:** Idempotent run creation, STT error fallback (no crash), deterministic repair logging, max repair attempts enforcement

## 8. Requirement-to-Test-Level Mapping

| Requirement ID | Requirement Summary | Unit | Integration | E2E | Performance | Security | Monitoring |
|---|---|---|---|---|---|---|---|
| FR-1 | Accept voice and text messages | Yes | Yes | Yes | No | No | No |
| FR-2 | Transcribe speech and save transcript | Yes | Yes | Yes | No | No | No |
| FR-3 | Build normalized goal | Yes | Yes | Yes | No | No | No |
| FR-4 | Missing info -> waiting_for_user | Yes | Yes | Yes | No | No | No |
| FR-5 | User questions as user_input steps | Yes | Yes | Yes | No | No | No |
| FR-6 | Decompose to atomic actions | Yes | Yes | Yes | No | No | No |
| FR-7 | Match tools by capabilities | Yes | Yes | No | No | No | No |
| FR-8 | Delivery only after critic-check | Yes | Yes | Yes | No | No | No |
| FR-9 | Human interrupt as first-class node | Yes | Yes | Yes | No | No | No |
| FR-10 | User response -> typed state update | Yes | No | Yes | No | No | No |
| FR-11 | Min 3 auto-repair attempts | Yes | Yes | Yes | No | No | No |
| FR-12 | Compile + import + smoke after patch | Yes | Yes | Yes | No | No | No |
| NFR-1 | First response <= 5 seconds | No | No | No | Yes | No | No |
| NFR-2 | Idempotent persistence | No | No | Yes | No | No | No |
| NFR-3 | STT errors -> fallback | No | No | Yes | No | No | No |
| NFR-4 | Clarification supports choices + text | Yes | Yes | No | No | No | No |
| NFR-5 | Resume in same thread_id | No | Yes | No | No | No | No |
| NFR-6 | Side effects only through tool-nodes | Yes | No | No | No | No | No |
| NFR-7 | Traceability per step | No | Yes | No | No | No | No |
| NFR-8 | Interrupt survives restart | No | No | No | No | No | Yes |
| NFR-9 | Reply latency <= 3 sec | No | No | No | Yes | No | No |
| NFR-10 | Sandboxed subprocess | Yes | No | No | No | Yes | No |
| NFR-11 | Deterministic repair logging | Yes | No | Yes | No | No | No |

## 9. Test Priorities

| Priority | Meaning | Requirements |
|----------|---------|--------------|
| High | Critical for business value, safety, or core workflow | FR-1, FR-2, FR-3, FR-6, FR-8, FR-11, FR-12, NFR-1, NFR-10 |
| Medium | Important but not release-blocking | FR-4, FR-5, FR-7, FR-9, FR-10, NFR-2, NFR-3, NFR-11 |
| Low | Useful but not critical | NFR-4, NFR-5, NFR-6, NFR-7, NFR-8, NFR-9 |

Priority is assigned based on:
- **High:** Core pipeline (intake -> plan -> execute -> deliver) and safety (sandbox, repair)
- **Medium:** Error handling, human-in-the-loop, tool matching
- **Low:** UX polish, monitoring, performance edge cases

## 10. Test Environment

- **Local developer environment:** Python 3.11+, pytest, all tests runnable without external services
- **CI pipeline:** Automated test suite runs on every commit/PR
- **Dependencies:** All external services (Telegram API, OpenAI, Google Docs) are mocked or stubbed
- **Database:** In-memory storage (RunManager dict) for unit/integration tests
- **Queue:** InMemoryQueue for async message testing
- **Sandbox:** Real subprocess execution with restricted environment and timeouts

## 11. Test Data Strategy

- **Valid inputs:** Standard voice/text messages, well-formed goals, complete plans
- **Invalid inputs:** Empty messages, missing chat_id, ambiguous goals with missing fields
- **Boundary values:** Max repair attempts (3), empty action lists, empty tool registry
- **Error data:** Syntax-broken Python files, invalid YAML, missing required files
- **Tracebacks:** Sample SyntaxError, ImportError, RuntimeError, routing errors
- **Security inputs:** Sensitive environment variables for sandbox stripping tests
- **Performance data:** 10 concurrent run creation, latency measurement

## 12. Automation Strategy

The project prioritizes automation of:
1. **Unit tests** for all models, services, and utilities (133 tests)
2. **Integration tests** for all cross-service pipelines (31 tests)
3. **E2E tests** for complete user workflows (10 tests)
4. **Non-functional tests** for performance, security, reliability (10 tests)

**Total automated tests: 184**

Manual testing will remain for:
- Exploratory testing of real Telegram bot interaction
- Visual review of Google Docs output formatting
- Real LLM response quality evaluation
- Production environment smoke testing

## 13. Entry and Exit Criteria

### 13.1 Entry Criteria

- All source code modules are implemented and importable
- Test fixtures and sample data are prepared
- pytest and all test dependencies are installed
- No unresolved merge conflicts in test files

### 13.2 Exit Criteria

- All 184 automated test cases executed
- No open critical defects (unit or integration level)
- All E2E scenarios pass
- Performance thresholds met (response < 5s, planning < 1s)
- Security checks pass (sandbox isolation, secret stripping)
- Coverage report generated

## 14. Quality Gates

1. All unit tests pass (133/133)
2. All integration tests pass (31/31)
3. All E2E tests pass (20/20)
4. No critical security findings (sandbox isolation verified)
5. Performance thresholds within limits (first response < 5s)
6. Code coverage >= 70% on `app/` source code
7. All repair loop tests confirm max 3 attempts respected

## 15. Risks and Limitations

1. External integrations (Telegram API, OpenAI, Google Docs) are mocked; real API behavior may differ
2. LLM output quality is not evaluated in automated tests; planner/critic use simplified logic
3. Performance tests measure in-memory operations; real latency with LLM calls will be higher
4. Sandbox tests use real subprocess execution; CI environments may have different restrictions
5. Database persistence is tested with in-memory storage; real PostgreSQL behavior not covered
6. Human interrupt persistence across service restarts (NFR-8) requires real checkpointer testing
7. Generated code repair relies on LLM patching; placeholder implementation always returns same code

## 16. Deliverables

| Deliverable | Location |
|-------------|----------|
| Test Strategy Document | `docs/test_strategy.md` |
| Traceability Matrix | `docs/traceability_matrix.md` |
| Unit Tests (133) | `tests/unit/` |
| Integration Tests (31) | `tests/integration/` |
| E2E Tests (20) | `tests/e2e/` |
| Test Fixtures | `tests/conftest.py`, `tests/fixtures/` |
| Sample Test Data | `tests/fixtures/sample_data.py` |
| pytest Configuration | `pyproject.toml` |
