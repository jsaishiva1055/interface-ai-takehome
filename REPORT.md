# 1 Architecture

I kept the architecture intentionally small so I could demonstrate the complete workflow end to end.

The project contains a local FastAPI application called LegacyBank Operations that represents a legacy banking application without an API. All members and balances in this application are synthetic test data.

Playwright interacts with the application through its actual browser UI.

During discovery, Gemini 3.6 Flash acts as the decision-making layer. The agent observes the current page, sends that observation together with the goal to Gemini, receives a structured action, validates the action through the safety layer, and executes it with Playwright.

The discovery loop is:

Goal → Observe → Gemini decides → Safety check → Playwright acts → Observe again

After successful discovery, the actions are converted into a typed, versioned capability artifact and stored as JSON.

Replay follows a separate execution path. It loads the saved capability, substitutes runtime parameters, validates actions, and executes the recorded steps directly with Playwright. Gemini is not called during replay.

This separation allows discovery to use flexible LLM reasoning while repeated execution remains deterministic and easier to test and debug.

The main abstraction seam is between the capability and the executor. The current executor uses Playwright for a web application. A future implementation could support other UI technologies while keeping the capability representation and orchestration concepts separate.


# 2 Artifact schema

A successful workflow is stored as a structured capability rather than treating the raw LLM transcript as the reusable artifact.

The current capability is `get_savings_balance`, version `1.1`.

The artifact contains typed inputs and outputs, ordered actions, parameterized runtime values, target specifications, and an explicit success condition.

For example, the member ID is stored as `{{member_id}}` rather than storing the specific member used during discovery. This allows the same capability to be replayed with different runtime member IDs.

Targets use a small structured specification:

- `primary` - the selector used by the executor
- `strategy` - how the selector should be interpreted
- `fallback` - an optional alternate target

The current prototype uses stable CSS IDs such as `#member-id`, `#search-button`, and `#savings-balance`.

The success condition is also stored in the artifact. For the current capability, `#savings-balance` must be visible before replay reports success.

Keeping the capability versioned and separate from the raw discovery conversation makes the workflow easier to review, test, reuse, and evolve.


# 3 Determinism & error handling

Replay does not ask Gemini what action should happen next. It loads the capability JSON, substitutes the runtime member ID, and executes the saved actions in order.

The runtime member ID can be supplied from the command line, allowing the same capability to exercise different application states.

I intentionally distinguish between different outcomes instead of treating everything as either success or an exception.

A normal member lookup returns `success` and the requested savings balance.

Member `99999` demonstrates an expected business outcome. LegacyBank displays `Member not found`, and replay returns `business_outcome` rather than throwing an application error.

Member `88888` demonstrates a recoverable application-level failure. The first lookup returns a temporary service issue. Replay recognizes that known state, performs a bounded deterministic retry through the application's retry control, and continues execution. The replay log records the recoverable condition, recovery action, and recovery status.

Member `66666` demonstrates an account state where automation should not continue. Replay detects the restricted account and returns `escalation_required` because additional authorization is needed.

Playwright timeout operations also have bounded retry behavior.

If an expected target still cannot be found or another unrecoverable browser error occurs, the run returns `hard_failure`. The structured result includes the failed step, expected target, observed problem, and error information.

For hard failures, the system also saves a screenshot and DOM snapshot. Sensitive member and balance elements are masked before this evidence is persisted.

This provides richer debugging information while keeping replay behavior bounded and predictable.


# 4 Heterogeneity & multi-tenant

The prototype implements one web application, but I kept the reusable capability separate from the application implementation.

The capability describes the ordered actions, parameterized values, target specifications, output shape, and success condition. Playwright is the current execution mechanism.

In a larger system, capabilities could include metadata for vendor, tenant, application version, and capability version.

Two financial institutions might perform the same logical operation but use different legacy applications. The logical capability could remain similar while target definitions or specialized versions differ by vendor, tenant, or application version.

Application drift can be detected through failed targets and success conditions. If a UI changes, replay should produce a structured failure instead of silently reporting success. That failure could trigger human review, capability specialization, or a new discovery run.

The `TargetSpec` model also leaves a seam for fallback targeting. This prototype primarily uses stable CSS IDs, but a larger implementation could add accessibility selectors, semantic targeting, or controlled selector recovery.

I did not implement a full multi-tenant platform because I wanted the take-home to remain a focused working vertical slice.


# 5 Escalation & handoff

I implemented human handoff using the same live Playwright browser session.

Member `77777` intentionally triggers a manual verification state during discovery.

When the agent detects this condition, it pauses and creates a structured handoff request containing the goal, current step, and reason for escalation.

The browser is not closed or recreated. The human receives control of the existing browser session, clicks `Approve and Continue`, and then presses Enter in the terminal.

Control is returned to the agent. The agent checks the resulting application state, observes the updated page, and continues the workflow in the same session.

A structured handoff record is stored under `evidence/`.

The restricted account scenario demonstrates a second escalation concept during deterministic replay. Member `66666` produces `escalation_required` instead of allowing automation to continue through a state requiring additional authorization.

The current human interaction is intentionally minimal. In production, the terminal prompt could be replaced with an operator interface that provides session ownership, auditing, screenshots, and explicit hand-back controls. The prototype focuses on demonstrating the underlying same-session control transfer.


# 6 Safety

The prototype uses an explicit allowlist rather than unrestricted browser automation.

The agent is restricted to the local LegacyBank host and known application routes. Browser actions are also checked before execution.

Supported actions include `fill`, `click`, and `extract`.

Examples of risky actions such as `transfer_money`, `submit_payment`, and `delete` are explicitly blocked by the safety policy.

Safety checks are applied before browser actions, and URL checks are also performed around navigation-sensitive execution and handoff paths.

Runtime member IDs are redacted from persisted replay evidence.

Persisted replay output values are also redacted while the runtime result can still return the extracted value to the caller.

For hard-failure evidence, known member ID, member name, and balance elements are masked before screenshots or DOM snapshots are stored.

The LegacyBank application uses only synthetic test members and balances. No real customer credentials, accounts, or personally identifiable information are required.

In a production implementation, I would extend this layer with action risk classifications, confirmation policies for irreversible operations, stronger PII classification, authentication and authorization controls, secret management, and more detailed audit policies.


# 7 Cuts

I intentionally kept the scope small and focused on demonstrating a complete vertical slice rather than building a production automation platform.

I did not implement desktop application automation, distributed workers, persistent multi-tenant storage, production authentication, a full operator dashboard, or automatic selector healing.

The current human handoff interface uses the terminal. A production implementation would provide a dedicated operator interface with session ownership and auditing.

Target robustness currently relies primarily on stable CSS IDs. The artifact schema provides a fallback field, but automated fallback resolution is not implemented.

The recorder is focused on the savings-balance capability rather than being a completely generic workflow compiler.

The synthetic LegacyBank application includes additional scenarios such as temporary service failure, restricted accounts, missing members, negative balances, and credit-card balances. These scenarios exist to exercise execution behavior without expanding the project into unrelated banking functionality.

Given more time, I would improve selector recovery and capability specialization, then add tenant/vendor/application-version metadata and a richer operator handoff interface.

The goal of this submission was to keep every core requirement thin but real: genuine LLM-driven discovery against a live UI, a typed and versioned reusable artifact, deterministic replay without LLM decisions, structured business and failure outcomes, recoverable execution, safety controls, evidence, and same-session human escalation.