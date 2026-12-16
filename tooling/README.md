# Shared tooling

Holds the documentation agents, their orchestrator, the reasoning interface, and deterministic tools. Regression tests live in `tests/`. Existing pod instructions define agent responsibilities; [Verification](../methodology/verification.md) governs result handling.

[checks_preflight.py](checks_preflight.py) implements configuration preflight for the `ai-pdlc-checks/0.3` , `/0.4` and `/0.5` profiles: schema/meta-schema validity, checks structure, package reference, unique check IDs, operation definitions, collections, selector paths and operand types. It supports Draft 2020-12 schemas with local JSON Pointer references and the explicitly registered shared business-logic schema and the declared property/`[*]` selectors. Unsupported selector shapes fail configuration; remote schemas are not fetched.

Package preflight also requires an unconditional `header.family` with one supported `const` and a matching marker in `template.yaml`. Orchestration caches this check only while all four package inputs and the shared business-logic schema remain unchanged, including the seed. The artifact validator repeats the schema-family check with configuration validation; it does not need the seed to validate an already filled artifact. Coverage of [family obligations](../templates/TEMPLATE-RULES.md#per-family-validation) remains a package-review responsibility; family checks are not automatically inherited, and Markdown seeds are not supported by this preflight.

Run from the repository root with Python 3.11+ (required by the pinned dependencies; tested on 3.13). These commands use the Windows virtual environment path; on POSIX use `.venv/bin/python` instead of `.venv/Scripts/python`.

```sh
python -m venv .venv
.venv/Scripts/python -m pip install -r tooling/requirements.txt
.venv/Scripts/python tooling/checks_preflight.py templates/use-case
.venv/Scripts/python tooling/validate_artifact.py templates/use-case path/to/candidate.yaml --output path/to/new-evidence.json
```

Run the tests from `tooling/` so the tool modules are importable, then return to the repository root:

```sh
cd tooling
../.venv/Scripts/python -m unittest discover -s tests -p "test_*.py"
cd ..
```

Preflight exits `0` for valid configuration and `2` for configuration failure. It does not check an artifact.

[validate_artifact.py](validate_artifact.py) runs preflight, L0, L1 with format assertions, then all declared L2 checks. L0/L1 failure stops dependent checks. Its declared operations implement the versioned checks contract; no model is called. It reads inputs without changing them and emits JSON evidence, optionally creating a new file with `--output`; existing evidence is never overwritten.

The report contains `execution`, `configuration`, `checks`, `local_result`, and `unfinished`, with SHA-256 pins in `input_refs`, `rule_refs`, and `executor.source_refs`, plus installed dependency versions. Each check records its level, result and all findings with paths and affected element IDs. Configuration/tool failure has no artifact result; completed checks are retained and missing checks listed. L3 is unfinished in this local report because it requires the separate project-aware executor below. Evidence files can be retained in `workspace/evaluations/reports/` and referenced from the work item's `report.yaml` under [Working File Layout](../methodology/WORKING-FILE-LAYOUT.md).

Artifact validator exit codes: `0` = local L0-L2 pass; `1` = local error, incomplete or review (read the individual results); `2` = configuration/tool failure. Neither exit `0` nor `local_result: pass` establishes approval, source coverage, L3 completion, or readiness for another pod. Orchestration applies Verification and the existing gates; the tool does not retry, modify candidates, or make human decisions.

## Project initialization

[init_project.py](init_project.py) creates the project and its first assignment using the existing record contracts. Supply actual authorized settings; it does not select policies, risk, reviewers, executors or limits.

```sh
.venv/Scripts/python tooling/init_project.py <project>-aipdlc --product "Project name" --adoption-mode brownfield-0 --policy <policy.yaml> --authority <authority.yaml> --risk-register <risk-register.yaml> --assignment <assignment.yaml>
```

The four input files are operator-supplied records, not extra framework configuration formats:

| Input | Required content / computed fields |
| --- | --- |
| `--policy` | Existing `policy` record: limitations, L4 requirement, gates, R0 sampling decision and reviewers. |
| `--authority` | Existing `authority` record with named humans and roles. |
| `--risk-register` | Existing `risk_register` for the supplied product, including the first work item's explicit classification decision. |
| `--assignment` | Existing `assignment` fields. `risk_ref` and source `digest` values may be omitted; the tool calculates them and rejects conflicting supplied values. `baseline.repository` is required; the tool resolves the supplied commit/revision, or `HEAD` when `baseline.commit` is omitted, to a full commit hash. All other fields remain explicit. |

Relative source and baseline repository paths are resolved against the assignment input file's directory. Existing context/counter pins must resolve under their declared project/framework root; the tool does not install dependencies or choose a token counter. An explicit `counter: null` remains missing budget verification and will block reasoning under the existing runtime rules.

The initializer validates schemas and uses the runtime's existing cross-record/package checks in a temporary directory before writing destination files. It writes exactly `README.md`, `project.yaml`, `policy.yaml`, `authority.yaml`, `workspace/risks/risk-register.yaml` and the work item's `description.yaml`. Pins refer to the installed relative paths and exact bytes. Original sources are read for hashes; snapshots, reports, decisions, candidates and `projection/` are created by later operations.

Exit `0` returns `initialized` or `unchanged`; record/file failures return `2` with an error. Repeating equivalent resolved inputs preserves existing bytes and timestamps; changed sources, Git baseline or settings are conflicts, not an instruction to reset the project. Publication uses the existing project writer lock and never overwrites a file. An I/O failure may leave some matching initialization files; a retry creates only missing files and refuses any differing file. Temporary validation files are cleaned on normal completion or exceptions. Initialization establishes configuration, not authenticated authority, approval, model readiness or a completed conversion; it creates no Git commit.

## Projection generation

`trace_catalog.py` also builds the documentation views defined in [Working File Layout](../methodology/WORKING-FILE-LAYOUT.md#projection-vs-workspace). It reads the initialized project, retained source map/snapshots and all registered canonical package revisions. The trace catalog includes separate coverage proposals and pinned report references; it does not mark unverified proposals as accepted links. It creates `projection/manifest.yaml`, `artifacts.yaml`, `trace-catalog.yaml`, `specifications/index.md` and byte-identical copies under `specifications/<package>/`. The [shared schemas](../schemas/README.md) define the three YAML records. Native packages additionally export retained content as `.schema.json`, `.openapi.json`, `.asyncapi.json`, `.tokens.json` or `.feature`; these are rebuildable copies, including drafts, not approvals. Other specialized pod views remain unimplemented.

```sh
.venv/Scripts/python tooling/trace_catalog.py <project> --rebuild
.venv/Scripts/python tooling/trace_catalog.py <project> --check-projection
```

The normal orchestrator rebuilds views on `completed` and returns the manifest pin. Explicit rebuilding is also available for retained drafts; it does not run reasoning, repeat L0-L4, select an accepted version or grant approval. Historical invalid drafts and their raw links remain visible. Canonical work-item reports remain the owners of check results, findings and decision references.

`--check-projection` writes no project records and reports `current` (exit 0) or `stale` (exit 1), including additions to the canonical inventory. Missing/malformed inputs and tool failures return exit 2. Run this check before consuming views; only manifest-listed files are the generated output set. Rebuild uses the same project writer lock, verifies retained hashes and refuses unrecognized edits or unfinished agent transactions. Missing inputs fail before publication. Files already matching planned bytes are reused, preserving timestamps. Obsolete generated files are removed only when listed by the prior manifest and still matching its digest.

The manifest is written last. Publication is atomic per file, not across the whole set: an I/O interruption can leave mixed files, which fail freshness checking. Retry with unchanged inputs to finish publication; a manifest is not by itself proof that its outputs are current. Existing illustrative skeletons are not runtime records; the tools do not overwrite placeholder/manual content or fabricate missing settings to migrate them.

## Agent orchestration

The bounded route uses the existing instructions and [shared record profile](../schemas/README.md). Prepare authorized records through [Project initialization](#project-initialization) or supply existing valid records; no business or authority defaults are generated. Do not copy synthetic test approvals or counters into a real project.

```sh
.venv/Scripts/python tooling/validate_records.py assignment <project>/workspace/work-items/WI-001-example/description.yaml
.venv/Scripts/python tooling/orchestrate.py <project> WI-001-example
.venv/Scripts/python tooling/trace_catalog.py <project> <candidate.yaml> --output <new-evidence.json>
```

`orchestrate.py` invokes the agents and continues until completion, a human gate, missing input, or pending reasoning. It selects work and authorized corrections; each agent prepares its bounded input, uses tools, calls the reasoning adapter, checks the return and saves its result. Agents have no private conversation history or model-selected workflow transitions.

Knowledge groups the assigned source portions. Authorized Product Strategy groups run before Requirements groups; each producer receives only its own editable candidates and needed read-only dependencies. `scope.artifact_refs` supplies exact existing canonical dependencies; related context produced from the same source scope is also attached to Requirements; other same-assignment contexts are offered for explicit applicability selection and bounded retrieval. `scope.editable_artifact_refs` authorizes exact existing owners; read-only refs never grant write permission. Unsupported groups stay unfinished. The service-only inventory digest detects concurrent ownership changes without putting every artifact's contents in the model input. Producers may propose exact existing coverage through `handling.covered_by`. Target/source resolution is recorded as `L3-coverage`; independent L4 is required before reuse completes, even without new candidates. Existing bytes/revisions and approval status are preserved. See [Existing coverage](../methodology/traceability.md#existing-coverage).

With the default `FileReasoning` adapter, `await_response` gives `model_input` and `reply_to` paths. Send only the contents of `model_input` to the reasoning model. Save its `{status, message, payload}` at `reply_to` and run the same command again. The agent constructs the CRP envelope, applies its result, and the orchestrator continues to the next boundary automatically. Do not write reports, IDs, approvals or the CRP envelope on the model's behalf. This replaces only reasoning, not execution of the agents or orchestration.

For a provider integration, supply a `ReasoningAdapter` to `orchestrate.run(project, work_item, reasoning=adapter)`. Its `respond(model_input, executor, exchange)` returns the same content result or `None` while awaiting it. A synchronous adapter lets the full chain run in one invocation. Executor configuration selects the assigned identity and verified budget; no provider is selected by default. All adapters must preserve the counted input and configured overhead. This interface is implemented and tested with synthetic reasoning; an actual provider client is not included.

| Tool | Responsibility |
| --- | --- |
| `init_project.py` | Validate supplied initialization records, derive pins/source hashes/Git baseline, create the project and first assignment without overwriting existing files or executing agents. |
| `validate_records.py` | Strict YAML and shared-schema validation, file pins and safe record writes; shared request-budget/input and response-content checks before reasoning and return application. |
| `source_intake.py` | Verify expected source bytes, retain snapshots, allocate source/fragment IDs and exact line locators. The controller applies gates before invoking intake. Standalone intake is a tool, not an authorization check. |
| `trace_catalog.py` | L3 reference checks; separately, build/check deterministic documentation projections from retained records. Rendering does not establish L3 success. |
| `agents.py` | `KnowledgeAgent`: index/group sources; `ProductStrategyAgent`: project/correct authorized strategy packages; `RequirementsAgent`: project/correct authorized requirement packages; `VerifierAgent`: compare sources/candidates through L4 reasoning and validate the returned scope. Each uses the existing instructions, bounded CRP and explicit write boundary. |
| `agent_tools.py` | Shared deterministic ID/version allocation, recoverable writes and L0-L3 dispatch/evidence reuse. |
| `reasoning.py` | Model-agnostic adapter contract, file adapter, measured-input enforcement, content validation and retained reasoning evidence. |
| `orchestrate.py` | Select agents and bounded tasks, enforce policy/gates, limit correction attempts and assess completion. |

`completed` covers only the requested operation and listed limitations. Internally, `response_applied` is a saved portion and triggers continuation. `blocked` and `human_gate` identify missing inputs/checks/decisions. CLI exit codes are `0` for completion, pending reasoning or explicit cancellation, `1` for a recorded stop, `2` for a tool/contract failure; a successful process is not approval. Applicable gates and recommendations are retained in the report. Gate decisions bind to the emitted `basis_digest`; adding evidence alone does not change candidate bytes. Named reviewers must match pinned authority records and cannot be the author. Gates and input pins are rechecked after reasoning before agent writes.

For `human_gate`, the authorized human records the emitted gate ID, operation, boundary and basis digest in the existing `decisions-gates.yaml`, with their named role, outcome, reason and evidence pins. A question gate uses the reason as its answer. Rerun the same command: only a matching `approve` without unresolved conditions resumes dependent work. Rejected, stale or absent decisions do not resume it. Unrelated source groups may progress while a question waits.

For `specification_acceptance`, the controller stages exact approval revisions in the work item's `deltas/`, retargets links within the set, and runs L0-L4 against those bytes. Required gates review the same set. Publication copies it unchanged into canonical storage and retains acceptance evidence in `report.accepted`. External canonical dependencies need current accepted evidence; otherwise acceptance is blocked. Subsequent consumers use exact references, not an implicit latest version. Retained basis snapshots preserve historical evidence; current applicable policy, reviewer authority, risk and revocations are checked before reuse. Unrelated risk-register appends do not revoke prior acceptance. Publication requires a registered exact content commit and creates no commit/merge. Architecture readiness is evaluated only when the assignment supplies its explicit minimum; coding readiness is not implemented.

Known L2/L3/L4 errors return to the owning producer only with `correct` permission and within the explicitly assigned correction-attempt limit. Earlier versions/results survive. A typed `needs_input` distinguishes context retrieval, business decision, configuration gap and scope/risk change. Retrieval uses `limits.context_requests` without spending correction attempts; only business questions invoke PO. Configuration/scope gaps require an explicit fix/reassessment. An approved business answer resumes its owner within the correction budget and rechecks the result. Changed completed assignments, unsupported policies or absent executors require explicit reconciliation; they do not trigger policy relaxation. `--cancel-request "reason"` retains and cancels an unapplied request, for example after fixing missing budget configuration. It does not undo completed portions. Changing already-processed scope/authority is not automated; use a separately authorized work item/reconciliation rather than editing history.

Requests pin source/assignment/rule versions. Replies with stale pins, wrong request IDs, or out-of-scope writes do not advance work. Raw reasoning outputs are retained and pinned from accepted agent responses. Resume reuses a saved model result rather than calling reasoning again. Interrupted multi-file application retains a transaction; the next command verifies before/after hashes and finishes it. A process killed while holding the project lock requires the operator to confirm that its recorded PID is no longer active before removing that lock. Agents execute locally in one process with separate explicit inputs; this is not physical process isolation, a distributed scheduler or a security sandbox.

The shared record profile is `0.10.0`; older pending requests pin different code/schema and must be reconciled or explicitly cancelled, not silently resumed under new instructions. Risk register `0.2.0` requires recorded assessment axes and critical exposure under the [Risk Model](../risk-model/risk-model.md#scoring); existing records are not automatically migrated. Non-null drift/non-determinism tolerances are rejected because monitoring is not implemented.

For relevance decisions, supply `scope.purpose` and `scope.project_scope`; both are passed to reasoning and required before a source exclusion can be recorded. New information is not excluded merely because canonical documents lack it. Semantic relevance is still model work; code validates the declared inputs, references and conflicting routing.

Run results, `--status`, and CLI assignment registration include `deferred_work`, a derived project-wide open list. To continue one entry, add `resumes_deferrals: [{work_item: WI-001-example, finding_id: F-0001}]` to a new authorized assignment containing the exact source versions. Registration does not close it. The runtime requires independent L4 and a completed conversion without limitations before closing the original finding with evidence. No background scheduler interprets `revisit`; the explicit continuation authorizes reconsideration, and agents still report unmet prerequisites. See [Deferred processing](../methodology/traceability.md#deferred-processing).

Current limits: local UTF-8 text, the implemented producing routes and package versions in the [Template registry](../templates/TEMPLATE-RULES.md#template-registry), explicit named authority and policy settings; no PDF/DOCX/code extraction, universal representation for arbitrary content, API provider, automatic splitting of a single fragment/candidate, delegated-authority evaluation or Git commit/merge automation. Scoped Specification provides the bounded fallback and optional shared business-logic representation described in [Template Rules](../templates/TEMPLATE-RULES.md#per-family-validation). Raw sources and source gaps are retained. The model configuration/counter and actual reviewer independence must be supplied and verified before a real run; a synthetic `test` executor cannot establish verified conversion. Tests prove control transitions, not model quality.

Package lookup currently selects the installed package by artifact type. Retained artifacts keep their declared version, but revalidating an older version after an incompatible package upgrade requires its matching package snapshot; automatic historical-package resolution is not implemented. L3 reports incomplete when the target structure cannot be verified. Retained bytes and earlier evidence are not migrated or erased.

## Folder intake and operator commands

After initialization, keep original files in a separate input folder. Register another authorized assignment with an empty `scope.sources`; the risk register must already contain its classification. The CLI inventories every file in stable path order, pins its bytes, lists supported UTF-8/unsupported formats, and creates the assignment without invoking agents. `--exclude` accepts an exact relative filename, not a pattern. Unsupported files stay explicit and block intake until extraction or a separately authorized exclusion; PDF/DOCX parsers are not included.

```sh
.venv/Scripts/python tooling/orchestrate.py <project> WI-002-intake --add-assignment assignment.yaml --sources-dir <input-folder>
.venv/Scripts/python tooling/orchestrate.py <project> WI-002-intake --status
.venv/Scripts/python tooling/orchestrate.py <project> WI-002-intake
.venv/Scripts/python tooling/orchestrate.py <project> WI-002-intake --record-decision human-decision.yaml
.venv/Scripts/python tooling/orchestrate.py <project> WI-002-intake --content-commit <hash> --content-repository <repository>
```

A decision file is the existing `decision` schema, filled by the named human against the emitted gate/basis. For a published result, the same command can append a revocation (`reject`/`revise`); a new approval requires reassessment. The CLI checks role, scope and evidence; it does not authenticate a person or manufacture approval. `await_content_commit` identifies staged files that must be committed by the operator. Registration verifies Git blob digests, including newline bytes, and exact staged membership; a commit from another repository/set is insufficient. Re-run the normal command to continue. Read/register commands return exit `0`; recorded holds return `1`, contract/tool failures `2`.

## Expanded template library

The existing Product Strategy agent can produce authorized Project Context, Metric, Idea and Project Risk; Requirements can produce Use Case, Scoped Specification, Glossary, Domain Model, Data Schema and User Story/AC. Each selected package README is pinned and included in the measured input. The seven new routes use existing allocation, correction, risk/gate and projection mechanisms. Other packages support local validation, typed L3 and view generation, but assignments for their unimplemented producer pods are rejected.

Checks `/0.4` add `unique_within`, `unique_by`, `acyclic` and `native_document`. Gherkin syntax uses `gherkin-official==29.0.0` (MIT, no runtime dependencies); parser/compiler success is not step execution. Newer Python releases of that library add a non-MIT runtime dependency, so this version is deliberate. JSON Schema uses the existing validator. Full OpenAPI/AsyncAPI and DTCG validation is not installed and deterministically returns incomplete. The package READMEs state supported profiles and limits.

## Optional FEEL / DMN runtime

`business_logic.py` validates shared contracts and manages immutable DMN companions; `business_logic.cjs` adapts the pinned MIT expression/table engine. `package.json` and `package-lock.json` pin Node 24.19.0 and the dependency tree. Run `npm ci --ignore-scripts --no-audit --no-fund` in `tooling/` before checking these representations. Prose-only artifacts do not invoke Node. The supported S-FEEL/DMN 1.1 subset, limits and model transport are defined once in [Business Logic](../templates/BUSINESS-LOGIC.md).

Local reports retain native input hashes and runtime fingerprints. L3 checks companion integrity; changes invalidate cached evidence. The orchestrator includes companion bytes in producer/verifier inputs and requires them in the registered content commit. Projection rebuild copies exact retained native bytes. Missing tools, unsupported features and unproved table coverage remain incomplete.
