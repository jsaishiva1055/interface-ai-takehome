# 1 Architecture

I kept the architecture intentionally small so I could build and demonstrate the full workflow end to end.

The project has a local FastAPI application called LegacyBank that represents a legacy banking application without an API. Playwright is responsible for interacting with the application through the browser.

During discovery, Gemini 3.6 Flash acts as the decision-making layer. The agent observes the current page, sends that observation together with the goal to Gemini, receives a structured action, validates the action through the safety layer, and then executes it with Playwright.

The basic discovery loop is:

Goal → Observe → Gemini decides → Safety check → Playwright acts → Observe again

After a successful discovery, the actions are converted into a typed capability artifact and stored as JSON.

Replay follows a different path. It loads the saved capability and executes the recorded actions directly with Playwright. Gemini is not called during replay. This separation is important because discovery can use flexible LLM reasoning while repeated execution stays deterministic.

The main abstraction seam is between the capability and the executor. Today the executor is Playwright for a web application. A different executor could later support another UI technology while keeping the capability model and orchestration concepts separate.


# 2 Artifact schema

A successful workflow is stored as a versioned capability instead of saving the raw LLM conversation.

The current capability is `get_savings_balance`, version `1.1`.

The artifact contains typed inputs and outputs, ordered actions, parameterized runtime values, target information, and a success condition.

For example, the member ID is stored as `{{member_id}}` instead of storing the member used during discovery. This allows the same capability to be replayed with another member.

Targets are represented with a small target specification:

- `primary` - the selector used by the executor
- `strategy` - how the selector should be interpreted
- `fallback` - a place for an alternate target if needed

For this prototype I use stable CSS IDs such as `#member-id`, `#search-button`, and `#savings-balance`.

The success condition is also part of the artifact. For this capability, `#savings-balance` must be visible before the replay is considered successful.

Versioning the artifact separately from the raw discovery transcript makes the workflow easier to review, test, reuse, and evolve.


# 3 Determinism & error handling

Replay does not ask Gemini what action to perform. It loads the capability JSON, substitutes the runtime input, and executes the saved steps in order.

This makes the replay behavior predictable and easier to debug.

I separated results into different outcomes instead of treating every unexpected state as a crash.

A successful lookup returns `success` with the extracted savings balance.

Member `99999` demonstrates an expected business outcome. The application displays `Member not found`, and replay returns `business_outcome` instead of throwing an unhandled exception.

Playwright timeout operations also have a bounded retry. If a temporary timeout occurs, the action is attempted one more time.

If the expected element still cannot be found, the run returns `hard_failure`. The result records the failed step, expected target, observed problem, and Playwright error.

For hard failures I also save a screenshot and DOM snapshot in the evidence directory. This gives more debugging information than an exception message alone.


# 4 Heterogeneity & multi-tenant

The prototype only implements one web application, but I tried to keep the reusable workflow separate from the application implementation.

The capability describes what actions should happen and how targets are identified. Playwright is the current executor.

For a larger system, capabilities could be associated with metadata such as vendor, tenant, application version, and capability version.

For example, two banks may perform the same business operation but use different legacy applications. They could share the same logical capability while specializing the target definitions for each vendor or application version.

Application drift can be detected through failed targets and success conditions. A changed UI would produce a structured failure instead of silently reporting success. That failure could trigger review or a new discovery run.

I did not implement a full multi-tenant platform because I wanted to keep the take-home focused on a working vertical slice.


# 5 Escalation & handoff

I implemented a real human handoff using the same live Playwright browser session.

Member `77777` intentionally triggers a page that requires human verification.

When the agent detects this state, it pauses and creates a handoff request containing the goal, current step, and reason for escalation.

The browser is not closed or recreated. The human receives control of the existing browser, clicks `Approve and Continue`, and then presses Enter in the terminal.

Control is then returned to the agent. The agent observes the updated state and continues the workflow from the same session.

A structured handoff record is saved under `evidence/`.

For a production system, the terminal prompt would be replaced by an operator interface, but the important control-transfer mechanism is already demonstrated here.


# 6 Safety

The prototype uses an explicit allowlist rather than allowing unrestricted browser automation.

The agent is restricted to the local LegacyBank host and known application routes. Actions are also checked before execution.

Supported actions include `fill`, `click`, and `extract`.

Examples of risky actions such as `transfer_money`, `submit_payment`, and `delete` are explicitly blocked by the safety policy.

Runtime member IDs are redacted from persisted replay evidence. Failure evidence also masks sensitive member ID elements before the screenshot or DOM is stored.

The LegacyBank application uses synthetic test members and balances. No real banking credentials, accounts, or customer information are used.

In production I would extend this layer with more detailed action risk levels, confirmation policies for irreversible operations, authentication controls, secret management, and stronger PII classification.


# 7 Cuts

I intentionally kept the scope small and focused on demonstrating the complete workflow rather than building a production platform.

I did not implement desktop application automation, distributed workers, a full operator dashboard, production authentication, persistent multi-tenant storage, or automatic selector healing.

The current handoff interface is terminal based. A production implementation would provide an operator UI with session ownership and auditing.

Target robustness currently uses stable CSS IDs with a schema that supports a fallback. A larger implementation could add accessibility selectors, semantic targeting, confidence scoring, and controlled selector recovery.

The recorder is focused on the savings-balance capability rather than being a completely generic workflow compiler.

Given more time, I would first improve discovery evidence and selector recovery, then add tenant/vendor/version metadata and a real operator handoff interface.

The goal of this submission was to keep each core requirement thin but real: LLM-driven discovery on a live UI, a reusable typed artifact, deterministic replay, structured error handling, safety checks, evidence, and same-session human escalation.