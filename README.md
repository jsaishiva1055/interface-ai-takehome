# Interface.ai Take-Home

This project is a small prototype of an AI agent that can learn how to complete a task on a web application and then repeat the same task later without needing the AI again.

For the demo, I built a simple **LegacyBank Admin** application. The task is straightforward:

> Find the savings balance for a member using their member ID.

The interesting part is how the system learns and reuses that workflow.

## How it works

There are two main parts: **discovery** and **replay**.

During discovery, Gemini looks at the current webpage and decides what action should happen next. Playwright performs that action in the browser.

For example:

```text
Goal: Find the savings balance for member 77777

Gemini observes the page
        ↓
Fill the member ID
        ↓
Click Search
        ↓
Observe the next page
        ↓
Extract the savings balance
```

Once the workflow succeeds, the system saves it as a structured JSON capability.

During replay, Gemini is not used at all. The saved capability is loaded and Playwright follows the recorded steps directly.

```text
Discovery

Goal → Gemini → Playwright → LegacyBank
                         ↓
                  Capability JSON


Replay

Input → Capability JSON → Playwright → Result
```

This means the expensive and less deterministic AI reasoning is used to discover the workflow, while repeated executions can stay predictable.

## Human handoff

I also wanted to handle cases where automation cannot continue by itself.

Member `77777` is a special demo case that requires human verification.

When the agent reaches that page, it stops and asks for human help:

```text
HUMAN HANDOFF REQUESTED

Goal: Find the savings balance
Reason: LegacyBank requires human verification
```

The browser stays open.

The human clicks **Approve and Continue** in that same browser session and then presses Enter in the terminal.

The agent gets control back, observes the updated page, and continues from where it stopped.

The handoff is also recorded under the `evidence/` directory.

## Capability artifact

After a successful discovery, the reusable workflow is saved here:

```text
artifacts/discovered_get_savings_balance.json
```

A simplified example looks like this:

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
  "steps": [
    {
      "action": "fill",
      "target": {
        "primary": "#member-id",
        "strategy": "css_id"
      },
      "value": "{{member_id}}"
    },
    {
      "action": "click",
      "target": {
        "primary": "#search-button",
        "strategy": "css_id"
      }
    },
    {
      "action": "extract",
      "target": {
        "primary": "#savings-balance",
        "strategy": "css_id"
      },
      "output": "savings_balance"
    }
  ]
}
```

The member ID is a parameter instead of being hardcoded into the workflow. Because of that, a workflow discovered with one member can be replayed with another member.

The artifact is also versioned so its structure can evolve over time.

## Deterministic replay

Replay is intentionally simple.

It loads the capability, substitutes the runtime input, and executes the recorded steps with Playwright.

No Gemini request is made during replay.

Run it with:

```bash
python -m app.replay
```

A successful result looks like:

```json
{
  "status": "success",
  "success": true,
  "outputs": {
    "savings_balance": "$8,725.50"
  }
}
```

The replay also checks the expected success condition before reporting success.

## Error handling

Not every run should be treated as either success or a crash.

For example, member `99999` does not exist.

The application returns:

```text
Member not found
```

The replay engine recognizes this as a normal business outcome and returns a structured result instead of throwing an application error.

For temporary browser timeouts, the executor retries the operation once.

If the expected UI element still cannot be found, the run becomes a hard failure. The result includes the failed step, expected target, and error information.

For debugging, the system also saves a screenshot and DOM snapshot when a hard failure happens.

## Safety

The agent is intentionally restricted.

It can only operate on the local demo application:

```text
127.0.0.1:8000
```

Only known routes and supported browser actions are allowed.

Actions such as these are explicitly treated as risky and blocked:

```text
transfer_money
submit_payment
delete
```

Runtime member IDs are redacted from persisted replay logs:

```json
{
  "member_id": "[REDACTED]"
}
```

The bank application and all member information used in this project are synthetic test data.

## Evidence

The `evidence/` directory contains examples from actual runs.

It includes successful replay results, human handoff records, business outcomes, hard failure results, screenshots, and DOM snapshots.

This makes it possible to see what happened during a run without depending only on terminal output.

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
│   └── main.py        # Local LegacyBank application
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

The application will run locally at:

```text
http://127.0.0.1:8000
```

### 4. Run discovery

In a second terminal:

```bash
source .venv/bin/activate
python -m app.agent
```

A browser opens and Gemini starts deciding the actions.

The current demo uses member `77777`, which intentionally triggers the human handoff.

When asked for human verification:

1. Click **Approve and Continue** in the browser.
2. Return to the terminal.
3. Press Enter.

The agent then continues in the same browser session.

After a successful discovery, the capability is written to:

```text
artifacts/discovered_get_savings_balance.json
```

### 5. Run deterministic replay

```bash
python -m app.replay
```

Replay loads the saved capability and performs the workflow without asking Gemini what to do.

## Main technologies

The project uses:

- Python
- FastAPI for the demo application
- Playwright for browser automation
- Gemini 3.6 Flash for discovery
- Pydantic for typed capability models
- JSON for capabilities and run evidence

## A note about Gemini limits

The discovery step requires a Gemini API key.

Free-tier Gemini accounts can occasionally return quota or availability errors. This only affects discovery.

Once a capability has been created, replay does not depend on Gemini and can continue running deterministically.