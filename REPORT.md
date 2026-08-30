# 1 Architecture

I built the project around two main flows: discovery and replay.

During discovery, the user gives the agent a goal. Gemini observes the current page and decides one browser action at a time. Before the action runs, it goes through the safety checks. Playwright then performs the action in the live browser.

The discovery flow is:

```text
Goal
→ Observe page
→ Gemini decides an action
→ Safety check
→ Playwright performs the action
→ Observe again
→ Task succeeds
→ Save capability
```

For the demo, I built a synthetic application called LegacyBank Operations. It represents an internal banking application that does not have an API.

The main capability in this project is finding a member's savings balance using a member ID.

After a successful discovery run, the workflow is saved as a structured capability.

Replay is different from discovery. It does not use Gemini to decide what to do. It loads the saved capability and performs the recorded steps directly with Playwright.

```text
Runtime input
→ Capability
→ Safety checks
→ Playwright
→ Success check
→ Structured result
```

I kept the demo application separate from the automation code.

`app/` contains the agent, replay, safety, recorder, models, and handoff logic.

`demo_app/` contains the synthetic banking application, member data, scenarios, templates, and styles.

This keeps the automation system separate from the application it is operating.

# 2 Artifact schema

A successful discovery run creates a reusable capability artifact.

The current artifact is version `1.1`.

The artifact contains:

- capability name and version
- typed inputs
- typed outputs
- ordered actions
- target information
- success condition

For example, the member ID is stored as:

```text
{{member_id}}
```

instead of storing the member ID used during discovery.

This allows the same capability to be replayed with another member.

Each action also contains a target specification. The current implementation mainly uses stable CSS IDs.

For example:

```json
{
  "primary": "#savings-balance",
  "strategy": "css_id",
  "fallback": null
}
```

I included the `fallback` field as a place where another targeting strategy could be added later.

The saved artifact is intentionally separate from the raw Gemini interaction. Replay only needs the structured capability.

# 3 Determinism & error handling

Replay is deterministic because Gemini is not used to make decisions during replay.

The system reads the saved capability and performs the actions in order.

For a normal member such as `12345`, replay fills the member ID, clicks search, extracts the savings balance, and verifies the success condition.

I also added different scenarios to test how replay behaves when the normal path changes.

A missing member is treated as a business outcome instead of a system failure.

A temporary service error is treated as recoverable. Replay retries the application request and continues.

A restricted account or frozen savings account returns:

```text
escalation_required
```

A member with no savings account returns:

```text
business_outcome
```

A member with multiple savings accounts returns:

```text
clarification_required
```

The system does not automatically choose one of the savings accounts because that would be guessing.

I also added non-blocking business warnings.

For example, a member may have a credit card that is over its limit or has a past-due payment. Those conditions are recorded as warnings, but they do not stop a savings-balance lookup when the savings balance is still available.

If Playwright cannot find an expected element, it performs a bounded retry.

If the problem still cannot be recovered, replay returns a structured:

```text
hard_failure
```

The failure result includes information such as the current step, expected target, observed problem, and error.

A failure screenshot and DOM snapshot can also be saved for debugging.

# 4 Heterogeneity & multi-tenant

This prototype only implements one synthetic web application, but I tried to keep the automation logic separate from the LegacyBank application.

In a larger system, different banks or vendors could have different applications, layouts, routes, and selectors.

The capability model provides a place to handle those differences.

For example, capabilities could eventually be organized by:

- vendor
- tenant
- application version
- capability version

The target model also separates the selector from the action itself.

Today it mainly uses a CSS ID:

```text
primary
strategy
fallback
```

A production version could add other targeting strategies or fallback selectors when an application's UI changes.

Capabilities could also be shared when applications are similar and specialized when a specific tenant or version behaves differently.

I did not implement a full multi-tenant system because I wanted to keep the take-home focused on the end-to-end workflow.

# 5 Escalation & handoff

Member `77777` demonstrates the human handoff flow.

After the agent searches for this member, LegacyBank displays a manual verification requirement.

Instead of failing or opening a new browser, the agent pauses and keeps the same Playwright session open.

The handoff request contains information about the current goal, step, and reason for the handoff.

The human can then interact with the same browser and click:

```text
Approve and Continue
```

After completing the manual action, the human returns to the terminal and presses Enter.

Control is returned to the agent.

The agent observes the updated page and continues from the same browser session.

A structured handoff record is also saved as evidence.

For this prototype, the terminal is used as the simple operator interface. A production system could replace this with an operator dashboard while keeping the same control-transfer idea.

# 6 Safety

The automation is intentionally limited to the local synthetic LegacyBank application.

The allowed host is:

```text
127.0.0.1:8000
```

Known application routes are allowlisted.

Browser actions are also checked before execution.

The main supported actions are:

```text
fill
click
extract
```

Risky actions such as money transfers, payment submission, and deletes are blocked.

The project also avoids persisting sensitive runtime information where possible.

Member IDs are redacted from saved replay evidence.

Extracted output values are redacted before evidence is written to disk.

Known member and balance elements are masked before failure screenshots and DOM snapshots are saved.

The LegacyBank data itself is completely synthetic. The project does not use real customer data, real banking credentials, or a real banking website.

# 7 Cuts

I intentionally kept the project focused on a small end-to-end implementation instead of trying to build a production platform.

Some things I did not implement are:

- desktop application automation
- a distributed worker system
- a full multi-tenant platform
- authentication and user management
- a full operator dashboard
- automatic selector healing
- advanced fallback targeting
- production secret management
- large-scale capability storage
- automatic capability migration between application versions

The human handoff uses the terminal as the operator control instead of a separate UI.

The artifact includes a fallback target field, but automatic fallback selection is not implemented.

The recorder is also focused on the savings-balance capability instead of being a completely generic workflow compiler.

These were intentional cuts so I could spend more time on the main requirements: real LLM-driven discovery, a structured capability artifact, deterministic replay, error handling, safety, evidence, and same-session human handoff.