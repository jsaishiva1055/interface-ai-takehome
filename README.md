# Interface.ai Take-Home

This project is a small prototype of an AI agent that can learn how to complete a task on a web application and then repeat the same task later without needing the AI again.

For the demo, I built a synthetic **LegacyBank Operations** application that represents an internal banking system without an API.

The main task is:

> Find the savings balance for a member using their member ID.

The project demonstrates LLM-driven discovery, reusable capability artifacts, deterministic replay, structured error handling, safety controls, evidence collection, and same-session human handoff.

## How it works

There are two main execution paths: **discovery** and **replay**.

During discovery, Gemini observes the current webpage and decides what action should happen next. Before execution, the action is checked by the safety layer. Playwright then performs the action in the live browser.

```text
Goal
  ↓
Observe page
  ↓
Gemini decides next action
  ↓
Safety check
  ↓
Playwright executes
  ↓
Observe again
  ↓
Success
  ↓
Capability JSON
```

A successful discovery is converted into a structured, versioned capability instead of saving the raw LLM conversation as the reusable workflow.

Replay follows a different path:

```text
Runtime Input
     ↓
Capability JSON
     ↓
Safety checks
     ↓
Playwright
     ↓
Checkpoint
     ↓
Structured Result
```

Gemini is not used during replay.

This lets the system use flexible LLM reasoning to discover a workflow once while keeping repeated executions predictable and easier to debug.

## Human handoff

Member `77777` demonstrates a human-in-the-loop workflow.

After the agent searches for this member, LegacyBank displays a manual verification requirement.

The agent pauses and creates a handoff request containing information such as:

```text
Goal
Current step
Reason for escalation
```

The same Playwright browser remains open.

The human clicks **Approve and Continue** in that existing browser session and then presses Enter in the terminal.

Control returns to the agent, which observes the updated page and continues the workflow.

A structured handoff record is saved under `evidence/`.

## Capability artifact

After successful discovery, the reusable workflow is saved to:

```text
artifacts/discovered_get_savings_balance.json
```

The current capability is version `1.1`.

A simplified example is:

```json
{
  "name": "get_savings_balance",
  "version": "1.1",
  "inputs": [
    {
      "name": "member_id",
      "type": "string",
      "required": true
    }
  ],
  "outputs": [
    {
      "name": "savings_balance",
      "type": "string"
    }
  ],
  "steps": [
    {
      "action": "fill",
      "target": {
        "primary": "#member-id",
        "strategy": "css_id",
        "fallback": null
      },
      "value": "{{member_id}}"
    },
    {
      "action": "click",
      "target": {
        "primary": "#search-button",
        "strategy": "css_id",
        "fallback": null
      }
    },
    {
      "action": "extract",
      "target": {
        "primary": "#savings-balance",
        "strategy": "css_id",
        "fallback": null
      },
      "output": "savings_balance"
    }
  ],
  "success_condition": {
    "target": {
      "primary": "#savings-balance",
      "strategy": "css_id",
      "fallback": null
    },
    "condition": "visible"
  }
}
```

The member ID is represented as `{{member_id}}` instead of being hardcoded.

Because of this, a capability discovered using one member can be replayed with another member ID.

The artifact contains typed inputs and outputs, ordered actions, target information, and an explicit success condition.

## Deterministic replay

Replay loads the saved capability and executes the recorded steps directly with Playwright.

There are no Gemini decisions during replay.

A member ID can be passed from the command line:

```bash
python -m app.replay 12345
```

A successful runtime result looks like:

```json
{
  "status": "success",
  "success": true,
  "outputs": {
    "savings_balance": "$4,350.00"
  }
}
```

Before reporting success, replay verifies the capability's expected success condition.

Runtime output can be returned to the caller, while persisted evidence redacts sensitive output values.

## Replay scenarios

The synthetic LegacyBank application contains several scenarios for exercising different execution paths.

### Normal success

```bash
python -m app.replay 12345
```

The workflow completes normally and extracts the savings balance.

### Recoverable temporary error

```bash
python -m app.replay 88888
```

The first account lookup displays a temporary service issue.

Replay recognizes the recoverable state, performs a bounded retry using the application's retry control, and continues the deterministic workflow.

The step log records the recoverable condition, recovery action, and recovery status.

### Restricted account

```bash
python -m app.replay 66666
```

The application returns an account restriction.

Replay does not continue blindly. It returns a structured result with:

```text
status: escalation_required
```

This represents a condition that requires additional authorization rather than a normal automation failure.

### Member not found

```bash
python -m app.replay 99999
```

LegacyBank displays:

```text
Member not found
```

This is treated as an expected business outcome.

Replay returns:

```text
status: business_outcome
```

instead of crashing.

## Error handling

Replay distinguishes between successful execution, expected business outcomes, recoverable conditions, escalation conditions, and hard failures.

A temporary service issue can be retried in a bounded way.

A restricted account stops automated processing and returns an escalation result.

A missing member returns a business outcome.

If an expected UI target still cannot be found or another unrecoverable Playwright error occurs, replay returns a structured `hard_failure`.

Failure information includes the failed step, expected target, observed problem, and error information.

For richer debugging evidence, hard failures also save a screenshot and DOM snapshot.

## Safety

The agent is intentionally restricted to the local synthetic application.

Allowed host:

```text
127.0.0.1:8000
```

Only known application routes and supported browser actions are allowed.

Supported browser actions include:

```text
fill
click
extract
```

Examples of risky actions that are explicitly blocked include:

```text
transfer_money
submit_payment
delete
```

Safety checks are applied before browser actions and around navigation-sensitive execution paths.

Runtime member IDs are redacted from persisted replay evidence.

Persisted extracted output values are also redacted:

```json
{
  "outputs": {
    "savings_balance": "[REDACTED]"
  }
}
```

Before hard-failure screenshots or DOM snapshots are stored, known member information and balance elements are masked.

All members, account information, and balances in LegacyBank are synthetic test data. No real banking credentials or customer information are used.

## Evidence

The `evidence/` directory contains saved examples from actual runs.

Evidence can include:

- discovery execution logs
- deterministic replay results
- capability examples
- human handoff records
- business outcomes
- recoverable error information
- hard failure results
- failure screenshots
- failure DOM snapshots

This provides a reviewable record of what the system did without depending only on terminal output.

## Demo scenarios

The local application includes synthetic member records for testing different behaviors.

| Member | Scenario |
|---|---|
| `12345` | Normal successful account |
| `11111` | Negative checking balance |
| `22222` | Credit card balance |
| `77777` | Human verification / handoff |
| `88888` | Temporary recoverable service error |
| `66666` | Restricted account |
| `99999` | Member not found |

The additional account data is only used to make the local legacy application behave more like a real internal system.

## Project structure

```text
interface-ai-takehome/
├── app/
│   ├── agent.py       # Gemini discovery loop
│   ├── recorder.py    # Creates capability artifacts
│   ├── replay.py      # Deterministic replay
│   ├── models.py      # Typed models
│   ├── safety.py      # Safety checks
│   └── handoff.py     # Human handoff
│
├── demo_app/
│   └── main.py        # Synthetic LegacyBank application
│
├── artifacts/         # Saved capabilities
├── evidence/          # Run evidence and failure data
├── tests/
├── requirements.txt
├── REPORT.md
└── README.md
```

## Running the project

### 1. Create the environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure Gemini

Create a `.env` file in the project root:

```text
GEMINI_API_KEY=your_api_key_here
```

The real `.env` file is ignored by Git.

### 3. Start LegacyBank

In the first terminal:

```bash
source .venv/bin/activate
python -m uvicorn demo_app.main:app --reload --port 8000
```

The application runs locally at:

```text
http://127.0.0.1:8000
```

### 4. Run discovery

In a second terminal:

```bash
source .venv/bin/activate
python -m app.agent
```

A browser opens and Gemini begins the observe-decide-act loop against the live application.

The current discovery demo uses member `77777`, which intentionally triggers human handoff.

When human verification is requested:

1. Click **Approve and Continue** in the open browser.
2. Return to the terminal.
3. Press Enter.

The agent then resumes in the same browser session.

After successful discovery, the capability is written to:

```text
artifacts/discovered_get_savings_balance.json
```

Discovery evidence is also written under:

```text
evidence/
```

### 5. Run deterministic replay

Normal successful replay:

```bash
python -m app.replay 12345
```

Recoverable temporary error:

```bash
python -m app.replay 88888
```

Restricted account:

```bash
python -m app.replay 66666
```

Expected business outcome:

```bash
python -m app.replay 99999
```

Replay loads the saved capability and performs the workflow without asking Gemini what to do.

## Main technologies

The project uses:

- Python
- FastAPI
- Playwright
- Gemini 3.6 Flash
- Pydantic
- JSON capability and evidence artifacts

## A note about Gemini limits

Discovery requires a Gemini API key.

API availability and quota limits can occasionally affect the discovery run.

This does not affect deterministic replay after a capability has already been created because replay does not make Gemini decisions.